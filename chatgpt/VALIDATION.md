# Verification of the packaged snapshot

Checked December 13, 2026, from the assembled project folder.

- Original source-table and frozen-fold copies match the recorded input SHA-256 hashes.
- Both original ChatGPT OOF files passed schema, five-digit key, uniqueness, target, fold, positivity, and metric checks.
- All four food/lodging sensitivity OOF files passed the same checks, including both nested-reselected and fixed-settings versions.
- Both original Claude OOF files passed independent re-scoring against the original source table and frozen folds.
- Each prediction file contains 29,901 eligible ZCTAs; the target total is 13,719 stores.
- Saved/recomputed Poisson deviance, MAE, Spearman, and average precision agree within 1e-10.
- Food/lodging comparison gaps, ranks, and top-20 membership were checked against saved predictions.
- The included verification runner completed successfully from this project folder using the previously installed versions recorded in requirements.txt.
- The SHA-256 manifest and final ZIP were checked for integrity. Runtime caches, dependency directories, and nested ZIP bundles are excluded.

A fresh virtual-environment installation was not performed for this packaging step. Model fits were completed in the prior analysis runs; this step re-scored the saved predictions instead of repeating all fits. Claude's supplied CSVs were re-scored, but its training was not rerun.

This verifies the supplied modeling evidence and relative-path verification workflow. It does not independently validate upstream location/geography construction or any proposed opening's profitability. Missing Claude sensitivity/figure files are listed in FILE_GUIDE.md.
