# Terrain/scenario quality and uncertainty checks

_Generated 2026-11-15T18:17:14+00:00_

## Passed checks

- Stored scenario masks reconstruct exactly from the same conditioned DEM and drainage threshold.
- Every tested wet context cell routes to another tested wet cell or its drainage/outlet along D8 paths.
- Main HAND reconstruction is numerically identical to the stored analysis grid.

Eight-neighbour spatial components are reported separately. State-border clipping can split physically connected context paths; component counts are not proof of disconnected hydraulic flooding.

## Zero-HAND reference

The zero-HAND terrain reference covers **618.7 km²** and contains about **18,992** modelled 2025 residents. It is a drainage/flat-terrain reference, **not observed river extent**. Total +1/+2/+3 m footprints include this reference area. Additional-above-zero areas are separate columns, not estimates of newly flooded land in an actual event.

## Finite upstream domain

About **16.2%** of main drainage cells are downstream of a routing path beginning on the context boundary. The buffer is not a full catchment. Upstream-area thresholds are therefore locally derived and can be underestimated on rivers entering the model domain. GloFAS and HydroRIVERS upstream areas must not be replaced by these local DEM upstream areas.

## Conditioning

1.06% of state cells were raised by more than 1 m; 0.08% by more than 3 m. Priority-flood conditioning can flatten depressions; this is a modelling choice, not evidence of observed water levels.

## Sensitivity

Area, population and water-point exposure are recomputed for 50/100/200 km² drainage definitions. See `data/processed/scenarios/scenario_sensitivity.csv`. These are parameter sensitivity cases, not confidence intervals. Small +1/+2/+3 m increments are not more precise than the DEM's vertical accuracy.