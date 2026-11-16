# Limitations & Data Gaps

_Maintained from Phase 1 onward; final report must include this section (§10.25)._

## Current status

**Phase 1 audit complete** — 184 catalogue rows in `docs/data_catalogue.csv`,
report in `docs/data_audit.md`, coverage map in `outputs/maps/00_data_coverage.png`.
This file mirrors the audit's gap table (`docs/data_audit.md` §6); re-run
`python -m src.audit` whenever new data lands and refresh the table below.

## Standing limitations (project-level)

1. **Screening-level, not measured contamination.** Unless laboratory
   observations are obtained, outputs describe *potential* risk only.
2. **Proximity ≠ contamination.** Distance to a mine/river is an exposure
   indicator, never proof of contamination (§2.4).
3. **Proximity ≠ hydraulic connection.** Euclidean distance to a river does
   not establish groundwater connectivity.
4. **Modelled ≠ measured.** Recharge proxies (rainfall, slope, soil),
   SoilGrids and DEM-derived flow are estimates, not observations (§2.5).
5. **Source-category caveats:** mineral occurrence ≠ active mine; mining
   title ≠ current extraction; OSM quarry points may be incomplete/outdated;
   water points ≠ monitoring wells (§3.2).
6. **Rainfall ≠ recharge.** Used only as contextual/proxy input.

## Data gaps

_(auto-summary from the audit — regenerate when re-running `01_data_audit.ipynb`)_

| Analysis | Minimum evidence | Status | Evidence at audit time |
|---|---|---|---|
| Mine-to-river proximity | mine/quarry locations + river network | ✅ possible | 1 mine, 1,728 river features in Benue |
| Mine-to-well proximity | mine/quarry locations + well locations | ✅ possible | 1 mine, 1,117 water points in Benue |
| Groundwater-level surface | water-level obs w/ coords, dates, datum | ❌ gap | no water-level field in any dataset |
| Groundwater chemistry map | georeferenced samples, analytes, units, dates | ❌ gap | no chemistry field in any dataset |
| Observed contamination comparison | chemistry + sources + context | ❌ gap | requires chemistry data (absent) |
| Vulnerability screening | geology/hydrogeology + supporting layers | ✅ possible | 5 geology units in Benue; DEM present |
| MODFLOW simulation | aquifer geometry, K/T, recharge, boundaries, stresses | ❌ gap | no aquifer parameter data identified |

`✅ possible` = datasets intersecting Benue exist; quality review still required
before use. Proximity screening currently rests on **sparse OSM mine points
(1)** — cadastre-quality mine locations are still the top manual-download
priority (`docs/manual_download_queue.md` item 3).

## Access limitations

- WEkEO HDA: 500 downloadable items/hour quota; download-only (no server-side
  processing — local subsetting required).
- Portal-gated datasets (GRID3/WPDx, IGRAC/GGMN, Mining Cadastre, HydroSHEDS)
  are in `docs/manual_download_queue.md` awaiting manual download.
- WaPOR course notebook absent from workspace → rainfall cross-check uses
  CHIRPS vs ERA5-Land instead (see `docs/course_workflow_reuse.md`).
