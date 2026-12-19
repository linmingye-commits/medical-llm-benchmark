"""Rebuild Qwen point estimates and paired bootstrap intervals without inference."""
import argparse
import csv
import hashlib
import json
import random
import sys
from pathlib import Path
from statistics import fmean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evaluation.metrics import (normalized, paired_separation, separates,
                                suspicion, threshold_oracle, validate_scores)

SIZES = ('7B', '14B', '32B', '72B')
COUNTS = {'validation': 256, 'test': 269, 'train': 960}
SEED, REPEATS = 20261128, 2000


def load():
    payload = (HERE / 'pairs.jsonl').read_bytes()
    ref = json.loads((HERE / 'sources.json').read_text())
    if hashlib.sha256(payload).hexdigest() != ref['pairs_sha256']:
        raise ValueError('Unexpected record digest')
    groups = {s: [] for s in COUNTS}
    for line in payload.splitlines():
        split, *models = json.loads(line)
        if len(models) != 4 or len({len(m[2]) for m in models}) != 1:
            raise ValueError('Misaligned case')
        for a, b, e, c in models:
            if any(type(x) is not int or x not in (0, 1, 2) for x in (a, b)):
                raise ValueError('Unknown decision code')
            validate_scores(dict(target=0, error_scores=e, corrected_scores=c))
        groups[split].append(models)
    if {s: len(v) for s, v in groups.items()} != COUNTS:
        raise ValueError('Missing cases')
    groups['pooled'] = sum(groups.values(), [])
    return groups


def bounds(columns):
    # Each model uses the same sequence of paired draws within a split.
    rng = random.Random(SEED)
    n = len(columns[0])
    samples = [[] for _ in columns]
    for _ in range(REPEATS):
        draw = rng.choices(range(n), k=n)
        for col, acc in zip(columns, samples):
            acc.append(sum(map(col.__getitem__, draw)) / n)
    return [[sorted(v)[int(q * (REPEATS - 1))] for q in (.025, .975)] for v in samples]


def score(split, model, cases):
    n = len(cases)
    pairs = [dict(target=0, error_scores=e, corrected_scores=c) for _, _, e, c in cases]
    raw, norm = suspicion(pairs), normalized(pairs)
    oracle = threshold_oracle(pairs)
    psr = paired_separation(pairs, n)
    columns = {
        'localization': [int(a == 1) for a, b, e, c in cases],
        'release': [int(b == 0) for a, b, e, c in cases],
        'BCR': [int(a == 1 and b == 0) for a, b, e, c in cases],
        'PWR': [float(e[0] > c[0]) + .5 * (e[0] == c[0]) for a, b, e, c in cases],
        'PSR': [int(separates(e, c, 0)) for a, b, e, c in cases],
        'reverse_PSR': [int(separates(c, e, 0)) for a, b, e, c in cases],
    }
    hits, release, both, _, forward, reverse = map(sum, columns.values())
    if forward != psr['passed'] or forward != oracle['feasible'] or raw['paired_win_rate'] != fmean(columns['PWR']):
        raise ValueError('Metric mismatch')
    persist = sum(a == b == 1 for a, b, e, c in cases)
    other = hits - both - persist
    row = dict(split=split, model=model, pairs=n)
    row.update({k: fmean(v) for k, v in columns.items()})
    row.update(persistence=persist / hits, redirected=other / hits, hit_n=hits,
               release_n=release, BCR_n=both, persistence_n=persist, redirected_n=other,
               error_only_n=hits-both, repair_only_n=release-both, neither_n=n-hits-release+both,
               error_nonzero_n=sum(any(e) for _, _, e, c in cases),
               unique_target_n=sum(e[0] > max(e[1:], default=0) for _, _, e, c in cases),
               PSR_n=forward, reverse_n=reverse, net_exploratory=(forward-reverse)/n,
               **norm['states'])
    intervals = dict(zip(columns, bounds(list(columns.values())))) if split != 'pooled' else {}
    detail = dict(summary=row, ci95=intervals, raw=raw, normalized=norm, oracle=oracle)
    return row, detail


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    rows, runs = [], []
    for split, cases in load().items():
        for size, group in zip(SIZES, zip(*cases)):
            row, detail = score(split, size, group)
            rows.append(row)
            runs.append(detail)
    with (args.output / 'summary.csv').open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    report = dict(seed=SEED, bootstrap=REPEATS, runs=runs)
    (args.output / 'metrics.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print('Recomputed', len(rows), 'model-by-split summaries')


if __name__ == '__main__':
    main()
