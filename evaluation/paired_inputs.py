"""Join public blinded inputs to pinned upstream annotations in memory."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from .submission import ROOT, frozen
from .metrics import separates

DATA = ROOT / 'data/MEDEC-MS-Paired'
SPLITS = {'validation': ('val', 256, 'MEDEC-MS-ValidationSet-with-GroundTruth-and-ErrorType.csv'),
          'test': ('test', 269, 'MEDEC-MS-TestSet-with-GroundTruth-and-ErrorType.csv'),
          'train': ('train', 960, 'MEDEC-Full-TrainingSet-with-ErrorType.csv')}


def split_catalog(split, source):
    if not __debug__:
        raise ValueError('Run without -O. Frozen structural checks rely on assertions.')
    # The original standalone preparation script imports its adjacent common.py.
    sys.path.insert(0, str(ROOT/'data/preparation/legacy'))
    try:
        from prepare import PROMPT, REV, normalize_pair
    finally:
        sys.path.pop(0)
    from scripts.prepare_b1 import convert

    spec = json.loads((DATA/'manifest.json').read_text(encoding='utf8'))
    prefix, n, filename = SPLITS[split]
    path = Path(source)/filename
    if not path.is_file():
        raise ValueError(f'Missing {filename}. Run python3 scripts/download_data.py --split {split} '
                         'or use --source-dir pointing to the folder containing the CSV.')
    if REV != spec['revision'] or sha256(path.read_bytes()).hexdigest() != spec['source_sha256'][filename]:
        raise ValueError(f'Upstream revision or SHA-256 mismatch for {split}')
    public = {}
    for k in ('a', 'b1'):
        rel = f'{split}/{k}.jsonl'
        rows = frozen(DATA/rel, spec['sha256'][rel])
        public[k] = {q['request_id']: q['user'] for q in rows}
        if len(rows) != 2*n or len(public[k]) != 2*n:
            raise ValueError(f'Unexpected request count or duplicate in {rel}')
    old = (ROOT/'prompts/original_b1_array.txt').read_text(encoding='utf8')
    common = old.split('Return only a JSON array', 1)[0]
    index = {'a': {}, 'b1': {}}
    seen = set()
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            cid = row['Text ID']
            if row['Error Flag'] != '1' or not re.fullmatch(f'ms-{prefix}-[0-9]+', cid):
                continue
            try:
                tasks, _, meta, _, _ = normalize_pair(row)
            except (AssertionError, ValueError):
                continue
            if cid in seen or {q['version'] for q in tasks} != {'error', 'corrected'}:
                raise ValueError('Duplicate or incomplete pair')
            seen.add(cid)
            for a in tasks:
                for k, q in [('a', a), ('b1', convert(a, old, common, PROMPT))]:
                    rid = sha256(('medec-v1/' + q['request_id'] + '/' + q['user']).encode()).hexdigest()
                    if public[k].pop(rid, None) != q['user']:
                        raise ValueError(f'Published prompt mismatch for {split}/{k}')
                    index[k][rid] = (q, meta['new_error_sentence_id'])
    if len(seen) != n or any(public.values()):
        raise ValueError(f'Incomplete reconstruction for {split}')
    return index


def diagnostics(records):
    valid = nonzero = unique = forward = reverse = 0
    for case in records.values():
        e, c = (case['b1'][v] for v in ('error', 'corrected'))
        if e is None or c is None:
            continue
        valid += 1
        t = case['target']
        nonzero += int(any(e))
        unique += int(e[t] > 0 and e[t] == max(e) and e.count(e[t]) == 1)
        forward += int(separates(e, c, t))
        reverse += int(separates(c, e, t))
    n = len(records)
    return dict(pairs=n, valid_pairs=valid, any_suspicion=nonzero, unique_target=unique,
                psr_pass=forward, reverse_pass=reverse, reverse_rate=reverse/n,
                exploratory_net=(forward-reverse)/n)
