"""Independently rescore saved CSVs and verify joins against original inputs."""
from pathlib import Path
import sys,json,argparse
ROOT=Path(__file__).resolve().parent
if (ROOT/'packages').exists():sys.path.insert(0,str(ROOT/'packages'))
import pandas as pd
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import mean_poisson_deviance,mean_absolute_error,average_precision_score

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data-dir',type=Path,required=True);a=ap.parse_args()
    source=pd.read_csv(a.data_dir/'zcta_model_table.csv',dtype={'zcta':str})
    source=source[source.eligible].merge(pd.read_csv(a.data_dir/'state_folds.csv'),on='state',validate='many_to_one')
    recorded=json.loads((ROOT/'results'/'metrics.json').read_text())
    audit=json.loads((ROOT/'results'/'audit.json').read_text());results={}
    for name in ['without_neighbors','with_neighbors']:
        p=pd.read_csv(ROOT/'results'/f'oof_{name}.csv',dtype={'zcta':str})
        assert list(p)==['zcta','fold','stores_resident','pred']
        assert len(p)==29901 and p.zcta.is_unique and p.zcta.str.fullmatch(r'\d{5}').all()
        check=source.merge(p,on='zcta',validate='one_to_one',suffixes=('_source','_saved'))
        assert len(check)==len(source) and (check.fold_source==check.fold_saved).all()
        assert (check.stores_resident_source==check.stores_resident_saved).all()
        assert np.isfinite(check.pred).all() and (check.pred>0).all()
        y=check.stores_resident_source;pred=check.pred
        s=dict(mean_poisson_deviance=float(mean_poisson_deviance(y,pred)),mae=float(mean_absolute_error(y,pred)),spearman=float(spearmanr(y,pred).statistic),pr_auc_has_store=float(average_precision_score(y>0,pred)))
        for k,v in s.items():assert abs(v-recorded[name][k])<1e-10
        forbidden={'zcta','state','fold','eligible','stores_resident','stores_all','stores_walmart','stores_special'}
        assert not forbidden.intersection(audit['features'][name])
        if name=='without_neighbors':assert not any(c.startswith('nbr_stores_') for c in audit['features'][name])
        ranking=pd.read_csv(ROOT/'results'/f'white_space_all_{name}.csv',dtype={'zcta':str})
        assert ranking.zcta.is_unique and len(ranking)==len(p)
        assert ranking.gap.is_monotonic_decreasing
        assert np.max(abs(ranking.predicted-ranking.actual-ranking.gap))<1e-8
        top=pd.read_csv(ROOT/'results'/f'top20_{name}.csv',dtype={'zcta':str})
        assert list(top.zcta)==list(ranking.head(20).zcta)
        results[name]={'status':'PASS','rows':len(p),'target_total':int(y.sum()),'recomputed_metrics':s,'flags_in_top20':int((top['flags']!='none').sum())}
    dest=ROOT/'results'/'independent_verification.json';dest.write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))

if __name__=='__main__':main()
