# Opportunity priorities — frozen version 1.0.0

Approved and frozen: 2026-12-13.

These are final model-priority lists for this snapshot. Inventory and site readiness are unassessed; none is a recommendation to open a restaurant.

| Priority | Markets | List |
| --- | ---: | --- |
| P1 | 93 | [priority_1.csv](data/processed/tiers_v1/priority_1.csv) |
| P2 | 417 | [priority_2.csv](data/processed/tiers_v1/priority_2.csv) |
| P3 | 78 | [priority_3.csv](data/processed/tiers_v1/priority_3.csv) |
| Below screening cutoff | 29,313 | Included in the all-eligible audit table |

[Frozen rule specification](TIER_RULES_V1.md) · [Machine-readable rules](config/tier_rules_v1.json) · [All 29,901 eligible areas](data/processed/tiers_v1/all_eligible.csv) · [First 25 P1 markets](data/processed/tiers_v1/priority_1_first25.csv)

## First P1 review batch

All inventory checks are `not_checked`; all readiness states are `not_assessed`. A flag changes the required review, never the priority.

| Rank | ZCTA | State | Population | Recorded stores | Lead prediction | Lead gap | Sensitivity floor | Review flags |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 85204 | AZ | 65,155 | 0 | 2.964 | 2.964 | 2.801 | nearby supply |
| 2 | 85008 | AZ | 59,716 | 0 | 2.836 | 2.836 | 2.553 | nearby supply; installation; sensitivity shift |
| 3 | 08701 | NJ | 139,149 | 0 | 2.769 | 2.769 | 2.979 | nearby supply; sensitivity shift |
| 4 | 11746 | NY | 65,747 | 0 | 2.656 | 2.656 | 2.592 | nearby supply |
| 5 | 21703 | MD | 41,960 | 0 | 2.401 | 2.401 | 2.057 | nearby supply |
| 6 | 92683 | CA | 89,833 | 1 | 3.324 | 2.324 | 2.039 | nearby supply |
| 7 | 77074 | TX | 38,660 | 0 | 2.313 | 2.313 | 1.936 | nearby supply |
| 8 | 85705 | AZ | 54,700 | 1 | 3.305 | 2.305 | 2.502 | nearby supply |
| 9 | 92407 | CA | 71,711 | 0 | 2.263 | 2.263 | 2.802 | nearby supply; sensitivity shift |
| 10 | 30060 | GA | 38,499 | 0 | 2.227 | 2.227 | 2.239 | nearby supply; installation |
| 11 | 11219 | NY | 94,196 | 0 | 2.221 | 2.221 | 1.742 | nearby supply; format |
| 12 | 06810 | CT | 55,833 | 1 | 3.100 | 2.100 | 2.027 | nearby supply |
| 13 | 85365 | AZ | 54,775 | 1 | 3.078 | 2.078 | 1.794 | installation |
| 14 | 88011 | NM | 33,064 | 0 | 2.076 | 2.076 | 1.908 | nearby supply; installation |
| 15 | 95112 | CA | 57,373 | 0 | 2.069 | 2.069 | 1.757 | nearby supply |
| 16 | 59718 | MT | 44,585 | 0 | 2.058 | 2.058 | 2.032 | nearby supply |
| 17 | 89074 | NV | 52,388 | 0 | 1.989 | 1.989 | 1.933 | nearby supply |
| 18 | 37042 | TN | 87,652 | 1 | 2.970 | 1.970 | 1.501 | none |
| 19 | 32825 | FL | 63,698 | 0 | 1.946 | 1.946 | 2.185 | nearby supply; sensitivity shift |
| 20 | 95407 | CA | 42,036 | 0 | 1.944 | 1.944 | 2.355 | nearby supply; sensitivity shift |
| 21 | 33610 | FL | 46,587 | 1 | 2.942 | 1.942 | 1.382 | nearby supply; sensitivity shift |
| 22 | 84790 | UT | 55,892 | 1 | 2.942 | 1.942 | 1.521 | nearby supply |
| 23 | 55904 | MN | 29,639 | 0 | 1.935 | 1.935 | 1.736 | nearby supply |
| 24 | 92672 | CA | 36,939 | 0 | 1.927 | 1.927 | 1.657 | nearby supply; installation |
| 25 | 10314 | NY | 93,915 | 1 | 2.924 | 1.924 | 1.826 | nearby supply |

## P1 review workload

| Review | Markets |
| --- | ---: |
| nearby_supply_review | 84 |
| installation_review | 7 |
| population_quality_review | 0 |
| stale_jobs_review | 0 |
| format_review | 5 |
| format_inputs_missing | 0 |
| sensitivity_shift_review | 8 |

Counts overlap because one market can carry multiple flags. A lack of proxy flags does not establish complete inventory, no nearby stores, or suitable property.

## Reproduce and verify

```bash
python src/build_tiers_v1.py
python src/build_tiers_v1.py --verify
python -m unittest discover -s tests -v
```

The builder uses only the Python standard library and saved out-of-fold predictions. It checks frozen input fingerprints, keys, folds, targets, and positive predictions; it does not fit models, alter inputs, or fetch data. `--verify` performs no writes.

SHA-256 fingerprints and source paths are recorded in [the manifest](data/processed/tiers_v1/manifest.json). Preserve ZCTA leading zeros when reading CSVs.

## Interpretation

Gap thresholds are screening choices, not estimates of profitable additional openings. Observed count frequencies are context only. No confidence or probability-of-success gate is used. These rules were reviewed after market names were examined, not preregistered.

Store data attribution: [SimpleMaps McDonald's locations](https://simplemaps.com/data/business/mcdonalds), CC BY 4.0; demographic and workplace inputs are supplied Census ACS/LODES features.
