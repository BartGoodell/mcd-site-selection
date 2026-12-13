"""Freeze geographic validation folds: whole states are assigned to 5 folds
once, with a fixed seed, before any modeling. Every model is evaluated on the
same held-out states, so nearby ZCTAs can't leak answers to each other and no
split can be cherry-picked.

Usage: python src/folds.py  (run once; do not rerun after modeling starts)
"""
from pathlib import Path

import numpy as np
import pandas as pd

out = Path("data/processed/state_folds.csv")
if out.exists():
    raise SystemExit(f"{out} already exists: folds are frozen.")

f = pd.read_csv("data/processed/zcta_model_table.csv", dtype={"zcta": str})
states = sorted(f.loc[f["eligible"], "state"].unique())
rng = np.random.default_rng(20261212)
shuffled = rng.permutation(states)
folds = pd.DataFrame({"state": shuffled, "fold": np.arange(len(shuffled)) % 5}).sort_values("state")
folds.to_csv(out, index=False)

summary = f[f["eligible"]].merge(folds, on="state").groupby("fold").agg(
    states=("state", "nunique"), zctas=("zcta", "size"), stores=("stores_resident", "sum"))
print(summary.to_string())
print(folds.groupby("fold")["state"].apply(" ".join).to_string())
