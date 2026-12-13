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
