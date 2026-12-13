from pathlib import Path
import os,sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'packages'))
os.environ['MPLCONFIGDIR']=str(root/'plot-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
metrics=json.loads((root/'results'/'metrics.json').read_text())
keys=['population_only_reproduced','without_neighbors','with_neighbors']
values=[metrics[k]['mean_poisson_deviance'] for k in keys]
labels=['Population only','Local market profile','Profile + nearby stores']
fig,ax=plt.subplots(figsize=(9.5,3.7),dpi=180)
fig.patch.set_facecolor('white');ax.set_facecolor('white')
bars=ax.barh(range(3),values,color=['#8793a1','#1b5677','#1b5677'],height=.50)
ax.invert_yaxis();ax.set_xlim(0,.52)
ax.set_yticks(range(3),labels,fontsize=11)
ax.set_xticks([0,.1,.2,.3,.4,.5]);ax.tick_params(axis='x',labelsize=9,colors='#52616e',length=0)
ax.tick_params(axis='y',length=0,pad=10)
ax.set_xlabel('Poisson deviance · lower is better',fontsize=10,labelpad=12,color='#394b59')
ax.set_axisbelow(True);ax.grid(axis='x',color='#e5e9ed',linewidth=.7)
for spine in ax.spines.values():spine.set_visible(False)
for i,v in enumerate(values):
    delta='' if i==0 else f'   {100*(1-v/values[0]):.1f}% lower'
    ax.text(v+.008,i,f'{v:.4f}{delta}',va='center',fontsize=10,color='#172c3c')
fig.suptitle('Richer local-market data improves store-count prediction',x=.03,ha='left',fontsize=14,fontweight='semibold',color='#172c3c',y=.98)
fig.text(.03,.875,'Every prediction tested on states excluded from its model’s training.',fontsize=10,color='#52616e')
fig.subplots_adjust(left=.29,right=.98,bottom=.23,top=.76)
fig.savefig(root/'executive_score_comparison.png',dpi=180,facecolor='white')
fig.savefig(root/'executive_score_comparison.svg',facecolor='white')
print(root/'executive_score_comparison.png')
