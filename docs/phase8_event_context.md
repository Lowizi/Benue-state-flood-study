# Phase 8 — Historical events and 2022 interpretation

_Generated 2026-11-15T18:59:40+00:00_

## DFO data quality

The scraped table contains 5,514 rows, including **1 repeated header row**. After excluding that header it contains **5,513 records**, of which **74** mention Nigeria. There are **17** Nigeria records starting in 2015–2025, and **5** starting in 2022. The latest start date in this downloaded table is 2024-02-26. Absence of a later record is not evidence that no later flood happened. Raw files remain unchanged.

Country-level area, fatality and displacement fields are retained as reported but **not summed or assigned to Benue**. Overlapping national reports may describe overlapping events or impacts. No accurate Benue event polygons, local river stages or matched observed inundation extents are supplied.

## Nigeria records starting in 2022

| DFO ID | Start | End | Reported cause | Source |
|---|---|---|---|---|
| 5249 | 2022-07-17 | 2022-07-17 | Heavy rain | FloodList |
| 5256 | 2022-08-01 | 2022-08-14 | Heavy rain | FloodList |
| 5273 | 2022-08-18 | 2022-08-22 | Heavy rain | FloodList |
| 5300 | 2022-09-28 | 2022-10-04 | Heavy rain | FloodList |
| 5309 | 2022-09-30 | 2022-10-11 | Heavy rain | FloodList |

## Rainfall context

| Product | 2022 total (mm) | Study mean (mm/year) | Rank (1 = wettest) |
|---|---:|---:|---:|
| CHIRPS | 1,395.9 | 1,405.5 | 6/11 |
| ERA5Land | 1,117.1 | 1,090.3 | 5/11 |

State-mean annual rainfall in 2022 is mid-ranked in both products. This does **not** imply the absence of a flood: local extremes, upstream-basin rainfall and operational releases cannot be inferred from the annual Benue average. The project does not attribute an event to reservoir operations.

## Model river-discharge context and positional sensitivity

Cells were selected from geometry and upstream area, not tuned to 2022 peaks. Selected model upstream areas agree closely with the independent HydroRIVERS reference values. All nearby candidates remain logged, including those rejected as off-channel or upstream-incompatible.

| LGA anchor | Selected 2022 peak (m³/s) | Represented day | Compatible-cell peak range (m³/s) | Rank among complete years |
|---|---:|---|---:|---:|
| Agatu | 15,718.1 | 2022-09-04 | 15,705.6–15,727.7 | 1/10 |
| Katsina-Ala | 4,814.7 | 2022-08-27 | 4,796.9–5,121.6 | 5/10 |
| Makurdi | 15,491.4 | 2022-09-03 | 15,439.2–15,530.4 | 1/10 |

These peaks are **modelled daily-mean discharge, not measured river stage**. Early-September model peaks near Makurdi/Agatu do not confirm the timing of the later September–October national reports. No discharge-to-stage conversion, rating curve, hydraulic calibration or scenario probability is inferred.

GloFAS v4.0 lacks 2024-12-31. The missing row stays blank; incomplete 2024 statistics are excluded from trends and complete-year ranks, and December 2024 is excluded from monthly climatology. Sensitivity spreads are positional alternatives, not statistical confidence intervals.

## Validation conclusion

Terrain connectivity and processing consistency checks pass, but **event-specific Benue validation is not possible with the downloaded evidence**. JRC v1.3 is legacy historical-water context with known provider defects, not a 2022 flood footprint. Independent 2022 SAR/water extents and local gauge/rating-curve data are listed as optional evidence improvements in `docs/manual_download_queue.md`.

## References

- https://floodobservatory.colorado.edu/wiki/FloodRecords
- https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical
- https://global-surface-water.appspot.com/download
