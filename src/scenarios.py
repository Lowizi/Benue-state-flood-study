"""Phases 5-6: HAND-based river-rise scenarios and exposure summaries."""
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
from rasterio.mask import mask as rio_mask
from rasterio.warp import Resampling, reproject
from shapely.geometry import mapping

from .config import ANALYSIS_CRS, GEO_CRS, cfg, docs_dir, interim_dir, processed_dir, raw_dir


NODATA = -9999.0


def _write(path, array, profile, nodata=255):
    p = profile.copy()
    p.update(
        dtype=str(array.dtype), nodata=nodata, compress="deflate", tiled=True,
        blockxsize=256, blockysize=256, predictor=2,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", **p) as dst:
        dst.write(array, 1)


def _population_to_grid(state, profile, state_mask):
    source_path = raw_dir("exposure") / "nga_pop_2025_CN_100m_R2025A_v1.tif"
    population = np.zeros((profile["height"], profile["width"]), dtype="float32")
    with rasterio.open(source_path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=population,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src.nodata,
            dst_transform=profile["transform"],
            dst_crs=profile["crs"],
            dst_nodata=0.0,
            resampling=Resampling.sum,
            init_dest_nodata=True,
        )
        state_src = state.to_crs(src.crs).geometry.union_all()
        source_crop, _ = rio_mask(
            src, [mapping(state_src)], crop=True, filled=False, indexes=1
        )
        source_total = float(source_crop.compressed().sum())
    population[~state_mask] = 0.0
    population[~np.isfinite(population)] = 0.0
    return population, source_total


def _water_points(state):
    path = raw_dir("groundwater") / "Water_points_in_Nigeria_-8965908392333722789.gpkg"
    points = gpd.read_file(path)
    if points.crs is None:
        points = points.set_crs(GEO_CRS)
    points = points.to_crs(ANALYSIS_CRS)
    geom = state.geometry.union_all()
    return points[points.within(geom)].copy()


def _sample_mask(mask, points, transform) -> np.ndarray:
    if points.empty:
        return np.zeros(0, dtype=bool)
    xs = points.geometry.x.to_numpy()
    ys = points.geometry.y.to_numpy()
    rows, cols = rasterio.transform.rowcol(transform, xs, ys)
    rows = np.asarray(rows)
    cols = np.asarray(cols)
    inside = (
        (rows >= 0) & (rows < mask.shape[0]) &
        (cols >= 0) & (cols < mask.shape[1])
    )
    result = np.zeros(len(points), dtype=bool)
    result[inside] = mask[rows[inside], cols[inside]]
    return result


def main() -> int:
    rises = [float(v) for v in cfg("river_rise_scenarios_m", [1, 2, 3])]
    thresholds = [
        float(v) for v in cfg("terrain.drainage_sensitivity_km2", [50, 100, 200])
    ]
    main_threshold = float(cfg("terrain.drainage_threshold_km2", 100))

    gpkg = processed_dir("study_area") / "benue_study_area.gpkg"
    state = gpd.read_file(gpkg, layer="state").to_crs(ANALYSIS_CRS)
    lgas = gpd.read_file(gpkg, layer="lgas").to_crs(ANALYSIS_CRS)
    outdir = processed_dir("scenarios")
    outdir.mkdir(parents=True, exist_ok=True)

    # Rebuild the flow object on the context grid once, then test all three
    # drainage-network definitions without altering the DEM.
    with rasterio.open(interim_dir("terrain") / "dem_90m_context.tif") as src:
        dem = src.read(1)
        profile = src.profile.copy()
        transform = src.transform
        valid = dem != src.nodata
    print(f"[scenarios] rebuilding flow paths for {valid.sum():,} context cells")
    filled, d8 = flw_dem.fill_depressions(dem, outlets="edge", nodata=NODATA)
    flw = pyflwdir.from_array(
        d8, ftype="d8", check_ftype=False, mask=valid,
        transform=transform, latlon=False,
    )
    upstream = flw.upstream_area(unit="km2").astype("float32")
    state_mask = rasterize(
        [(state.geometry.union_all(), 1)], out_shape=dem.shape,
        transform=transform, fill=0, dtype="uint8",
    ).astype(bool)
    cell_area_km2 = abs(transform.a * transform.e) / 1_000_000
    state_area_grid = float(state_mask.sum() * cell_area_km2)

    print("[scenarios] projecting population counts to analysis grid")
    population, source_population = _population_to_grid(state, profile, state_mask)
    projected_population = float(population.sum())
    pop_profile = profile.copy()
    pop_profile.update(dtype="float32", nodata=0.0, predictor=3)
    with rasterio.open(outdir / "population_2025_90m.tif", "w", **pop_profile) as dst:
        dst.write(population, 1)

    points = _water_points(state)
    lgas = lgas.sort_values("lga_name").reset_index(drop=True)
    lga_codes = rasterize(
        [(geom, i + 1) for i, geom in enumerate(lgas.geometry)],
        out_shape=dem.shape, transform=transform, fill=0, dtype="int16",
    )
    points_lga = gpd.sjoin(
        points, lgas[["lga_name", "geometry"]], how="left", predicate="within"
    ) if not points.empty else points.assign(lga_name=pd.Series(dtype=str))

    summaries: list[dict] = []
    lga_rows: list[dict] = []
    sensitivity_rows: list[dict] = []
    main_hand = None

    for threshold in thresholds:
        print(f"[scenarios] HAND sensitivity: drainage ≥ {threshold:g} km²")
        drain = (upstream >= threshold) & valid
        hand = flw.hand(drain, filled).astype("float32")
        hand[(~valid) | (hand < 0)] = NODATA
        if threshold == main_threshold:
            main_hand = hand.copy()

        for rise in rises:
            inundated = state_mask & (hand != NODATA) & (hand <= rise)
            area = float(inundated.sum() * cell_area_km2)
            sensitivity_rows.append({
                "drainage_threshold_km2": threshold,
                "rise_m": rise,
                "footprint_km2": area,
                "state_pct": 100 * area / state_area_grid,
            })

            if threshold != main_threshold:
                continue

            out = np.full(dem.shape, 255, dtype="uint8")
            out[state_mask] = 0
            out[inundated] = 1
            suffix = f"{rise:g}".replace(".", "p")
            _write(outdir / f"river_rise_{suffix}m_90m.tif", out, profile, nodata=255)

            exposed_population = float(population[inundated].sum())
            point_hit = _sample_mask(inundated, points, transform)
            summaries.append({
                "rise_m": rise,
                "drainage_threshold_km2": main_threshold,
                "footprint_km2": area,
                "state_pct": 100 * area / state_area_grid,
                "population_2025": exposed_population,
                "water_points": int(point_hit.sum()),
            })

            for i, row in lgas.iterrows():
                code = i + 1
                zone = inundated & (lga_codes == code)
                in_lga_points = points_lga["lga_name"].eq(row["lga_name"]).to_numpy()
                lga_rows.append({
                    "rise_m": rise,
                    "lga_name": row["lga_name"],
                    "footprint_km2": float(zone.sum() * cell_area_km2),
                    "population_2025": float(population[zone].sum()),
                    "water_points": int((point_hit & in_lga_points).sum()),
                })

    if main_hand is None:
        raise RuntimeError("Main drainage threshold is absent from sensitivity list")

    # Save the context-consistent main HAND grid for animation and reproducibility.
    hand_state = main_hand.copy()
    hand_state[~state_mask] = NODATA
    hand_profile = profile.copy()
    hand_profile.update(dtype="float32", nodata=NODATA, predictor=3)
    with rasterio.open(outdir / "hand_main_90m.tif", "w", **hand_profile) as dst:
        dst.write(hand_state, 1)

    summary_df = pd.DataFrame(summaries)
    lga_df = pd.DataFrame(lga_rows)
    sensitivity_df = pd.DataFrame(sensitivity_rows)
    summary_df.to_csv(outdir / "scenario_summary.csv", index=False, encoding="utf-8-sig")
    lga_df.to_csv(outdir / "scenario_lga_summary.csv", index=False, encoding="utf-8-sig")
    sensitivity_df.to_csv(
        outdir / "scenario_sensitivity.csv", index=False, encoding="utf-8-sig"
    )

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    metadata = {
        "phases": [5, 6],
        "generated_utc": now,
        "method": "HAND <= river-rise scenario, connected along D8 flow paths",
        "working_resolution_m": abs(transform.a),
        "main_drainage_threshold_km2": main_threshold,
        "sensitivity_thresholds_km2": thresholds,
        "rise_scenarios_m": rises,
        "state_grid_area_km2": round(state_area_grid, 2),
        "population_source_sum": round(source_population),
        "population_projected_sum": round(projected_population),
        "population_reprojection_difference_pct": round(
            100 * (projected_population - source_population) / source_population, 3
        ),
        "water_points_in_state": int(len(points)),
        "raw_modified": False,
    }
    (outdir / "metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    lines = [
        "# Phases 5–6 — River-rise scenarios and exposure",
        "",
        f"_Generated {now}_",
        "",
        "## Interpretation",
        "",
        "The +1/+2/+3 m layers are deterministic HAND-based terrain screens. "
        "They are **not hydraulic simulations, forecasts or observed flood depths**. "
        "They assume a uniform level increment along drainage cells and do not model "
        "levees, bridges, channel capacity, timing or two-dimensional flow.",
        "",
        "## Main scenario results",
        "",
        "| Rise | Footprint (km²) | State (%) | Population (2025) | Water points |",
        "|---:|---:|---:|---:|---:|",
    ]
    for row in summaries:
        lines.append(
            f"| +{row['rise_m']:g} m | {row['footprint_km2']:,.1f} | "
            f"{row['state_pct']:.2f} | {row['population_2025']:,.0f} | "
            f"{row['water_points']:,} |"
        )
    lines += [
        "",
        "## Sensitivity",
        "",
        "Results are recomputed with 50, 100 and 200 km² drainage thresholds. "
        "This tests dependence on how much of the tributary network is assumed to rise. "
        "The 100 km² network is the main screening case; the full table is in "
        "`data/processed/scenarios/scenario_sensitivity.csv`.",
        "",
        "## Exposure caveat",
        "",
        "WorldPop is a modelled 2025 population surface and GRID3 water points are "
        "asset locations. Counts describe possible exposure within scenario footprints, "
        "not people actually flooded or damaged.",
    ]
    (docs_dir() / "phase5_6_scenarios_exposure.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )

    print(summary_df.to_string(index=False))
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
