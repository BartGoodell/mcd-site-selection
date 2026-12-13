# Finding gaps in the McDonald's U.S. network: analysis and results

*Bart Goodell, December 2026. A rebuild of my 2020 MS Data Science capstone, done with two AI assistants (Claude and ChatGPT) working independently and checking each other. Every decision and correction is logged in [DECISIONS.md](DECISIONS.md).*

## The question
Which U.S. ZIP code areas have the traffic profile of places that usually support McDonald's restaurants, yet have fewer restaurants than expected? The goal is a **screened shortlist for a site team**, not a verdict on any parcel. McDonald's has its own site-selection blueprint; this work points it at places worth a look.

McDonald's describes the same inputs in its own 2025 Form 10-K (Properties section): to assess a site's potential, the company "analyzes traffic and walking patterns, census data and other relevant data." This project uses public proxies for those same categories (census data and workplace jobs as daytime traffic); it does not reproduce McDonald's proprietary method.

## Key results
1. **Daytime traffic beats population.** Adding jobs, highways and demographics cuts held-out prediction error by about 35% vs population alone (Poisson deviance 0.431 to 0.281).
2. **Retail and food & lodging jobs are the strongest drivers.** Where people work and shop predicts store counts better than who lives there. Income, education and age barely matter.
3. **The result survives its biggest weakness.** Food & lodging jobs include McDonald's own staff. Removing every feature that counts them still leaves a 29% improvement over the baseline. The strongest gaps hold (Lakewood, Mesa, Huntington Station, Tucson 85705); 11 of the top 20 stay in the top 20 and 16 stay in the top 40.
4. **Two AIs, built blind, agree (a robustness check, not independent proof: same data and features).** ChatGPT's independently built model scores the same (0.2809 vs 0.2812) and its predictions correlate 0.995 with mine. I re-scored its predictions from its files; they match its report exactly.
5. **The strongest suburban gaps** include Lakewood NJ (08701, 139,000 people, no McDonald's), Mesa AZ (85204), Huntington Station NY (11746) and Frederick MD (21703).

## Data
| Source | What it provides |
|---|---|
| [SimpleMaps U.S. McDonald's locations](https://simplemaps.com/data/business/mcdonalds) (free Basic, CC BY 4.0, updated July 2026) | 13,766 store coordinates outside Puerto Rico. The 10-K reports 13,706 U.S. restaurants at year-end 2025. Similar totals suggest broad coverage but do not prove every store is present and correctly placed. |
| Census ACS 2020-2024 5-year estimates | Population, age, households, income, poverty, education, housing, vehicles, commuting, unemployment by ZCTA |
| Census LEHD LODES 8 (2023 workplace data) | Jobs located in each ZCTA, by industry: daytime traffic |
| Census TIGER/Line 2020-2024 | ZCTA boundaries, land area, interstates and primary highways |
| Census 2020 centers of population | Population-weighted center of each ZCTA, used for distances |
| McDonald's 2025 Form 10-K | Store count check, drive-thru share, site-selection description, growth context |

**Unit:** ZCTA (Census ZIP Code Tabulation Area). 29,901 ZCTAs with at least 200 residents.
**Target:** McDonald's restaurants serving the public. Airport terminal and on-base military stores are removed; they serve captive traffic, and base stores aren't franchisable.

## Method
- **Validation by whole states.** States were assigned once to 5 frozen groups (fixed seed) before any modeling. Each model trains on 4 groups and predicts the 5th, so a ZCTA's prediction never comes from a model that saw its state. Missing-value filling and scaling happen inside each training fold only.
- **Score:** mean Poisson deviance (the standard error measure for count predictions; lower is better), plus mean absolute error, rank correlation and PR-AUC for "has at least one store".
- **Baseline:** Poisson regression on log(population). Every model must beat 0.431.
- **Models:** Poisson regression (explainable) and gradient-boosted trees with a Poisson loss (captures thresholds and interactions, e.g. an interstate matters most in small towns).
- **Gap** = predicted stores minus actual stores, using held-out predictions.

## Results

### 1. Model accuracy
![Model scores](figures/fig1_model_scores.png)

| Model (held-out states) | Deviance | Mean abs. error | Rank corr. | PR-AUC |
|---|---|---|---|---|
| Population only (baseline) | 0.431 | 0.314 | 0.718 | 0.856 |
| Claude: Poisson regression | 0.318 | 0.257 | 0.759 | 0.917 |
| Claude: boosted trees **(primary screen)** | 0.281 | 0.225 | 0.763 | 0.922 |
| ChatGPT: boosted trees | 0.281 | 0.227 | 0.764 | 0.922 |
| Claude: boosted trees + nearby stores | 0.270 | 0.219 | 0.769 | 0.932 |
| ChatGPT: boosted trees + nearby stores | 0.271 | 0.222 | 0.768 | 0.932 |

Every one of the 5 held-out state groups improved (primary screen deviance by group: 0.312, 0.324, 0.221, 0.256, 0.280). Dropping Alaska and Michigan, whose jobs data are older (2016 and 2021), barely changes the result (0.278).

**Primary screen: boosted trees without nearby-store counts.** Nearby-store counts improve the score slightly, but they build in McDonald's past placement decisions. Both AIs agreed the demand estimate should not depend on them. Nearby stores are kept as a visible review flag instead.

### 2. What drives store counts
![Drivers](figures/fig3_drivers.png)

Poisson regression effects per standard deviation; labels are multipliers on expected stores. Food & lodging jobs (2.8x) and retail jobs (1.8x) lead. Density is negative: comparing areas with the same people and jobs, denser ones have fewer stores (walk-up traffic, delivery, competition, and no room for drive-thrus, which over 95% of U.S. McDonald's have). ChatGPT's permutation importance agrees: retail jobs 0.69 and food & lodging 0.55; every other feature is below 0.05.

### 3. Sensitivity: removing McDonald's own staff
![Food sensitivity](figures/fig2_food_sensitivity.png)

LODES food & lodging jobs include the people working at the McDonald's being predicted, so part of that feature counts the target. Total jobs and jobs per resident include them too.

| Variant (primary screen) | Deviance | Improvement vs baseline | Top-20 gaps kept | Top-50 kept | Top-100 kept |
|---|---|---|---|---|---|
| All features | 0.281 | 35% | n/a | n/a | n/a |
| Without food & lodging jobs | 0.303 | 30% | 12 | 32 | 74 |
| Without any McDonald's-staff feature | 0.306 | 29% | 11* | 34 | 73 |

\*Counting by rank cutoff; 16 of the original top 20 stay in the top 40, so most that drop out sit just below the cutoff (see table below). The variant with restaurant-employment features removed also pulls in more zero-store ZCTAs. Gap rankings correlate 0.90 with the full model. As expected, removing these features slightly enlarges gaps in ZCTAs with no store, which means the full model's gaps are, if anything, conservative.

**ChatGPT ran the same test independently** (dropping food & lodging jobs, re-tuning inside training states). I re-scored its predictions: deviance 0.302 (a 30% improvement over baseline), the same accuracy as mine, but **18 of its original top 20 stayed in its top 20**, vs 12 of 20 for my model. Its model is more heavily regularized (larger minimum leaf size, stronger L2 penalty), which likely explains the steadier rankings. For a shortlist, ranking stability matters as much as accuracy. Notable moves in its version: Lakewood NJ 08701 rises from 2.77 to 3.61 predicted stores (gap rank 3 to 1); Mesa AZ 85204 holds (rank 1 to 3); Clarksville-area TN 37042 drops from rank 18 to 101 and needs review.

### 4. Claude vs ChatGPT
![AI agreement](figures/fig4_ai_agreement.png)

Built blind on the same table, folds and score. Predictions correlate 0.995; 14 of the top 20 gaps are shared, 37 of 50 and 80 of 100. The two models share data and features, so this agreement shows the result is **robust to modeling choices**; it is not independent proof. ChatGPT's code was reviewed for leakage (none found); it tuned settings with nested cross-validation inside the training states and added a state-level bootstrap confirming the gain over baseline is not luck.

### 5. The top 20 gaps
![Top gaps](figures/fig5_top_gaps.png)

| Rank | ZCTA | State | Population | Actual | Claude pred | ChatGPT pred | Pred. without restaurant-employment features | Stores 0-3 mi (other ZCTAs) | Commute by car | Flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 85008 | AZ | 59,716 | 0 | 3.14 | 2.84 | 2.55 | 4 | 76% | military installation |
| 2 | 85204 | AZ | 65,155 | 0 | 2.88 | 2.96 | 2.80 | 6 | 81% | none |
| 3 | 08701 | NJ | 139,149 | 0 | 2.79 | 2.77 | 2.98 | 2 | 79% | none |
| 4 | 11746 | NY | 65,747 | 0 | 2.47 | 2.66 | 2.80 | 3 | 73% | none |
| 5 | 21703 | MD | 41,960 | 0 | 2.43 | 2.40 | 2.06 | 5 | 78% | none |
| 6 | 85705 | AZ | 54,700 | 1 | 3.40 | 3.30 | 3.60 | 4 | 79% | none |
| 7 | 65201 | MO | 50,011 | 1 | 3.29 | 2.80 | 3.18 | 3 | 75% | not in ChatGPT top 20 |
| 8 | 30060 | GA | 38,499 | 0 | 2.28 | 2.23 | 2.42 | 3 | 79% | military installation |
| 9 | 06810 | CT | 55,833 | 1 | 3.21 | 3.10 | 3.25 | 2 | 83% | none |
| 10 | 88011 | NM | 33,064 | 0 | 2.19 | 2.08 | 1.91 | 1 | 83% | military installation; drops out without McD-staff features |
| 11 | 77074 | TX | 38,660 | 0 | 2.18 | 2.31 | 2.02 | 8 | 76% | drops out without McD-staff features |
| 12 | 92683 | CA | 89,833 | 1 | 3.18 | 3.32 | 3.33 | 3 | 84% | none |
| 13 | 79705 | TX | 46,653 | 0 | 2.14 | 1.61 | 1.82 | 1 | 93% | drops out without McD-staff features; not in ChatGPT top 20 |
| 14 | 92407 | CA | 71,711 | 0 | 2.12 | 2.26 | 2.98 | 1 | 86% | none |
| 15 | 78223 | TX | 58,983 | 2 | 4.10 | 3.76 | 3.61 | 1 | 85% | military installation; drops out without McD-staff features; not in ChatGPT top 20 |
| 16 | 95112 | CA | 57,373 | 0 | 2.06 | 2.07 | 1.86 | 7 | 67% | drops out without McD-staff features |
| 17 | 89074 | NV | 52,388 | 0 | 2.03 | 1.99 | 1.93 | 6 | 79% | drops out without McD-staff features |
| 18 | 92805 | CA | 74,661 | 1 | 3.03 | 2.82 | 2.53 | 7 | 83% | drops out without McD-staff features; not in ChatGPT top 20 |
| 19 | 76116 | TX | 49,856 | 1 | 3.02 | 2.77 | 2.81 | 3 | 83% | drops out without McD-staff features; not in ChatGPT top 20 |
| 20 | 78213 | TX | 40,526 | 0 | 2.01 | 1.90 | 2.00 | 5 | 82% | drops out without McD-staff features; not in ChatGPT top 20 |

*Stores 0-3 mi counts McDonald's in other ZCTAs within 3 miles of the population-weighted center; it describes the area, not a specific parcel. "Urban format" = over 20,000 people per square mile or under 50% commuting by car (none in this top 20; Borough Park 11219 ranks 33rd here and 17th without McDonald's-staff features, Brighton Beach 11235 ranks 39th).*

![Map](figures/fig6_top50_map.png)

### 6. How unusual is a gap? Testing the probability question
![Zero-store calibration](figures/fig7_zero_calibration.png)

A natural way to rank gaps is a Poisson tail probability: "if this area's expected count is 2.4, how likely is zero?" ChatGPT challenged calling that "the chance the gap is luck." I tested it on held-out predictions:

- **The averages are well calibrated.** In every band of predicted stores, the average actual count matches the average prediction (e.g. predicted 2-3: 2.38 predicted, 2.37 actual).
- **The spread is not Poisson.** Observed counts vary less around the predictions than Poisson assumes (dispersion 0.87 for my model, 0.50 for ChatGPT's; Poisson is 1.0). This is a distributional mismatch; on its own it does not show why (for example, it does not prove McDonald's deliberately spaces restaurants). Among areas receiving a held-out prediction between 2 and 3 stores from my original no-nearby-stores model, Poisson expects 9.6% to have none; only **1.1%** actually do (12 of 1,108). ChatGPT independently reproduced these numbers.
- **So the Poisson probability is the wrong number,** and it errs in the direction of understating how unusual these gaps are. A Poisson "under 10%" cutoff would have selected only 5 ZCTAs nationwide.

**Decision:** no "confidence" or "chance it's luck" labels. Observed held-out frequencies are context, not gates, e.g. "among 1,108 areas this model predicted to have 2-3 stores, 12 have none; Lakewood is one of them under this model" (its prediction changes in other versions). This is a descriptive frequency. It does not mean a particular gap has a 98.9% probability of being unmet demand: inventory errors, boundary effects and local conditions the model cannot see remain possible explanations.

## Limitations
- **Association, not causation.** The model learns where McDonald's already is. A gap means "places like this usually have more stores," not "a store here would be profitable."
- **ZCTA boundaries are not trade areas.** A store just across the line can serve a ZCTA with zero stores (Lakewood's nearest restaurant on Route 70 is an example to verify).
- **Not modeled:** land and lease costs, zoning, parcel availability, drive-thru feasibility, competitors, recent closures, and cultural factors (e.g. large kosher-observant communities in Lakewood NJ and Borough Park NY).
- **Military ZCTAs** are flagged; demand there belongs to the base, where stores aren't franchisable.
- **Store list:** free SimpleMaps data. The count matches the 10-K, but individual locations on the shortlist should be checked against McDonald's official locator.
- **Highways:** roads TIGER classes as secondary (e.g. CA-58 at Tehachapi) are not counted as primary highways. Traffic volumes (AADT) are not yet included.

## Frozen opportunity priorities — version 1

The user approved and froze the tier specification on December 13, 2026. [TIER_RULES_V1.md](TIER_RULES_V1.md) is the controlling policy; [TIER_RESULTS_V1.md](TIER_RESULTS_V1.md) links the final lists and first review batch. The underlying model inputs and out-of-fold predictions are unchanged. All inventory/readiness fields remain unassessed pending market validation. Historical top-20/model comparisons above remain exploratory analysis rather than the frozen priority list.

## Next steps
1. **Completed December 13, 2026:** [priority rules v1.0.0](TIER_RULES_V1.md) are approved and frozen. ChatGPT's no-neighbor model leads; Claude and reduced-employment variants provide support. [Final lists](TIER_RESULTS_V1.md) contain 93 P1, 417 P2, and 78 P3 markets. Flags do not change priority. These are reviewed rules adopted after examining markets, not preregistered thresholds.
2. Verify the shortlist: official store locator, nearest-store distance, drive-thru feasibility.
3. Add highway traffic volumes (FHWA HPMS AADT), the most real-estate-like public data available.

## Reproduce
Python 3.13; geopandas, pandas, scikit-learn, statsmodels, scipy, matplotlib. Run from the project folder, in order:

```
python src/flag_stores.py          # clean stores, flag airports, bases, Walmart, highway travel centers
python src/assign_zcta.py          # place each store in a ZCTA
python src/pull_acs.py             # ACS 5-year tables (bulk files, no API key)
python src/pull_lodes.py           # LODES workplace jobs by ZCTA
python src/zcta_centers.py         # population-weighted ZCTA centers
python src/highway_features.py     # interstate and highway distances
python src/neighbor_features.py    # stores in nearby ZCTAs by distance band
python src/build_features.py       # model table
python src/folds.py                # freeze state folds (run once)
python src/baseline.py             # population-only baseline
python src/model_full.py           # Claude's models
python src/sensitivity_food.py     # McDonald's-staff sensitivity
python src/make_figures.py         # figures
```

ChatGPT's code and results are in [`chatgpt/`](chatgpt/), as delivered.

Store locations: SimpleMaps, https://simplemaps.com/data/business/mcdonalds, licensed CC BY 4.0. Not affiliated with or endorsed by McDonald's Corporation.
