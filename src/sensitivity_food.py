"""Sensitivity test: does the model still work without features that count
McDonald's own employees?

LODES "food & lodging" jobs (NAICS 72) include the staff of the McDonald's
stores we are predicting, so the feature partly counts the target (reverse
causation). jobs_total and jobs_per_resident include them too, diluted.
Retail jobs (NAICS 44-45) do not.

Variants of the primary screen (boosted trees, no nearby-store counts):
  full            all features
  no_food         drop jobs_food_lodging
  no_mcd_staff    drop jobs_food_lodging, jobs_total, jobs_per_resident
Same frozen state folds and settings as src/model_full.py.

Usage: python src/sensitivity_food.py  (run from the site-selection folder)
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import model_full as mf  # reuses features, folds, model settings and scoring

d, X, y = mf.d, mf.X, mf.y
base = mf.LOG + mf.SHARE + mf.FLAG
variants = {
    "full": base,
    "no_food": [c for c in base if c != "jobs_food_lodging"],
    "no_mcd_staff": [c for c in base if c not in ("jobs_food_lodging", "jobs_total", "jobs_per_resident")],
}
preds, results = {}, {}
for name, cols in variants.items():
    preds[name] = mf.oof(mf.gbm, cols)
    results[name] = mf.scores(y, preds[name])
    print(name, results[name])

gap = {k: p - y for k, p in preds.items()}
for name in ["no_food", "no_mcd_staff"]:
    results[name]["gap_spearman_vs_full"] = round(spearmanr(gap["full"], gap[name]).statistic, 4)
    for n in (20, 50, 100):
        a = set(np.argsort(-gap["full"])[:n])
        b = set(np.argsort(-gap[name])[:n])
        results[name][f"top{n}_overlap_with_full"] = len(a & b)
    # Do zero-store ZCTAs get larger gaps once McDonald's staff are removed?
    zero = y == 0
    results[name]["mean_gap_change_zero_store_zctas"] = round(float((gap[name] - gap["full"])[zero].mean()), 4)
    print(name, {k: v for k, v in results[name].items() if "overlap" in k or "gap" in k})

json.dump(results, open("data/processed/sensitivity_food_metrics.json", "w"), indent=2)
out = d[["zcta", "state", "fold", "pop", "stores_resident"]].copy()
for k, p in preds.items():
    out[f"pred_{k}"] = p
out.to_csv("data/processed/sensitivity_food_predictions.csv", index=False)
