"""Nearby supply: publicly accessible McDonald's in OTHER ZCTAs within exclusive
distance bands (0-3, 3-5, 5-10 miles) of each ZCTA's population-weighted center.
Same-ZCTA stores are excluded because they are the target. Military-base and
airport-terminal stores are excluded (not publicly accessible for most customers).

Usage: python src/neighbor_features.py  (after src/zcta_centers.py)
"""
import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

M_PER_MI = 1609.344
BANDS = [(0, 3), (3, 5), (5, 10)]

c = pd.read_csv("data/interim/zcta_centers_albers.csv", dtype={"zcta": str}).set_index("zcta")
s = pd.read_csv("data/interim/stores_with_zcta.csv", dtype={"zcta": str})
s = s[~(s.flag_airport_name | s.flag_military_name)]
sp = gpd.GeoSeries(gpd.points_from_xy(s.lng, s.lat), crs="EPSG:4326").to_crs("EPSG:5070")
sxy = np.c_[sp.x, sp.y]
szcta = s["zcta"].to_numpy()

tree = cKDTree(sxy)
cxy = c[["x", "y"]].to_numpy()
hits = tree.query_ball_point(cxy, r=10 * M_PER_MI)

out = np.zeros((len(c), len(BANDS)), dtype=int)
for i, (z, idx) in enumerate(zip(c.index, hits)):
    if not idx:
        continue
    idx = np.array(idx)
    idx = idx[szcta[idx] != z]  # other ZCTAs only
    d = np.hypot(*(sxy[idx] - cxy[i]).T) / M_PER_MI
    for b, (lo, hi) in enumerate(BANDS):
        out[i, b] = ((d >= lo) & (d < hi)).sum()

nb = pd.DataFrame(out, index=c.index, columns=[f"nbr_stores_{lo}_{hi}mi" for lo, hi in BANDS])
nb.index.name = "zcta"
nb.to_csv("data/interim/neighbor_stores_by_zcta.csv")
print(nb.describe().round(2).to_string())
