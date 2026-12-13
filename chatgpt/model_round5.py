"""Reproducible nested state-held-out Poisson modeling. See README.txt for usage."""
import os
os.environ.setdefault('OMP_NUM_THREADS', '4')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import sys
from pathlib import Path
LOCAL = Path(__file__).resolve().parent / 'packages'
if LOCAL.exists():
    sys.path.insert(0, str(LOCAL))
import argparse, hashlib, json, platform, warnings
import numpy as np
import pandas as pd
import scipy, sklearn, lightgbm
from scipy.stats import spearmanr
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_poisson_deviance, mean_absolute_error, average_precision_score, precision_recall_curve, auc
from lightgbm import LGBMRegressor
from threadpoolctl import threadpool_limits

SEED = 20261212
DROP = {'zcta','state','fold','eligible','stores_resident','stores_all','stores_walmart','stores_special'}
LOG = {'pop','pop_moe','households','median_hh_income','median_hh_income_moe','land_sqmi','density','interstate_miles','primary_road_miles','miles_to_interstate','miles_to_primary_hwy','jobs_per_resident'}
CONFIGS = [dict(kind='glm',alpha=a) for a in [0.01,0.1]] + [dict(kind='gbm',leaves=l,trees=t) for l,t in [(7,400),(15,350),(31,300)]]

def metrics(y,p):
    p=np.maximum(np.asarray(p),1e-10)
    precision,recall,_=precision_recall_curve(y>0,p)
    return dict(mean_poisson_deviance=float(mean_poisson_deviance(y,p)),mae=float(mean_absolute_error(y,p)),spearman=float(spearmanr(y,p).statistic),pr_auc_has_store=float(average_precision_score(y>0,p)),pr_auc_trapezoidal=float(auc(recall,precision)),mean_actual=float(np.mean(y)),mean_pred=float(np.mean(p)),n=len(y))

def features(df,neighbors):
    x=df.drop(columns=list(DROP)).copy()
    if not neighbors:
        x=x.drop(columns=[c for c in x if c.startswith('nbr_stores_')])
    for c in x:
        x[c]=pd.to_numeric(x[c],errors='raise').astype(float)
    # Fixed, label-free transformations. No global imputation/scaling or learned thresholds.
    x['pop_moe_ratio']=x.pop_moe/x['pop']
    x['income_moe_ratio']=x.median_hh_income_moe/x.median_hh_income
    for c in list(x):
        if c in LOG or c.startswith('jobs_') and c not in {'jobs_stale_vintage'} or c.startswith('nbr_stores_'):
            assert (x[c].dropna()>=0).all(),c
            x[c]=np.log1p(x[c])
    return x.replace([np.inf,-np.inf],np.nan)

def fit(cfg,x,y):
    imp=SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True)
    if cfg['kind']=='glm':
        model=make_pipeline(imp,StandardScaler(),PoissonRegressor(alpha=cfg['alpha'],max_iter=1000,tol=1e-7))
    else:
        model=make_pipeline(imp,LGBMRegressor(objective='poisson',num_leaves=cfg['leaves'],n_estimators=cfg['trees'],learning_rate=0.035,min_child_samples=100,reg_lambda=10,verbosity=-1,n_jobs=4,random_state=SEED,deterministic=True,force_col_wise=True))
    model.fit(x,y)
    return model

