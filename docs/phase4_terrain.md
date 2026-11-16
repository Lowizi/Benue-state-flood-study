# Phase 4 — Terrain and drainage

_Generated 2026-11-15T17:32:26+00:00_

## Method

- Copernicus GLO-30 tiles were read directly from the raw ZIP archives.
- A **90 m** UTM Zone 32N working grid was used for state-scale screening.
- Depressions were filled with the Wang–Liu priority-flood method implemented by pyflwdir.
- D8 flow directions and upstream area were derived from the conditioned DEM.
- Drainage cells were defined at upstream area ≥ **100 km²**.
- HAND is vertical height above the nearest downstream drainage cell along D8 flow paths.

## Important interpretation

These are terrain-screening derivatives, not observed flood depths. The 90 m working resolution and DEM vertical uncertainty limit interpretation of small level changes. The drainage threshold is tested at 50/100/200 km² in scenario sensitivity analysis.

## Summary

- Elevation range: 36.9–1,124.3 m.
- Median elevation: 141.9 m.
- Median slope: 1.42°.
- Median HAND: 34.46 m.