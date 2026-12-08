"""Oracle thresholds, suspicion concentration and old-valid/new-valid paired case analyses."""
from pathlib import Path
import json
import numpy as np,pandas as pd
from scipy.stats import rankdata
from analysis_support import read,save
R=Path(__file__).resolve().parent;O=R/'analysis';plan=json.loads((R/'analysis_plan.json').read_text());rng=np.random.default_rng(plan['seed']);B=plan['bootstrap_resamples'];summary={};oracle_rows=[];concentration=[];subset=[]
def desc(x):
 a=np.asarray(x,dtype=float);a=a[np.isfinite(a)];return dict(n=len(a),mean=float(a.mean()),median=float(np.median(a)),sd=float(a.std(ddof=1))if len(a)>1 else None,q1=float(np.quantile(a,.25)),q3=float(np.quantile(a,.75)))if len(a)else dict(n=0)
def ci(x):
 x=np.asarray(x,dtype=float);x=x[np.isfinite(x)]
 if not len(x):return {'n':0}
 vals=x[rng.integers(0,len(x),(B,len(x)))].mean(axis=1);return dict(n=len(x),estimate=float(x.mean()),ci95=np.quantile(vals,[.025,.975]).tolist())
def auc(e,c):
 n=len(e);return (rankdata(np.r_[e,c])[:n].sum()-n*(n+1)/2)/(n*n)if n else None
