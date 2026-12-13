"""Download ACS 5-year detailed tables for every ZCTA from the Census bulk
table-based summary files (no API key needed). Streams each nationwide file and
keeps only ZCTA rows (GEO_ID starts with 860Z200US).

Usage: python src/pull_acs.py  (run from the site-selection folder)
"""
import csv
import io
from pathlib import Path

import requests

YEAR = 2024  # ACS 2020-2024 5-year estimates
BASE = f"https://www2.census.gov/programs-surveys/acs/summary_file/{YEAR}/table-based-SF/data/5YRData"
TABLES = [
    "B01003",  # total population
    "B01001",  # sex by age
    "B01002",  # median age
    "B11001",  # households
    "B11005",  # households with children under 18
    "B19013",  # median household income
    "B17001",  # poverty status
    "B15003",  # educational attainment (25+)
    "B25003",  # tenure (owner/renter)
    "B08201",  # vehicles available
    "B08301",  # means of transportation to work
    "B23025",  # employment status
]
OUT = Path("data/raw/census/acs")
OUT.mkdir(parents=True, exist_ok=True)

for t in TABLES:
    dest = OUT / f"acs5_{YEAR}_{t.lower()}_zcta.csv"
    if dest.exists():
        print("skip", dest.name)
        continue
    url = f"{BASE}/acsdt5y{YEAR}-{t.lower()}.dat"
    with requests.get(url, stream=True, timeout=600) as r:
        r.raise_for_status()
        r.encoding = "utf-8"
        lines = r.iter_lines(decode_unicode=True)
        header = next(lines).split("|")
        rows = [ln.split("|") for ln in lines if ln.startswith("860Z200US")]
    with dest.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(t, len(rows), "ZCTAs,", len(header), "columns")
