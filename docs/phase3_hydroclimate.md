# Phase 3 — Rainfall and discharge evidence

_Generated 2026-11-15T18:30:37+00:00_

## Scope

Complete 2015–2025 native-grid daily rainfall and virtual river-discharge context. CHIRPS and ERA5-Land are gridded rainfall estimates; GloFAS is a model reanalysis, not an observed stage gauge.

GloFAS has **4,017 available days per site** and one explicit gap, **31 December 2024**. A version-matched single-day request was rejected by the store, while both adjacent dates passed its cost/validity check. No interpolation or model-version substitution was used. The missing calendar row is retained with blank discharge. Incomplete 2024 annual statistics are flagged and excluded from trends; December 2024 is excluded from the monthly climatology.

## Timing and units

- CHIRPS daily precipitation: mm/day, retained on source dates.
- ERA5-Land: daily total is the following day's 00 UTC accumulation multiplied by 1000. Hourly increments are differenced within each forecast; 01 UTC resets the accumulation. The boundary field valid at 2026-01-01 00 UTC completes rainfall for 2025-12-31 only.
- GloFAS: the stored valid time ends the last-24-hour mean. The analysis date is valid time minus one day; discharge is m³/s. No discharge-to-stage conversion is attempted without a rating curve.

## Spatial and extreme statistics

Cell/state overlaps are calculated in UTM Zone 32N. Cell extremes are calculated first, then overlap-area averaged. The maximum of the state-mean daily series is a separate column. Wet days are ≥1 mm; heavy-day counts use ≥10 and ≥20 mm. R95p-style totals use cell wet-day 95th percentiles from the short 2015–2025 study window, not a standard 30-year climate-normal reference.

## Mean annual rainfall

| Product | 2015–2025 mean (mm) | 2022 total (mm) | 2022 rank (1 = wettest) |
|---|---:|---:|---:|
| CHIRPS | 1,405.5 | 1,395.9 | 6/11 |
| ERA5Land | 1,090.3 | 1,117.1 | 5/11 |

## Selected model river cells

| LGA anchor | 2022 peak mean discharge (m³/s) | Date of represented day |
|---|---:|---|
| Agatu | 15,718.1 | 2022-09-04 |
| Katsina-Ala | 4,814.7 | 2022-08-27 |
| Makurdi | 15,491.4 | 2022-09-03 |

Cell coordinates, reference river IDs, upstream areas, all candidates and neighboring-cell sensitivity are in `data/processed/hydroclimate/`. Selection uses geometry and upstream area, not the magnitude of a particular flood peak.

## Supporting ERA5 monthly product caveat

ECMWF documents incorrect monthly averaged accumulated fields for September 2022–February 2024. The existing supporting monthly file is preserved and compared in `era5land_monthly_product_qc.csv`, but hourly-derived totals are the primary ERA5-Land evidence.

## Limits

The short-record trend statistics are descriptive, not evidence of a stable long-term climate trend. No flood probability, return period, river stage or scenario calibration is inferred from these series.

## References

- https://confluence.ecmwf.int/spaces/CKB/pages/140385202/ERA5-Land+data+documentation
- https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical