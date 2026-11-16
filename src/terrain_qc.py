"""Scenario connectivity, conditioning, exposure and finite-domain checks."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import geopandas as gpd
import numpy as np
import pandas as pd
import pyflwdir
import rasterio
from pyflwdir import dem as flw_dem
from rasterio.features import rasterize
from scipy.ndimage import binary_erosion, label

from .config import ANALYSIS_CRS, cfg, docs_dir, interim_dir, processed_dir
from .scenarios import _sample_mask, _water_points


NODATA = -9999.0


def _write(path, values, profile, nodata=NODATA):
    p = profile.copy()
    p.update(dtype=str(values.dtype), nodata=nodata, compress="deflate",
             predictor=3 if values.dtype.kind == "f" else 2)
    with rasterio.open(path, "w", **p) as dst:
        dst.write(values, 1)


def main() -> int:
    with rasterio.open(interim_dir("terrain") / "dem_90m_context.tif") as src:
        dem = src.read(1)
        profile = src.profile.copy()
        valid = dem != src.nodata
    transform = profile["transform"]
    print(f"[terrain QC] reconstructing flow paths on {valid.sum():,} context cells")
    filled, d8 = flw_dem.fill_depressions(dem, outlets="edge", nodata=NODATA)
    flw = pyflwdir.from_array(d8, ftype="d8", mask=valid, check_ftype=False,
                            transform=transform, latlon=False)
    upstream = flw.upstream_area(unit="km2").astype("float32")
    gpkg = processed_dir("study_area") / "benue_study_area.gpkg"
    state = gpd.read_file(gpkg, layer="state").to_crs(ANALYSIS_CRS)
    lgas = gpd.read_file(gpkg, layer="lgas").to_crs(ANALYSIS_CRS).sort_values("lga_name").reset_index(drop=True)
    state_mask = rasterize([(state.geometry.union_all(), 1)], out_shape=dem.shape,
                           transform=transform, fill=0, dtype="uint8").astype(bool)
    lga_codes = rasterize([(geom, i + 1) for i, geom in enumerate(lgas.geometry)],
                         out_shape=dem.shape, transform=transform, fill=0, dtype="int16")
    cell_area = abs(transform.a * transform.e) / 1e6
    with rasterio.open(processed_dir("scenarios") / "population_2025_90m.tif") as src:
        if src.transform != transform or src.shape != dem.shape:
            raise ValueError("Population grid is not congruent with terrain")
        population = src.read(1).astype("float64")
    points = _water_points(state)
    threshold = float(cfg("terrain.drainage_threshold_km2", 100))
    rises = [float(v) for v in cfg("river_rise_scenarios_m", [1, 2, 3])]
    ds_indices = flw.idxs_ds
    # Boundary cells that route onward, not outlets, flag possible unmodelled
    # inflow. Propagate that flag downstream to show where upstream areas are
    # domain-censored. A 25 km buffer is NOT a complete Benue catchment.
    boundary = valid & ~binary_erosion(valid, structure=np.ones((3, 3)))
    self_index = np.arange(dem.size).reshape(dem.shape)
    seeds = boundary & (ds_indices.reshape(dem.shape) != self_index)
    edge_influence = flw.accuflux(seeds.astype("float32")) > 0
    _write(processed_dir("terrain") / "upstream_domain_censored_90m.tif",
           np.where(state_mask, edge_influence.astype("uint8"), 255).astype("uint8"), profile, nodata=255)
    # These saved context derivatives also avoid clipping the GIF terrain at
    # the administrative border, while final exposure remains Benue-only.
    _write(interim_dir("terrain") / "elevation_conditioned_90m_context.tif", filled.astype("float32"), profile)
    _write(interim_dir("terrain") / "d8_90m_context.tif", np.where(valid, d8, 255).astype("uint8"), profile, nodata=255)
    _write(interim_dir("terrain") / "upstream_area_km2_90m_context.tif",
           np.where(valid, upstream, NODATA).astype("float32"), profile)
    sensitivity, qc_rows = [], []
    main_hand = None
    for cutoff in [float(v) for v in cfg("terrain.drainage_sensitivity_km2", [50, 100, 200])]:
        drain = (upstream >= cutoff) & valid
        hand = flw.hand(drain, filled).astype("float32")
        hand[(~valid) | (hand < 0)] = NODATA
        if cutoff == threshold:
            main_hand = hand.copy()
            _write(interim_dir("terrain") / "hand_100km2_90m_context.tif", hand, profile)
        for rise in rises:
            wet_context = valid & (hand != NODATA) & (hand <= rise)
            wet_state = wet_context & state_mask
            sensitivity.append({"drainage_threshold_km2": cutoff, "rise_m": rise,
                                "footprint_km2": float(wet_state.sum() * cell_area),
                                "state_pct": 100 * wet_state.sum() / state_mask.sum(),
                                "population_2025": float(population[wet_state].sum()),
                                "water_points": int(_sample_mask(wet_state, points, transform).sum())})
            if cutoff != threshold:
                continue
            wet_indices = np.flatnonzero(wet_context)
            downstream = ds_indices[wet_indices]
            downstream_valid = (downstream >= 0) & (downstream < hand.size)
            failures = int((~wet_context.ravel()[downstream[downstream_valid]]).sum())
            suffix = f"{rise:g}".replace(".", "p")
            with rasterio.open(processed_dir("scenarios") / f"river_rise_{suffix}m_90m.tif") as src:
                current = src.read(1) == 1
            mismatch = int((current != wet_state).sum())
            components, n_components = label(wet_state, structure=np.ones((3, 3)))
            sizes = np.bincount(components.ravel())[1:]
            qc_rows.append({"rise_m": rise, "downstream_connectivity_failures_context": failures,
                            "stored_mask_mismatch_cells": mismatch, "state_spatial_components_8neighbor": int(n_components),
                            "single_cell_spatial_components": int((sizes == 1).sum()),
                            "unassigned_lga_footprint_km2": float((wet_state & (lga_codes == 0)).sum() * cell_area),
                            "unassigned_lga_population": float(population[wet_state & (lga_codes == 0)].sum()),
                            "footprint_domain_censored_upstream_pct": 100 * (wet_state & edge_influence).sum() / wet_state.sum()})
            if failures or mismatch:
                raise ValueError(f"Scenario +{rise:g} m failed connectivity or reconstruction QC")
    if main_hand is None:
        raise ValueError("Main HAND threshold missing")
    with rasterio.open(processed_dir("scenarios") / "hand_main_90m.tif") as src:
        existing_hand = src.read(1)
    difference = float(np.abs(main_hand[state_mask] - existing_hand[state_mask]).max())
    if difference > 1e-5:
        raise ValueError("Reconstructed HAND differs from stored main scenario HAND")
    sensitivity_df = pd.DataFrame(sensitivity)
    sensitivity_df.to_csv(processed_dir("scenarios") / "scenario_sensitivity.csv", index=False)
    qc = pd.DataFrame(qc_rows)
    qc.to_csv(processed_dir("scenarios") / "scenario_quality.csv", index=False)
    reference = state_mask & (main_hand == 0)
    baseline_area = float(reference.sum() * cell_area)
    baseline_population = float(population[reference].sum())
    summary = pd.read_csv(processed_dir("scenarios") / "scenario_summary.csv")
    summary["hand_zero_reference_km2"] = baseline_area
    summary["additional_above_hand_zero_km2"] = summary.footprint_km2 - baseline_area
    summary["population_hand_zero_reference"] = baseline_population
    summary["population_additional_above_hand_zero"] = summary.population_2025 - baseline_population
    summary.to_csv(processed_dir("scenarios") / "scenario_summary.csv", index=False)
    fill_depth = filled[state_mask] - dem[state_mask]
    drainage_state = state_mask & (upstream >= threshold)
    meta = {"phase": 8, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "connectivity_checks_passed": True, "stored_scenario_reconstruction_passed": True,
            "main_hand_reconstruction_max_error_m": difference,
            "hand_zero_reference_area_km2": baseline_area, "hand_zero_reference_population_2025": baseline_population,
            "state_conditioning_depth_percentiles_m": {str(p): float(np.percentile(fill_depth, p)) for p in [50, 90, 95, 99, 100]},
            "state_conditioning_over_1m_pct": 100 * float((fill_depth > 1).mean()),
            "state_conditioning_over_3m_pct": 100 * float((fill_depth > 3).mean()),
            "main_drainage_domain_censored_pct": 100 * float(edge_influence[drainage_state].mean()),
            "finite_domain_caution": "25 km terrain context is not the complete upstream Benue basin",
            "raw_modified": False}
    (processed_dir("scenarios") / "quality_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    lines = ["# Terrain/scenario quality and uncertainty checks", "", f"_Generated {meta['generated_utc']}_", "",
             "## Passed checks", "", "- Stored scenario masks reconstruct exactly from the same conditioned DEM and drainage threshold.",
             "- Every tested wet context cell routes to another tested wet cell or its drainage/outlet along D8 paths.",
             "- Main HAND reconstruction is numerically identical to the stored analysis grid.", "",
             "Eight-neighbour spatial components are reported separately. State-border clipping can split physically connected "
             "context paths; component counts are not proof of disconnected hydraulic flooding.", "", "## Zero-HAND reference", "",
             f"The zero-HAND terrain reference covers **{baseline_area:,.1f} km²** and contains about **{baseline_population:,.0f}** "
             "modelled 2025 residents. It is a drainage/flat-terrain reference, **not observed river extent**. "
             "Total +1/+2/+3 m footprints include this reference area. Additional-above-zero areas are separate columns, "
             "not estimates of newly flooded land in an actual event.", "", "## Finite upstream domain", "",
             f"About **{meta['main_drainage_domain_censored_pct']:.1f}%** of main drainage cells are downstream of a routing "
             "path beginning on the context boundary. The buffer is not a full catchment. Upstream-area thresholds are "
             "therefore locally derived and can be underestimated on rivers entering the model domain. GloFAS and HydroRIVERS "
             "upstream areas must not be replaced by these local DEM upstream areas.", "", "## Conditioning", "",
             f"{meta['state_conditioning_over_1m_pct']:.2f}% of state cells were raised by more than 1 m; "
             f"{meta['state_conditioning_over_3m_pct']:.2f}% by more than 3 m. Priority-flood conditioning can flatten depressions; "
             "this is a modelling choice, not evidence of observed water levels.", "", "## Sensitivity", "",
             "Area, population and water-point exposure are recomputed for 50/100/200 km² drainage definitions. "
             "See `data/processed/scenarios/scenario_sensitivity.csv`. These are parameter sensitivity cases, "
             "not confidence intervals. Small +1/+2/+3 m increments are not more precise than the DEM's vertical accuracy."]
    (docs_dir() / "phase8_terrain_quality.md").write_text("\n".join(lines), encoding="utf-8")
    print(qc.to_string(index=False))
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
