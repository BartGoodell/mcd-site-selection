"""Highway traffic proxies per ZCTA from Census TIGER 2024 primary roads
(interstates and other limited-access divided highways, e.g. US highways and
turnpikes):
  - interstate_miles / primary_road_miles inside the ZCTA
  - miles from the ZCTA's population-weighted center to the nearest interstate
    and to the nearest primary highway of any kind
Also writes each store's distance to both, used to check the features against
travel-center store names.

Usage: python src/highway_features.py  (after src/zcta_centers.py)
"""
import geopandas as gpd
import pandas as pd

M_PER_MI = 1609.344
ALBERS = "EPSG:5070"

roads = gpd.read_file("zip://data/raw/census/tl_2024_us_primaryroads.zip").to_crs(ALBERS)
roads["is_interstate"] = roads["RTTYP"].eq("I")
inter = roads[roads["is_interstate"]][["geometry"]]
allp = roads[["geometry"]]

zcta = gpd.read_file("zip://data/raw/census/tl_2020_us_zcta520.zip", columns=["ZCTA5CE20"]).to_crs(ALBERS)
zcta = zcta.rename(columns={"ZCTA5CE20": "zcta"})

# Length of road inside each ZCTA
pieces = gpd.overlay(roads[["is_interstate", "geometry"]], zcta, how="intersection", keep_geom_type=True)
pieces["miles"] = pieces.length / M_PER_MI
miles = pieces.groupby(["zcta", "is_interstate"])["miles"].sum().unstack(fill_value=0)
feat = pd.DataFrame(index=zcta["zcta"])
feat["interstate_miles"] = miles.get(True, 0)
feat["primary_road_miles"] = miles.sum(axis=1)
feat = feat.fillna(0)


def nearest_miles(points, lines):
    n = gpd.sjoin_nearest(points, lines, how="left", distance_col="d")
    return n[~n.index.duplicated()]["d"] / M_PER_MI


c = pd.read_csv("data/interim/zcta_centers_albers.csv", dtype={"zcta": str}).set_index("zcta")
cp = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c.x, c.y), crs=ALBERS)
feat["miles_to_interstate"] = nearest_miles(cp, inter).reindex(feat.index)
feat["miles_to_primary_hwy"] = nearest_miles(cp, allp).reindex(feat.index)
feat.index.name = "zcta"
feat.to_csv("data/interim/highway_by_zcta.csv")

# Store-level distances, for validation
s = pd.read_csv("data/interim/stores_with_zcta.csv", dtype={"zcta": str})
sp = gpd.GeoDataFrame(s, geometry=gpd.points_from_xy(s.lng, s.lat), crs="EPSG:4326").to_crs(ALBERS)
s["miles_to_interstate"] = nearest_miles(sp, inter).values
s["miles_to_primary_hwy"] = nearest_miles(sp, allp).values
s.to_csv("data/interim/stores_with_zcta.csv", index=False)

print(feat.describe().round(2).to_string())
