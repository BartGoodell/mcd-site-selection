Round 5: state-held-out McDonald's count modeling

Files
  model_round5.py              Full modeling, evaluation, interpretation and export code
  results/metrics.json         Global/fold scores, stale-jobs sensitivity, bootstrap intervals
  results/audit.json           Input SHA-256 hashes, feature lists, software versions
  results/selection.json       Training-only inner-CV scores and selected model per outer fold
  results/oof_without_neighbors.csv  Recommended demand-screening predictions
  results/oof_with_neighbors.csv     Existing-network conditional predictions
  results/top20_*.csv          Top 20 positive OOF residuals, with review flags
  results/white_space_all_*.csv      Complete eligible-ZCTA residual rankings
  results/feature_importance_and_direction.csv  Held-out permutation importance and marginal effects
  results/*_by_fold.csv        Fold-level interpretation diagnostics

Reproduce in Python 3.12 or a compatible environment
  python -m pip install -r requirements.txt
  python model_round5.py --data-dir PATH_TO_THE_FIVE_INPUT_FILES --out-dir results
  python verify_results.py --data-dir PATH_TO_THE_FIVE_INPUT_FILES
  python make_report.py

The verification/report scripts expect results in the directory adjacent to
the code, named results (the modeling script's default output).

The bundled desktop runtime did not include scipy/sklearn/LightGBM. Dependencies
were installed in the adjacent packages directory. The script detects that local
directory if present. The downloadable archive omits packages; use pip as above.

Method
  Only eligible rows; 29,901 observations. Frozen five outer state folds.
  Two feature variants, with/without the three neighboring-store columns.
  Excludes target, stores_all, stores_walmart, stores_special, zcta, state,
  eligible and fold from predictors. Fold is used only for splitting.
  Prespecified log1p transformations of positive count/scale/distance variables;
  derived relative population/income MOEs. These do not learn from labels/data.
  Training-fold median imputation plus missing indicators. GLM additionally uses
  training-fold standardization. Boosting sees the same log-transformed features.
  Five candidates: Poisson GLM alpha .01/.1; Poisson LightGBM with 7/15/31 leaves,
  400/350/300 trees respectively, rate .035, min leaf 100, L2 penalty 10.
  Select by pooled inner OOF deviance across the four remaining frozen state
  groups. Refit on the four outer training folds and predict untouched fifth.
  No early stopping or hyperparameter selection on the outer validation fold.
  Fixed random seed 20261212. Four computational threads.
  Final scores pool all 29,901 outer OOF predictions, rather than average folds.
  PR-AUC denotes average precision; trapezoidal PR AUC is separately provided.

Interpretation
  Permute each original feature twice within each held-out fold and calculate
  the deviance increase, pooling fold estimates by row count. Missing indicators
  follow their source feature through imputation. Correlated features can share
  importance, so low individual importance does not prove irrelevance.
  Direction compares marginal mean predictions with the feature set to its
  outer-training 25th/75th percentiles (10th/90th if equal, 0/1 for constant-
  quantile binary flags). Other predictors are held fixed. Effects can be
  nonlinear or unsupported for correlated feature combinations, and are not causal.
  The marginal direction is not a local effect at a particular proposed site.

Sensitivity and uncertainty
  Refit each selected outer-fold configuration excluding stale-vintage AK/MI
  training rows; report performance both on common nonstale rows and on all rows.
  This does not redo tuning, so it isolates a fixed-configuration refit sensitivity.
  Bootstrap 51 states/DC clusters 2,000 times, paired against reproduced baseline.
  Intervals condition on existing OOF fits; no model refitting or selection
  uncertainty is included. Neighboring geographic dependencies can remain.

Planning use and limits
  Prioritize the model without neighboring stores as an independent demand
  screen; use the neighboring-store model as a network-context cross-check.
  Neighboring inventory is known at deployment but comes from the same observed
  store network, including held-out states' other ZCTAs. It can encode market
  clustering, shared geography and network allocation; positive associations do
  not demonstrate that more nearby stores cause more demand. The validation is
  conditional on this contemporaneous inventory, not a forecast of future entry.
  Positive residuals describe locations unlike the existing allocation; they do
  not establish unmet demand, feasibility, profitability, or room for that exact
  number of additional stores. Proposed entry changes the network itself.
  Food/lodging employment may partly reflect existing restaurant activity;
  employment predictors are not purely external measures of potential demand.
  Many leading gaps have zero recorded stores in populous ZCTAs. Check the
  source inventory and boundary assignment before treating these as opportunities.
  ZCTA borders, tourist traffic, base access, missing traffic counts, parcels,
  zoning, rents and other chains remain important limitations.
  Installation flags trigger review: mixed public/base ZCTAs are not dropped.
  Population MOE/pop > .5 and stale job vintages are flagged in rankings.
  Keep ZIP/ZCTA values as text when loading CSVs, preserving leading zeros.

Attribution
  McDonald's locations supplied through SimpleMaps, CC BY 4.0:
  https://simplemaps.com/data/business/mcdonalds
  Demographics and jobs are the supplied Census ACS and LODES features.
