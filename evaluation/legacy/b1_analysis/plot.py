from pathlib import Path
import json
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent;O=R/'analysis';F=O/'figures';F.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','DejaVu Sans'],'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42,'figure.dpi':150})
colors={'error':'#C26D35','corrected':'#267E9E'};D={m:pd.read_csv(O/f'pairs_{m}.csv') for m in ['7b','32b']};D={m:d[d.valid_pair].copy() for m,d in D.items()}
def start(title):
 fig,ax=plt.subplots(1,2,figsize=(7.2,3.3),layout='constrained');fig.suptitle(title,fontsize=11)
 for x,m in zip(ax,D):x.set_title(f'{m.upper()} · valid pairs n={len(D[m])}',fontsize=10)
 return fig,ax
def end(fig,name):
 for ext in ['png','svg','pdf']:fig.savefig(F/f'{name}.{ext}',dpi=220)
 plt.close(fig)
f,axs=start('Target segment suspicion scores')
for ax,(m,d) in zip(axs,D.items()):
 for v in ['error','corrected']:ax.hist(d['S_'+v],bins=np.arange(-2.5,105,5),histtype='step',linewidth=1.7,label=v,color=colors[v])
 ax.set(xlabel='Target score (0–100)',ylabel='Cases',xlim=(-3,103));ax.legend(frameon=False)
end(f,'01_target_distributions')
f,axs=start('Paired response to author correction')
for ax,(m,d) in zip(axs,D.items()):
 ax.plot([0,100],[0,100],color='#999999',lw=1,ls='--');ax.scatter(d.S_error,d.S_corrected,s=18,alpha=.45,color='#267E9E',edgecolors='none');ax.set(xlabel='Error target score',ylabel='Corrected target score',xlim=(-3,103),ylim=(-3,103));ax.set_aspect('equal')
end(f,'02_paired_scatter')
f,axs=start('Content response: Δ = error − corrected')
for ax,(m,d) in zip(axs,D.items()):
 ax.hist(d.Delta,bins=np.arange(-102.5,105,5),color='#267E9E',alpha=.8);ax.axvline(0,color='#555555',lw=1);ax.set(xlabel='Δ score',ylabel='Cases',xlim=(-103,103))
end(f,'03_delta_distribution')
f,axs=plt.subplots(2,2,figsize=(7.2,6),layout='constrained')
for j,(m,d) in enumerate(D.items()):
 a=axs[0,j];a.scatter(d.P_error,d.P_corrected,s=18,alpha=.45,color='#267E9E',edgecolors='none');a.plot([0,1],[0,1],color='#999999',ls='--',lw=1);a.set(title=f'{m.upper()} · nonzero in both n={d.P_delta.notna().sum()}',xlabel='Error target normalized weight',ylabel='Corrected target normalized weight',xlim=(-.02,1.02),ylim=(-.02,1.02))
 a=axs[1,j];a.scatter(d.rank_error,d.rank_corrected,s=18,alpha=.45,color='#267E9E',edgecolors='none');hi=max(d.rank_error.max(),d.rank_corrected.max(),1) if len(d) else 1;a.plot([1,hi],[1,hi],color='#999999',ls='--',lw=1);a.set(xlabel='Error target midrank',ylabel='Corrected target midrank',title='Ties retained as midranks')
f.suptitle('Relative suspicion weight and target rank',fontsize=11);end(f,'04_weights_ranks')
t=pd.read_csv(O/'threshold_scan.csv');f,axs=start('Exploratory validation threshold scan (0–101)')
for ax,m in zip(axs,D):
 z=t[t.model==m]
 for col,label,c,ls in [('location_rate','Localization','#C26D35','-'),('release_rate','Corrected release','#267E9E','-'),('double_rate','Paired pass','#343C45','--')]:ax.plot(z.threshold,z[col],label=label,color=c,ls=ls,lw=1.6)
 ax.set(xlabel='Threshold (max score < threshold → NONE)',ylabel='Rate / all 256 cases',ylim=(-.02,1.02));ax.legend(frameon=False,fontsize=8);ax.set_title(m.upper()+' · fractional tie credit')
end(f,'05_threshold_curves')
f,axs=start('Experiment A: both versions selected the target')
for ax,(m,d) in zip(axs,D.items()):
 z=d[d.A_persistent];ax.plot([0,100],[0,100],color='#999999',ls='--',lw=1);ax.scatter(z.S_error,z.S_corrected,s=24,alpha=.5,color='#267E9E',edgecolors='none');ax.set(xlabel='B1 error target score',ylabel='B1 corrected target score',xlim=(-3,103),ylim=(-3,103),title=f'{m.upper()} · valid pairs {len(z)}/'+('64' if m=='7b' else '105')+' in A subgroup');ax.set_aspect('equal')
end(f,'06_A_persistence_subgroups')
print('Saved six figures in PNG/SVG/PDF',F)
