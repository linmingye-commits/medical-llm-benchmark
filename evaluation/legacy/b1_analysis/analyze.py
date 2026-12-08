"""B1 descriptive analysis; case-level paired percentile bootstrap, no new inference."""
from pathlib import Path
import json,collections,argparse
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from analysis_support import read,save,validate,sha
R=Path(__file__).resolve().parent;O=R/'analysis';O.mkdir(exist_ok=True)
PLAN=json.loads((R/'analysis_plan.json').read_text());NBOOT=PLAN['bootstrap_resamples'];rng=np.random.default_rng(PLAN['seed'])
def stats(x):
 x=np.asarray(x,dtype=float);x=x[np.isfinite(x)]
 if not len(x):return {'n':0}
 return dict(n=len(x),mean=float(x.mean()),median=float(np.median(x)),sd=float(x.std(ddof=1)) if len(x)>1 else None,q1=float(np.quantile(x,.25)),q3=float(np.quantile(x,.75)),min=float(x.min()),max=float(x.max()))
def auc(e,c):
 # Mann-Whitney AUC, each bootstrap samples paired cases, not independent texts.
 n=len(e)
 return float((rankdata(np.r_[e,c])[:n].sum()-n*(n+1)/2)/(n*n)) if n else float('nan')
def pair_metrics(d):
 e=d.S_error.to_numpy();c=d.S_corrected.to_numpy();de=e-c
 return dict(mean_delta=float(np.mean(de)),median_delta=float(np.median(de)),pairwise_win_rate=float(np.mean((de>0)+.5*(de==0))),target_auc=auc(e,c),mean_S_error=float(np.mean(e)),mean_S_corrected=float(np.mean(c)),mean_rank_change=float(np.mean(d.rank_corrected-d.rank_error)),mean_corrected_max=float(np.mean(d.max_corrected)),mean_corrected_mean=float(np.mean(d.mean_corrected)),corrected_zero_rate=float(np.mean(d.zero_corrected)))
def bootstrap(d):
 if not len(d):return {}
 point=pair_metrics(d);samples=collections.defaultdict(list)
 for _ in range(NBOOT):
  z=pair_metrics(d.iloc[rng.integers(0,len(d),len(d))])
  for k,v in z.items():samples[k].append(v)
 return {k:dict(estimate=v,ci95_percentile=np.quantile(samples[k],[.025,.975]).tolist(),n_cases=len(d)) for k,v in point.items()}
def segment_features(s,k):
 s=np.asarray(s,dtype=float);score=float(s[k]);higher=int(sum(s>score));ties=int(sum(s==score));best=higher+1;worst=higher+ties;total=float(s.sum());other=np.delete(s,k)
 return dict(S=score,P=score/total if total else np.nan,rank=(best+worst)/2,rank_best=best,rank_worst=worst,top1=best==1,unique_top1=best==worst==1,tied_top1=best==1 and ties>1,top1_fractional=1/ties if best==1 else 0,top2=best<=2,top3=best<=3,top2_guaranteed=worst<=2,top3_guaranteed=worst<=3,max=float(s.max()),mean=float(s.mean()),zero=total==0,non_target_mean=float(other.mean()) if len(other) else np.nan,gap=score-float(other.max()) if len(other) else np.nan)
