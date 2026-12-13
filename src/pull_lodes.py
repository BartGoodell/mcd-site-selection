"""Daytime jobs by ZCTA from Census LODES 8 (2023 Workplace Area Characteristics).
Downloads each state's block-level job counts and the LODES geography crosswalk
(which maps every 2020 block to its ZCTA and military installation), then sums
to ZCTA.

Usage: python src/pull_lodes.py  (run from the site-selection folder)
"""
from pathlib import Path

import pandas as pd

YEAR = 2023
BASE = "https://lehd.ces.census.gov/data/lodes/LODES8"
STATES = ("al ak az ar ca co ct de dc fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt "
          "ne nv nh nj nm ny nc nd oh ok or pa ri sc sd tn tx ut vt va wa wv wi wy").split()
# LODES industry columns (NAICS sectors)
COLS = {
    "C000": "jobs_total",
    "CNS07": "jobs_retail",            # 44-45 retail trade
    "CNS15": "jobs_education",         # 61 educational services (universities, schools)
    "CNS16": "jobs_health",            # 62 health care (hospitals)
    "CNS18": "jobs_food_lodging",      # 72 accommodation and food services (tourism, competitors)
    "CNS20": "jobs_public_admin",      # 92 public administration (prisons, government)
}
RAW = Path("data/raw/lodes")
RAW.mkdir(parents=True, exist_ok=True)

def read_wac(st):
    """Latest available year for the state. Alaska's latest LODES file is 2016."""
    for y in range(YEAR, 2015, -1):
        try:
            return y, pd.read_csv(f"{BASE}/{st}/wac/{st}_wac_S000_JT00_{y}.csv.gz",
                                  usecols=["w_geocode", *COLS], dtype={"w_geocode": str})
        except Exception:
            continue
    raise RuntimeError(f"no LODES WAC file for {st}")


parts, years = [], {}
for st in STATES:
    years[st], wac = read_wac(st)
    xw = pd.read_csv(f"{BASE}/{st}/{st}_xwalk.csv.gz", usecols=["tabblk2020", "zcta", "mil"],
                     dtype={"tabblk2020": str, "zcta": str, "mil": str})
    df = wac.merge(xw, left_on="w_geocode", right_on="tabblk2020", how="left")
    # Blocks outside any installation carry a code of all 9s
    on_base = df["mil"].notna() & ~df["mil"].fillna("").str.fullmatch(r"9+|")
    df["jobs_military_installation"] = df["C000"].where(on_base, 0)
    parts.append(df.groupby("zcta")[[*COLS, "jobs_military_installation"]].sum())
    print(st, years[st], len(wac), "blocks,", int(wac["C000"].sum()), "jobs,", "unmatched", int(df["zcta"].isna().sum()))

out = pd.concat(parts).groupby(level=0).sum().rename(columns=COLS)
out.index = out.index.str.zfill(5)
out.index.name = "zcta"
out.to_csv(RAW / f"lodes_wac_{YEAR}_by_zcta.csv")
print("states not on", YEAR, {k: v for k, v in years.items() if v != YEAR})
print(out.shape, int(out["jobs_total"].sum()), "total jobs")
