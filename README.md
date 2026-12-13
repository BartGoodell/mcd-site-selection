# Finding gaps in the McDonald's U.S. network with public data

> **Opportunity priority rules v1 are frozen.** [Read the rules](TIER_RULES_V1.md) and [final lists](TIER_RESULTS_V1.md): 93 P1, 417 P2, and 78 P3 markets. Inventory and site readiness remain unassessed.

A national screen of 29,901 U.S. ZIP code areas (ZCTAs) for places whose daytime traffic, roads and demographics look like areas that usually support McDonald's restaurants, but that have fewer restaurants than expected. The output is a **shortlist for a site team to investigate**, not a verdict on any property.

This project rebuilds my 2020 MS Data Science capstone. This time I worked with two AI assistants, **Claude and ChatGPT**, that built models independently ("blind"), reviewed each other's work, and re-scored each other's predictions. Every decision, disagreement and correction is logged in [DECISIONS.md](DECISIONS.md).

## Main findings
![Model scores](figures/fig1_model_scores.png)

- **Daytime traffic beats population.** Adding workplace jobs, highways and demographics cuts held-out prediction error about 35% compared with population alone (Poisson deviance 0.431 to 0.281).
- **Where people work and shop matters most.** Retail jobs and food & lodging jobs are the strongest predictors; income, education and age barely matter.
- **The result survives removing restaurant employment.** Food & lodging jobs include McDonald's own staff. With those features removed, the models still improve about 30% over the baseline, and the leading gaps (Lakewood NJ, Mesa AZ, Huntington Station NY, Tucson AZ) hold.
- **Two AIs, built blind, agree.** Claude's and ChatGPT's predictions correlate 0.995 and score within 0.001 of each other. They share data and features, so this shows robustness to modeling choices, not independent proof.
- **A gap is a lead, not a conclusion.** A gap can reflect unmet demand, a store just across a ZIP line, a missing record, or local factors the model can't see (zoning, land cost, culture). That is why the output goes to a site team.

Full results, charts and limitations: **[ANALYSIS.md](ANALYSIS.md)**.

## Why this question
McDonald's describes its own approach in its [2025 Form 10-K](https://corporate.mcdonalds.com/corpmcd/investors.html) (Properties section): to assess a site's potential, the company "analyzes traffic and walking patterns, census data and other relevant data." This project uses public proxies for those categories. It does not reproduce McDonald's proprietary method. My working thesis from 2020 still drives the design: a drive-thru restaurant lives on **traffic**, including the people passing through, working nearby, or visiting hospitals, campuses and bases, not just the residents.

## How it works
1. **Stores:** 13,766 McDonald's locations (outside Puerto Rico) placed in ZCTAs. Airport terminal and on-base military stores are removed from the target: they serve captive traffic, and base stores aren't franchisable.
2. **Features:** Census ACS demographics, LEHD LODES workplace jobs by industry (daytime traffic), interstate and highway distance from population-weighted centers, and nearby stores in other ZCTAs.
3. **Validation:** states are split once into 5 frozen groups. Every model trains on 4 groups of states and predicts the 5th, so no prediction comes from a model that saw its own state.
4. **Models:** a population-only Poisson baseline, Poisson regression, and gradient-boosted trees with a Poisson loss.
5. **Gap** = predicted minus actual stores, using held-out predictions.

## Repository layout
| Path | Contents |
|---|---|
| [ANALYSIS.md](ANALYSIS.md) | Full write-up: results, sensitivity tests, AI comparison, calibration, top 20, limitations |
| [DECISIONS.md](DECISIONS.md) | Decision log, including disagreements and corrections |
| `src/` | Claude's pipeline (raw data to model table) and models |
| `chatgpt/` | ChatGPT's code, results and documentation, as delivered (see [its note](chatgpt/SNAPSHOT_NOTE.md)) |
| `figures/` | Charts used in the write-up |
| `data/processed/` | Model table, frozen folds, held-out predictions, metrics |
| `data/interim/` | Store-level and ZCTA-level intermediate files |
| `data/raw/` | Store locations and aggregated LODES jobs (large Census downloads are not stored; see below) |
| `prompts/` | The modeling brief given to ChatGPT |

