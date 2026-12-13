# Data sources, scope, and attribution

## McDonald's locations

Store features and target counts were supplied as a derived ZCTA table built from the SimpleMaps free McDonald's database. The supplied decision log identifies a July 29, 2026 update, 13,860 source locations, and CC BY 4.0 licensing.

Attribution: **SimpleMaps McDonald's locations data**, https://simplemaps.com/data/business/mcdonalds, licensed under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).

Changes described by the supplied source workflow include removing Puerto Rico, assigning stores to Census ZCTAs, excluding flagged airport/on-base locations from the resident-serving target, and aggregating nearby public stores into distance bands. The modeling scripts apply eligibility filtering, fixed feature transformations, cross-validation, and prediction/ranking. Raw location rows and original GIS processing scripts were not supplied, so this package reproduces modeling from the provided table rather than rebuilding its upstream geography.

The original raw store CSV is not included because it was not provided. Similar aggregate totals do not establish completeness or correct placement.

## Census features

- ACS 2020–2024 five-year demographics and margins of error, as supplied in the modeling table.
- LODES workplace employment: 2023 for most states, Alaska 2016 and Michigan 2021, with stale-vintage flags.
- TIGER/Line geography and primary-road features, and population-weighted centers described by the supplied decision log.

Source entry points: [ACS](https://www.census.gov/programs-surveys/acs), [LODES](https://lehd.ces.census.gov/data/), [TIGER/Line](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html).

These are supplied derived features. We did not independently recreate the upstream Census joins, point-in-polygon store assignment, road measurements, or distance-band construction.

## Licensing and redistribution

Keep the SimpleMaps attribution with redistributed source-derived tables and outputs. No blanket software license is applied to this project snapshot. Data-source licensing and any future software license should be documented separately. No endorsement by McDonald's, SimpleMaps, or Census is implied.
