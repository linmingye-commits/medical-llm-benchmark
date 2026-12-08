"""Shared, versioned parsers. No imports from historical experiment directories."""
from pathlib import Path
import hashlib
import json
import math
import os
import re

PARSER_VERSION = 'ascii-strict-v2__firstline-lf-crlf-v2__b1-json-array-v1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def text_sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def read_jsonl(path):
    return [json.loads(s) for s in Path(path).read_text(encoding='utf-8').splitlines() if s.strip()]


def index_unique(rows, key='request_id'):
    result = {r[key]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError('duplicate_' + key)
    return result


def clean_json(value):
    if isinstance(value, float) and not math.isfinite(value):
        return 'Infinity' if value > 0 else '-Infinity' if value < 0 else None
    if isinstance(value, dict):
        return {k: clean_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean_json(v) for v in value]
    return value


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(clean_json(value), ensure_ascii=False, indent=2,
                               allow_nan=False) + '\n', encoding='utf-8')
    os.replace(temp, path)


def write_jsonl(path, rows):
    Path(path).write_text(''.join(json.dumps(clean_json(r), ensure_ascii=False,
                                           allow_nan=False) + '\n' for r in rows), encoding='utf-8')


def answer(text, ids):
    if text == 'NONE':
        return 'NONE', None
    allowed = {str(i) for i in ids}
    if re.fullmatch(r'(?:0|[1-9][0-9]*)', text, flags=re.ASCII):
        return (text, None) if text in allowed else (None, 'out_of_range')
    return None, 'invalid_format'


def parse_a_strict(raw, ids, eos, truncated):
    if truncated or not eos:
        return None, 'truncated_or_missing_eos'
    return answer(raw.strip(), ids)


def parse_a_firstline(raw, ids, eos):
    # ASCII LF or CRLF only. A lone CR, VT, FF, NEL and U+2028/2029 are not
    # delimiters. They cannot silently create a valid prefix answer.
    match = re.search(r'\r?\n', raw)
    if match:
        first = raw[:match.start()].strip(' \t')
    elif eos:
        first = raw.strip(' \t')
    else:
        return None, 'first_line_not_confirmed_complete'
    return answer(first, ids)


def parse_b1(raw, n, eos, truncated):
    if truncated or not eos:
        return None, 'truncated_or_missing_eos'
    def bad_constant(s):
        raise ValueError('non_json_constant:' + s)
    try:
        value = json.loads(raw, parse_constant=bad_constant)
    except (ValueError, TypeError):
        return None, 'invalid_json'
    if not isinstance(value, list):
        return None, 'not_array'
    if len(value) != n:
        return None, 'wrong_length'
    if any(type(x) is not int for x in value):
        return None, 'not_integer'  # bool is deliberately rejected.
    if any(x < 0 or x > 100 for x in value):
        return None, 'out_of_range'
    return value, None


def normalize(scores):
    total = sum(scores)
    return None if total == 0 else [s / total for s in scores]


def midrank(scores, position):
    s = scores[position]
    greater = sum(x > s for x in scores)
    tied = sum(x == s for x in scores)
    return 1 + greater + (tied - 1) / 2


def token_budget(n, config):
    return max(config['min_new_tokens_budget'],
               config['tokens_per_fragment'] * n + config['budget_overhead'])


def check_b1_configs(root):
    configs=[load_json(Path(root)/f'config_{m}.json') for m in ['7b','32b']]
    fields=['dtype','batch_size','attention','seed','do_sample','num_beams',
            'truncation','repetition_penalty','cpu_threads','torch','transformers',
            'min_new_tokens_budget','tokens_per_fragment','budget_overhead']
    for name in fields:
        if configs[0].get(name)!=configs[1].get(name) or name not in configs[0]:
            raise ValueError('cross_model_B1_setting_mismatch:'+name)
    if any('max_new_tokens' in c for c in configs):
        raise ValueError('obsolete_A_output_limit_in_B1_config')
    return True


def verify_manifest(root):
    root = Path(root)
    manifest = load_json(root / 'data_manifest.json')
    for name, h in manifest['sha256'].items():
        if sha(root / name) != h:
            raise ValueError('frozen_data_hash_mismatch:' + name)
    return manifest


def validate_pairs(tasks, gold):
    t, g = index_unique(tasks), index_unique(gold)
    if set(t) != set(g):
        raise ValueError('tasks_gold_request_set_mismatch')
    pairs = {}
    for q, row in t.items():
        v = row['version']
        if v not in {'error', 'corrected'} or not row['sentence_ids']:
            raise ValueError('invalid_task_metadata:' + q)
        if row['sentence_ids'] != list(range(len(row['sentence_ids']))):
            raise ValueError('unexpected_A7_numbering:' + q)
        if row['case_id'] != g[q]['case_id'] or v != g[q]['version']:
            raise ValueError('gold_metadata_mismatch:' + q)
        if v in pairs.setdefault(row['case_id'], {}):
            raise ValueError('duplicate_case_version')
        pairs[row['case_id']][v] = q
        expected = str(g[q]['new_error_sentence_id']) if v == 'error' else 'NONE'
        if g[q]['answer'] != expected:
            raise ValueError('invalid_reference:' + q)
    if any(set(p) != {'error', 'corrected'} for p in pairs.values()):
        raise ValueError('incomplete_input_pair')
    return t, g, pairs
