# Analysis: market screening, sensitivity, and independent checks

Snapshot date: December 13, 2026. Results describe the supplied store inventory and covariates, not subsequent openings or financial performance.

## 1. Executive interpretation

The model predicts observed resident-serving store counts more effectively than population alone. A large positive predicted-minus-actual gap identifies a market worth investigating. It does not establish an economically supportable number of new restaurants. ZCTAs are statistical areas, not store catchments or available properties.

The no-neighbor model is the primary screen. The neighboring-store model is a conditional network comparison. Field and property teams must verify inventory, assess customer overlap, find accessible sites, and underwrite rent/royalty cash flows and franchisee viability before an investment decision.

## 2. Data and validation

- Source table: 33,640 rows and 47 columns; model only 29,901 rows marked eligible (population at least 200).
- Target: `stores_resident`, excluding flagged airport and on-base stores; 13,719 target stores across eligible rows; 9,472 eligible ZCTAs have at least one.
- Whole states use the supplied frozen five-fold assignment. All predictions evaluated here are outer out-of-fold predictions.
- Within each outer training set, four-way CV on the remaining frozen state groups chooses among five prespecified configurations.
- Candidates: Poisson GLM alpha .01/.1, and Poisson LightGBM with 7/15/31 leaves, 400/350/300 trees, rate .035, minimum leaf size 100, and L2 penalty 10.
- Each fit learns median imputation and missing indicators on its training split. GLM scaling is learned there too. Log transforms and relative-MOE calculations are fixed, label-free operations.
- Excluded: ZCTA/state IDs, fold, eligibility, target, `stores_all`, `stores_walmart`, and `stores_special`.
- Poisson boosting won the original inner comparisons in all five outer folds for both variants. This is best among the tested candidates, not a claim of global optimality.

## 3. Scores and what they mean

| Run | Poisson deviance ↓ | MAE ↓ | Spearman ↑ | Average precision ↑ |
| --- | --- | --- | --- | --- |
| population_only_reproduced | 0.4309 | 0.3141 | 0.7179 | 0.8560 |
| without_neighbors | 0.2809 | 0.2274 | 0.7636 | 0.9220 |
| with_neighbors | 0.2714 | 0.2219 | 0.7683 | 0.9315 |
| no_food_without_neighbors | 0.3019 | 0.2385 | 0.7570 | 0.9131 |
| no_food_with_neighbors | 0.2911 | 0.2316 | 0.7627 | 0.9243 |

Poisson deviance measures count-prediction loss; lower is better. The original no-neighbor result is 34.8% lower than the reproduced baseline; the no-food result is 29.9% lower. MAE is average absolute count error; the many zero/small-count areas influence that average. Spearman measures ranking association and is not percentage accuracy. Average precision evaluates ranking areas that have a store and is not a probability that a new store succeeds. Trapezoidal PR area is separately saved in JSON.

The reproduced population baseline is 0.430933; its agreement with the supplied 0.4309 baseline supports comparability. Pooled OOF scoring is used, not an unweighted average of the five folds.

## 4. Feature interpretation

Held-out permutation importance shows retail and food/lodging jobs dominate the original models. Population and households also matter. Marginal high-versus-low substitutions point upward for those variables and downward for bachelor's share. More nearby stores within three miles lower the neighboring-store model's marginal predictions consistently across folds. The 5–10-mile direction is inconsistent. These are descriptive associations, not causal effects.

Permutation importance uses two permutations per feature per held-out fold and row-weighted averaging. Correlated predictors can share importance. Marginal substitutions can create uncommon combinations, especially among employment and population variables. GLM coefficients from Claude's analysis should not be treated as explanations of its boosted model.

After food/lodging removal, retail jobs remain the strongest predictor, followed by total jobs. Full fold-level results and interpretation tables are included in the original/sensitivity output folders.

## 5. Food/lodging sensitivity

Only `jobs_food_lodging` was removed. Both original per-fold settings and fresh nested selection were evaluated, using the same outer folds and candidate grid.

