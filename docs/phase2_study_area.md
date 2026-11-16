# Phase 2 — Study-area preparation

_Generated 2026-11-15T17:16:07+00:00_

## Result

- Benue State area in `EPSG:32632`: **30,858.9 km²**.
- Benue LGAs retained: **23**.
- Analysis context: state boundary plus **25 km** buffer.
- WGS84 bounds: `7.5305, 6.4013, 9.8886, 8.1582`.
- Raw source files were not changed.

## LGA selection

The ADM2 source has no parent-state field. LGAs were selected where their representative point falls within the Benue polygon. This returns the official set of 23 LGAs and excludes neighbouring LGAs that only touch the border.

## Derived outputs

- `data/processed/study_area/benue_study_area.gpkg` (state, LGAs, context buffer)
- `data/processed/study_area/benue_state_wgs84.geojson`
- `data/processed/study_area/benue_lgas_wgs84.geojson`
- `data/processed/study_area/lga_areas.csv`