# Methodology Notes

Decisions that must be documented *before* analysis (brief §5, §10.12).

## Coordinate reference systems

| Purpose | CRS | Rationale |
|---|---|---|
| Storage / exchange | EPSG:4326 (WGS84) | Universal; matches almost all source data |
| Distance & area analysis | **EPSG:32632 (WGS 84 / UTM zone 32N)** | Benue State (≈7.4–10.1 °E) falls inside UTM zone 32N (6–12 °E); metre units, distortion acceptable at state scale |

- Distances/areas are **never** computed in geographic degrees (§10.12).
- Alternative under test: EPSG:26332 (Nigeria Mid Belt) — comparison of
  sample distances will be recorded here before final adoption.
- Every reprojection is logged with source CRS → target CRS in processing notes.

## Distance bands (screening scenarios, NOT safety thresholds)

Band set (config `distance_bands_km`): **1, 2, 5, 10, 20 km**.

Chosen to span facility-scale (1–2 km) to landscape-scale (10–20 km)
influence. These are *screening scenarios*; multiple bands are always
reported, and no band is interpreted as a safe/unsafe limit.

## Study-area clipping (display & analysis)

Per instruction, neighbouring-state data we do not need is clipped out:

- **Window:** Benue State boundary + **25 km context buffer**
  (`config → study_area.buffer_km`), so upstream catchments and
  border-crossing features remain visible for proximity work.
- **Buffer is computed in EPSG:32632** (metres), then reprojected back —
  never buffered in degrees (§10.12).
- **Raw files are never modified.** Clipping happens in memory at
  read time (`src/audit.py: study_area_geometry()` /
  `_points_from_records(clip_geom=...)`); `data/raw/` stays byte-identical
  to what was downloaded.
- **Points/lines** intersecting the window are kept; **polygons** are
  trimmed with `intersection()` so border features are cut, not dropped.
- National/global files (CHIRPS, GRID3 Nigeria, ERA5 tile) remain whole
  on disk; only the displayed/audited subset is limited to the window.

## Processing conventions

- Random seed: 42 (config `random_seed`) for any stochastic step.
- Raster resampling: documented per layer (nearest for categorical,
  bilinear for continuous) at processing time.
- Raw files are never modified; cleaned copies go to `data/interim/`
  and analysis-ready data to `data/processed/`.

## Final figure plan (deliverable, brief §11)

A single publication-style A–D panel figure (example provided by user),
`outputs/maps/final_figure.png`, built only after the screening model is
approved. Layout — one message per panel, nothing congested:

| Panel | Content | Source |
|---|---|---|
| A | Locator: Nigeria ADM1 grey, Benue highlighted, area annotation (km², computed in EPSG:32632) | geoBoundaries ADM1 |
| B | Main thematic map 1 (screening result / exposure) clipped to study area | Phase 7 output |
| C | Main thematic map 2 (vulnerability / context layer) clipped to study area | DEM, geology, land cover |
| D | State-average monthly pattern (bars + line, dual axis) with a 3-line stats box | ERA5-Land monthly + CHIRPS |

Design rules: study-area clip only; ≤6 legend entries grouped like the audit
map (`_map_group`); colourblind-safe palettes; 2nd–98th percentile raster
stretch; north arrow + scale bar on panel B only; mean/stat annotations in a
small white box; source + licence + "screening-level, not measured
contamination" footer; ≥9 pt fonts, 300 dpi.

## Risk screening (Phase 7 — not yet defined)

To be specified **after** the data audit is reviewed:

```
Potential risk screening = source pressure × environmental vulnerability × exposure context
```

Conceptual only — weights, class breaks and their sensitivity tests will be
documented here before any overlay is produced (§7 Phase 7, §10.16).
