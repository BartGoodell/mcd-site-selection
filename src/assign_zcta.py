"""Assign each store to the Census 2020 ZCTA (TIGER/Line) that contains it (point-in-polygon).
Stores that fall outside every ZCTA (rounded coordinates in water, or areas with
no ZCTA) are matched to the nearest ZCTA within 2 km and flagged.

Usage: python src/assign_zcta.py  (run from the site-selection folder)
"""
import geopandas as gpd
import pandas as pd

stores = pd.read_csv("data/interim/stores_flagged.csv")
pts = gpd.GeoDataFrame(stores, geometry=gpd.points_from_xy(stores.lng, stores.lat), crs="EPSG:4326")
# Detailed TIGER/Line boundaries: Census advises against the simplified
# cartographic file for point-in-polygon work.
zcta = gpd.read_file("zip://data/raw/census/tl_2020_us_zcta520.zip", columns=["ZCTA5CE20"])
zcta = zcta.to_crs("EPSG:4326")

joined = gpd.sjoin(pts, zcta, how="left", predicate="within").drop(columns="index_right")
joined["zcta_match"] = "within"

miss = joined["ZCTA5CE20"].isna()
if miss.any():
    proj = "EPSG:5070"  # US Albers equal-area, meters
    near = gpd.sjoin_nearest(
        pts[miss.values].to_crs(proj), zcta.to_crs(proj), how="left", max_distance=2000, distance_col="dist_m"
    )
    near = near[~near.index.duplicated()]
    joined.loc[miss, "ZCTA5CE20"] = near["ZCTA5CE20"].values
    joined.loc[miss, "zcta_match"] = ["nearest" if pd.notna(z) else "none" for z in near["ZCTA5CE20"]]

out = pd.DataFrame(joined.drop(columns="geometry")).rename(columns={"ZCTA5CE20": "zcta"})
out.to_csv("data/interim/stores_with_zcta.csv", index=False)
print(out["zcta_match"].value_counts().to_dict())
print("ZCTAs with a store:", out["zcta"].nunique())
