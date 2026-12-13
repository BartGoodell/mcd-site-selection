"""Claude's round-5 models: does traffic beat population alone?

Two model families, each with and without nearby-store counts:
  glm : Poisson regression on log/standardized features (explainable)
  gbm : gradient-boosted trees with Poisson loss (flexible, catches interactions)
Same frozen state folds and score as src/baseline.py. Imputation and scaling
are fit inside each training fold (pipelines), so held-out states never leak.

Usage: python src/model_full.py  (run from the site-selection folder)
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import average_precision_score, mean_poisson_deviance
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

f = pd.read_csv("data/processed/zcta_model_table.csv", dtype={"zcta": str})
folds = pd.read_csv("data/processed/state_folds.csv")
d = f[f["eligible"]].merge(folds, on="state").reset_index(drop=True)
y = d["stores_resident"].to_numpy()

# Counts and sizes are heavily skewed: use log(1+x). Shares stay as they are.
LOG = ["pop", "households", "pop_no_households", "land_sqmi", "density",
       "interstate_miles", "primary_road_miles", "miles_to_interstate", "miles_to_primary_hwy",
       "jobs_total", "jobs_retail", "jobs_education", "jobs_health", "jobs_food_lodging",
       "jobs_public_admin", "jobs_military_installation", "jobs_per_resident"]
SHARE = ["sh_under18", "sh_18_34", "sh_65plus", "median_age", "sh_hh_children",
         "median_hh_income", "sh_poverty", "sh_bachelors_plus", "sh_hs_or_less", "sh_renter",
         "sh_zero_vehicle", "sh_commute_car", "sh_work_from_home", "unemployment_rate"]
FLAG = ["income_topcoded", "income_bottomcoded", "contains_installation", "jobs_stale_vintage"]
NBR = ["nbr_stores_0_3mi", "nbr_stores_3_5mi", "nbr_stores_5_10mi"]

X = pd.DataFrame({c: np.log1p(d[c]) for c in LOG + NBR})
X[SHARE] = d[SHARE]
X["median_hh_income"] = np.log(d["median_hh_income"])
X[FLAG] = d[FLAG].astype(float)


def glm():
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                         PoissonRegressor(alpha=1e-4, max_iter=3000))


def gbm():
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                         HistGradientBoostingRegressor(loss="poisson", learning_rate=0.05,
                                                       max_iter=600, max_leaf_nodes=31,
                                                       min_samples_leaf=50, l2_regularization=1.0,
                                                       random_state=0))


def scores(y, p):
    return {"mean_poisson_deviance": round(mean_poisson_deviance(y, p), 4),
            "mae": round(float(np.mean(np.abs(y - p))), 4),
            "spearman": round(spearmanr(y, p).statistic, 4),
            "pr_auc_has_store": round(average_precision_score(y > 0, p), 4)}


def oof(make, cols):
    p = np.zeros(len(d))
    for k in range(5):
        tr, te = d["fold"].ne(k).to_numpy(), d["fold"].eq(k).to_numpy()
        p[te] = make().fit(X.loc[tr, cols], y[tr]).predict(X.loc[te, cols])
    return p


def main():
    base_cols = LOG + SHARE + FLAG
    runs = {"glm_no_nbr": (glm, base_cols), "glm_with_nbr": (glm, base_cols + NBR),
            "gbm_no_nbr": (gbm, base_cols), "gbm_with_nbr": (gbm, base_cols + NBR)}
    results, preds = {}, {}
    for name, (make, cols) in runs.items():
        preds[name] = oof(make, cols)
        results[name] = {"overall": scores(y, preds[name]),
                         "by_fold": {k: scores(y[d.fold.eq(k)], preds[name][d.fold.eq(k)])["mean_poisson_deviance"]
                                     for k in range(5)}}
        print(name, results[name])

    # Sensitivity: drop AK and MI (stale jobs data) and rescore the same predictions
    fresh = ~d["jobs_stale_vintage"].to_numpy()
    for name in runs:
        results[name]["without_ak_mi"] = scores(y[fresh], preds[name][fresh])["mean_poisson_deviance"]

    # Explainability: GLM coefficients on the full eligible set (standardized units)
    for tag, cols in [("no_nbr", base_cols), ("with_nbr", base_cols + NBR)]:
        m = glm().fit(X[cols], y)
        names = m[:-1].get_feature_names_out(cols)
        coef = pd.Series(m[-1].coef_, index=names).sort_values(key=abs, ascending=False)
        coef.to_csv(f"data/processed/glm_coefficients_{tag}.csv", header=["coef_per_sd"])

    out = d[["zcta", "state", "fold", "pop", "pop_moe", "contains_installation", "jobs_stale_vintage",
             "stores_resident"]].copy()
    for name in runs:
        out[f"pred_{name}"] = preds[name]
    out.to_csv("data/processed/claude_oof_predictions.csv", index=False)
    json.dump(results, open("data/processed/claude_model_metrics.json", "w"), indent=2)


if __name__ == "__main__":
    main()
