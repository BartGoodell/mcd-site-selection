"""Drop food/lodging employment, repeat nested state CV, and rescore Claude.

Usage: python food_lodging_sensitivity.py --data-dir PATH --claude-dir PATH
Requires the original model_round5.py and results/ in the same directory.
Writes only food_lodging_sensitivity/; original results and inputs are unchanged.
"""
from pathlib import Path
import sys,os,json,argparse,hashlib,zipfile,html
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'packages'))
import model_round5 as m
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import mean_poisson_deviance
from threadpoolctl import threadpool_limits

def ranks(zcta,y,p):
    t=pd.DataFrame({'zcta':zcta,'gap':p-y}).sort_values(['gap','zcta'],ascending=[False,True])
    t['rank']=np.arange(1,len(t)+1)
    return t.set_index('zcta')['rank'].reindex(zcta).to_numpy()

def load_prediction(path,df):
    p=pd.read_csv(path,dtype={'zcta':str})
    assert list(p)==['zcta','fold','stores_resident','pred'],path
    assert len(p)==len(df) and p.zcta.is_unique and p.zcta.str.fullmatch(r'\d{5}').all()
    q=df[['zcta','fold','stores_resident']].merge(p,on='zcta',how='left',validate='one_to_one',suffixes=('','_saved'),sort=False)
    assert q.pred.notna().all() and np.isfinite(q.pred).all() and (q.pred>0).all()
    assert (q.fold==q.fold_saved).all() and (q.stores_resident==q.stores_resident_saved).all()
    return q.pred.to_numpy()

def deviance_rows(y,p):
    t=np.zeros(len(y));nz=y>0;t[nz]=y[nz]*np.log(y[nz]/p[nz]);return 2*(t-y+p)

