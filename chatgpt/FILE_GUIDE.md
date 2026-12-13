# File guide

| Path | Contents |
| --- | --- |
| README.md | Executive overview and primary links |
| ANALYSIS.md | Complete interpretation, scores, sensitivity, original top 20, limitations |
| DECISIONS.md | Current working design, recommendations, unresolved tier questions |
| REPRODUCING.md | Verification/refitting commands |
| DATA_SOURCES.md | Source scope, transformations, attribution |
| VALIDATION.md | Checks performed and limits of package verification |
| data/input/ | All five supplied modeling inputs, unchanged |
| model_round5.py | Original nested state-held-out modeling/evaluation code |
| food_lodging_sensitivity.py | Food/lodging removal, fixed/nested controls, Claude CSV re-score, report |
| verify_results.py | Original prediction verification |
| verify_food_sensitivity.py | Sensitivity prediction verification |
| rescore_claude.py | Standalone independent scoring of Claude's original files |
| run_all.py | Portable verification or full-analysis runner |
| package_manifest.py | Generate/check SHA-256 package manifest |
| results/ | Original OOF predictions, all-area rankings, top 20, feature effects/importance, selection, audits, report |
| food_lodging_sensitivity/ | Four new OOF files, scores, full market comparisons, original-top-20 follow-ups, new top 20, importances, audits, report/chart |
| reference/claude/ | Supplied original Claude code, two prediction CSVs, source decision-log snapshot |
| requirements.txt | Recorded modeling package versions |
| requirements-figures.txt | Optional plotting dependencies |
| manifest.sha256.json | SHA-256 of included files, excluding manifest itself and runtime caches |

## Evidence not supplied

Claude's later `sensitivity_food.py`, `make_figures.py`, and `ANALYSIS.md` were mentioned in a status update but were absent from the provided folders. The available Claude decision log is a source snapshot, not a guarantee that its latest revisions have been copied here. Claude's food-removal results and regenerated maps/charts are not included or inferred.

Also not supplied: raw store-level inventory, upstream Census/GIS build scripts and boundary files, measured traffic volumes, parcel/zoning/rent information, internal restaurant sales, customer origins, or site investment outcomes. The model is reproducible from the supplied ZCTA table; upstream source-table construction and financial/site-success modeling are outside this snapshot.
