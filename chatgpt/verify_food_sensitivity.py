"""Fresh-process verification of the saved food-removal predictions and rankings."""
from pathlib import Path
import sys,json,argparse
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'packages'))
import pandas as pd
import numpy as np
from sklearn.metrics import mean_poisson_deviance,mean_absolute_error,average_precision_score
from scipy.stats import spearmanr

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data-dir',type=Path,required=True);a=ap.parse_args()
    out=ROOT/'food_lodging_sensitivity'
    d=pd.read_csv(a.data_dir/'zcta_model_table.csv',dtype={'zcta':str});d=d[d.eligible].merge(pd.read_csv(a.data_dir/'state_folds.csv'),on='state',validate='many_to_one')
    r=json.loads((out/'metrics_and_stability.json').read_text());v={}
    for name in ['without_neighbors','with_neighbors']:
        for tag,key in [('no_food','no_food_nested_reselected'),('no_food_original_settings','no_food_original_settings')]:
            p=pd.read_csv(out/f'oof_{tag}_{name}.csv',dtype={'zcta':str})
            assert list(p)==['zcta','fold','stores_resident','pred'] and len(p)==29901 and p.zcta.is_unique and p.zcta.str.fullmatch(r'\d{5}').all()
            j=d.merge(p,on='zcta',validate='one_to_one',suffixes=('_source','_saved'))
            assert len(j)==len(d) and (j.fold_source==j.fold_saved).all() and (j.stores_resident_source==j.stores_resident_saved).all()
            assert np.isfinite(j.pred).all() and (j.pred>0).all()
            y=j.stores_resident_source;s={'mean_poisson_deviance':float(mean_poisson_deviance(y,j.pred)),'mae':float(mean_absolute_error(y,j.pred)),'spearman':float(spearmanr(y,j.pred).statistic),'pr_auc_has_store':float(average_precision_score(y>0,j.pred))}
            for k,val in s.items():assert abs(val-r[name][key][k])<1e-10
            v[f'{tag}_{name}']={'status':'PASS','metrics':s}
        compare=pd.read_csv(out/f'all_market_comparison_{name}.csv',dtype={'zcta':str})
        assert len(compare)==29901 and compare.zcta.is_unique
        assert compare.no_food_gap_rank.is_monotonic_increasing
        assert np.max(abs(compare.no_food_pred-compare.actual-compare.no_food_gap))<1e-8
        assert np.max(abs(compare.original_pred-compare.actual-compare.original_gap))<1e-8
        top=pd.read_csv(out/f'top20_no_food_{name}.csv',dtype={'zcta':str})
        assert list(compare.head(20).zcta)==list(top.zcta)
        overlap=int(((compare.original_gap_rank<=20)&(compare.no_food_gap_rank<=20)).sum())
        assert overlap==r[name]['stability']['shortlist_overlap']['20']
    (out/'fresh_process_verification.json').write_text(json.dumps(v,indent=2));print(json.dumps(v,indent=2))

if __name__=='__main__':main()
