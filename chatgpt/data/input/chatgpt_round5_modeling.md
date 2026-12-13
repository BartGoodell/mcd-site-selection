Round 5: your turn to model. Claude is building its own model separately and has NOT shared its approach, so this is a blind head-to-head. Same data, same held-out states, same score.

**Files attached**
- `zcta_model_table.csv`: 33,640 US ZCTAs x 47 columns (dictionary below)
- `state_folds.csv`: frozen fold (0-4) for each state. Do not change it.
- `baseline_metrics.json`: the population-only baseline you need to beat
- `DECISIONS.md`: the decision log you have reviewed before

**Task**
1. Use only rows where `eligible == True` (29,901 ZCTAs, population 200 or more).
2. Target: `stores_resident` (McDonald's count per ZCTA, airport and on-base stores removed).
3. Evaluate with 5-fold cross-validation grouped by `state_folds.csv`: train on 4 folds of states, predict the held-out fold, rotate. Any imputation, scaling or tuning must happen inside the training folds only.
4. Main score: **mean Poisson deviance of the out-of-fold predictions** (sklearn `mean_poisson_deviance`). Baseline (Poisson on log(pop)) = **0.431**. Also report MAE, Spearman, and PR-AUC for "has at least one store".
5. Choose whatever model(s) you think are best. Explain why.
6. **Do not use as predictors:** `stores_all`, `stores_walmart`, `stores_special` (they are part of the target), or `zcta`/`state` as IDs.
7. The `nbr_stores_*` columns (stores in OTHER ZCTAs nearby) are a judgment call: report your best model **with and without** them, and tell me which version a franchise planner should trust, and why.
8. Show which features matter and in which direction.
9. White space: among eligible ZCTAs, list the **top 20** where your out-of-fold predicted stores most exceed actual stores (zcta, state, pop, actual, predicted, gap). Flag any that look suspicious (military bases via `contains_installation`, high `pop_moe`/`pop`, `jobs_stale_vintage`).
10. **Give me a downloadable CSV of your out-of-fold predictions** with columns `zcta, fold, stores_resident, pred` so Claude can independently re-score it, plus your full code.

Be honest about anything that didn't work.

**Data dictionary**
| Column(s) | Meaning |
|---|---|
| zcta, state | ZIP Code Tabulation Area (5 chars, keep leading zeros), state |
| pop, pop_moe | Population and margin of error (ACS 2020-24 5-year) |
| sh_under18, sh_18_34, sh_65plus, median_age | Age mix |
| households, sh_hh_children, pop_no_households | Households; share with kids; population living outside households (dorms, prisons, barracks) |
| median_hh_income (+_moe), income_topcoded, income_bottomcoded | Median household income; flags for $250K+ and under-$2,500 codes |
| sh_poverty, sh_bachelors_plus, sh_hs_or_less | Poverty and education shares |
| sh_renter, sh_zero_vehicle, sh_commute_car, sh_work_from_home, unemployment_rate | Housing, car access, commuting, labor |
| land_sqmi, density | Land area, people per square mile |
| interstate_miles, primary_road_miles | Miles of interstate / any primary highway inside the ZCTA |
| miles_to_interstate, miles_to_primary_hwy | Distance from the ZCTA's population-weighted center |
| jobs_total, jobs_retail, jobs_education, jobs_health, jobs_food_lodging, jobs_public_admin | Jobs located in the ZCTA (LODES 2023 workplace data): daytime traffic |
| jobs_military_installation, contains_installation | Civilian jobs on a military base; base flag |
| jobs_per_resident | jobs_total / pop |
| jobs_stale_vintage | AK jobs are 2016, MI 2021 |
| nbr_stores_0_3mi, _3_5mi, _5_10mi | Public McDonald's in OTHER ZCTAs within each distance band |
| stores_resident | **Target** |
| stores_all, stores_walmart, stores_special | Not predictors (target leakage) |
| eligible | pop >= 200 |

Missing values exist in the ACS columns (up to 3,219 for income), mostly in small ZCTAs. Our decision was median-fill inside folds plus a was-missing indicator; deviate if you have a better reason.