| Variant | Original deviance | No-food, fixed settings | No-food, nested reselected | Top 20 retained | Top 50 retained | Top 100 retained |
| --- | --- | --- | --- | --- | --- | --- |
| without_neighbors | 0.280888 | 0.302134 | 0.301928 | 18 | 38 | 78 |
| with_neighbors | 0.271425 | 0.291563 | 0.291111 | 13 | 39 | 73 |

The primary screen's leading list is fairly stable, although the broader rankings and individual cases can change. Both variants' prediction correlations with their original predictions are approximately .989. The primary original top-20 prediction change averages +0.0605 stores, but changes vary in sign and size; removal is not uniformly conservative or aggressive.

Paired state-cluster bootstrap intervals for the increase in deviance after removal are [0.0161, 0.0257] without neighbors and [0.0150, 0.0242] with neighbors. These condition on fitted OOF predictions and omit uncertainty from refitting/model selection. They are not market-level confidence intervals or opening-success probabilities.

This sensitivity was requested after reviewing the original results. It is an exploratory robustness check using established folds, not a new untouched test set. We did not select a new primary model simply by taking the best score after review.

### Example markets

| ZCTA | State | Actual | Original prediction | No-food prediction | Original gap rank | No-food gap rank |
| --- | --- | --- | --- | --- | --- | --- |
| 85204 | AZ | 0 | 2.96 | 2.87 | 1 | 3 |
| 08701 | NJ | 0 | 2.77 | 3.61 | 3 | 1 |
| 37042 | TN | 1 | 2.97 | 2.52 | 18 | 101 |
| 33311 | FL | 1 | 2.44 | 3.12 | 143 | 14 |

Mesa's signal changes little. Lakewood's predicted gap grows; this does not establish that consumer preferences, competition, or available sites support a restaurant. Tennessee 37042 changes enough to merit closer review. Florida 33311 illustrates an area whose priority rises substantially. Keep both model outputs visible rather than treating one top-20 list as ground truth.

Total jobs and jobs per resident still include restaurant employment. Removing a single industry feature neither removes all reverse causation nor proves that its predictive contribution was entirely circular. No employer-level subtraction was possible from these inputs.

## 6. Independent re-score of Claude

| Claude variant | Deviance | MAE | Spearman | Average precision | Top-20 overlap with ChatGPT |
| --- | --- | --- | --- | --- | --- |
| without_neighbors | 0.281215 | 0.225350 | 0.763445 | 0.921851 | 14 |
| with_neighbors | 0.270019 | 0.219036 | 0.768519 | 0.931656 | 14 |

All 29,901 keys, targets, and folds matched the original inputs. Predictions were finite and positive. The reported scores reproduce. Pearson prediction correlations between original ChatGPT and Claude outputs are 0.9950 without neighbors and 0.9947 with neighbors. Both share 14 top-20 markets; the shared data/features make this a robustness comparison, not independent confirmation of unmet demand.

The supplied Claude code uses explicit feature lists and training-fold pipelines; no outer-held-out-label leakage was found in that code review. Its fixed settings are not selected by outer-fold search. Its stale-jobs section scores the same predictions on a fresh-state subset; it does not refit after excluding stale training states. ChatGPT's stale-state sensitivity does refit. We re-scored Claude's original CSVs; we did not regenerate them by rerunning Claude training, and have not received its newer food/lodging sensitivity outputs.

## 7. Original primary top 20

| ZCTA | State | Population | Actual | Predicted | Gap | Review flags |
| --- | --- | --- | --- | --- | --- | --- |
| 85204 | AZ | 65155 | 0 | 2.964 | 2.964 | none |
| 85008 | AZ | 59716 | 0 | 2.836 | 2.836 | installation |
| 08701 | NJ | 139149 | 0 | 2.769 | 2.769 | none |
| 11746 | NY | 65747 | 0 | 2.656 | 2.656 | none |
| 21703 | MD | 41960 | 0 | 2.401 | 2.401 | none |
| 92683 | CA | 89833 | 1 | 3.324 | 2.324 | none |
| 77074 | TX | 38660 | 0 | 2.313 | 2.313 | none |
| 85705 | AZ | 54700 | 1 | 3.305 | 2.305 | none |
| 92407 | CA | 71711 | 0 | 2.263 | 2.263 | none |
| 30060 | GA | 38499 | 0 | 2.227 | 2.227 | installation |
| 11219 | NY | 94196 | 0 | 2.221 | 2.221 | none |
| 06810 | CT | 55833 | 1 | 3.100 | 2.100 | none |
| 85365 | AZ | 54775 | 1 | 3.078 | 2.078 | installation |
| 88011 | NM | 33064 | 0 | 2.076 | 2.076 | installation |
| 95112 | CA | 57373 | 0 | 2.069 | 2.069 | none |
| 59718 | MT | 44585 | 0 | 2.058 | 2.058 | none |
| 89074 | NV | 52388 | 0 | 1.989 | 1.989 | none |
| 37042 | TN | 87652 | 1 | 2.970 | 1.970 | none |
| 32825 | FL | 63698 | 0 | 1.946 | 1.946 | none |
| 95407 | CA | 42036 | 0 | 1.944 | 1.944 | none |

