# Opportunity tier rules — frozen version 1.0.0

Approved by Bart Goodell and frozen on **December 13, 2026**. This specification supersedes the earlier draft/placeholder tier proposals in the decision log.

## Purpose

Prioritize market investigation, followed by customer-overlap, property, and financial diligence. Priority measures the strength of the modeled gap. Review flags describe unresolved questions. A high priority is not a recommendation to open a restaurant or an estimate of profitable additional locations.

## Models, population, and gaps

Use **ChatGPT's original model without neighboring-store predictors** for the headline prediction and ranking. Use only the 29,901 ZCTAs marked eligible in the frozen modeling table.

- **Lead gap:** ChatGPT's original no-neighbor predicted count minus recorded resident-serving stores.
- **Confirmation gap:** Claude's original no-neighbor predicted count minus the same recorded count.
- **Sensitivity floor:** the smallest gap across ChatGPT's no-food model, Claude's no-food model, and Claude's expanded restaurant-employment ablation (food/lodging, total jobs, and jobs per resident removed).

Use the saved outer out-of-fold predictions. All source files, keys, folds, and targets must match the frozen fingerprints and joins in [the configuration](config/tier_rules_v1.json). Do not train new models or alter inputs when generating these lists. Shared-data model comparisons are robustness checks, not independent proof of unmet demand.

## Priority rules

Apply the following rules in order, with inclusive cutoffs and unrounded input values:

| Priority | Conditions | Markets in this snapshot | Intended action |
| --- | --- | ---: | --- |
| **P1 — Highest investigation priority** | Lead gap >= 1.5; confirmation gap >= 1.5; sensitivity floor >= 1.0 | 93 | Prioritize inventory validation and customer-overlap assessment. |
| **P2 — Secondary investigation priority** | Not P1; lead gap >= 1.0; confirmation gap >= 1.0; sensitivity floor >= 0.5 | 417 | Investigate as capacity permits. |
| **P3 — Exploratory, model-dependent lead** | Lead gap >= 1.0, but fails P1/P2 support requirements | 78 | Review model disagreement or sensitivity before property work. |
| **Below current screening cutoff** | Lead gap < 1.0 | 29,313 | Retain in the audit data without current shortlist priority. |

These are operational screening choices, not statistical-confidence or profitability thresholds. The first review batch is the top **25 P1** markets; the other P1 markets stay in the queue. Thresholds are not adjusted to produce a preferred list size.

Within each priority, sort by lead gap descending, sensitivity floor descending, then five-character ZCTA ascending. No top-20 membership, probability, proximity, or format condition changes priority.

## Review flags — separate from priority

| Review | Trigger | Required response |
| --- | --- | --- |
| **Inventory verification** | Status is not checked, or a discrepancy is found | Confirm recorded locations and boundary assignments; document source and date. |
| **Nearby supply** | At least one other-ZCTA public store in the supplied 0–3-mile band | Assess customer overlap. Display same-ZCTA recorded stores separately. |
| **Installation access** | `contains_installation` is true | Distinguish publicly accessible town opportunities from restricted base areas. |
| **Population uncertainty** | Population MOE/population > 0.50, or unavailable | Investigate dependence on unreliable population estimates. |
| **Stale jobs** | Existing `jobs_stale_vintage` flag is true | Review reliance on older employment data. |
| **Format/access** | Density >= 20,000 people/sq. mile OR car-commuting share < 0.50 | Investigate appropriate formats and access; retain each trigger separately. Missing inputs mean not assessed. |
| **Material sensitivity shift** | Absolute prediction change >= 0.5 stores within either model after removing employment features | Examine the movement even when the market still passes its priority thresholds. |

The sensitivity-shift calculation is the maximum of: ChatGPT no-food minus ChatGPT original; Claude no-food minus Claude original; Claude expanded ablation minus Claude original, using absolute values. This compares changes within each model and does not confuse cross-model differences with feature-removal effects.

Multiple flags can coexist. The three-mile measure is from a ZCTA center and excludes same-ZCTA stores: it does not establish parcel-level separation. No nearby-supply flag does not prove a site has no nearby McDonald's. Format indicators do not prove drive-through feasibility. These thresholds are review proxies rather than validated urban classifications.

## Readiness and validation

Every released row starts with **inventory_check = not_checked** and **readiness = not_assessed**. Source-table/model validation is not an official locator or field check. Unknown is not a pass.

A high-priority market can remain inventory-verification pending or require customer-overlap, installation-access, format, or data review. Property investigation follows the required market checks. Discovered inventory errors require a documented correction and versioned re-scoring; do not silently edit frozen prediction or result files.

Observed held-out frequencies are contextual only and must identify their model and prediction band. There is no confidence, chance-of-luck, probability-of-unmet-demand, or opening-success gate.

## Reproduction and version control

- [Machine-readable approved configuration](config/tier_rules_v1.json)
- [Generation/verification code](src/build_tiers_v1.py)
- [Results and first review batch](TIER_RESULTS_V1.md)
- [Input/output fingerprints](data/processed/tiers_v1/manifest.json)

```bash
python src/build_tiers_v1.py
python src/build_tiers_v1.py --verify
python -m unittest discover -s tests -v
```

Generation uses only the Python standard library. Verification writes nothing. Results are deterministic and input hashes are checked before any output is generated. Retain ZCTA identifiers as text.

Git tag **tiers-v1.0.0** identifies the approved implementation, rules, and results. Subsequent changes to rules, model outputs, or this data snapshot require a new version and a documented comparison. Market names were examined before approval, so these are reviewed rules frozen for this screening pass, not preregistered thresholds.

Store source: [SimpleMaps McDonald's locations](https://simplemaps.com/data/business/mcdonalds), CC BY 4.0. Census demographic/workplace data retain their source attribution. These lists do not determine site eligibility, access rights, profitability, or capital approval.
