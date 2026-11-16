# Phase 6 — Land-cover exposure

_Generated 2026-11-15T18:15:59+00:00_

## Method

The 2020 LCM-10 map is nearest-neighbour sampled on a 10 m UTM Zone 32N subgrid, with 81 subcells counted inside each 90 m scenario cell. This preserves small built-up, water and wetland fractions that a majority-class 90 m raster would discard. Raw source tiles remain unchanged.

The embedded LCM-10 legend is used: **90 = built-up and 100 = permanent water bodies**. These codes must not be confused with ESA WorldCover codes.

## Selected exposed classes

| Scenario | Cropland (km²) | Built-up (km²) | Wetland (km²) | Permanent water (km²) |
|---|---:|---:|---:|---:|
| +1 m | 179.68 | 5.76 | 62.88 | 117.19 |
| +2 m | 252.89 | 9.21 | 72.43 | 143.65 |
| +3 m | 321.10 | 13.46 | 76.83 | 168.63 |

## Interpretation

Areas describe 2020 land-cover classes inside year-independent terrain scenario footprints. They are not documented crop losses, flooded buildings, or a 2022 event footprint. Permanent-water areas are reported separately; the total footprint must not be called newly inundated land.

No-data and unclassifiable subcells are explicit categories. Full class tables and LGA tables are in `data/processed/exposure/`. Class areas sum exactly to each scenario's 90 m grid area.