The original list contains four installation flags, no population MOE/pop above .50, and no stale-jobs flags. The new no-food list and every original candidate's follow-up appear in separate CSVs. Installation flags require review of public access in mixed public/base areas, not automatic exclusion. Large gaps with zero recorded stores require inventory and boundary validation first.

## 8. Probabilities: unresolved before tier rules

A Poisson lower-tail calculation describes how unusual a count would be under a specified count law and fitted mean. It is not the probability the gap is due to luck, the probability of unmet demand, or the probability a proposed opening is viable. Optimizing Poisson loss does not establish distributional calibration; the supplied population-baseline dispersion was below one.

Before using percentage-confidence thresholds, define the event being estimated and validate the distribution and calibration. Account for fitted-mean uncertainty, geographic dependence, and screening thousands of locations. A site-success probability additionally requires historical site outcomes, sales, costs, and a defined financial hurdle and time horizon.

For now: use transparent count-gap thresholds, model and sensitivity comparisons, and review flags. Do not label a candidate as having a less-than-10% chance of being luck or a 90% probability of success. No tier thresholds have been assigned or frozen in this package. Historical proposal language is preserved in the source decision-log snapshots for traceability, not adopted by the code.

## 9. Recommended executive handoff

1. Strong gap, reliable data, limited apparent nearby supply: validate the market and investigate properties.
2. Strong gap with nearby stores: retain the market and study customer overlap and sales diversion.
3. Questionable inventory, installation access, noisy data, or unstable predictions: resolve those issues before property diligence.

Three miles is a provisional area-level review flag. The supplied count is measured from a ZCTA center, includes only OTHER-ZCTA stores, and cannot establish parcel-level separation. For verified zero-store ZCTAs the same-ZCTA omission is absent, but the center/parcel distinction remains. At the site stage, assess all relevant stores and actual access/catchments.

Keep market priority separate from an urban-format review flag. Density, household vehicle access, and commute mode are screening indicators, not proof that a drive-through cannot fit. Format suitability, zoning, parcel availability, access, and development costs remain property-team work. These data do not measure traffic volume or walking patterns directly.

```mermaid
flowchart LR
    A[National market screen] --> B[Inventory and local-market validation]
    B --> C[Catchments and existing-store overlap]
    C --> D[Property shortlist and format feasibility]
    D --> E[Corporate and franchisee financial underwriting]
    E --> F[Human investment decision]
```

## 10. Evidence boundaries and reproducibility

The raw inputs and original output predictions are preserved. Input SHA-256 hashes and software versions are in `results/audit.json`; package-wide fingerprints are in `manifest.sha256.json`. Verification re-joins predictions by five-digit ZCTA, checks targets/folds, and recomputes scores. No confidential internal McDonald's sales, customer-origin, parcel, or financial data is present.

McDonald's describes considering traffic/walking patterns, census information, and other data in its [2025 10-K Properties section](https://www.sec.gov/Archives/edgar/data/63908/000006390826000035/mcd-20251231.htm). Our public demographic, employment, and road proxies align with categories it describes; they do not reproduce its proprietary site selection process. Similar national store totals do not validate inventory completeness. A 25–50-market shortlist is a diligence workload, not an implied number of openings.

See [data attribution](DATA_SOURCES.md), [file guide](FILE_GUIDE.md), and [reproduction instructions](REPRODUCING.md).
