"""Independently rescore Claude's provided predictions without fitting models."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import mean_poisson_deviance, mean_absolute_error, average_precision_score

root=Path(__file__).resolve().parent
d=pd.read_csv(root/'data/input/zcta_model_table.csv',dtype={'zcta':str})
d=d[d.eligible].merge(pd.read_csv(root/'data/input/state_folds.csv'),on='state',validate='many_to_one')
reference=json.loads((root/'food_lodging_sensitivity/claude_independent_rescore.json').read_text())
answer={}
for name in ['without_neighbors','with_neighbors']:
    p=pd.read_csv(root/f'reference/claude/claude_oof_{name}.csv',dtype={'zcta':str})
    assert list(p)==['zcta','fold','stores_resident','pred'] and len(p)==29901 and p.zcta.is_unique
    assert p.zcta.str.fullmatch(r'\d{5}').all()
    q=d.merge(p,on='zcta',validate='one_to_one',suffixes=('_source','_saved'))
    assert len(q)==len(d) and (q.fold_source==q.fold_saved).all()
    assert (q.stores_resident_source==q.stores_resident_saved).all()
    assert np.isfinite(q.pred).all() and (q.pred>0).all()
    y=q.stores_resident_source
    scores={'mean_poisson_deviance':float(mean_poisson_deviance(y,q.pred)), 'mae':float(mean_absolute_error(y,q.pred)), 'spearman':float(spearmanr(y,q.pred).statistic), 'pr_auc_has_store':float(average_precision_score(y>0,q.pred))}
    for metric,value in scores.items():assert abs(value-reference[name][metric])<1e-10
    answer[name]={'status':'PASS','rows':len(q),'scores':scores}
(root/'food_lodging_sensitivity/claude_fresh_process_verification.json').write_text(json.dumps(answer,indent=2))
print(json.dumps(answer,indent=2))
