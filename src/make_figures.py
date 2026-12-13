"""Figures for ANALYSIS.md (written to figures/).

Colors follow the entity: baseline gray, Claude blue, ChatGPT orange.
Every bar carries a direct value label (orange/green fall below 3:1 contrast
on white, so labels are required, not decorative).

Usage: python src/make_figures.py  (run from the site-selection folder)
"""
import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyogrio

OUT = Path("figures")
OUT.mkdir(exist_ok=True)
BLUE, ORANGE, GRAY, INK, MUTED, GRID = "#257de0", "#f47230", "#b4b2a9", "#1a1a1a", "#666666", "#e7e7e7"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#c2c2c2",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})
P = Path("data/processed")
base = json.load(open(P / "baseline_metrics.json"))["population_only_poisson"]["mean_poisson_deviance"]
mine = json.load(open(P / "claude_model_metrics.json"))
sens = json.load(open(P / "sensitivity_food_metrics.json"))
gpt = json.load(open("chatgpt/results/metrics.json"))


def hbar(ax, labels, vals, colors, xlabel, ref=None):
    yy = np.arange(len(vals))[::-1]
    ax.barh(yy, vals, color=colors, height=0.6)
    for y_, v in zip(yy, vals):
        ax.text(v + max(vals) * 0.01, y_, f"{v:.3f}", va="center", fontsize=9, color=INK)
    ax.set_yticks(yy, labels)
    ax.set_xlabel(xlabel)
    ax.xaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    if ref is not None:
        ax.axvline(ref, color=MUTED, lw=1.5, ls=(0, (6, 4)))
        ax.text(ref, len(vals) - 0.35, f" baseline {ref:.3f}", color=MUTED, fontsize=9)


# 1. Model scores on held-out states
rows = [("Population only (baseline)", base, GRAY),
        ("Claude: Poisson regression", mine["glm_no_nbr"]["overall"]["mean_poisson_deviance"], BLUE),
        ("Claude: boosted trees", mine["gbm_no_nbr"]["overall"]["mean_poisson_deviance"], BLUE),
        ("ChatGPT: boosted trees", gpt["without_neighbors"]["mean_poisson_deviance"], ORANGE),
        ("Claude: boosted trees + nearby stores", mine["gbm_with_nbr"]["overall"]["mean_poisson_deviance"], BLUE),
        ("ChatGPT: boosted trees + nearby stores", gpt["with_neighbors"]["mean_poisson_deviance"], ORANGE)]
fig, ax = plt.subplots(figsize=(8, 3.6))
hbar(ax, *zip(*[(r[0], r[1], r[2]) for r in rows]), "Mean Poisson deviance on held-out states (lower is better)")
ax.set_xlim(0, 0.5)
fig.suptitle("Traffic features cut prediction error about 35% vs population alone", x=0.01, ha="left", color=INK, fontsize=11)
fig.tight_layout()
fig.savefig(OUT / "fig1_model_scores.png")

# 2. Food/lodging sensitivity
rows = [("Population only (baseline)", base, GRAY),
        ("All features", sens["full"]["mean_poisson_deviance"], BLUE),
        ("Without food & lodging jobs", sens["no_food"]["mean_poisson_deviance"], BLUE),
        ("Without any McDonald's-staff features", sens["no_mcd_staff"]["mean_poisson_deviance"], BLUE)]
fig, ax = plt.subplots(figsize=(8, 2.8))
hbar(ax, *zip(*rows), "Mean Poisson deviance on held-out states (lower is better)")
ax.set_xlim(0, 0.5)
fig.suptitle("Removing features that count McDonald's own staff keeps most of the gain", x=0.01, ha="left", color=INK, fontsize=11)
fig.tight_layout()
fig.savefig(OUT / "fig2_food_sensitivity.png")

# 3. Drivers (Poisson regression, per standard deviation)
coef = pd.read_csv(P / "glm_coefficients_no_nbr.csv", index_col=0)["coef_per_sd"]
coef = coef[~coef.index.str.startswith("missingindicator")].head(13).sort_values()
names = {"jobs_food_lodging": "Food & lodging jobs", "jobs_retail": "Retail jobs", "pop": "Population",
         "households": "Households", "jobs_total": "Total jobs", "sh_commute_car": "Commute by car",
         "jobs_health": "Health jobs", "median_hh_income": "Median income", "sh_bachelors_plus": "Bachelor's degree",
         "sh_65plus": "Age 65+", "sh_renter": "Renters", "land_sqmi": "Land area", "density": "Density"}
