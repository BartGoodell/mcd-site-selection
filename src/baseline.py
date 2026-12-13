"""Population-only baseline: the number every later model has to beat.

Model: Poisson regression of resident-serving store count on log(population),
fit on 4 folds of states and scored on the held-out fold (5 rotations).
Also reports overdispersion AFTER conditioning on population (Pearson
chi-square / df), which decides Poisson vs negative binomial.

Usage: python src/baseline.py  (run from the site-selection folder)
"""
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import spearmanr
from sklearn.metrics import average_precision_score, mean_poisson_deviance

f = pd.read_csv("data/processed/zcta_model_table.csv", dtype={"zcta": str})
folds = pd.read_csv("data/processed/state_folds.csv")
d = f[f["eligible"]].merge(folds, on="state")
y = d["stores_resident"].to_numpy()
X = sm.add_constant(np.log(d[["pop"]]).rename(columns={"pop": "log_pop"}))

pred = np.zeros(len(d))
for k in range(5):
    tr, te = d["fold"].ne(k).to_numpy(), d["fold"].eq(k).to_numpy()
    m = sm.GLM(y[tr], X[tr], family=sm.families.Poisson()).fit()
    pred[te] = m.predict(X[te])
d["pred_baseline"] = pred


def scores(y, p):
    return {
        "mean_poisson_deviance": round(mean_poisson_deviance(y, p), 4),
        "mae": round(float(np.mean(np.abs(y - p))), 4),
        "spearman": round(spearmanr(y, p).statistic, 4),
        "pr_auc_has_store": round(average_precision_score(y > 0, p), 4),
        "share_with_store": round(float((y > 0).mean()), 4),
    }


overall = scores(y, pred)
by_fold = {int(k): scores(y[d.fold.eq(k)], pred[d.fold.eq(k)]) for k in range(5)}

full = sm.GLM(y, X, family=sm.families.Poisson()).fit()
dispersion = float(full.pearson_chi2 / full.df_resid)

# Simplest possible yardstick: same stores-per-resident rate everywhere
rate = np.zeros(len(d))
for k in range(5):
    tr, te = d["fold"].ne(k), d["fold"].eq(k)
    rate[te.to_numpy()] = d.loc[te, "pop"] * y[tr.to_numpy()].sum() / d.loc[tr, "pop"].sum()
flat = scores(y, rate)

result = {"population_only_poisson": overall, "flat_rate_per_resident": flat,
          "by_fold": by_fold, "log_pop_coef": round(float(full.params["log_pop"]), 4),
          "pearson_dispersion": round(dispersion, 3)}
json.dump(result, open("data/processed/baseline_metrics.json", "w"), indent=2)
d[["zcta", "state", "fold", "pop", "stores_resident", "pred_baseline"]].to_csv(
    "data/processed/baseline_predictions.csv", index=False)
print(json.dumps({k: v for k, v in result.items() if k != "by_fold"}, indent=2))
print(pd.DataFrame(by_fold).T.to_string())