A=read(R/'A_history/all_rescored_records.jsonl');ai={(x['model'],x['request_id']):x for x in A};gold={x['request_id']:x for x in read(R/'gold.jsonl')};tasks={x['request_id']:x for x in read(R/'tasks.jsonl')};cases=list(dict.fromkeys(t['case_id'] for t in tasks.values()));assert len(cases)==256
summary={};pair_frames={};thresholds=[];segments=[];records=[];invalid=[];subgroups=[]
for model in ['7b','32b']:
 validate(R);proto=json.loads((R/'results'/model/'protocol_formal.json').read_text());assert proto['input_hashes']==json.loads((R/'input_manifest.json').read_text())
 rows=read(R/'results'/model/'formal_scored.jsonl');ix={x['request_id']:x for x in rows};assert len(ix)==len(rows)==512 and set(ix)==set(tasks)
 pair=[];reasons=collections.Counter()
 for x in rows:
  records.append(dict(model=model,**x))
  if not x['valid']:
   invalid.append(dict(model=model,**x));reasons.update(x['invalid_reasons'])
  else:
   for j,v in enumerate(x['scores']):segments.append(dict(model=model,case_id=x['case_id'],request_id=x['request_id'],version=x['version'],segment_id=x['sentence_ids'][j],score=v,is_target=j==x['target_index'],error_type=x['error_type']))
 for cid in cases:
  e=ix[cid+'__error'];c=ix[cid+'__corrected'];g=gold[e['request_id']];row=dict(model=model,case_id=cid,error_type=g['error_type'],valid_error=e['valid'],valid_corrected=c['valid'],valid_pair=e['valid'] and c['valid'],target_id=g['new_error_sentence_id'])
  a_e=ai[model,e['request_id']];a_c=ai[model,c['request_id']];rule='strict' if model=='7b' else 'first_line';ae=a_e[rule];ac=a_c[rule];target=str(g['new_error_sentence_id'])
  row.update(A_rule=rule,A_persistent=bool(ae['valid'] and ac['valid'] and str(ae['parsed'])==target and str(ac['parsed'])==target),A_both_correct=ae['correct'] and ac['correct'],A_error_miss=ae['valid'] and ae['parsed']=='NONE',A_wrong_location=ae['valid'] and ae['parsed']!='NONE' and not ae['correct'],A_corrected_false_alarm=ac['valid'] and ac['parsed']!='NONE')
  for ver,x in [('error',e),('corrected',c)]:
   if x['valid']:row.update({k+'_'+ver:v for k,v in segment_features(x['scores'],x['target_index']).items()})
  if row['valid_pair']:
   row['Delta']=row['S_error']-row['S_corrected'];row['P_delta']=row['P_error']-row['P_corrected'];row['rank_change']=row['rank_corrected']-row['rank_error'];row['score_decreased_gt5_rank_worse']=row['Delta']>5 and row['rank_change']>0
   de=row['Delta'];row['response_pattern']='almost_unchanged_abs_delta_le5' if abs(de)<=5 else 'increased_gt5' if de < -5 else 'decreased_gt5_still_top1' if row['top1_corrected'] else 'decreased_gt5_rank_worse' if row['rank_change']>0 else 'decreased_gt5_other_rank_response'
  pair.append(row)
 df=pd.DataFrame(pair);pair_frames[model]=df;v=df[df.valid_pair].copy();expected=64 if model=='7b' else 105;assert int(df.A_persistent.sum())==expected
 for group in ['all','A_persistent','A_both_correct','A_error_miss','A_wrong_location','A_corrected_false_alarm']:
  d=df if group=='all' else df[df[group]];dv=d[d.valid_pair];entry=dict(model=model,group=group,total_cases=len(d),valid_pairs=len(dv),missing_pairs=len(d)-len(dv),bootstrap=bootstrap(dv),patterns=dv.response_pattern.value_counts().to_dict() if len(dv) else {})
  subgroups.append(entry)
 cat=[]
 for typ,d in df.groupby('error_type'):
  z=d[d.valid_pair];cat.append(dict(error_type=typ,total_cases=len(d),valid_pairs=len(z),bootstrap=bootstrap(z),delta_gt0=int((z.Delta>0).sum()),delta_eq0=int((z.Delta==0).sum()),delta_lt0=int((z.Delta<0).sum())))
 sm=dict(total_cases=256,total_requests=512,valid_requests=int(sum(x['valid'] for x in rows)),valid_pairs=len(v),invalid_requests=len(invalid)-sum(x.get('invalid_requests',0) for x in summary.values()),invalid_reason_counts=dict(reasons),missing_requests=0,complete_structure_without_eos=sum(x['complete_structure_without_eos'] for x in rows),truncated=sum(x['truncated'] for x in rows),A_persistent_n=expected,paired_bootstrap=bootstrap(v),categories=cat,delta=stats(v.Delta),delta_gt0=int((v.Delta>0).sum()),delta_eq0=int((v.Delta==0).sum()),delta_lt0=int((v.Delta<0).sum()),patterns=v.response_pattern.value_counts().to_dict())
 for metric in ['S','P','rank','max','mean','non_target_mean','gap']:
  for ver in ['error','corrected']:sm[metric+'_'+ver]=stats(df.get(metric+'_'+ver,pd.Series(dtype=float)))
 for ver in ['error','corrected']:
  vd=df[df['valid_'+ver]];sm['ranks_'+ver]={k:dict(numerator=float(vd[k+'_'+ver].sum()),valid_denominator=len(vd),full_denominator=256) for k in ['top1','unique_top1','tied_top1','top1_fractional','top2','top3','top2_guaranteed','top3_guaranteed','zero']}
 for t in range(102):
  loc=[];release=[];unique=[];ambiguous=0
  for cid in cases:
   e=ix[cid+'__error'];c=ix[cid+'__corrected'];credit=0.;uc=0
   if e['valid'] and max(e['scores'])>=t:
    s=e['scores'];k=e['target_index'];w=sum(z==max(s) for z in s);credit=(1./w) if s[k]==max(s) else 0.;uc=int(w==1 and credit>0);ambiguous+=int(w>1)
   loc.append(credit);unique.append(uc);release.append(int(c['valid'] and max(c['scores'])<t))
  loc=np.array(loc);release=np.array(release);z=dict(model=model,threshold=t,denominator=256,location_expected_n=float(loc.sum()),location_rate=float(loc.mean()),location_unique_n=int(sum(unique)),release_n=int(release.sum()),release_rate=float(release.mean()),double_expected_n=float((loc*release).sum()),double_rate=float((loc*release).mean()),corrected_false_alarm_n=sum(x['valid'] and max(x['scores'])>=t for x in rows if x['version']=='corrected'),error_tied_selection_n=ambiguous)
  z['corrected_false_alarm_rate']=z['corrected_false_alarm_n']/256;thresholds.append(z)
 best=max([x for x in thresholds if x['model']==model],key=lambda z:z['double_rate']);sm['exploratory_best_threshold']=best
 sm['P_delta']=stats(v.P_delta);sm['rank_change']=stats(v.rank_change);sm['decreased_gt5_and_rank_worse']=int(v.score_decreased_gt5_rank_worse.sum());summary[model]=sm;df.to_csv(O/f'pairs_{model}.csv',index=False)