for m in ['7b','32b']:
 d=pd.read_csv(O/f'pairs_{m}.csv');old=pd.read_csv(R/'history_B1'/f'pairs_{m}.csv').set_index('case_id');raw={x['request_id']:x for x in read(R/'results'/m/'formal_scored.jsonl')};mat_unique=np.zeros((256,102));mat_expected=mat_unique.copy();known=[];widths=[];reasons={};oc=[];ec=[]
 for j,z in d.iterrows():
  cid=z.case_id;e=raw[cid+'__error'];c=raw[cid+'__corrected'];q=dict(model=m,case_id=cid,error_type=z.error_type,valid_pair=bool(z.valid_pair),old_B1_valid_pair=bool(old.loc[cid].valid_pair));oracle=expected=0
  if z.valid_pair:
   s=e['scores'];t=c['scores'];k=e['target_index'];se=s[k];other=[a for i,a in enumerate(s)if i!=k];mo=max(other)if other else -1;mc=max(t);unique=se>mo;top=se==max(s);tie=sum(a==max(s)for a in s);feasible=unique and se>mc;expected=(1/tie)if top and se>mc else 0;oracle=int(feasible);kind='oracle_feasible'if feasible else 'target_not_unique_highest'if not unique else 'unique_target_not_separable_from_corrected_max';q.update(S_error=se,M_other=mo,M_corrected=mc,classification=kind,unique_target=unique,target_tie_size=tie if top else 0,oracle=oracle,expected_oracle_credit=expected,threshold_lower_open=mc if feasible else None,threshold_upper_closed=se if feasible else None,integer_threshold_min=mc+1 if feasible else None,integer_threshold_max=se if feasible else None,feasible_width=se-mc if feasible else 0,feasible_integer_count=se-mc if feasible else 0)
   for th in range(102):
    release=mc<th;mat_unique[j,th]=int(unique and se>=th and release);mat_expected[j,th]=(1/tie)if top and se>=th and release else 0
   if feasible:widths.append(se-mc)
   if not unique:q['localization_failure_detail']='error_all_zero'if max(s)==0 else 'target_below_other_max'if se<mo else 'target_tied_highest'
   q['corrected_peak_source']='all_zero'if mc==0 else 'target_unique'if t[k]==mc and sum(a==mc for a in t)==1 else 'target_tied'if t[k]==mc else 'non_target'
  else:q.update(classification='invalid_pair_unknown',oracle=0,expected_oracle_credit=0)
  known.append(bool(z.valid_pair));oc.append(oracle);ec.append(expected);reasons[q['classification']]=reasons.get(q['classification'],0)+1;oracle_rows.append(q)
  for version,x in [('error',e),('corrected',c)]:
   rr=dict(model=m,case_id=cid,version=version,valid=x['valid'],zero=None,HHI=None,normalized_entropy=None,effective_suspected_segments=None,target_weight=None)
   if x['valid']:
    a=np.asarray(x['scores'],dtype=float);total=a.sum();rr['zero']=bool(total==0)
    if total:
     p=a/total;pos=p[p>0];hhi=float((p*p).sum());rr.update(HHI=hhi,normalized_entropy=float(-(pos*np.log(pos)).sum()/np.log(len(p)))if len(p)>1 else 0.,effective_suspected_segments=1/hhi,target_weight=float(p[x['target_index']]))
   concentration.append(rr)
 ou=np.array(oc);oe=np.array(ec);vu=np.array(known);idx=rng.integers(0,256,(B,256));bestu=mat_unique.mean(0);beste=mat_expected.mean(0);bu=np.argmax(bestu);be=np.argmax(beste);bsu=mat_unique[idx].mean(1).max(1);bse=mat_expected[idx].mean(1).max(1)
 summary[m]=dict(total_cases=256,valid_pairs=int(vu.sum()),classification_counts=reasons,unique_oracle=dict(numerator=int(ou.sum()),denominator_full=256,denominator_valid=int(vu.sum()),bootstrap_full=ci(ou)),expected_oracle=dict(numerator=float(oe.sum()),denominator_full=256,bootstrap_full=ci(oe)),best_global_unique=dict(threshold=int(bu),numerator=float(bestu[bu]*256),denominator=256,rate=float(bestu[bu]),exploratory_bootstrap_best_rate_ci95=np.quantile(bsu,[.025,.975]).tolist()),best_global_expected=dict(threshold=int(be),numerator=float(beste[be]*256),denominator=256,rate=float(beste[be]),exploratory_bootstrap_best_rate_ci95=np.quantile(bse,[.025,.975]).tolist()),unique_oracle_minus_global_rate=float(ou.mean()-bestu.max()),expected_oracle_minus_global_rate=float(oe.mean()-beste.max()),feasible_width=desc(widths),interpretation='Case-specific oracle uses retrospective thresholds, not deployable accuracy. Invalid pairs are unknown, retained as failures in full-denominator rates.')
 for label,mask in [('old_B1_valid',d.case_id.map(old.valid_pair)),('newly_valid_after_fix',~d.case_id.map(old.valid_pair)),('all',np.ones(len(d),dtype=bool))]:
  zz=d[mask];v=zz[zz.valid_pair];delta=v.Delta.to_numpy();oldcommon=old.loc[v.case_id];oldcommon=oldcommon[oldcommon.valid_pair];entry=dict(model=m,group=label,total_cases=len(zz),new_valid_pairs=len(v),Delta=desc(delta),mean_delta_ci=ci(delta),win_rate_ci=ci((delta>0)+.5*(delta==0)),target_auc=auc(v.S_error.to_numpy(),v.S_corrected.to_numpy()),corrected_max=desc(v.max_corrected),corrected_mean=desc(v.mean_corrected),corrected_target_weight=desc(v.P_corrected),corrected_rank=desc(v.rank_corrected))
  if len(oldcommon):
   cur=v.set_index('case_id').loc[oldcommon.index];entry['paired_new_minus_old_Delta_ci']=ci(cur.Delta-oldcommon.Delta);entry['old_on_same_cases_Delta']=desc(oldcommon.Delta)
  subset.append(entry)
pd.DataFrame(oracle_rows).to_csv(O/'case_threshold_oracle.csv',index=False);c=pd.DataFrame(concentration);c.to_csv(O/'concentration.csv',index=False);save(O/'oracle_summary.json',summary);save(O/'old_B1_subset_comparison.json',subset)
comp=[]
for version in ['error','corrected']:
 a=c[(c.model=='7b')&(c.version==version)].set_index('case_id');b=c[(c.model=='32b')&(c.version==version)].set_index('case_id')
 for metric in ['HHI','normalized_entropy','effective_suspected_segments','target_weight']:
  ids=a.index[a[metric].notna()&b[metric].notna()];comp.append(dict(version=version,metric=metric,common_nonzero_valid_cases=len(ids),difference_32b_minus_7b=ci(b.loc[ids,metric]-a.loc[ids,metric]),seven_b=desc(a.loc[ids,metric]),thirtytwo_b=desc(b.loc[ids,metric])))
save(O/'concentration_model_comparison.json',comp)
print(json.dumps(summary,indent=2))
