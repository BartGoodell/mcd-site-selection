# Retail Site Selection: decision log

Notes for the README and for interviews. Each entry: what was decided and why.

## Question
Which US ZCTAs have fewer McDonald's than their demographic and daytime profile supports ("white space" and underserved areas), for prospective franchisees?

## Data
- **Stores:** SimpleMaps free McDonald's database, CC BY 4.0, updated 07/29/2026, 13,860 US locations. Attribution required: link to https://simplemaps.com/data/business/mcdonalds
- **Demographics:** Census ACS 5-year by ZCTA (to pull)
- **Daytime jobs:** Census LODES (to pull)

## Decisions
| Date | Decision | Why |
|---|---|---|
| 2026-12-12 | Unit of analysis = Census ZCTA (~33,800), not USPS ZIP (~41,000) | ZIPs are delivery routes; ~7,000 are PO-box or single-building codes with no residents. Census data is published by ZCTA. |
| 2026-12-12 | Assign stores to ZCTAs by coordinates (point-in-polygon), not by ZIP | Free store file has no ZIP; coordinates match the Census areas directly. 2020 version joined by ZIP. |
| 2026-12-12 | Model expected store COUNT (Poisson regression; negative binomial if overdispersed), rank by expected minus actual | One ZCTA can support several stores, so "has a store" understates demand. Catches underserved areas that already have stores. |
| 2026-12-12 | Keep distance-to-nearest-McDonald's out of the model | Data leakage: it encodes the answer and penalizes exactly the white-space areas we want to find. |
| 2026-12-12 | Drop Puerto Rico (94 stores) | Daytime jobs data (LODES) does not fully cover PR. Noted as a limitation. |
| 2026-12-12 | Keep Alaska (27) and Hawaii (72) | Small, and Census data covers them. |
| 2026-12-12 | Keep in-Walmart stores, flagged (127) | They still reflect local residential demand; test models with and without them. |
| 2026-12-12 | Flag airport-terminal stores (24) and military-base stores (11) by name; confirm with airport/base boundary files | Their demand comes from travelers or base personnel, not residents. |

| 2026-12-12 | ACS 2020-2024 5-year from Census bulk table files (no API key); 2020 ZCTA cartographic boundaries | Latest 5-year vintage available; the Census API now requires a key. Scripts: src/pull_acs.py, src/assign_zcta.py, src/build_features.py |
| 2026-12-12 | Model only ZCTAs with population >= 200 (29,901 of 33,640) | Below that, demographics are missing or meaningless. The 18 stores in these near-empty ZCTAs turned out to be special venues: DFW, DTW, MSP, BWI and SeaTac airports, Penn Station/MSG, Boston South Station, Disney All-Star, NIST campus. A data-driven check that caught venues the name patterns missed (SeaTac). |
| 2026-12-12 | Target = stores_resident (all stores minus airport and military flags) | Airport and base demand comes from travelers and personnel. |

## Round 2 review (ChatGPT design review, 2026-12-12)
ChatGPT's file audit was verified and correct. Adopted, in order:
1. Detailed TIGER/Line ZCTA boundaries for store assignment (Census advises against simplified cartographic files for point matching); add an explicit eligibility flag column.
2. Group-quarters population by type (2020 Census): Bart's point that universities, prisons, hospitals/nursing homes and bases have many people but few households. Bart's correction: the demand is TRAFFIC (workers and visitors), not the residents. Hospitals (not nursing homes): staff and visitors. Prisons: staff, not inmates. Military bases: personnel (in 2020 he found bases factored in). Universities: students living there plus staff. Measure with daytime jobs by industry (LODES: health care CNS16, educational services CNS15, public administration CNS20) plus group-quarters counts only for college dorms and military barracks, whose residents do buy food. Flag ACS top-coded incomes ($250,001 = "$250K+").
3. TRAFFIC, which Bart ranks among the most important drivers: drive-thru customers passing through. Start with free interstate/highway presence per ZCTA (Census TIGER primary roads, interchanges), then road traffic volumes (FHWA HPMS AADT) if feasible.
4. Daytime jobs (LODES) and stores in neighboring ZCTAs (cannibalization; legitimate, unlike own-ZCTA distance).
5. Model against a population-only baseline; check overdispersion after conditioning on predictors before choosing negative binomial.
Not adopted (out of scope for free data): zoning, rents, developable parcels, paid competitor data.

