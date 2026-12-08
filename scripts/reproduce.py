"""CPU-only point-statistic replay from reviewed, text-free result records."""
from pathlib import Path
import argparse,json,sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from evaluation.metrics import paired_detection,suspicion,normalized,threshold_oracle


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=R/'local/recomputed.json')
    a=p.parse_args()
    if a.output.resolve().is_relative_to((R/'results').resolve()):
        raise ValueError('Write replay to local/, not archived results/')
    detection=[json.loads(x) for x in (R/'results/records/a_detection.jsonl').read_text().splitlines()]
    scoring=[json.loads(x) for x in (R/'results/records/b1_fix_scores.jsonl').read_text().splitlines()]
    result={'A':{mode:paired_detection(detection,mode) for mode in ['strict','first_line']},'B1':{}}
    for m in ['7b','32b']:
        rows=[r for r in scoring if r['model']==m]
        result['B1'][m]={'raw':suspicion(rows),'normalized':normalized(rows),
            'normalized_A_persistent':normalized([r for r in rows if r['A_persistent']]),
            'oracle':threshold_oracle(rows)}
    expected=json.loads((R/'results/summaries/point_estimates.json').read_text())
    if result!=expected:raise ValueError('Replay differs from audited point estimates')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('PASS: A, B1-fix, normalization, zero transitions and Oracle point estimates match.')
    print(a.output)


if __name__=='__main__':main()
