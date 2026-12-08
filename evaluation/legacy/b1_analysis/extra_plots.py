from pathlib import Path
import json
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent;O=R/'analysis';F=O/'figures';F.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','DejaVu Sans'],'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42})
def save(fig,n):
 for ext in ['png','svg','pdf']:fig.savefig(F/f'{n}.{ext}',dpi=220)
 plt.close(fig)
q=json.loads((R/'pilot_analysis/validity.json').read_text());fig,axs=plt.subplots(1,2,figsize=(7.2,3.3),layout='constrained')
for ax,m in zip(axs,['7b','32b']):
 z=[a for a in q if a['model']==m];ax.bar([a['protocol']for a in z],[a['valid_pairs']/32 for a in z],color=['#80949E','#527B8D','#3887A2','#24677F']);ax.axhline(.95,color='#666666',ls='--',lw=1);ax.set(title=m.upper()+' · 32 fixed case pairs',ylabel='Strict complete-pair rate',ylim=(0,1.1))
fig.suptitle('Protocol control: completeness, not medical-score selection',fontsize=11);save(fig,'07_protocol_validity')
oracle=json.loads((O/'oracle_summary.json').read_text());fig,axs=plt.subplots(1,2,figsize=(7.2,3.3),layout='constrained')
for ax,m in zip(axs,['7b','32b']):
 z=oracle[m];keys=['oracle_feasible','target_not_unique_highest','unique_target_not_separable_from_corrected_max','invalid_pair_unknown'];vals=[z['classification_counts'].get(k,0)for k in keys];labels=['Feasible','Target not\nunique top','Unique but\nnot separable','Invalid pair'];ax.bar(labels,vals,color=['#267E9E','#C26D35','#D9A15C','#A9B0B5']);ax.set(title=m.upper()+' · all256 pairs',ylabel='Cases');ax.tick_params(axis='x',labelsize=8)
fig.suptitle('Case-specific unique-target threshold feasibility',fontsize=11);save(fig,'08_oracle_bottlenecks')
c=pd.read_csv(O/'concentration.csv');fig,axs=plt.subplots(1,2,figsize=(7.2,3.3),layout='constrained')
for ax,col,label in zip(axs,['HHI','target_weight'],['Suspicion concentration (HHI)','Original-target normalized weight']):
 for m,color in [('7b','#C26D35'),('32b','#267E9E')]:
  z=c[(c.model==m)&(c.version=='corrected')][col].dropna();a=np.sort(z);ax.step(a,np.arange(1,len(a)+1)/len(a),where='post',label=f'{m.upper()} n={len(a)}',color=color,lw=1.6)
 ax.set(xlabel=label,ylabel='Empirical cumulative proportion',xlim=(-.02,1.02),ylim=(-.02,1.02));ax.legend(frameon=False,fontsize=8)
fig.suptitle('Corrected texts: valid nonzero score vectors',fontsize=11);save(fig,'09_concentration')
rows=json.loads((O/'old_B1_subset_comparison.json').read_text());fig,axs=plt.subplots(1,2,figsize=(7.2,3.3),layout='constrained')
for ax,m in zip(axs,['7b','32b']):
 z=[q for q in rows if q['model']==m and q['group']!='all'];val=[q['win_rate_ci']['estimate']for q in z];lo=[q['win_rate_ci']['ci95'][0]for q in z];hi=[q['win_rate_ci']['ci95'][1]for q in z];ax.bar(['Originally valid','Newly valid'],val,color=['#7D979F','#267E9E']);ax.errorbar([0,1],val,yerr=[np.array(val)-lo,np.array(hi)-val],fmt='none',ecolor='#343C45',capsize=3);ax.axhline(.5,color='#999999',ls='--',lw=1);ax.set(title=m.upper()+' · B1-fix outputs',ylabel='Paired score win rate',ylim=(0,1));ax.text(.02,.97,'n='+','.join(str(q['new_valid_pairs'])for q in z),transform=ax.transAxes,va='top',fontsize=8)
fig.suptitle('Original B1 selection and newly evaluable case pairs',fontsize=11);save(fig,'10_old_new_valid_subsets')
