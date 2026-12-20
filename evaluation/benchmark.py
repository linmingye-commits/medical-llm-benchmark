"""Offline CLI for external predictions. Never calls a model."""
import argparse
import csv
from .paired_inputs import SPLITS, split_catalog, diagnostics
import json
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import fmean
from xml.sax.saxutils import escape

from .metrics import separates
from .submission import MODES, catalog, evaluate, export


def measures(records):
    """Per-case contributions. Omitted keys have an undefined denominator."""
    result = {}
    for cid, c in records.items():
        t = c['target']
        row = result[cid] = {}
        if 'a' in c:
            for mode in MODES:
                e, r = (c['a'][v][mode] for v in ('error', 'corrected'))
                hit = e == str(t)
                row[mode+'.localization'] = int(hit)
                row[mode+'.release'] = int(r == 'NONE')
                row[mode+'.paired'] = int(hit and r == 'NONE')
                if hit:
                    row[mode+'.persistence'] = int(r == e)
        if 'b1' not in c:
            continue
        e, r = c['b1']['error'], c['b1']['corrected']
        row['b1.valid'] = int(e is not None and r is not None)
        row['b1.psr'] = int(row['b1.valid'] and separates(e, r, t))
        row['b1.coverage'] = 0
        if not row['b1.valid']:
            continue
        d = e[t] - r[t]
        row['raw.drop'] = d
        row['raw.win'] = (d > 0) + .5*(d == 0)
        se, sr = sum(e), sum(r)
        if se and sr:
            row['b1.coverage'] = 1
            diff = e[t]*sr - r[t]*se
            row['weight.drop'] = diff/(se*sr)
            row['weight.win'] = (diff > 0) + .5*(diff == 0)
    return result


def intervals(groups, repeats, seed):
    """Resample case IDs jointly, recomputing each conditional denominator."""
    ids = sorted(groups[0])
    keys = sorted(set().union(*(r.keys() for g in groups for r in g.values())))
    if 'b1.valid' in keys:
        keys = sorted(set(keys) | {'raw.win','raw.drop','weight.win','weight.drop'})
    if 'strict.paired' in keys:
        keys = sorted(set(keys) | {m+'.persistence' for m in MODES})
    vectors = {}
    for k in keys:
        vectors[k] = [None if any(k not in g[i] for g in groups)
                      else [g[i][k] for g in groups] for i in ids]
    rng = Random(seed)
    samples = {k: [] for k in keys}
    for _ in range(repeats):
        draw = rng.choices(range(len(ids)), k=len(ids))
        for k, v in vectors.items():
            vals = [v[i] for i in draw if v[i] is not None]
            if vals:
                samples[k].append(fmean(x[0]-x[1] if len(x)==2 else x[0] for x in vals))
    output = {}
    for k, v in vectors.items():
        valid = [x for x in v if x is not None]
        means = [fmean(col) for col in zip(*valid)]
        s = sorted(samples[k])
        output[k] = dict(n=len(valid), means=means, bootstrap_valid=len(s),
                         ci95=[s[int(q*(len(s)-1))] for q in (.025,.975)] if s else None)
        if len(groups) == 2:
            output[k]['difference'] = means[0]-means[1] if means else None
    return output