fig, ax = plt.subplots(figsize=(8, 4.6))
ax.barh([names.get(i, i) for i in coef.index], coef.values, color=[BLUE if v > 0 else ORANGE for v in coef], height=0.6)
for i, v in enumerate(coef.values):
    ax.text(v + (0.02 if v > 0 else -0.02), i, f"{np.exp(v):.2f}x", va="center", ha="left" if v > 0 else "right", fontsize=9, color=INK)
ax.axvline(0, color="#c2c2c2", lw=1)
ax.set_xlim(-0.75, 1.3)
ax.set_xlabel("Effect of 1 standard deviation more (log scale; labels = multiplier on expected stores)")
ax.xaxis.grid(True, color=GRID)
ax.set_axisbelow(True)
fig.suptitle("Where people work and shop matters more than who lives there", x=0.01, ha="left", color=INK, fontsize=11)
fig.tight_layout()
fig.savefig(OUT / "fig3_drivers.png")

# 4. Claude vs ChatGPT predictions
c = pd.read_csv(P / "claude_oof_predictions.csv", dtype={"zcta": str})
g = pd.read_csv("chatgpt/results/oof_without_neighbors.csv", dtype={"zcta": str})
m = c.merge(g[["zcta", "pred"]], on="zcta")
r = np.corrcoef(m["pred_gbm_no_nbr"], m["pred"])[0, 1]
fig, ax = plt.subplots(figsize=(5.2, 5))
ax.scatter(m["pred_gbm_no_nbr"], m["pred"], s=4, color=BLUE, alpha=0.25, linewidths=0)
lim = max(m["pred_gbm_no_nbr"].max(), m["pred"].max()) * 1.05
ax.plot([0, lim], [0, lim], color=MUTED, lw=1.5, ls=(0, (6, 4)))
ax.text(lim * 0.97, lim * 0.9, "perfect agreement", color=MUTED, ha="right", fontsize=9)
ax.set_xlim(0, lim)
ax.set_ylim(0, lim)
ax.set_xlabel("Claude: predicted stores")
ax.set_ylabel("ChatGPT: predicted stores")
ax.grid(True, color=GRID)
ax.set_axisbelow(True)
ax.set_title(f"Two AIs, built blind: correlation {r:.3f} (29,901 ZCTAs)", loc="left", color=INK, fontsize=11)
fig.tight_layout()
fig.savefig(OUT / "fig4_ai_agreement.png")

# 5. Top-20 gaps (primary screen: boosted trees, no nearby stores)
t = pd.read_csv("data/processed/zcta_model_table.csv", dtype={"zcta": str}).set_index("zcta")
s = pd.read_csv(P / "sensitivity_food_predictions.csv", dtype={"zcta": str})
s = s.merge(g[["zcta", "pred"]].rename(columns={"pred": "pred_gpt"}), on="zcta")
s["gap"] = s["pred_full"] - s["stores_resident"]
clean_top = set(s.assign(gc=s.pred_no_mcd_staff - s.stores_resident).nlargest(20, "gc").zcta)
gpt_top = set(s.assign(gg=s.pred_gpt - s.stores_resident).nlargest(20, "gg").zcta)
top = s.nlargest(20, "gap").iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 6.4))
yy = np.arange(len(top))
ax.hlines(yy, top["stores_resident"], top["pred_full"], color=GRID, lw=3)
ax.scatter(top["stores_resident"], yy, s=60, color=GRAY, edgecolor="white", lw=1.5, zorder=3, label="Actual stores")
ax.scatter(top["pred_full"], yy, s=70, marker="D", color=BLUE, edgecolor="white", lw=1.5, zorder=3, label="Predicted stores")
labels = []
for z, st in zip(top["zcta"], top["state"]):
    tags = ("*" if z in clean_top else "") + ("+" if z in gpt_top else "") + (" [base]" if t.loc[z, "contains_installation"] else "")
    labels.append(f"{z} {st} {tags}")
