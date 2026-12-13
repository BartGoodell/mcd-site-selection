Run: python food_lodging_sensitivity.py --data-dir PATH --claude-dir PATH
Requires original model_round5.py, original results/, Python dependencies from the original requirements.txt.
OOF no_food files are nested-reselected models; no_food_original_settings files are fixed-settings controls.
All CSVs retain five-digit ZCTA text keys. See audit_and_limits.json for essential limitations.
This is a single-feature sensitivity; aggregate jobs still include food/lodging.
No tiers or probability-of-success claims are produced.
McDonald's store data supplied through SimpleMaps, CC BY 4.0: https://simplemaps.com/data/business/mcdonalds