def paired_bootstrap(df,y,pold,pnew):
    # Positive delta means removal worsens loss. Fixed OOF fits, state resampling.
    d=deviance_rows(y,pnew)-deviance_rows(y,pold)
    t=pd.DataFrame({'state':df.state,'d':d}).groupby('state').d.agg(['sum','count'])
    rng=np.random.default_rng(m.SEED);draws=[]
    sums=t['sum'].to_numpy();counts=t['count'].to_numpy()
    for _ in range(2000):
        ids=rng.integers(0,len(t),len(t));draws.append(sums[ids].sum()/counts[ids].sum())
    return {'deviance_change_no_food_minus_original':float(d.mean()),'state_cluster_95pct':np.quantile(draws,[.025,.975]).tolist(),'interpretation':'positive means loss is higher after removal; conditions on fitted OOF predictions'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data-dir',type=Path,required=True);ap.add_argument('--claude-dir',type=Path,required=True);a=ap.parse_args()
    out=ROOT/'food_lodging_sensitivity';out.mkdir(exist_ok=True)
    df=pd.read_csv(a.data_dir/'zcta_model_table.csv',dtype={'zcta':str})
    fm=pd.read_csv(a.data_dir/'state_folds.csv')
    df=df.loc[df.eligible].merge(fm,on='state',validate='many_to_one',how='left',sort=False).reset_index(drop=True)
    assert len(df)==29901 and df.zcta.is_unique and df.fold.notna().all()
    y=df.stores_resident.to_numpy(dtype=float);fold=df.fold.to_numpy()
    orig_audit=json.loads((ROOT/'results'/'audit.json').read_text())
    for name in ['zcta_model_table.csv','state_folds.csv']:
        assert hashlib.sha256((a.data_dir/name).read_bytes()).hexdigest()==orig_audit['input_sha256'][name]
    orig_sel=json.loads((ROOT/'results'/'selection.json').read_text())
    orig_cfg={(r['variant'],r['fold']):r['selected'] for r in orig_sel}
    results={};review={};selections=[];importance=[];verify={};tables={}
    claude={};old={}
    for name in ['without_neighbors','with_neighbors']:
        old[name]=load_prediction(ROOT/'results'/f'oof_{name}.csv',df)
        claude[name]=load_prediction(a.claude_dir/f'claude_oof_{name}.csv',df)
        cr=ranks(df.zcta,y,claude[name]);orr=ranks(df.zcta,y,old[name])
        review[name]={'status':'PASS: schema, unique keys, leading zeros, frozen folds, targets, finite positive predictions',**m.metrics(y,claude[name]),'by_fold':{str(f):m.metrics(y[fold==f],claude[name][fold==f]) for f in range(5)},'pearson_with_chatgpt':float(np.corrcoef(old[name],claude[name])[0,1]),'spearman_with_chatgpt':float(spearmanr(old[name],claude[name]).statistic),'overlap':{str(n):int(((cr<=n)&(orr<=n)).sum()) for n in [20,50,100]},'input_sha256':hashlib.sha256((a.claude_dir/f'claude_oof_{name}.csv').read_bytes()).hexdigest()}
    (out/'claude_independent_rescore.json').write_text(json.dumps(review,indent=2))
    print('CLAUDE VERIFIED',json.dumps(review,indent=2),flush=True)
    for name in ['without_neighbors','with_neighbors']:
        x=m.features(df,name=='with_neighbors').drop(columns=['jobs_food_lodging'])
        assert 'jobs_food_lodging' not in x and not m.DROP.intersection(x.columns)
        pred=np.empty(len(y));fixed=np.empty(len(y))
        for f in range(5):
            tr=fold!=f;te=~tr;it=np.flatnonzero(tr);ie=np.flatnonzero(te)
            cfg,scores=m.select(x.iloc[it],y[tr],fold[tr])
            model=m.fit(cfg,x.iloc[it],y[tr]);pred[te]=np.maximum(model.predict(x.iloc[ie]),1e-10)
            ocfg=orig_cfg[(name,f)]
            if cfg==ocfg:fixed[te]=pred[te]
            else:fixed[te]=np.maximum(m.fit(ocfg,x.iloc[it],y[tr]).predict(x.iloc[ie]),1e-10)
            selections.append(dict(variant=name,fold=f,selected_no_food=cfg,original_config=ocfg,candidate_scores=[dict(config=c,inner_deviance=float(s)) for c,s in zip(m.CONFIGS,scores)]))
            # Reuse original feature-level permutation seeds, two permutations.
            base=mean_poisson_deviance(y[te],pred[te])
            original_columns=list(m.features(df,name=='with_neighbors').columns)
            for c in x:
                j=original_columns.index(c);ds=[]
                for rep in range(2):
                    xp=x.iloc[ie].copy();rng=np.random.default_rng(m.SEED+f*10000+j*10+rep);xp[c]=rng.permutation(xp[c].to_numpy())
                    ds.append(mean_poisson_deviance(y[te],np.maximum(model.predict(xp),1e-10))-base)
                importance.append(dict(variant=name,fold=f,feature=c,n=len(ie),deviance_increase=float(np.mean(ds))))
            print('NO FOOD',name,'fold',f,'selected',cfg,'inner',np.round(scores,5),'outer',m.metrics(y[te],pred[te]),flush=True)
        results[name]={'original':m.metrics(y,old[name]),'no_food_original_settings':m.metrics(y,fixed),'no_food_nested_reselected':m.metrics(y,pred),'by_fold':{str(f):{'original':m.metrics(y[fold==f],old[name][fold==f]),'no_food':m.metrics(y[fold==f],pred[fold==f])} for f in range(5)},'paired_state_bootstrap':paired_bootstrap(df,y,old[name],pred)}
        orig_rank=ranks(df.zcta,y,old[name]);new_rank=ranks(df.zcta,y,pred)
        results[name]['stability']={'prediction_pearson':float(np.corrcoef(old[name],pred)[0,1]),'prediction_spearman':float(spearmanr(old[name],pred).statistic),'gap_spearman':float(spearmanr(old[name]-y,pred-y).statistic),'shortlist_overlap':{str(n):int(((orig_rank<=n)&(new_rank<=n)).sum()) for n in [20,50,100]},'mean_absolute_prediction_change':float(np.mean(abs(pred-old[name]))),'original_top20_mean_prediction_change':float(np.mean((pred-old[name])[orig_rank<=20]))}
        for tag,p in [('no_food',pred),('no_food_original_settings',fixed)]:
            exp=df[['zcta','fold','stores_resident']].copy();exp['pred']=p;path=out/f'oof_{tag}_{name}.csv';exp.to_csv(path,index=False,float_format='%.12g')
            saved=load_prediction(path,df);assert abs(mean_poisson_deviance(y,saved)-m.metrics(y,p)['mean_poisson_deviance'])<1e-10
            verify[path.name]={'status':'PASS','n':len(saved),'recomputed_deviance':float(mean_poisson_deviance(y,saved))}
        t=df[['zcta','state','fold','pop','stores_resident','jobs_food_lodging','jobs_total','jobs_per_resident','contains_installation','jobs_stale_vintage','pop_moe']].rename(columns={'stores_resident':'actual'}).copy()
        t['original_pred']=old[name];t['no_food_pred']=pred;t['fixed_settings_no_food_pred']=fixed;t['claude_original_pred']=claude[name]
        t['original_gap']=old[name]-y;t['no_food_gap']=pred-y;t['prediction_change']=pred-old[name]
        t['original_gap_rank']=orig_rank;t['no_food_gap_rank']=new_rank;t['rank_change']=orig_rank-new_rank
        t['pop_moe_ratio']=t.pop_moe/t['pop'];t['high_pop_moe']=t.pop_moe_ratio>.5
        t['flags']=t.apply(lambda r:'; '.join(k for k,v in [('installation',r.contains_installation),('population MOE >50%',r.high_pop_moe),('stale jobs',r.jobs_stale_vintage)] if v) or 'none',axis=1)
        t=t.sort_values('no_food_gap_rank');t.to_csv(out/f'all_market_comparison_{name}.csv',index=False,float_format='%.12g')
        t.head(20).to_csv(out/f'top20_no_food_{name}.csv',index=False,float_format='%.12g')
        t[t.original_gap_rank<=20].sort_values('original_gap_rank').to_csv(out/f'original_top20_followup_{name}.csv',index=False,float_format='%.12g')
        tables[name]=t
        print('VARIANT COMPLETE',name,json.dumps(results[name],indent=2),flush=True)
    (out/'metrics_and_stability.json').write_text(json.dumps(results,indent=2))
    (out/'selection.json').write_text(json.dumps(selections,indent=2))
    (out/'independent_export_checks.json').write_text(json.dumps(verify,indent=2))
    ip=pd.DataFrame(importance);ip.to_csv(out/'permutation_importance_by_fold.csv',index=False)
    summary=ip.groupby(['variant','feature']).apply(lambda g:pd.Series({'deviance_increase':np.average(g.deviance_increase,weights=g.n),'positive_folds':int((g.deviance_increase>0).sum())}),include_groups=False).reset_index().sort_values(['variant','deviance_increase'],ascending=[True,False])
    summary.to_csv(out/'permutation_importance.csv',index=False)
    notes={'change':'remove only jobs_food_lodging; repeat original five-candidate, four-way inner state CV inside each frozen outer fold','fixed_settings_control':'also refit original per-fold settings after removal, to separate feature removal from retuning','remaining_endogeneity':'jobs_total and jobs_per_resident still include food/lodging employment; this is a single-feature sensitivity, not proof of eliminating all restaurant employment or reverse causation','comparison_limit':'reusing the established outer folds for a new sensitivity is exploratory; do not treat the best post-review score as a fresh blind-test result','probability_limit':'count predictions and Poisson tails do not estimate probability of a viable or profitable opening, or probability the gap is due to luck','tier_limit':'no opportunity thresholds or tiers are assigned or frozen by this run','claude_code_review':'Explicit feature lists exclude target/IDs/fold; imputation and scaling occur in outer-training pipelines. HistGradientBoosting internal stopping uses outer-training data. Fixed hyperparameters have no outer-fold search in supplied code. GLM coefficient explanations are not explanations of the boosted model. The stale-jobs subsection only rescored fresh rows; it did not refit without stale training states. CSV re-scoring does not prove the supplied code generated the supplied files; this run does not reproduce Claude training.','source_sha256':{'model_round5.py':hashlib.sha256((ROOT/'model_round5.py').read_bytes()).hexdigest(),'claude_model_full.py':hashlib.sha256((a.claude_dir/'model_full.py').read_bytes()).hexdigest(),'table':orig_audit['input_sha256']['zcta_model_table.csv'],'folds':orig_audit['input_sha256']['state_folds.csv']}}
    (out/'audit_and_limits.json').write_text(json.dumps(notes,indent=2))
    def tbl(t):return t.to_html(index=False,border=0,float_format=lambda v:f'{v:.4f}')
    sections=[]
    score_rows=[]
    for name,r in results.items():
        for label in ['original','no_food_original_settings','no_food_nested_reselected']:score_rows.append({'variant':name,'run':label,**r[label]})
    sections.append('<h2>Scores</h2>'+tbl(pd.DataFrame(score_rows)))
    for name,r in results.items():
        sections.append('<h2>'+name.replace('_',' ')+'</h2><pre>'+html.escape(json.dumps({'stability':r['stability'],'paired_state_bootstrap':r['paired_state_bootstrap']},indent=2))+'</pre>')
        t=tables[name];cols=['zcta','state','pop','actual','original_pred','no_food_pred','original_gap','no_food_gap','original_gap_rank','no_food_gap_rank','flags']
        sections.append('<h3>New top 20</h3>'+tbl(t.head(20)[cols]))
        sections.append('<h3>Original top 20 followed through removal</h3>'+tbl(t[t.original_gap_rank<=20].sort_values('original_gap_rank')[cols]))
        sections.append('<h3>Largest remaining predictors by held-out permutation loss</h3>'+tbl(summary[summary.variant==name].head(12)))
    sections.append('<h2>Claude independent re-score</h2><pre>'+html.escape(json.dumps(review,indent=2))+'</pre>')
    sections.append('<h2>Protocol and limitations</h2><pre>'+html.escape(json.dumps(notes,indent=2))+'</pre>')
    report='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Food/lodging employment sensitivity</title><style>body{font:16px/1.5 system-ui,sans-serif;max-width:1400px;margin:36px auto;padding:0 24px;color:#172c3c}table{display:block;overflow-x:auto;border-collapse:collapse;font-size:13px;white-space:nowrap}th,td{padding:7px 10px;border-bottom:1px solid #dae2e8;text-align:right}th{background:#edf2f6}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f5f7;padding:16px}h2{margin-top:36px}</style><h1>Food/lodging employment sensitivity</h1><p>29,901 eligible ZCTAs; original frozen state folds; removal of one employment feature; unchanged candidate grid.</p>'+''.join(sections)+'</html>'
    (out/'report.html').write_text(report,encoding='utf-8')
    (out/'README.txt').write_text('Run: python food_lodging_sensitivity.py --data-dir PATH --claude-dir PATH\nRequires original model_round5.py, original results/, Python dependencies from the original requirements.txt.\nOOF no_food files are nested-reselected models; no_food_original_settings files are fixed-settings controls.\nAll CSVs retain five-digit ZCTA text keys. See audit_and_limits.json for essential limitations.\nThis is a single-feature sensitivity; aggregate jobs still include food/lodging.\nNo tiers or probability-of-success claims are produced.\nMcDonald\'s store data supplied through SimpleMaps, CC BY 4.0: https://simplemaps.com/data/business/mcdonalds\n')
    with zipfile.ZipFile(ROOT/'food_lodging_sensitivity_and_claude_rescore.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in [Path(__file__),ROOT/'model_round5.py',ROOT/'requirements.txt',ROOT/'results'/'selection.json',ROOT/'results'/'audit.json',ROOT/'results'/'oof_without_neighbors.csv',ROOT/'results'/'oof_with_neighbors.csv']+sorted(out.glob('*')):
            if p.is_file():z.write(p,p.relative_to(ROOT))
    print('FINAL',json.dumps(results,indent=2),flush=True)

if __name__=='__main__':
    with threadpool_limits(limits=4):main()
