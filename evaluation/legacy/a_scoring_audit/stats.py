"""Paired-case descriptive statistics; exact McNemar; seeded case bootstrap."""
import math
import random
import statistics


def exact_mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def target_behavior(observations):
    # Complete valid pairs only: an invalid output is missing, not a negative.
    valid = [p for p in observations if p is not None]
    cells = dict(both_target=0, error_only_target=0,
                 corrected_only_target=0, neither_target=0)
    for e, c in valid:
        k = ('both_target' if e and c else 'error_only_target' if e else
             'corrected_only_target' if c else 'neither_target')
        cells[k] += 1
    n = len(valid)
    a, b = cells['both_target'], cells['error_only_target']
    c, d = cells['corrected_only_target'], cells['neither_target']
    tpr, fpr = ((a+b)/n, (a+c)/n) if n else (None, None)
    lr = (tpr / fpr if fpr else math.inf if tpr else None) if n else None
    return dict(valid_pairs=n, unresolved_pairs=len(observations)-n, cells=cells,
                error_target_selection_rate=tpr,
                corrected_target_selection_rate=fpr,
                target_selection_lr_positive=lr,
                target_content_response_difference=(b-c)/n if n else None,
                mcnemar_discordant_pairs=b+c,
                mcnemar_exact_two_sided=exact_mcnemar(b,c))


def percentile(values, p):
    a = sorted(values)
    if not a:
        return None
    k = (len(a)-1) * p
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi or a[lo] == a[hi]:
        return a[lo]
    if math.isinf(a[hi]):
        return a[hi]
    if math.isinf(a[lo]):
        return a[lo]
    return a[lo] + (a[hi]-a[lo]) * (k-lo)


def bootstrap(rows, reducer, keys, draws=2000, seed=20261206):
    result = {k: [] for k in keys}
    if rows:
        rng = random.Random(seed)
        for _ in range(draws):
            s = reducer([rows[rng.randrange(len(rows))] for _ in rows])
            for k in keys:
                if s[k] is not None:
                    result[k].append(s[k])
    return {k: dict(low=percentile(v, .025), high=percentile(v, .975),
                    confidence=.95, method='paired-case percentile bootstrap',
                    requested_draws=draws, defined_draws=len(v),
                    infinite_draws=sum(math.isinf(x) for x in v), seed=seed)
            for k, v in result.items()}


B1_KEYS = ['mean_target_score_drop', 'median_target_score_drop',
           'positive_target_response_rate', 'mean_rank_drop',
           'mean_target_relative_weight_drop', 'mean_corrected_max_score']


def b1_summary(rows):
    valid = [r for r in rows if r.get('valid_pair')]
    drops = [r['target_score_drop'] for r in valid]
    weights = [r['target_relative_weight_drop'] for r in valid
               if r['target_relative_weight_drop'] is not None]
    return dict(total_pairs=len(rows), valid_pairs=len(valid),
                missing_or_invalid_pairs=len(rows)-len(valid),
                mean_target_score_drop=statistics.mean(drops) if drops else None,
                median_target_score_drop=statistics.median(drops) if drops else None,
                positive_target_response_count=sum(d > 0 for d in drops),
                positive_target_response_denominator=len(drops),
                positive_target_response_rate=sum(d > 0 for d in drops)/len(drops) if drops else None,
                zero_target_response_count=sum(d == 0 for d in drops),
                negative_target_response_count=sum(d < 0 for d in drops),
                mean_rank_drop=statistics.mean(r['rank_drop'] for r in valid) if valid else None,
                relative_weight_defined_pairs=len(weights),
                mean_target_relative_weight_drop=statistics.mean(weights) if weights else None,
                mean_corrected_max_score=statistics.mean(r['corrected_max_score'] for r in valid) if valid else None)
