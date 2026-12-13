"""Optional executive chart. Requires matplotlib in addition to modeling deps."""
from pathlib import Path
import sys,os,json,zipfile
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'packages'))
os.environ['MPLCONFIGDIR']=str(ROOT/'plot-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
out=ROOT/'food_lodging_sensitivity'
r=json.loads((out/'metrics_and_stability.json').read_text())
fig,(ax,bx)=plt.subplots(1,2,figsize=(11,4.7),dpi=180,gridspec_kw={'width_ratios':[1.55,1]})
fig.patch.set_facecolor('white')
labels=['Without neighboring stores','With neighboring stores']
old=[r[k]['original']['mean_poisson_deviance'] for k in ['without_neighbors','with_neighbors']]
new=[r[k]['no_food_nested_reselected']['mean_poisson_deviance'] for k in ['without_neighbors','with_neighbors']]
for i in range(2):
    ax.barh(i-.15,old[i],height=.26,color='#8e9ca8',label='Original' if i==0 else None)
    ax.barh(i+.15,new[i],height=.26,color='#205c7a',label='Food/lodging removed' if i==0 else None)
    ax.text(old[i]+.004,i-.15,f'{old[i]:.4f}',va='center',fontsize=9)
    ax.text(new[i]+.004,i+.15,f'{new[i]:.4f}',va='center',fontsize=9)
ax.set_yticks([0,1],labels,fontsize=10);ax.invert_yaxis();ax.set_xlim(0,max(new+old)+.055)
ax.set_xlabel('Poisson deviance · lower is better',fontsize=10,labelpad=10)
ax.set_title('Store-count prediction loss',fontsize=12,loc='left',pad=18)
ax.legend(frameon=False,fontsize=9,loc='lower left',bbox_to_anchor=(-.02,-.42))
retained=[r[k]['stability']['shortlist_overlap']['20'] for k in ['without_neighbors','with_neighbors']]
bx.barh([0,1],retained,color='#205c7a',height=.48)
bx.set_yticks([0,1],['Without neighbors','With neighbors'],fontsize=10);bx.invert_yaxis();bx.set_xlim(0,22);bx.set_xticks([0,5,10,15,20])
bx.set_xlabel('Original top 20 retained',fontsize=10,labelpad=10)
bx.set_title('Shortlist stability',fontsize=12,loc='left',pad=18)
for i,n in enumerate(retained):bx.text(n+.3,i,f'{n}/20',va='center',fontsize=10)
for a in [ax,bx]:
    a.set_axisbelow(True);a.grid(axis='x',color='#e4e9ed',linewidth=.6);a.tick_params(length=0,labelsize=9)
    for s in a.spines.values():s.set_visible(False)
fig.suptitle('Food/lodging employment: what changes when we remove it?',x=.025,ha='left',fontsize=14,y=.98)
fig.text(.025,.88,'Same frozen state folds; settings reselected using training states only.',fontsize=10,color='#4a5c69')
fig.subplots_adjust(left=.23,right=.97,top=.73,bottom=.29,wspace=.62)
for suffix in ['png','svg']:fig.savefig(out/f'executive_comparison.{suffix}',facecolor='white',dpi=180)
# Add the new chart and its source without replacing or duplicating existing entries.
archive=ROOT/'food_lodging_sensitivity_and_claude_rescore.zip'
with zipfile.ZipFile(archive,'a',zipfile.ZIP_DEFLATED) as z:
    for p in [Path(__file__),out/'executive_comparison.png',out/'executive_comparison.svg']:
        if str(p.relative_to(ROOT)).replace('\\','/') not in z.namelist():z.write(p,p.relative_to(ROOT))
print(out/'executive_comparison.png')
