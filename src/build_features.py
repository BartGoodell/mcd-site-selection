"""Build the modeling table: one row per ZCTA (50 states + DC) with store
counts and ACS 2020-2024 5-year features.

Usage: python src/build_features.py  (run from the site-selection folder)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pyogrio

ACS = Path("data/raw/census/acs")


def load(table):
    df = pd.read_csv(ACS / f"acs5_2024_{table.lower()}_zcta.csv", dtype={"GEO_ID": str})
    df["zcta"] = df.pop("GEO_ID").str[-5:]
    df = df.set_index("zcta").apply(pd.to_numeric, errors="coerce")
    return df.where(df > -100000)  # Census sentinels (-666666666 etc.) mean "not available"


def e(df, table, *nums):
    return sum(df[f"{table}_E{n:03d}"] for n in nums)


def share(num, den):
    return (num / den.replace(0, np.nan)).astype(float)


t = {k: load(k) for k in ["B01003", "B01001", "B01002", "B11001", "B11005", "B19013",
                          "B17001", "B15003", "B25003", "B08201", "B08301", "B23025"]}
f = pd.DataFrame(index=t["B01003"].index)

f["pop"] = t["B01003"]["B01003_E001"]
f["pop_moe"] = t["B01003"]["B01003_M001"]
a = t["B01001"]
f["sh_under18"] = share(e(a, "B01001", *range(3, 7)) + e(a, "B01001", *range(27, 31)), a["B01001_E001"])
f["sh_18_34"] = share(e(a, "B01001", *range(7, 13)) + e(a, "B01001", *range(31, 37)), a["B01001_E001"])
f["sh_65plus"] = share(e(a, "B01001", *range(20, 26)) + e(a, "B01001", *range(44, 50)), a["B01001_E001"])
f["median_age"] = t["B01002"]["B01002_E001"]
f["households"] = t["B11001"]["B11001_E001"]
f["sh_hh_children"] = share(t["B11005"]["B11005_E002"], t["B11005"]["B11005_E001"])
f["median_hh_income"] = t["B19013"]["B19013_E001"]
# ACS codes open-ended income categories: 250001 = "$250,000+", 2499 = "under $2,500"
f["income_topcoded"] = f["median_hh_income"].eq(250001)
f["income_bottomcoded"] = f["median_hh_income"].eq(2499)
f["median_hh_income_moe"] = t["B19013"]["B19013_M001"]
f["sh_poverty"] = share(t["B17001"]["B17001_E002"], t["B17001"]["B17001_E001"])
ed = t["B15003"]
f["sh_bachelors_plus"] = share(e(ed, "B15003", *range(22, 26)), ed["B15003_E001"])
f["sh_hs_or_less"] = share(e(ed, "B15003", *range(2, 19)), ed["B15003_E001"])
f["sh_renter"] = share(t["B25003"]["B25003_E003"], t["B25003"]["B25003_E001"])
f["sh_zero_vehicle"] = share(t["B08201"]["B08201_E002"], t["B08201"]["B08201_E001"])
f["sh_commute_car"] = share(t["B08301"]["B08301_E002"], t["B08301"]["B08301_E001"])
f["sh_work_from_home"] = share(t["B08301"]["B08301_E021"], t["B08301"]["B08301_E001"])
f["unemployment_rate"] = share(t["B23025"]["B23025_E005"], t["B23025"]["B23025_E003"])

# Land area and a state for each ZCTA (from its interior point) for density and spatial holdouts
z = pyogrio.read_dataframe("zip://data/raw/census/tl_2020_us_zcta520.zip", columns=["ZCTA5CE20", "ALAND20"])
z["zcta"] = z["ZCTA5CE20"]
pts = z.set_geometry(z.geometry.representative_point())
states = pyogrio.read_dataframe("https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_state_500k.zip")
import geopandas as gpd
st = gpd.sjoin_nearest(pts.to_crs("EPSG:5070"), states[["STUSPS", "geometry"]].to_crs("EPSG:5070"), how="left")
st = st[~st.index.duplicated()]
geo = pd.DataFrame({"zcta": z["zcta"], "land_sqmi": z["ALAND20"] / 2_589_988.11, "state": st["STUSPS"].values}).set_index("zcta")
f = f.join(geo, how="left")
f["density"] = f["pop"] / f["land_sqmi"].replace(0, np.nan)
f["pop_no_households"] = f["pop"].gt(0) & f["households"].eq(0)  # group quarters only (dorms, prisons, bases)

# Traffic proxies: highways (TIGER primary roads) and daytime jobs by industry (LODES)
f = f.join(pd.read_csv("data/interim/highway_by_zcta.csv", dtype={"zcta": str}).set_index("zcta"), how="left")
jobs = pd.read_csv("data/raw/lodes/lodes_wac_2023_by_zcta.csv", dtype={"zcta": str}).set_index("zcta")
f = f.join(jobs, how="left")
f[jobs.columns] = f[jobs.columns].fillna(0)
f["jobs_per_resident"] = f["jobs_total"] / f["pop"].replace(0, np.nan)
f["jobs_stale_vintage"] = f["state"].isin(["AK", "MI"])  # AK 2016, MI 2021 LODES

# Nearby supply in other ZCTAs (exclusive bands from the population-weighted center)
f = f.join(pd.read_csv("data/interim/neighbor_stores_by_zcta.csv", dtype={"zcta": str}).set_index("zcta"), how="left")
# ZCTAs containing military-installation jobs: flagged for human review, not dropped
f["contains_installation"] = f["jobs_military_installation"].gt(0)

# Store counts
s = pd.read_csv("data/interim/stores_with_zcta.csv", dtype={"zcta": str})
s["special"] = s["flag_airport_name"] | s["flag_military_name"]
g = s.groupby("zcta")
f["stores_all"] = g.size()
f["stores_resident"] = g["special"].apply(lambda x: (~x).sum())  # excludes airport + military
f["stores_walmart"] = g["flag_walmart"].sum()
f["stores_special"] = g["special"].sum()
for c in ["stores_all", "stores_resident", "stores_walmart", "stores_special"]:
    f[c] = f[c].fillna(0).astype(int)

# Scope: 50 states + DC (drop Puerto Rico and ZCTAs with no state match)
f = f[f["state"].notna() & (f["state"] != "PR")]
# Modeling eligibility, stored in the table so the filter is explicit
f["eligible"] = f["pop"].ge(200)
f.index.name = "zcta"
Path("data/processed").mkdir(parents=True, exist_ok=True)
f.to_csv("data/processed/zcta_model_table.csv")
print(f.shape)
print("ZCTAs with zero population:", (f["pop"] == 0).sum())
print("stores counted:", f["stores_all"].sum(), "| resident:", f["stores_resident"].sum())
print(f.isna().sum()[lambda x: x > 0].to_dict())
