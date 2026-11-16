# Phases 7–8 — Terrain and historical-water evidence

_Generated 2026-11-15T18:54:28+00:00_

## Historical-water method

The corrected **10N** tile selection is used. The earlier 0N tiles are preserved but excluded. JRC v1.3 occurrence describes 1984–2020; its seasonality layer describes 2020, not 2022. Nearest-neighbour sampling on a 30 m UTM Zone 32N subgrid gives nine samples per 90 m scenario cell. Historical-water overlap uses these fractions, not a majority-class water mask.

**Provider caveat:** Legacy v1.3: provider reports occurrence inconsistencies after 2015 and seasonality overestimation during 2016-2021; corrected v1.5 is available. These products are provisional historical context, not event validation.

## Scenario overlap

These are historical overlap statistics, **not validation accuracy**. A terrain footprint includes river-reference terrain and potentially wet ground; historical permanent water is not newly inundated land.

| Terrain level | ≥1% occurrence overlap (km²) | ≥50% overlap (km²) | ≥90% overlap (km²) |
|---|---:|---:|---:|
| Zero-HAND reference | 79.14 | 53.79 | 9.02 |
| +1 m | 129.38 | 81.32 | 12.52 |
| +2 m | 157.71 | 93.98 | 12.98 |
| +3 m | 184.36 | 103.65 | 13.41 |

## Transparent evidence screen

The main combination is the +3 m terrain screen and ≥1% historical occurrence in at least one 30 m sample. The six codes retain agreement, disagreement and incomplete historical-water coverage. They are **not ranked high/medium/low hazard classes**. Areas below describe whole screening grid cells, not the fractional area of historical water. Rainfall remains separate native-resolution context: a coarse rainfall cell is not transformed into precise 90 m flood likelihood.

| Evidence combination | Grid area (km²) | Modelled 2025 population | GRID3 points |
|---|---:|---:|---:|
| Outside terrain screen; no historical water detected | 28,859.65 | 6,527,943 | 1115 |
| Terrain screen only; no historical water detected | 1,663.35 | 84,804 | 2 |
| Historical water only; outside terrain screen | 118.50 | 3,669 | 0 |
| Terrain screen and historical water | 217.31 | 1,837 | 0 |
| Outside terrain screen; historical water incomplete | 0.00 | 0 | 0 |
| Terrain screen; historical water incomplete | 0.00 | 0 | 0 |

## Sensitivity and interpretation

The evidence table tests all configured +1/+2/+3 m levels against 1/50/90% occurrence thresholds. These are screening choices, not flood-frequency thresholds or confidence intervals. Terrain-only locations are candidates for checking, not confirmed floods. Historical-water-only locations flag disagreement with this terrain/drainage definition. Neither indicator being present does not prove safety: pluvial, flash and urban drainage flooding are not resolved by this screen.

Data tables and labelled GIS rasters are in `data/processed/surfacewater/` and `data/processed/hazard/`. No additional presentation map is generated.

## Reference

- https://global-surface-water.appspot.com/download
