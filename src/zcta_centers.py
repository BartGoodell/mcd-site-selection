"""Population-weighted center of each ZCTA, from the 2020 Census block-group
centers of population: each block group's center is placed in its ZCTA and the
ZCTA center is the population-weighted mean. ZCTAs with no populated block-group
center fall back to the polygon's interior point.

Usage: python src/zcta_centers.py  (run from the site-selection folder)
"""
import geopandas as gpd
import numpy as np
import pandas as pd

ALBERS = "EPSG:5070"
bg = pd.read_csv("data/raw/census/CenPop2020_Mean_BG.txt", encoding="utf-8-sig")
bg = bg[bg["POPULATION"] > 0]
bgp = gpd.GeoDataFrame(bg, geometry=gpd.points_from_xy(bg.LONGITUDE, bg.LATITUDE), crs="EPSG:4326").to_crs(ALBERS)

zcta = gpd.read_file("zip://data/raw/census/tl_2020_us_zcta520.zip", columns=["ZCTA5CE20"]).to_crs(ALBERS)
zcta = zcta.rename(columns={"ZCTA5CE20": "zcta"})
j = gpd.sjoin(bgp, zcta, how="inner", predicate="within")
j["x"], j["y"] = j.geometry.x, j.geometry.y
w = j.groupby("zcta").apply(
    lambda d: pd.Series({"x": np.average(d.x, weights=d.POPULATION), "y": np.average(d.y, weights=d.POPULATION)}),
    include_groups=False)

rep = zcta.set_index("zcta").representative_point()
c = pd.DataFrame({"x": rep.x, "y": rep.y})
c["center_method"] = "interior_point"
c.loc[w.index, ["x", "y"]] = w[["x", "y"]].values
c.loc[w.index, "center_method"] = "pop_weighted"
c.index.name = "zcta"
c.to_csv("data/interim/zcta_centers_albers.csv")
print(c.center_method.value_counts().to_dict())
