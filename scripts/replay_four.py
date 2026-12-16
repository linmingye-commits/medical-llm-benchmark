"""Recalculate the four-model table from reviewed numeric records on CPU."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.metrics import paired_detection, paired_separation

def replay():
    models = ['7b','14b','32b','72b']
    ids = (ROOT/'data/case_ids.txt').read_text().splitlines()
    sizes = {r['case_id']:len(r['sentence_ids']) for r in
             json.loads((ROOT/'data/b1_id_mappings.json').read_text())}
    rows = (ROOT/'results/records/four_models.jsonl').read_text().splitlines()
    expected = json.loads((ROOT/'results/summaries/four_models.json').read_text())
    if len(set(ids)) != 256 or len(rows) != 1024:
        raise ValueError('Unexpected coverage')
    labels, results = {}, {}
    for i, model in enumerate(models):
        a, b = [], []
        for cid, line in zip(ids, rows[i*256:(i+1)*256]):
            m, case, t, e, c, u, v = json.loads(line)
            if (m,case) != (model,cid) or labels.setdefault(cid,t) != t or len(u)!=sizes[cid]:
                raise ValueError('Model, case, target or size mismatch')
            for version,answer in [('error',e),('corrected',c)]:
                if answer != 'NONE' and answer not in map(str,range(len(u))):
                    raise ValueError('Invalid answer')
                a.append(dict(model=m,case_id=cid,target=t,version=version,strict=answer))
            b.append(dict(target=t,error_scores=u,corrected_scores=v))
        results[model] = dict(a2=paired_detection(a,'strict')[model],
                              psr=paired_separation(b,256))
    if results != expected:
        raise ValueError('Mismatch with published table')
    return results

if __name__ == '__main__':
    print('Model   Located  Released    BCR     PSR   (counts out of 256)')
    for m,r in replay().items():
        a = r['a2']
        print(f"{m:6} {a['localization']:8} {a['corrected_release']:9} {a['paired_correct']:6} {r['psr']['passed']:7}")