Status: 1 DONE, 3 (highway part) DONE, 3 (exits, traffic volumes) PLANNED, 2 and 4 IN PROGRESS, 5 PLANNED. Audit results in the sections below were computed on the original table (cartographic boundaries) unless marked otherwise.

## Round 3 review (ChatGPT, 2026-12-12) and decisions
- **Military (Bart's decision):** on-base stores are excluded from the target and base ZCTAs are never recommended, because franchisees cannot open on a base (exchange contracts). Whether base personnel count as demand for public stores outside the gate is DEFERRED; Bart sees it as a possible opportunity to revisit.
- Neighboring supply will be measured as stores within distance bands (3, 5, 10 miles) rather than adjacent-ZCTA counts.
- Leakage, stated precisely: a distance computed from the same store inventory can mechanically encode the target. Geography itself is not leakage.
- Highway presence is a traffic proxy, not measured drive-thru demand. Exits and traffic volumes come next.
- Group-quarters categories kept as diagnostics; industry jobs are proxies for workers and visitors.
- Output is "areas worth investigating"; site feasibility and profitability are left to later diligence.

## Results after the fixes (2026-12-12)
- **TIGER/Line boundaries:** all 13,766 stores fall inside a ZCTA (Navy Pier included); 25 stores (0.2%) changed ZCTA versus the simplified file.
- **Interstate feature validated:** stores whose names mention interstates or travel centers (512) sit a median 0.14 miles from an interstate (94% within 1 mile), versus 2.28 miles (33%) for other stores. The farthest "highway" stores are Love's travel centers on US highways and turnpikes, not interstates: add distance to any primary highway. "Pilot Knob" is a town, a false name match.
- **Jobs data:** LODES 2023 for 49 states + DC; Alaska's latest file is 2016 (Alaska stopped participating) and Michigan's is 2021. 150.9 million jobs across 32,572 ZCTAs.
- **Rebuilt table:** 33,640 ZCTAs x 40 columns, with an `eligible` flag (29,901 eligible; 9,472 with a resident-serving store), income top/bottom-code flags (100 top-coded), and a `pop_no_households` flag (268 eligible ZCTAs).

## First look: traffic matters beyond population (2026-12-12, no model yet)
Average resident-serving stores per ZCTA, holding population roughly constant:

| Population | Low jobs per resident | Mid | High |
|---|---|---|---|
| 200-10K | 0.01 | 0.10 | 0.22 |
| 10-25K | 0.40 | 0.72 | 0.95 |
| 25-50K | 0.91 | 1.27 | 1.66 |
| 50K+ | 1.83 | 2.11 | 2.41 |

- Daytime jobs roughly double store counts at the same population: Bart's traffic point holds.
- Interstates matter mostly for small places: ZCTAs under 10K people within 2 miles of an interstate average 0.21 stores versus 0.07 farther away (3x). Above 10K, little difference.
- Median household income barely relates to store counts (Spearman 0.08). Population (0.72), retail jobs (0.74), food/lodging jobs (0.73) and health jobs (0.69) relate strongly.

## Round 4 review (ChatGPT) and Bart's approved decisions (2026-12-12)
- **Military, refined:** ZCTAs containing an installation are flagged `contains_installation` for human review, not dropped: a ZCTA can hold both a base and a public town (Fort Bragg / Fayetteville). On-base stores stay out of the target. Installation found from LODES block crosswalk (`mil` code; all-9s means "not on a base"). 567 eligible ZCTAs flagged. Note: LODES covers civilian and federal civilian jobs, not uniformed personnel.
- **Neighboring supply:** publicly accessible stores (airport and base stores excluded) in OTHER ZCTAs, in exclusive bands 0-3, 3-5, 5-10 miles from the ZCTA's population-weighted center (2020 block-group centers of population; interior point for 7,392 ZCTAs with no block-group center). Same-ZCTA stores are excluded because they are the target.
- **Missing ACS values:** median-fill inside each training fold plus a "was missing" indicator.
- **Income codes:** keep the value, flag top-coded (250001) and bottom-coded (2499).
- **Large MOEs:** keep, flag > 50%, check whether top recommendations rely on noisy ZCTAs.
- **Remaining special venues:** Penn Station, South Station etc. sit in ineligible ZCTAs (no change). Orlando tourist stores stay: tourist traffic is real public demand.
- **Stale jobs data:** AK (2016) and MI (2021) flagged `jobs_stale_vintage`; run models with and without them as a sensitivity check.
- **Validation folds frozen:** whole states assigned once to 5 folds (seed 20261212), file data/processed/state_folds.csv. Fold 0: CT FL HI ME MT NV NY OK SC VA WY. 1: CA LA MA MI MO NJ OH OR SD WV. 2: AR AZ GA IA IN KY MS NC ND TN. 3: AL CO DE KS MD MN NE NM PA UT. 4: AK DC ID IL NH RI TX VT WA WI.
- **Highway distance to any primary highway** added: catches Love's on US highways and turnpikes (Willow Springs MO 0.10 mi, Indian Nation Turnpike 0.08 mi). Stores within 1 mile of a primary highway: 97% of highway-named stores vs 47% of others. Limitation: highways that TIGER classes as secondary roads (CA-58 at Tehachapi, US-190 at Hearne) are not "primary".

## Baseline: population only (2026-12-12)
Poisson regression of resident-serving stores on log(population), scored on held-out states (src/baseline.py, data/processed/baseline_metrics.json).

| Metric (held-out states) | Population-only |
|---|---|
| Mean Poisson deviance (lower is better) | **0.431** |
| Mean absolute error (stores) | 0.314 |
| Spearman rank correlation | 0.718 |
| PR-AUC for "has a store" (32% base rate) | 0.856 |

- **log(population) coefficient = 1.04:** stores scale almost exactly in proportion to population. A flat "same stores per resident everywhere" rule scores identically.
- **Dispersion after conditioning on population = 0.53 (below 1):** no overdispersion, so plain Poisson is fine; negative binomial is not needed. The raw variance > mean seen earlier came from population differences between ZCTAs, as ChatGPT's round-2 review predicted.
- Weakest fold: 3 (AL CO DE KS MD MN NE NM PA UT), Spearman 0.67.
- **The bar for every later model: beat 0.431 deviance on the same held-out states.**

## Claude's round-5 models (2026-12-13, built blind while ChatGPT models separately)
src/model_full.py. Same frozen state folds; imputation (median + missing flag) and scaling fit inside training folds. Out-of-fold predictions: data/processed/claude_oof_predictions.csv.

| Model (held-out states) | Poisson deviance | MAE | Spearman | PR-AUC |
|---|---|---|---|---|
| Baseline: population only | 0.431 | 0.314 | 0.718 | 0.856 |
| Poisson GLM, traffic features | 0.318 | 0.257 | 0.759 | 0.917 |
| + nearby stores | 0.313 | 0.255 | 0.761 | 0.922 |
| Boosted trees (Poisson loss), traffic features | 0.281 | 0.225 | 0.763 | 0.922 |
| **+ nearby stores** | **0.270** | **0.219** | **0.769** | **0.932** |

- Traffic features cut deviance 37% vs population alone; every fold improves. Dropping AK/MI barely changes scores (0.270 -> 0.266), so stale jobs data isn't distorting results.
- **Biggest drivers (GLM, per SD):** food/lodging jobs +1.04, retail jobs +0.57, population +0.37 (falls to +0.18 once jobs are in), density -0.48 (dense cities need fewer stores per person: walk-up, delivery, competition), land area -0.27. Income, education and age are small and negative. Bart's TRAFFIC thesis holds: where people work and shop predicts stores better than where they live.
- Nearby stores add a little; within 3 miles the GLM sign is negative (saturation): an area already ringed by stores needs fewer of its own.
- **White space needs checking before trusting it:** top gaps include 08701 Lakewood NJ (139K people, 0 stores; a store at Shorrock Rd & Rt 70 is listed online as Lakewood but sits outside the ZCTA), 85204 Mesa AZ (65K, 0 stores; Mesa has 24 stores, none in 85204), 11219 Borough Park and 11235/11355 NYC. Some gaps are real demand, some are cultural (large Orthodox Jewish communities in Lakewood and Borough Park keep kosher), and some may be missing rows in the free SimpleMaps list. Base-flagged ZCTAs (85008, 30060, 78223, 85365) also rank high and need review. Next: verify the top 20 against the official locator before calling them opportunities.

## ChatGPT's review of ANALYSIS.md, and the draft repository (2026-12-13)
ChatGPT independently reproduced the calibration example (1,108 areas; 12 zeros = 1.08%; Poisson 9.59%; mean predicted/actual 2.379/2.367). Four wording corrections, all accepted by Claude and applied to ANALYSIS.md:
1. **Comparison group:** "areas receiving a held-out prediction between 2 and 3 stores from Claude's original no-neighbor model," not "areas with the same traffic profile." Lakewood belongs to that group under this model only.
2. **Rarity is not confidence:** 1.08% is a descriptive frequency, not a 98.9% probability of unmet demand.
3. **No spatial mechanism claimed:** fewer zeros than Poisson shows a distributional mismatch; it does not by itself prove McDonald's spaces restaurants evenly. (Claude had overclaimed this.)
4. **Earlier qualifications restored:** similar national totals don't establish inventory completeness; our features are public proxies for the categories the 10-K names, not McDonald's method; the expanded ablation is "restaurant-employment features removed," not "leakage-free."
- **Tiers are provisional.** Retain gap size, model agreement, sensitivity and review flags; observed frequencies are context, not gates. Because market names have been examined, the eventual cutoffs will be described as reviewed rules frozen for the next screening pass, not rules set before seeing results.
- **Agreed sequence:** draft repository -> correct and document claims -> include Claude's sensitivity/figure scripts and outputs -> agree versioned tier rules -> validate the shortlist.

## Food & lodging sensitivity test (2026-12-13; agreed by Bart, Claude and ChatGPT before freezing tiers)
src/sensitivity_food.py, primary screen (boosted trees, no nearby stores), same folds and settings.

| Variant | Deviance | vs baseline | Top-20 kept | Top-50 kept | Top-100 kept |
|---|---|---|---|---|---|
| All features | 0.281 | -35% | | | |
| Drop food & lodging jobs | 0.303 | -30% | 12 | 32 | 74 |
| Drop food & lodging, total jobs, jobs per resident (all features containing McDonald's staff) | 0.306 | -29% | 11 | 34 | 73 |

- Most of the gain survives; the reverse-causation worry does not explain the result.
- 16 of the original top 20 stay in the clean model's top 40; Lakewood, Mesa, Huntington Station, Tucson 85705, Danbury 06810 and San Bernardino 92407 hold firmly. Drop-outs sit near the cutoff.
- As predicted, the clean model enlarges gaps in zero-store ZCTAs slightly (+0.01 on average): the full model's gaps are conservative.
- Open decision for tiers: require a ZCTA to pass cutoffs in the clean model too (Claude's lean), or use it only as a flag.
- Write-up: ANALYSIS.md with figures/ (src/make_figures.py). Top 20 saved to data/processed/top20_primary_screen.csv.

### ChatGPT's food & lodging test and the probability question (2026-12-13)
ChatGPT's files: external/gpt_food/. Claude re-scored them.
- ChatGPT dropped jobs_food_lodging only, re-tuned inside training states: deviance 0.3019 (re-score matches), 18 of its top 20 kept (19 in top 40). Same accuracy as Claude's no-food variant (0.303) but far more stable rankings than Claude's 12/20. Likely cause: ChatGPT's stronger regularization (min leaf 100, L2 10 vs Claude's 50 and 1). **Point to ChatGPT; consider its settings for the final screen.**
- Moves: Lakewood 08701 2.77 -> 3.61 (gap rank 3 -> 1); Mesa 85204 2.96 -> 2.87 (1 -> 3); 37042 TN rank 18 -> 101 (review).
- ChatGPT re-scored Claude's predictions: matches exactly (0.2812 / 0.2700).
- **Probability:** ChatGPT objected to calling a Poisson tail probability "the chance a gap is luck." Claude tested calibration on held-out predictions (data/processed/calibration_zero_share.csv, figures/fig7_zero_calibration.png): band averages match, but counts are underdispersed (Pearson dispersion 0.87 Claude, 0.50 ChatGPT). Predicted 2-3 stores: Poisson implies 9.6% zeros, observed 1.1% (12 of 1,108). A Poisson "< 10%" cutoff would select only 5 ZCTAs. **Agreed: drop Poisson-probability labels and confidence language.** Use the observed held-out frequency instead ("12 of 1,108 similar areas have none"), described as a frequency, not a probability of success.

## McDonald's 2025 Form 10-K: what it means for this project (2026-12-13; source suggested by ChatGPT)
- **Their own method matches ours.** Properties section: to assess a site's potential, the company "analyzes traffic and walking patterns, census data and other relevant data." Our inputs (ACS census data, workplace jobs as daytime traffic, highways) are the public version of that.
- **Store list completeness:** 10-K reports 13,706 U.S. restaurants at year-end 2025; our SimpleMaps file (July 2026) has 13,766 outside Puerto Rico. Coverage looks essentially complete, so "missing rows" is unlikely to be a widespread problem (still verify the shortlist; a complete count doesn't rule out misplaced coordinates).
- **Drive-thru is the format:** over 95% of ~13,700 U.S. locations have a drive-thru, and the vast majority of new U.S. and IOM openings will include one. Implication: very dense, low-car ZCTAs (11219 Borough Park: 63,000 people per sq mi, 53% of households without a car; 11355 Flushing, 11235 Brighton Beach similar) are poor fits for the standard new store even when the model shows a gap. Proposed: flag as "urban format" (Tier 3 or a note) rather than Tier 1. Suburban gaps (08701 Lakewood, 85204 Mesa, 11746 Huntington Station: 73-81% commute by car) fit the drive-thru model.
- **Real estate:** company owns ~56% of the land and ~80% of the buildings in consolidated markets; otherwise long-term leases. Franchise terms are generally 20 years. Development costs "vary widely" with real estate and construction costs (a site-team factor, not modeled).
- **Scale check for tiers:** U.S. restaurants grew 13,457 (2023) -> 13,557 (2024) -> 13,706 (2025), about +100 to +150 net per year. A Tier 1 of 25-50 ZCTAs is roughly a quarter to a third of one year's U.S. net growth: a realistic, actionable size.
- Growth plan: about 2,600 openings globally in 2026 (about 750 in the U.S. and International Operated Markets combined), targeting 50,000 restaurants worldwide by end of 2027.

## Round 5 head-to-head: ChatGPT vs Claude (2026-12-13)
ChatGPT's files: external/chatgpt_round5/ (code model_round5.py, results/). Claude re-scored its out-of-fold predictions independently from the frozen table and folds.

| Held-out deviance | ChatGPT (reported) | ChatGPT (Claude re-score) | Claude |
|---|---|---|---|
| Without nearby stores | 0.2809 | 0.2809 | 0.2812 |
| With nearby stores | 0.2714 | 0.2714 | 0.2700 |

- **Re-score matches exactly** on all four metrics; 29,901 rows, folds and targets identical to ours, no duplicates, leading zeros intact.
- **Code review: no leakage found.** Banned columns dropped; imputation/scaling inside folds; hyperparameters chosen by nested CV on the 4 training folds only (more rigorous than Claude's fixed settings). Picked LightGBM Poisson in every fold. Added state-cluster bootstrap: improvement over baseline is clearly real (95% interval excludes zero).
- **Independent agreement:** predictions correlate 0.995; 14 of 20 top white-space ZCTAs shared in both variants, 37-39 of 50, 77-80 of 100. The non-shared ones sit near the rank-20 cutoff with similar predictions from both (e.g. 11219: 2.22 vs 1.88), so disagreement is mostly boundary noise.
- **Same drivers:** retail and food/lodging jobs dominate (ChatGPT permutation importance 0.69 and 0.55; everything else < 0.05).
- **Disagreement:** ChatGPT recommends the no-nearby-stores model as the primary screen (nearby stores bake in McDonald's historical placement). Claude had leaned toward the with-neighbors model. Claude's view after review: ChatGPT's argument is stronger for finding demand, and the tier rule "no store within ~3 miles" handles cannibalization transparently. Proposed: without-neighbors model for demand + explicit 3-mile rule. Pending Bart's decision.
- **Lesson for the tier rule:** "both AIs agree" must be defined by thresholds (both models show gap and confidence above cutoff), not by both top-20 lists, or rank-boundary noise drops good candidates.
- ~~ChatGPT did not raise the food/lodging-jobs reverse-causation issue~~ **Correction:** ChatGPT did flag it (README line 76 and report: food/lodging employment "may partly reflect existing restaurant activity"). Claude missed this on review. Neither AI has run the test yet (drop the feature, check scores and top candidates).

### ChatGPT's reply to Claude's review (2026-12-13)
- Agrees: no-nearby-stores model as primary screen; "both models agree" defined by shared thresholds, not top-20 membership; keep both predictions and gaps visible.
- **Adjustment accepted by Claude:** 3 miles should be a visible review flag, not an automatic rejection. Our neighbor measure counts stores in OTHER ZCTAs from the population-weighted center, so it can't say whether a specific parcel has a McDonald's within 3 miles (parcel far from center, highway barriers, same-ZCTA stores excluded). Claude's note: for ZCTAs with 0 stores there are no same-ZCTA stores to miss, so the flag is most reliable exactly where the biggest gaps are; it still describes the area, not a parcel.
- **Correction accepted:** the two models share data and features, so their agreement is a robustness check, not independent proof.
- Bootstrap shows real improvement over baseline; it does not show any market would be profitable.
- Proposed executive actions: (1) strong gap, clean data, little nearby supply -> validate market, search properties; (2) strong gap but nearby stores -> keep, study customer overlap and sales diversion; (3) questionable inventory, installation, noisy data -> resolve before property diligence.
- Next agreed step: food/lodging sensitivity check BEFORE fixing tiers. ChatGPT has not yet re-scored Claude's predictions (files provided in Downloads/chatgpt-round5/claude_files).

## Deliverable: opportunity tiers (agreed 2026-12-13, Bart + Claude)
- **Goal:** find holes of opportunity, not explain why a store would work. McDonald's (essentially a real estate company) has its own site blueprint; we hand execs a screened shortlist and they rank it for ground teams.
- **The five gap explanations:** checks we run (missing store rows via an independent source such as OpenStreetMap, stores just across the ZCTA line via a radius around where people live, chance via Poisson probability) vs things left to the site team (culture, zoning, rent, closures; base ZCTAs flagged).
- **Tiers (cutoffs are placeholders, to be frozen BEFORE looking at which places land where):**
  - Tier 1, strong opportunity: gap >= 1.5 stores, < 10% chance it's luck, no store within ~3 miles of where people live, passes data checks, **and both Claude's and ChatGPT's models flag it**.
  - Tier 2, worth a look: gap >= 1, < 25% chance it's luck.
  - Tier 3, verify first: big gap, but flagged (base, noisy population, stale jobs, possible missing store).
  - Target Tier 1 size: ~25-50 ZCTAs. Present with a three-color map.
- **Food/lodging jobs caveat:** includes McDonald's own staff (reverse causation). This makes gaps conservative rather than inflated; rerun without it is still planned.
- **Next:** Bart discusses the tier logic with ChatGPT; each AI argues its reasoning, then we judge each other's logic and freeze the rules.

## Building the ZCTA table (2026-12-12)
- 13,765 of 13,766 stores placed in a ZCTA by point-in-polygon; Navy Pier (on the water) matched to the nearest ZCTA within 2 km.
- 1 store dropped: Brentwood, NY. ZCTAs 11717 and 11798 (Brentwood, Wyandanch NY) are in the 2020 boundary file but absent from the 2024 ACS tables. Other missing ZCTAs are US territories.
- 9,474 of 29,901 modeled ZCTAs (31.7%) have at least one resident-serving store; mean 0.46 stores per ZCTA, variance 0.64 (variance > mean suggests overdispersion; test negative binomial against Poisson).
- Highest-count ZCTA: 60018 (Des Plaines IL, O'Hare) with 11 stores, 8 of them O'Hare terminals. Next: 32819 (Orlando, International Drive / Universal) with 8: tourist demand, a non-residential driver not yet flagged.
- Stores rise with population: 0.01 per ZCTA under 2,000 residents, 0.20 at 2-10K, 0.80 at 10-25K, 1.47 at 25-50K, 2.21 above 50K. Population is the baseline to beat.

## Audit of the store file (2026-12-12)
- 13,860 rows, 5 fields (store_name, city_name, state_id, lat, lng); no missing values; no duplicate rows or duplicate coordinates.
- Coordinates rounded to 3 decimals (~100 m).
- 270 repeated store names are different towns with the same name, not duplicates.
- After dropping PR: 13,766 stores.
- First keyword pass for special venues gave false positives: "Airport" street names (Powers & Airport), Fort Collins matched "FT", Santa Fe matched "TA", "Gate"/"Terminal" matched Golden Gate, Gate City, Atlantic Terminal. Tightened patterns require an airport name plus terminal/concourse.
- **8 of the 24 airport stores are O'Hare terminals** ("CHGO-DOM TERM #1 CONC. B", etc.). The 2020 analysis found the highest-count ZIP (8 stores) was Chicago including O'Hare: likely these terminal stores.


## Approved and frozen: opportunity priority rules v1.0.0 (2026-12-13)

Bart approved the displayed version 1 draft and requested final lists and publication. This section supersedes older placeholder tier rules and provisional statuses above; historical entries are retained.

- Lead: ChatGPT original no-neighbor OOF predictions. Confirmation: Claude original no-neighbor predictions. Sensitivity floor: minimum gap across ChatGPT no-food, Claude no-food, and Claude expanded restaurant-employment removal.
- P1: lead and confirmation gaps each >= 1.5; sensitivity floor >= 1.0. P2: not P1, lead/confirmation each >= 1.0 and sensitivity floor >= 0.5. P3: remaining lead gaps >= 1.0. Other areas stay below the current screening cutoff.
- Approved-snapshot counts: 93 P1; 417 P2; 78 P3; 29,313 below cutoff, totaling 29,901 eligible areas.
- Priority is separate from nearby supply, installation access, population uncertainty, stale jobs, format/access, and sensitivity-shift reviews. No flag demotes a market.
- Format/access trigger: density >= 20,000 OR car-commute share < 0.50, with missing inputs separately unassessed. Population review: MOE/pop > 0.50 or missing. Material within-model sensitivity shift: absolute prediction change >= 0.5 stores.
- Rank within priority by lead gap descending, sensitivity floor descending, and ZCTA ascending. First review batch: top 25 P1; do not tune thresholds to force a list size.
- No probability/confidence/luck gates. All inventory checks start not_checked and readiness not_assessed; no field validation or opening feasibility is inferred.
- Frozen policy, input hashes, deterministic generation, boundary tests, results, and output fingerprints are committed together. Version tag: tiers-v1.0.0. Subsequent changes require a versioned update and comparison.
- Policy: [TIER_RULES_V1.md](TIER_RULES_V1.md). Results: [TIER_RESULTS_V1.md](TIER_RESULTS_V1.md). Model/data input files and the preserved ChatGPT snapshot are unchanged.
