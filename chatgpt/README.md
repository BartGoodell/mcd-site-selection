# McDonald's market screening with public data

A reproducible national screen for areas where the recorded McDonald's network is thin relative to demographics, workplace employment, and road characteristics. The output prioritizes **market investigation**, followed by property and financial diligence.

**29,901 eligible ZCTAs · five frozen state folds · nested model selection · independent re-scoring**

## Main results

| Run | Poisson deviance ↓ | MAE ↓ | Spearman ↑ | Average precision ↑ |
| --- | --- | --- | --- | --- |
| population_only_reproduced | 0.4309 | 0.3141 | 0.7179 | 0.8560 |
| without_neighbors | 0.2809 | 0.2274 | 0.7636 | 0.9220 |
| with_neighbors | 0.2714 | 0.2219 | 0.7683 | 0.9315 |
| no_food_without_neighbors | 0.3019 | 0.2385 | 0.7570 | 0.9131 |
| no_food_with_neighbors | 0.2911 | 0.2316 | 0.7627 | 0.9243 |

Without neighboring-store counts, the original model reduces Poisson deviance by **34.8%** against population alone. Removing food/lodging employment still gives a **29.9%** improvement and retains **18 of the original top 20** markets. These are improvements in count-prediction loss, not percentages of profitable opportunities.

![Held-out store-count scores](executive_score_comparison.png)

![Food/lodging sensitivity and shortlist stability](food_lodging_sensitivity/executive_comparison.png)

## Start here

- [Full analysis and interpretation](ANALYSIS.md)
- [Working decisions and unresolved questions](DECISIONS.md)
- [Reproduce or independently re-score](REPRODUCING.md)
- [Data sources and attribution](DATA_SOURCES.md)
- [File guide and available/missing evidence](FILE_GUIDE.md)
- [Verification performed on this package](VALIDATION.md)
- [Original detailed HTML report](results/report.html) and [sensitivity report](food_lodging_sensitivity/report.html): download/open locally to view.

## Predictions to re-score

| Purpose | File |
| --- | --- |
| Primary screen, original | [results/oof_without_neighbors.csv](results/oof_without_neighbors.csv) |
| Network comparison, original | [results/oof_with_neighbors.csv](results/oof_with_neighbors.csv) |
| Primary screen, without food/lodging | [food_lodging_sensitivity/oof_no_food_without_neighbors.csv](food_lodging_sensitivity/oof_no_food_without_neighbors.csv) |
| Network comparison, without food/lodging | [food_lodging_sensitivity/oof_no_food_with_neighbors.csv](food_lodging_sensitivity/oof_no_food_with_neighbors.csv) |

Each file contains exactly `zcta, fold, stores_resident, pred`. Read ZCTA as text to preserve leading zeros. Score all rows together, rather than averaging fold scores without row weighting.

## Scope of this snapshot

This package includes all supplied model inputs, ChatGPT's completed original and sensitivity analyses, Claude's supplied original code/predictions, and ChatGPT's independent re-score of Claude. Claude's newer `sensitivity_food.py`, `make_figures.py`, and `ANALYSIS.md` were mentioned in a pasted status update but were not available in the supplied folders when this snapshot was assembled. Their results are not inferred or represented as included.

The repository is prepared locally for review. No remote repository or publication is created by these scripts. A software license has not been selected; source-data attribution is documented separately.