def select(x,y,fold):
    # Four inner splits reuse the four remaining frozen state groups.
    # All five candidates see exactly the same training-only inner splits.
    scores=[]
    for cfg in CONFIGS:
        p=np.full(len(y),np.nan)
        for f in sorted(np.unique(fold)):
            a=fold!=f;b=~a
            model=fit(cfg,x.iloc[np.flatnonzero(a)],y[a])
            p[b]=model.predict(x.iloc[np.flatnonzero(b)])
        scores.append(mean_poisson_deviance(y,np.maximum(p,1e-10)))
    best=int(np.argmin(scores))
    return CONFIGS[best],scores

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--data-dir',type=Path,required=True)
    ap.add_argument('--out-dir',type=Path,default=Path(__file__).resolve().parent/'results')
    args=ap.parse_args(); out=args.out_dir;out.mkdir(parents=True,exist_ok=True)
    df=pd.read_csv(args.data_dir/'zcta_model_table.csv',dtype={'zcta':str,'state':str})
    fm=pd.read_csv(args.data_dir/'state_folds.csv',dtype={'state':str})
    assert len(df)==33640 and df.zcta.is_unique and fm.state.is_unique
    assert set(df.eligible.unique()) <= {True,False}
    df=df.loc[df.eligible].copy().reset_index(drop=True)
    assert len(df)==29901 and (df['pop']>=200).all() and df.zcta.str.fullmatch(r'\d{5}').all()
    df=df.merge(fm,on='state',how='left',validate='many_to_one',sort=False)
    assert df.fold.notna().all() and set(df.fold)==set(range(5))
    assert (df.stores_resident>=0).all() and (df.stores_resident%1==0).all()
    y=df.stores_resident.to_numpy(dtype=float); folds=df.fold.to_numpy(); stale=df.jobs_stale_vintage.to_numpy(dtype=bool)
    allmetrics={}; selections=[]; importances=[]; effects=[]; predictions={}; sensitivities={}
    baseline=np.empty(len(y));flat=np.empty(len(y))
    for f in range(5):
        tr=folds!=f;te=~tr
        m=PoissonRegressor(alpha=0,max_iter=1000,tol=1e-9).fit(np.log(df.loc[tr,['pop']]),y[tr])
        baseline[te]=m.predict(np.log(df.loc[te,['pop']]))
        flat[te]=df.loc[te,'pop']*y[tr].sum()/df.loc[tr,'pop'].sum()
    allmetrics['population_only_reproduced']=metrics(y,baseline)
    allmetrics['flat_rate_reproduced']=metrics(y,flat)
    for neighbors in [False,True]:
        name='with_neighbors' if neighbors else 'without_neighbors'
        x=features(df,neighbors); pred=np.empty(len(y)); sens=np.empty(len(y))
        for f in range(5):
            tr=folds!=f;te=~tr; it=np.flatnonzero(tr);ie=np.flatnonzero(te)
            xt=x.iloc[it];xv=x.iloc[ie]
            cfg,scores=select(xt,y[tr],folds[tr])
            print(name,'fold',f,'selected',cfg,'inner',np.round(scores,5),flush=True)
            selections.append(dict(variant=name,fold=f,selected=cfg,candidate_scores=[dict(config=c,inner_deviance=float(s)) for c,s in zip(CONFIGS,scores)]))
            model=fit(cfg,xt,y[tr]);p=np.maximum(model.predict(xv),1e-10);pred[te]=p
            # Stale-vintage sensitivity: same training-selected configuration,
            # refit removing AK/MI from the outer training set. No held-out labels.
            clean=tr & ~stale
            sm=fit(cfg,x.loc[clean],y[clean]);sens[te]=sm.predict(xv)
            base=mean_poisson_deviance(y[te],p)
            for j,c in enumerate(x.columns):
                ds=[]
                for repeat in range(2):
                    xp=xv.copy();rng=np.random.default_rng(SEED+f*10000+j*10+repeat)
                    xp[c]=rng.permutation(xp[c].to_numpy())
                    ds.append(mean_poisson_deviance(y[te],np.maximum(model.predict(xp),1e-10))-base)
                importances.append(dict(variant=name,fold=f,feature=c,n=len(ie),deviance_increase=float(np.mean(ds))))
                # Training quartiles, evaluated on held-out covariates; marginal
                # substitutions are descriptive and can leave observed support.
                lo,hi=xt[c].quantile([.25,.75]).to_numpy()
                if lo==hi:
                    lo,hi=xt[c].quantile([.1,.9]).to_numpy()
                if lo==hi and set(xt[c].dropna().unique()) <= {0.,1.}:
                    lo,hi=0.,1.
                xp=xv.copy();xp[c]=lo;pl=model.predict(xp).mean();xp[c]=hi;ph=model.predict(xp).mean()
                effects.append(dict(variant=name,fold=f,feature=c,n=len(ie),low=float(lo),high=float(hi),mean_pred_low=float(pl),mean_pred_high=float(ph),difference=float(ph-pl)))
            print('outer',metrics(y[te],p),flush=True)
        predictions[name]=pred;sensitivities[name]=sens
        allmetrics[name]=metrics(y,pred)
        allmetrics[name]['by_fold']={str(f):metrics(y[folds==f],pred[folds==f]) for f in range(5)}
        allmetrics[name]['stale_sensitivity']={'configuration':'same outer-training-selected settings; drop stale states from refit only','all_rows_refit':metrics(y,sens),'nonstale_original':metrics(y[~stale],pred[~stale]),'nonstale_refit':metrics(y[~stale],sens[~stale]),'stale_original':metrics(y[stale],pred[stale]),'stale_refit':metrics(y[stale],sens[stale])}
        export=df[['zcta','fold','stores_resident']].copy();export['pred']=pred
        export.to_csv(out/f'oof_{name}.csv',index=False,float_format='%.12g')
        ranking=df[['zcta','state','pop','stores_resident','contains_installation','pop_moe','jobs_stale_vintage']].rename(columns={'stores_resident':'actual'}).copy()
        ranking['predicted']=pred;ranking['gap']=pred-y;ranking['pop_moe_ratio']=ranking.pop_moe/ranking['pop']
        ranking['high_pop_moe']=ranking.pop_moe_ratio>.5
        ranking['flags']=ranking.apply(lambda r:'; '.join(k for k,v in [('installation',r.contains_installation),('population MOE >50%',r.high_pop_moe),('stale jobs',r.jobs_stale_vintage)] if v) or 'none',axis=1)
        ranking=ranking.sort_values(['gap','zcta'],ascending=[False,True])
        ranking.to_csv(out/f'white_space_all_{name}.csv',index=False,float_format='%.12g')
        ranking.head(20).to_csv(out/f'top20_{name}.csv',index=False,float_format='%.12g')
    pd.DataFrame(selections).to_json(out/'selection.json',orient='records',indent=2)
    imp=pd.DataFrame(importances); eff=pd.DataFrame(effects)
    imp.to_csv(out/'permutation_importance_by_fold.csv',index=False);eff.to_csv(out/'feature_effects_by_fold.csv',index=False)
    summary=imp.groupby(['variant','feature']).apply(lambda g:pd.Series({'deviance_increase':np.average(g.deviance_increase,weights=g.n),'positive_folds':int((g.deviance_increase>0).sum())}),include_groups=False).reset_index()
    direction=eff.groupby(['variant','feature']).apply(lambda g:pd.Series({'pred_low':np.average(g.mean_pred_low,weights=g.n),'pred_high':np.average(g.mean_pred_high,weights=g.n),'positive_direction_folds':int((g.difference>0).sum())}),include_groups=False).reset_index()
    summary=summary.merge(direction,on=['variant','feature']);summary['high_low_ratio']=summary.pred_high/summary.pred_low
    summary.sort_values(['variant','deviance_increase'],ascending=[True,False]).to_csv(out/'feature_importance_and_direction.csv',index=False)
    # Cluster bootstrap by state, same resampled states for paired comparisons.
    rng=np.random.default_rng(SEED);states=df.state.unique(); draws={k:[] for k in predictions}
    def row_deviance(p):
        yy=y.copy();term=np.zeros(len(y));nz=yy>0;term[nz]=yy[nz]*np.log(yy[nz]/p[nz]);return 2*(term-yy+p)
    bd=row_deviance(baseline)
    sd={k:pd.DataFrame({'state':df.state,'delta':bd-row_deviance(p)}).groupby('state').delta.agg(['sum','count']).reindex(states) for k,p in predictions.items()}
    for b in range(2000):
        ids=rng.integers(0,len(states),len(states))
        for k,t in sd.items():draws[k].append(t['sum'].to_numpy()[ids].sum()/t['count'].to_numpy()[ids].sum())
    for k in predictions:allmetrics[k]['state_bootstrap_baseline_improvement_95pct']=np.quantile(draws[k],[.025,.975]).tolist()
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.data_dir.iterdir() if p.name in ['zcta_model_table.csv','state_folds.csv','baseline_metrics.json','DECISIONS.md','chatgpt_round5_modeling.md']}
    audit=dict(rows=len(df),features={k:list(features(df,k=='with_neighbors').columns) for k in predictions},input_sha256=hashes,versions=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,sklearn=sklearn.__version__,lightgbm=lightgbm.__version__),pr_auc_definition='average_precision_score; trapezoidal PR AUC also supplied',selection='nested four-way CV of remaining frozen state folds; all transformations learned inside each split',bootstrap='2000 paired state-cluster resamples of fixed OOF predictions; does not refit models or measure full model-selection uncertainty')
    (out/'metrics.json').write_text(json.dumps(allmetrics,indent=2));(out/'audit.json').write_text(json.dumps(audit,indent=2))
    # Check serialized outputs independently against the frozen input mapping.
    for k in predictions:
        saved=pd.read_csv(out/f'oof_{k}.csv',dtype={'zcta':str})
        assert list(saved)==['zcta','fold','stores_resident','pred'] and len(saved)==29901
        assert saved.zcta.is_unique and np.isfinite(saved.pred).all() and (saved.pred>0).all()
        assert np.array_equal(saved.zcta,df.zcta) and np.array_equal(saved.fold,folds) and np.array_equal(saved.stores_resident,y)
        assert abs(mean_poisson_deviance(y,saved.pred)-allmetrics[k]['mean_poisson_deviance'])<1e-10
    print('FINAL METRICS',json.dumps(allmetrics,indent=2),flush=True)

if __name__=='__main__':
    with threadpool_limits(limits=4):
        main()