ax.set_yticks(yy, labels, fontsize=9)
ax.set_xlabel("Stores (held-out prediction vs actual)")
ax.xaxis.grid(True, color=GRID)
ax.set_axisbelow(True)
ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False)
fig.suptitle("Top 20 gaps: places where the traffic profile predicts stores that aren't there", x=0.01, ha="left", color=INK, fontsize=11)
fig.text(0.01, 0.01, "*  also top 20 without McDonald's-staff features    +  also in ChatGPT's top 20    [base]  contains a military installation",
         color=MUTED, fontsize=8)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(OUT / "fig5_top_gaps.png")

# 6. Map of the top 50 gaps (lower 48)
STATES = Path("data/raw/census/cb_2020_us_state_20m.zip")  # Census download; fetched if not saved locally
states = pyogrio.read_dataframe(STATES if STATES.exists()
                                else "https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_state_20m.zip")
states = states[~states.STUSPS.isin(["AK", "HI", "PR"])].to_crs(5070)
cen = pd.read_csv("data/interim/zcta_centers_albers.csv", dtype={"zcta": str})
top50 = s.nlargest(50, "gap").merge(cen, on="zcta")
top50 = top50[~top50.state.isin(["AK", "HI"])]
fig, ax = plt.subplots(figsize=(9, 5.6))
states.plot(ax=ax, color="#f1efe8", edgecolor="white", lw=0.8)
size = 20 + 40 * (top50["gap"] - top50["gap"].min())
ax.scatter(top50["x"], top50["y"], s=size, color=BLUE, edgecolor="white", lw=1, alpha=0.9, zorder=3)
ax.set_axis_off()
ax.set_title("Top 50 gaps cluster in Sun Belt metros, the Northeast corridor and California",
             loc="left", color=INK, fontsize=11)
fig.text(0.01, 0.02, "Dot size = gap (predicted minus actual stores). Lower 48 shown.", color=MUTED, fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "fig6_top50_map.png")

# 7. Calibration: averages match, but zeros are much rarer than Poisson implies
from scipy.stats import poisson  # noqa: E402
cal = c[["stores_resident", "pred_gbm_no_nbr"]].rename(columns={"stores_resident": "y", "pred_gbm_no_nbr": "mu"})
bins = [0, 0.25, 0.5, 1, 1.5, 2, 3, 10]
cal["b"] = pd.cut(cal["mu"], bins)
tb = cal.groupby("b", observed=True).agg(n=("y", "size"), obs=("y", lambda v: (v == 0).mean()),
                                          poi=("mu", lambda v: np.exp(-v).mean()))
tb.to_csv(P / "calibration_zero_share.csv")
lab = ["0-0.25", "0.25-0.5", "0.5-1", "1-1.5", "1.5-2", "2-3", "3+"]
xx = np.arange(len(tb))
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.bar(xx - 0.18, tb["poi"] * 100, width=0.34, color=GRAY, label="Poisson says")
ax.bar(xx + 0.18, tb["obs"] * 100, width=0.34, color=BLUE, label="Actually observed")
for x_, a, b in zip(xx, tb["poi"] * 100, tb["obs"] * 100):
    ax.text(x_ - 0.18, a + 1.5, f"{a:.0f}%" if a >= 1 else f"{a:.1f}%", ha="center", fontsize=8, color=INK)
    ax.text(x_ + 0.18, b + 1.5, f"{b:.0f}%" if b >= 1 else f"{b:.1f}%", ha="center", fontsize=8, color=INK)
ax.set_xticks(xx, lab)
ax.set_xlabel("Predicted stores (held-out)")
ax.set_ylabel("Share of ZCTAs with zero stores (%)")
ax.yaxis.grid(True, color=GRID)
ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper right")
fig.suptitle("Zero-store areas are far rarer than Poisson predicts once 1+ store is expected", x=0.01, ha="left", color=INK, fontsize=11)
fig.tight_layout()
fig.savefig(OUT / "fig7_zero_calibration.png")
print(sorted(p.name for p in OUT.iterdir()))
