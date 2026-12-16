"""Portable adapters for the historically evaluated metric definitions.

Inputs are reviewed numeric-only records. Original parsers/grammar are retained
under legacy/, and provenance/source_map.json identifies source implementations.
"""
from collections import Counter
from fractions import Fraction
import statistics


def auc(error, corrected):
    if not error or len(error) != len(corrected):
        raise ValueError('AUC requires nonempty matched collections')
    positive, negative = Counter(error), Counter(corrected)
    credit = sum(n * sum(k * ((x > y) + .5 * (x == y))
                         for y, k in negative.items()) for x, n in positive.items())
    return credit / (len(error) * len(corrected))


def paired_detection(records, mode):
    if mode not in {'strict', 'first_line'}:
        raise ValueError('Unknown parsing endpoint')
    pairs = {}
    for r in records:
        key = (r['model'], r['case_id'])
        if r['version'] in pairs.setdefault(key, {}):
            raise ValueError('Duplicate case/version')
        pairs[key][r['version']] = r
    result = {}
    for model in sorted({k[0] for k in pairs}):
        subset = [p for (m, c), p in pairs.items() if m == model]
        if any(set(p) != {'error', 'corrected'} for p in subset):
            raise ValueError('Incomplete detection pair')
        cells = Counter(); localization = release = persistence = invalid = 0
        for p in subset:
            e, c = p['error'], p['corrected']
            ep, cp = e[mode], c[mode]
            ec = ep is not None and ep == str(e['target'])
            cc = cp == 'NONE'
            localization += ec; release += cc
            persistence += ec and cp == str(e['target'])
            invalid += ep is None; invalid += cp is None
            cells['both_correct' if ec and cc else 'error_only' if ec else
                  'corrected_only' if cc else 'both_wrong'] += 1
        n = len(subset)
        result[model] = dict(pairs=n, outputs=2*n, localization=localization,
            corrected_release=release, paired_correct=cells['both_correct'],
            invalid=invalid, persistence=persistence,
            persistence_denominator=localization,
            localization_rate=localization/n, corrected_release_rate=release/n,
            paired_accuracy=cells['both_correct']/n,
            persistence_rate=persistence/localization if localization else None,
            paired_cells={k:cells[k] for k in
                          ['both_correct','error_only','corrected_only','both_wrong']})
    return result


def midrank(scores, target):
    value=scores[target]
    return 1+sum(s>value for s in scores)+(sum(s==value for s in scores)-1)/2


def validate_scores(row):
    if type(row['target']) is not int or row['target'] < 0:
        raise ValueError('Invalid original target index')
    for name in ['error_scores','corrected_scores']:
        scores=row[name]
        if not scores or any(type(s) is not int or not 0<=s<=100 for s in scores):
            raise ValueError('Scores must be complete integer vectors in 0..100')
    if len(row['error_scores'])!=len(row['corrected_scores']):
        raise ValueError('Pair length mismatch')
    if row['target']>=len(row['error_scores']):
        raise ValueError('Target out of range')


def suspicion(records):
    if not records:return {'pairs':0}
    for r in records:validate_scores(r)
    e=[r['error_scores'][r['target']] for r in records]
    c=[r['corrected_scores'][r['target']] for r in records]
    delta=[a-b for a,b in zip(e,c)];n=len(records)
    return dict(pairs=n,down=sum(d>0 for d in delta),same=sum(d==0 for d in delta),
        up=sum(d<0 for d in delta),mean_delta=statistics.mean(delta),
        median_delta=statistics.median(delta),
        paired_win_rate=sum((d>0)+.5*(d==0) for d in delta)/n,
        target_auc=auc(e,c),mean_error=statistics.mean(e),
        mean_corrected=statistics.mean(c),
        mean_rank_change=statistics.mean(midrank(r['corrected_scores'],r['target'])-
                                         midrank(r['error_scores'],r['target']) for r in records))


def normalized(records):
    states=Counter();pairs=[];raw_down=raw_down_not_weight_down=0
    for r in records:
        validate_scores(r)
        e,c=r['error_scores'],r['corrected_scores'];se,sc=sum(e),sum(c);t=r['target']
        states[('nonzero' if se else 'zero')+'_to_'+('nonzero' if sc else 'zero')]+=1
        if se and sc:
            a,b=Fraction(e[t],se),Fraction(c[t],sc)
            pairs.append((a,b))
            raw_down+=e[t]>c[t]
            raw_down_not_weight_down+=e[t]>c[t] and a<=b
    n=len(pairs);result=dict(pairs=len(records),comparable_pairs=n,
        coverage=n/len(records) if records else None,
        states={k:states[k] for k in
                ['nonzero_to_nonzero','nonzero_to_zero','zero_to_nonzero','zero_to_zero']})
    if not n:return result
    e=[x[0] for x in pairs];c=[x[1] for x in pairs]
    down=sum(a>b for a,b in pairs);same=sum(a==b for a,b in pairs)
    result.update(mean_error_weight=float(sum(e)/n),mean_corrected_weight=float(sum(c)/n),
        mean_drop=float((sum(e)-sum(c))/n),down=down,same=same,up=n-down-same,
        paired_win_rate=(down+.5*same)/n,target_auc=auc(e,c),
        raw_down=raw_down,raw_down_weight_not_down=raw_down_not_weight_down)
    return result


def threshold_oracle(records):
    groups=Counter();feasible=0;best=0;best_thresholds=[]
    for r in records:
        validate_scores(r)
        e,c,t=r['error_scores'],r['corrected_scores'],r['target']
        s=e[t];other=max((x for i,x in enumerate(e) if i!=t),default=-1)
        if sum(e)==0:groups['error_all_zero']+=1
        elif s<other:groups['target_below_other']+=1
        elif s==other:groups['nonzero_target_tie']+=1
        elif s<=max(c):groups['unique_target_not_separable']+=1
        else:groups['feasible']+=1;feasible+=1
    for threshold in range(102):
        score=sum(r['error_scores'][r['target']]>=threshold and
                  r['error_scores'][r['target']]>max((x for i,x in enumerate(r['error_scores'])
                    if i!=r['target']),default=-1) and max(r['corrected_scores'])<threshold
                  for r in records)
        if score>best:best=score;best_thresholds=[threshold]
        elif score==best:best_thresholds.append(threshold)
    return dict(pairs=len(records),classification_counts=dict(groups),
                feasible=feasible,best_global_unique=best,best_thresholds=best_thresholds,
                retrospective=True,rule='unique maximum localization; release if max < threshold')


def separates(error, corrected, target):
    """Strict pooled top-1 on a pair of validated, aligned score vectors."""
    return error[target] > max(error[:target] + error[target+1:] + corrected)


def paired_separation(pairs, total):
    """PSR on all expected cases. Invalid pairs receive no credit."""
    if not 0 < total or len(pairs) > total:
        raise ValueError('Invalid PSR denominator')
    passed = 0
    for r in pairs:
        validate_scores(r)
        passed += separates(r['error_scores'], r['corrected_scores'], r['target'])
    return dict(passed=passed, total=total, invalid_pairs=total-len(pairs),
                rate=passed/total)