## Reproduce
Python 3.13 (see [requirements.txt](requirements.txt)). From the repository root:

```
python src/baseline.py             # population-only baseline
python src/model_full.py           # Claude's models (several minutes)
python src/sensitivity_food.py     # restaurant-employment sensitivity
python src/make_figures.py         # figures
```

These start from the committed `data/processed/zcta_model_table.csv`. To rebuild the table from raw data, first download these Census files into `data/raw/census/`:
- [tl_2020_us_zcta520.zip](https://www2.census.gov/geo/tiger/TIGER2020/ZCTA520/tl_2020_us_zcta520.zip) (ZCTA boundaries)
- [tl_2024_us_primaryroads.zip](https://www2.census.gov/geo/tiger/TIGER2024/PRIMARYROADS/tl_2024_us_primaryroads.zip) (interstates and primary highways)
- [CenPop2020_Mean_BG.txt](https://www2.census.gov/geo/docs/reference/cenpop2020/blkgrp/CenPop2020_Mean_BG.txt) (block-group centers of population)
- [cb_2020_us_state_20m.zip](https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_state_20m.zip) (state outlines for the map)

then run, in order: `flag_stores.py`, `assign_zcta.py`, `pull_acs.py`, `pull_lodes.py`, `zcta_centers.py`, `highway_features.py`, `neighbor_features.py`, `build_features.py` (the two `pull_` scripts download ACS and LODES data themselves). `folds.py` refuses to run if the frozen folds already exist.

ChatGPT's work reproduces from inside `chatgpt/`; see [chatgpt/REPRODUCING.md](chatgpt/REPRODUCING.md).

## Frozen opportunity lists

- [Approved version 1 rules](TIER_RULES_V1.md)
- [Results, review workload, and first 25 P1 markets](TIER_RESULTS_V1.md)
- [Machine-readable policy](config/tier_rules_v1.json)
- [P1 list](data/processed/tiers_v1/priority_1.csv), [P2 list](data/processed/tiers_v1/priority_2.csv), [P3 list](data/processed/tiers_v1/priority_3.csv), and [all eligible areas](data/processed/tiers_v1/all_eligible.csv)

Reproduce these lists without training models or installing dependencies:

```bash
python src/build_tiers_v1.py
python src/build_tiers_v1.py --verify
python -m unittest discover -s tests -v
```

The 93 P1 markets are an investigation pool, not 93 opening recommendations. All inventory checks are initially `not_checked` and readiness is `not_assessed`. Market names were examined before rule approval; these are reviewed rules frozen for this screening pass.

## Status
- **Done:** data pipeline, baseline, models, restaurant-employment sensitivity, calibration check, two-way re-scoring between Claude and ChatGPT.
- **Frozen:** opportunity priority rules v1.0.0, using ChatGPT's no-neighbor model as lead, Claude confirmation, and reduced-employment sensitivity support. Priority is separate from review flags. See [rules](TIER_RULES_V1.md) and [final lists](TIER_RESULTS_V1.md).
- **Next:** validate the first 25 P1 markets against the official store inventory, cross-boundary supply, access, and format constraints. Property and financial diligence follow; measured highway traffic volumes remain future work.

## Data and attribution
- Store locations: [SimpleMaps U.S. McDonald's Locations](https://simplemaps.com/data/business/mcdonalds), Basic version, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Included as `data/raw/mcdonalds.csv`.
- U.S. Census Bureau: American Community Survey 2020-2024 5-year estimates; LEHD Origin-Destination Employment Statistics (LODES 8); TIGER/Line and cartographic boundary files; 2020 centers of population. Census data are public.
- McDonald's Corporation 2025 Form 10-K, cited for context; not redistributed here.

This is an independent portfolio project. It is not affiliated with, sponsored by or endorsed by McDonald's Corporation. "McDonald's" is a trademark of McDonald's Corporation.

## License
Code is released under the [MIT License](LICENSE). Data files keep their original terms (above).

---
Bart Goodell · [GitHub](https://github.com/BartGoodell)