def chart(reports):
    lines = []
    y = 34
    for r in reports:
        name = escape(''.join(c if c.isprintable() else ' ' for c in r['model'][:65]))
        lines.append(f'<text x="20" y="{y}" font-weight="bold">{name}</text>')
        y += 30
        for k, label in [('strict.paired','A strict paired accuracy'),
                         ('first_line.paired','A first-line paired (secondary)'),
                         ('b1.psr','B1 paired separation rate'),
                         ('raw.win','B1 raw paired win'), ('weight.win','B1 weight paired win'),
                         ('b1.coverage','B1 comparable / all pairs')]:
            d = r['intervals'].get(k)
            if not d or not d['n']:
                continue
            value = d['means'][0]
            lines.append(f'<text x="20" y="{y}">{label} (n={d["n"]})</text>'
                         f'<rect x="330" y="{y-13}" width="{380*value}" height="14" fill="#27677b"/>'
                         f'<text x="730" y="{y}">{value:.2%}</text>')
            y += 26
        y += 25
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="830" height="{y}" '
            f'font-family="sans-serif" font-size="15">' + ''.join(lines) + '</svg>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['export','validate','score'])
    parser.add_argument('--a-dir', type=Path)
    parser.add_argument('--b1-dir', type=Path)
    parser.add_argument('--split', choices=[*SPLITS, 'val'], help='Public paired release split')
    parser.add_argument('--source-dir', type=Path, help='Pinned upstream MEDEC-MS CSV directory')
    parser.add_argument('--a', action='append', type=Path, default=[])
    parser.add_argument('--b1', action='append', type=Path, default=[])
    parser.add_argument('--output', type=Path)
    parser.add_argument('--bootstrap', type=int, default=2000)
    parser.add_argument('--seed', type=int, default=20261128)
    a = parser.parse_args()
    if a.action != 'validate' and not a.output:
        parser.error('Provide a fresh --output directory')
    if a.output and a.output.exists():
        parser.error('Output directory already exists')
    if a.bootstrap < 0:
        parser.error('Bootstrap count must be nonnegative')
    if a.split and (a.a_dir or a.b1_dir):
        parser.error('Use either --split or legacy prepared directories')
    if a.source_dir and not a.split:
        parser.error('--source-dir requires --split')
    if a.split == 'val':
        a.split = 'validation'

    def inputs():
        if a.split:
            return split_catalog(a.split, a.source_dir or Path('local/upstream/MEDEC/MEDEC-MS'))
        b = (a.b1_dir or Path('local/data_b1')) if a.b1 or a.action == 'export' else None
        return catalog(a.a_dir or Path('local/data_a7'), b)

    if a.action == 'export':
        if a.a or a.b1:
            parser.error('Export does not accept predictions')
        index = inputs()
        export(index, a.output)
        print('Exported', len(index['a']), 'independent prompts per task.')
        return
    if not (a.a or a.b1) or (a.a and a.b1 and len(a.a)!=len(a.b1)):
        parser.error('Provide --a and/or --b1, with matching run counts if both')
    index = inputs()
    runs = []
    for i in range(max(len(a.a), len(a.b1))):
        files = {k: paths[i] for k, paths in [('a',a.a),('b1',a.b1)] if paths}
        report, records = evaluate(index, files)
        if 'b1' in files:
            report['b1']['funnel'] = diagnostics(records)
        if any(r['model']==report['model'] for r, _ in runs):
            parser.error('Use a distinct model/run label for each submission')
        print(json.dumps({'model':report['model'], 'failures':{k:report[k]['failures'] for k in files},
                          'valid_b1_pairs':report.get('b1',{}).get('valid_pairs')}))
        runs.append((report, measures(records)))
    if a.action == 'validate':
        return
    for r, g in runs:
        r['intervals'] = intervals([g], a.bootstrap, a.seed)
    comparisons = []
    for (r, g), (s, h) in combinations(runs, 2):
        comparisons.append(dict(models=[r['model'],s['model']],
            same_protocol=all(r[k]['protocol']==s[k]['protocol'] for k in files),
            common_cases=intervals([g,h], a.bootstrap, a.seed)))
    reports = [r for r,_ in runs]
    result = dict(version='medec-v1', seed=a.seed, bootstrap=a.bootstrap,
                  runs=reports, pairwise=comparisons)
    if a.split:
        result.update(version='medec-ms-paired-v1', split=a.split)
    if len(runs)>2:
        result['all_common'] = intervals([g for _,g in runs], 0, a.seed)
    a.output.mkdir(parents=True, exist_ok=False)
    (a.output/'summary.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf8')
    (a.output/'summary.svg').write_text(chart(reports), encoding='utf8')
    with (a.output/'summary.csv').open('x', encoding='utf8', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['split','model','pairs','A_protocol','B1_protocol','localization',
                         'release','BCR','persistence','A_invalid','B1_valid_pairs','PWR',
                         'PSR','reverse_PSR','normalized_coverage'])
        for r in reports:
            ar, br = r.get('a', {}), r.get('b1', {})
            strict = ar.get('strict', {})
            label = r['model']
            if label.lstrip().startswith(('=', '+', '-', '@')):
                label = "'" + label
            writer.writerow([a.split or 'validation', label, len(index['a'])//2,
                             ar.get('protocol'), br.get('protocol'), strict.get('localization_rate'),
                             strict.get('corrected_release_rate'), strict.get('paired_accuracy'),
                             strict.get('persistence_rate'), strict.get('invalid'), br.get('valid_pairs'),
                             br.get('raw', {}).get('paired_win_rate'), br.get('psr', {}).get('rate'),
                             br.get('funnel', {}).get('reverse_rate'), br.get('coverage')])
    print('Saved summary.csv, summary.json and summary.svg in', a.output)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