# Common-case model comparison preserves pairing across models and versions.
a=pair_frames['7b'];b=pair_frames['32b'];a=a.set_index('case_id');b=b.set_index('case_id');common=a.index[a.valid_pair & b.valid_pair];ad=a.loc[common];bd=b.loc[common]
diffkeys=['Delta','S_corrected','max_corrected','mean_corrected','rank_corrected'];diff={}
for k in diffkeys:
 x=(bd[k]-ad[k]).to_numpy();boots=np.array([x[rng.integers(0,len(x),len(x))].mean() for _ in range(NBOOT)]) if len(x) else np.array([np.nan]);diff[k]=dict(n_common_cases=len(x),mean_32b_minus_7b=float(x.mean()) if len(x) else None,ci95_percentile=np.quantile(boots,[.025,.975]).tolist())
# A behavior-change groups and B1 response, including both model directions.
changes=[]
for label,mask in [('32b_gained_A_double',~a.A_both_correct & b.A_both_correct),('32b_lost_A_double',a.A_both_correct & ~b.A_both_correct),('both_A_double',a.A_both_correct & b.A_both_correct),('neither_A_double',~a.A_both_correct & ~b.A_both_correct)]:
 ids=a.index[mask];changes.append(dict(group=label,n_cases=len(ids),models={m:dict(valid_pairs=int(d.loc[ids].valid_pair.sum()),delta=stats(d.loc[ids].get('Delta'))) for m,d in [('7b',a),('32b',b)]}))
pd.DataFrame(thresholds).to_csv(O/'threshold_scan.csv',index=False);pd.DataFrame(segments).to_csv(O/'segment_scores.csv',index=False)
for name,rows in [('all_outputs_and_scores',records),('invalid_outputs',invalid)]:
 (O/(name+'.jsonl')).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
save(O/'summary.json',dict(models=summary,common_model_differences=diff,subgroups=subgroups,A_changes=changes,analysis_plan=PLAN))
# Deterministic case examples: largest drops/increases, unchanged persistence, and rank changes. Selection uses both signs.
selected=[]
for m,df in pair_frames.items():
 v=df[df.valid_pair]
 for why,z in [('largest_drop',v.sort_values('Delta',ascending=False)),('largest_increase',v.sort_values('Delta')),('persistent_nearly_unchanged',v[v.A_persistent & (v.Delta.abs()<=5)]),('decreased_still_top1',v[(v.Delta>5)&v.top1_corrected]),('rank_decline',v.sort_values('rank_change',ascending=False))]:
  if len(z):selected.append((m,why,z.iloc[0].case_id))
examples=[]
for m,why,cid in selected:
 ex=dict(selection_model=m,selection_reason=why,case_id=cid,error_type=gold[cid+'__error']['error_type'],target_id=gold[cid+'__error']['new_error_sentence_id'],target_display_id=tasks[cid+'__error']['display_ids'][tasks[cid+'__error']['sentence_ids'].index(gold[cid+'__error']['new_error_sentence_id'])],original_error_sentence=gold[cid+'__error']['original_error_sentence'],original_corrected_sentence=gold[cid+'__error']['original_corrected_sentence'],versions={})
 for ver in ['error','corrected']:
  rid=cid+'__'+ver;ex['versions'][ver]=dict(numbered_text=tasks[rid]['user'].rsplit('\n\n',1)[-1],A_gold=gold[rid]['answer'],models={mm:dict(A_raw=ai[mm,rid]['raw_output'],B1=next(x for x in records if x['model']==mm and x['request_id']==rid)) for mm in ['7b','32b']})
 examples.append(ex)
save(O/'representative_cases.json',examples)
print(json.dumps({k:{z:v[z] for z in ['valid_requests','valid_pairs','delta','delta_gt0','delta_eq0','delta_lt0','exploratory_best_threshold']} for k,v in summary.items()},indent=2))
