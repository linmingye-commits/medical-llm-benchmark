"""Clarify all-zero top-rank ties, without altering inference, strict scores or original tie-inclusive categories."""
from pathlib import Path
import json
import pandas as pd
from analysis_support import save,read
R=Path(__file__).resolve().parent;O=R/'analysis';s=json.loads((O/'summary.json').read_text());rows=[]
for m in ['7b','32b']:
 d=pd.read_csv(O/f'pairs_{m}.csv');v=d[d.valid_pair].copy();v['tie_inclusive_response_pattern']=v.response_pattern
 def classify(z):
  if abs(z.Delta)<=5:return 'almost_unchanged_abs_delta_le5'
  if z.Delta < -5:return 'score_increased_gt5'
  if z.zero_corrected:return 'decreased_gt5_to_all_zero_no_suspicion'
  if z.top1_corrected:return 'decreased_gt5_still_highest_nonzero'
  if z.rank_change>0:return 'decreased_gt5_and_rank_worse'
  return 'decreased_gt5_other_rank_response'
 v['zero_aware_response_pattern']=v.apply(classify,axis=1);v.to_csv(O/f'zero_aware_patterns_{m}.csv',index=False)
 for group in ['all','A_persistent']:
  z=v if group=='all' else v[v.A_persistent];total=256 if group=='all' else (64 if m=='7b' else 105)
  q=dict(model=m,group=group,total_cases=total,valid_pairs=len(z),patterns=z.zero_aware_response_pattern.value_counts().to_dict());rows.append(q)
 s['models'][m]['zero_aware_response_patterns']={q['group']:q for q in rows if q['model']==m}
s['zero_aware_note']='All-zero vectors retain mathematical tie-inclusive rank in original tables; substantive persistence after a score drop requires positive corrected maximum. No inferred answer remapping or new inference.'
save(O/'summary.json',s);save(O/'zero_aware_subgroups.json',rows)
# Preserve parsed JSON even for length-invalid responses; never align it to segment indices.
xs=read(O/'all_outputs_and_scores.jsonl')
for x in xs:
 try:x['parsed_json_value']=json.loads(x['raw_output'],parse_constant=lambda z:(_ for _ in ()).throw(ValueError(z)))
 except ValueError:x['parsed_json_value']=None
(O/'all_outputs_and_scores.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in xs))
print(json.dumps(rows,indent=2))
# Keep distinct complete cases; retain all deterministic selection reasons.
examples=json.loads((O/'representative_cases.json').read_text());unique={}
for q in examples:
 if q['selection_reason']=='decreased_still_top1':q['selection_reason']='decreased_to_all_zero_tied_top1' if q['selection_model']=='7b' else 'decreased_still_nonzero_top1'
 cid=q['case_id']
 if cid not in unique:unique[cid]=q
 elif q['selection_reason'] not in unique[cid]['selection_reason']:unique[cid]['selection_reason']+='; '+q['selection_reason']
save(O/'representative_cases.json',list(unique.values()))
