from pathlib import Path
import json,collections
import numpy as np,pandas as pd
from analysis_support import read,save
R=Path(__file__).resolve().parent;O=R/'analysis';s=json.loads((O/'summary.json').read_text());plan=s['analysis_plan'];rng=np.random.default_rng(plan['seed']);B=plan['bootstrap_resamples'];metrics=[];category=[];sub=[];inv=[];ranks=[]
for m in ['7b','32b']:
 d=pd.read_csv(O/f'pairs_{m}.csv');sm=s['models'][m];rows=read(R/'results'/m/'formal_scored.jsonl');idx={x['request_id']:x for x in rows};v=d[d.valid_pair]
 for x in rows:
  if not x['valid']:
   try:a=json.loads(x['raw_output'])
   except ValueError:a=None
   n=len(x['sentence_ids']);actual=len(a) if isinstance(a,(list,dict)) else None;reason=';'.join(x['invalid_reasons'])
   inv.append(dict(model=m,request_id=x['request_id'],case_id=x['case_id'],version=x['version'],reason=reason,expected_length=n,actual_length=actual,length_difference=actual-n if actual is not None else None,eos=x['eos'],truncated=x['truncated'],missing_ids=x['missing_ids'],duplicate_ids=x['duplicate_ids'],extra_ids=x['extra_ids'],raw_output=x['raw_output']))
 for k,z in sm['paired_bootstrap'].items():metrics.append(dict(model=m,metric=k,estimate=z['estimate'],denominator=z['n_cases'],ci_low=z['ci95_percentile'][0],ci_high=z['ci95_percentile'][1],population='strict valid pairs'))
 for cat in sm['categories']:
  for k,z in cat['bootstrap'].items():category.append(dict(model=m,error_type=cat['error_type'],total_cases=cat['total_cases'],valid_pairs=cat['valid_pairs'],metric=k,estimate=z['estimate'],ci_low=z['ci95_percentile'][0],ci_high=z['ci95_percentile'][1]))
 for group in [x for x in s['subgroups'] if x['model']==m]:
  for k,z in group['bootstrap'].items():sub.append(dict(model=m,group=group['group'],total_cases=group['total_cases'],valid_pairs=group['valid_pairs'],metric=k,estimate=z['estimate'],ci_low=z['ci95_percentile'][0],ci_high=z['ci95_percentile'][1]))
 # Rank coverage retains invalid in full denominator, plus explicit valid-only rates.
 for ver in ['error','corrected']:
  good=d[d['valid_'+ver]]
  for metric in ['top1','unique_top1','tied_top1','top1_fractional','top2','top3','top2_guaranteed','top3_guaranteed','zero']:
   full=d[metric+'_'+ver].fillna(0).to_numpy(dtype=float);bs=full[rng.integers(0,len(full),(B,len(full)))].mean(axis=1);num=float(full.sum());ranks.append(dict(model=m,version=ver,metric=metric,numerator=num,full_denominator=256,valid_denominator=len(good),rate_full=num/256,rate_valid=num/len(good) if len(good) else None,ci95_low=float(np.quantile(bs,.025)),ci95_high=float(np.quantile(bs,.975))))
 # Threshold pointwise CI with case resampling; paired versions always stay together.
 indices=rng.integers(0,256,(B,256));thr=[]
 for t in range(102):
  loc=[];rel=[];fa=[];unique=[]
  for _,z in d.iterrows():
   e=idx[z.case_id+'__error'];c=idx[z.case_id+'__corrected'];credit=0;un=0
   if e['valid'] and max(e['scores'])>=t:
    a=e['scores'];ties=a.count(max(a));credit=(1/ties) if a[e['target_index']]==max(a) else 0;un=int(ties==1 and credit>0)
   loc.append(credit);unique.append(un);rel.append(int(c['valid'] and max(c['scores'])<t));fa.append(int(c['valid'] and max(c['scores'])>=t))
  loc=np.array(loc);rel=np.array(rel);fa=np.array(fa);un=np.array(unique)
  for name,vec in [('localization_expected',loc),('release',rel),('double_expected',loc*rel),('false_alarm',fa),('localization_unique',un),('double_unique',un*rel)]:
   bs=vec[indices].mean(axis=1);thr.append(dict(model=m,threshold=t,metric=name,numerator=float(vec.sum()),denominator=256,estimate=float(vec.mean()),ci95_low=float(np.quantile(bs,.025)),ci95_high=float(np.quantile(bs,.975))))
 pd.DataFrame(thr).to_csv(O/f'threshold_ci_{m}.csv',index=False)
 # Non-target distribution is descriptive; segments are never treated as independent bootstrap units.
 seg=pd.read_csv(O/'segment_scores.csv');zz=seg[(seg.model==m)&~seg.is_target]
 sm['non_target_segment_distribution']={ver:dict(n_segments=len(q),median=float(q.score.median()) if len(q) else None,q1=float(q.score.quantile(.25)) if len(q) else None,q3=float(q.score.quantile(.75)) if len(q) else None,mean=float(q.score.mean()) if len(q) else None) for ver,q in zz.groupby('version')}
 sm['invalid_detailed_reason_counts']=dict(collections.Counter(x['reason'] for x in inv if x['model']==m));sm['invalid_minus_one_length']=sum(x['length_difference']==-1 for x in inv if x['model']==m)
 sm['normalized_pairs_available']=int(v.P_delta.notna().sum());sm['zero_in_either_valid_pair']=int((v.zero_error|v.zero_corrected).sum())
for name,rows in [('summary_metrics',metrics),('category_metrics',category),('A_subgroup_metrics',sub),('invalid_output_details',inv),('rank_coverage',ranks)]:
 frame=pd.DataFrame(rows)
 if name=='invalid_output_details' and not rows:frame=pd.DataFrame(columns=['model','request_id','case_id','version','reason','expected_length','actual_length','length_difference','eos','truncated','missing_ids','duplicate_ids','extra_ids','raw_output'])
 frame.to_csv(O/f'{name}.csv',index=False)
save(O/'summary.json',s)
print('Extended tables and paired threshold bootstrap complete')
