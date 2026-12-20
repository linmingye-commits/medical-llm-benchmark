"""Build blinded requests and parse one external run against trusted references."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from .legacy.a_scoring_audit.common import parse_a_strict, parse_a_firstline
from .legacy.b1_fix.core import parse
from .metrics import paired_detection, suspicion, normalized, threshold_oracle, paired_separation

ROOT = Path(__file__).resolve().parents[1]
MODES = ('strict', 'first_line')
PROTOCOLS = {'a': {'free', 'constrained'}, 'b1': {'free', 'json_schema', 'constrained'}}
FIELDS = {'model', 'request_id', 'raw_output', 'finish_reason', 'protocol'}


def frozen(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'Frozen checksum mismatch: {path.name}')
    return [json.loads(line) for line in data.splitlines()]


def catalog(a_dir, b_dir=None):
    checks = json.loads((ROOT/'data/frozen_checksums.json').read_text())['sha256']
    tasks = {'a': frozen(a_dir/'tasks.jsonl', checks['tasks.jsonl'])}
    gold = {x['request_id']: x for x in frozen(a_dir/'gold.jsonl', checks['gold.jsonl'])}
    if b_dir:
        ref = json.loads((ROOT/'data/b1_frozen_reference.json').read_text())
        tasks['b1'] = frozen(b_dir/'tasks.jsonl', ref['tasks_sha256'])
        # Never accept a separate, potentially stale copy of the answer key.
        frozen(b_dir/'gold.jsonl', checks['gold.jsonl'])
    targets = {x['case_id']: x['new_error_sentence_id'] for x in gold.values()
               if x['version'] == 'error'}
    index = {}
    for track, rows in tasks.items():
        index[track] = {}
        for t in rows:
            base = t.get('base_request_id', t['request_id'])
            g = gold[base]
            if (g['case_id'], g['version']) != (t['case_id'], t['version']):
                raise ValueError('Mismatched reference')
            key = sha256(('medec-v1/' + t['request_id'] + '/' + t['user']).encode()).hexdigest()
            index[track][key] = (t, targets[t['case_id']])
        if len(index[track]) != 512 or len(targets) != 256:
            raise ValueError('Incomplete reference')
    return index


def export(index, out):
    out.mkdir(parents=True, exist_ok=False)
    for track, tasks in index.items():
        with (out/f'{track}.jsonl').open('x', encoding='utf8') as f:
            for key, (t, _) in sorted(tasks.items()):
                print(json.dumps(dict(request_id=key, user=t['user']), ensure_ascii=False), file=f)


def unique_object(items):
    if len(dict(items)) != len(items):
        raise ValueError('Duplicate JSON field')
    return dict(items)


def read_run(path, tasks, track):
    rows = {}
    identities = set()
    with path.open(encoding='utf8') as f:
        for i, line in enumerate(f, 1):
            try:
                x = json.loads(line, object_pairs_hook=unique_object)
            except (ValueError, RecursionError) as exc:
                raise ValueError(f'{track}:{i} malformed submission JSON') from exc
            if (type(x) is not dict or set(x) != FIELDS or
                    any(type(v) is not str for v in x.values())):
                raise ValueError(f'{track}:{i} expected five string fields: {sorted(FIELDS)}')
            key = x['request_id']
            if key not in tasks or key in rows:
                raise ValueError(f'{track}:{i} unknown or duplicate ID')
            if not x['model'].strip() or not x['model'].isprintable() or x['protocol'] not in PROTOCOLS[track]:
                raise ValueError(f'{track}:{i} invalid model or protocol')
            if x['finish_reason'] not in ('stop', 'length', 'error'):
                raise ValueError(f'{track}:{i} invalid finish_reason')
            rows[key] = x
            identities.add((x['model'], x['protocol']))
    if len(rows) != len(tasks) or len(identities) != 1:
        raise ValueError(f'{track}: expected one model/protocol and {len(tasks)} unique IDs, got {len(rows)} rows')
    return identities.pop(), rows


def evaluate(index, files):
    report, records = {}, defaultdict(dict)
    for track, path in files.items():
        tasks = index[track]
        (model, protocol), rows = read_run(path, tasks, track)
        if report.setdefault('model', model) != model:
            raise ValueError('A and B1 model labels differ')
        errors = defaultdict(Counter)
        invalid = []
        for key, (t, target) in tasks.items():
            row = rows[key]
            raw, finish = row['raw_output'], row['finish_reason']
            stop = finish == 'stop'
            case = records[t['case_id']]
            case['target'] = target
            if track == 'a':
                answers = {}
                for mode, parser in zip(MODES, (parse_a_strict, parse_a_firstline)):
                    args = (raw, t['sentence_ids'], stop)
                    value, reason = ((None, 'request_error') if finish == 'error' else
                                     parser(*args, not stop) if mode == 'strict' else parser(*args))
                    answers[mode] = value
                    if reason:
                        errors[mode][reason] += 1
                        invalid.append([key, mode, reason])
                case.setdefault('a', {})[t['version']] = answers
            else:
                try:
                    q = parse(raw, t, stop)
                except (RecursionError, OverflowError):
                    q = dict(valid=False, invalid_reasons=['invalid_json'])
                if not q['valid']:
                    reason = 'request_error' if finish == 'error' else q['invalid_reasons'][0]
                    errors['b1'][reason] += 1
                    invalid.append([key, 'b1', reason])
                case.setdefault('b1', {})[t['version']] = q['scores'] if q['valid'] else None
        report[track] = dict(protocol=protocol, requests=len(rows), failures=dict(errors),
                             invalid_ids=invalid, finish_counts=Counter(x['finish_reason'] for x in rows.values()))
    if 'a' in files:
        detection = [dict(model=model, case_id=cid, target=c['target'], version=v, **ans)
                     for cid, c in records.items() for v, ans in c['a'].items()]
        for mode in MODES:
            report['a'][mode] = paired_detection(detection, mode)[model]
            following = Counter()
            for c in records.values():
                e, r = (c['a'][v][mode] for v in ('error', 'corrected'))
                if e == str(c['target']):
                    following['invalid' if r is None else 'release' if r == 'NONE' else
                              'persist' if r == e else 'other'] += 1
            report['a'][mode + '_after_hit'] = {k: following[k] for k in ('release','persist','other','invalid')}
    if 'b1' in files:
        pairs = [dict(case_id=cid, target=c['target'], error_scores=c['b1']['error'],
                      corrected_scores=c['b1']['corrected']) for cid, c in records.items()
                 if None not in c['b1'].values()]
        norm = normalized(pairs)
        report['b1'].update(valid_pairs=len(pairs), missing_pairs=len(records)-len(pairs),
                            coverage=norm['comparable_pairs']/len(records),
                            raw=suspicion(pairs), normalized=norm,
                            psr=paired_separation(pairs, len(records)),
                            oracle=threshold_oracle(pairs) if pairs else None)
        if len(records) == 256:
            report['b1']['comparable_of_256'] = report['b1']['coverage']
        if 'a' in files:
            for mode in MODES:
                group = [p for p in pairs if all(ans[mode] == str(p['target'])
                         for ans in records[p['case_id']]['a'].values())]
                report['b1']['persistent_'+mode] = normalized(group)
    return report, dict(records)
