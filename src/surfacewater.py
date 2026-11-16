"""Legacy historical-water comparison and an unweighted terrain evidence screen.

JRC v1.3 is historical context, not a 2022 flood footprint. Its documented
provider defects are carried into the outputs; no validation accuracy is
calculated. Nine 30 m UTM samples per 90 m cell preserve small water fractions.
"""
from __future__ import annotations

import json
from contextlib import ExitStack
from datetime import datetime, timezone

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from rasterio.features import rasterize
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling
from rasterio.windows import Window

from .config import ANALYSIS_CRS, cfg, docs_dir, processed_dir, raw_dir
from .scenarios import _sample_mask, _water_points


JRC_REFERENCE = "https://global-surface-water.appspot.com/download"
JRC_CAVEAT = (
    "Legacy v1.3: provider reports occurrence inconsistencies after 2015 and "
    "seasonality overestimation during 2016-2021; corrected v1.5 is available. "
    "These products are provisional historical context, not event validation."
)


def count_subcells(mask: np.ndarray, ratio: int) -> np.ndarray:
    """Aggregate a boolean aligned subgrid, without majority-class replacement."""
    height, width = mask.shape
    if ratio < 1 or ratio * ratio > 254 or height % ratio or width % ratio:
        raise ValueError("Subgrid must align exactly and fit uint8 cell counts")
    return mask.reshape(height // ratio, ratio, width // ratio, ratio).sum(
        axis=(1, 3)).astype("uint8")


def evidence_classes(terrain, water_counts, valid_counts, state, total_subcells):
    """Non-ordinal combinations; incomplete absence-of-water stays unknown.

    0 neither; 1 terrain only; 2 historical water only; 3 both;
    4 incomplete water evidence outside terrain; 5 incomplete water in terrain.
    Historical-water presence can be asserted from a valid positive sample,
    but absence is not asserted when some subcells are unavailable.
    """
    arrays = [np.asarray(a) for a in (terrain, water_counts, valid_counts, state)]
    terrain, water_counts, valid_counts, state = arrays
    if any(a.shape != state.shape for a in arrays):
        raise ValueError("Evidence arrays must share the same grid")
    if ((water_counts < 0) | (water_counts > valid_counts) |
            (valid_counts > total_subcells) | (valid_counts < 0))[state].any():
        raise ValueError("Historical water counts are inconsistent with coverage")
    code = terrain.astype("uint8") + 2 * (water_counts > 0).astype("uint8")
    incomplete_absence = (valid_counts < total_subcells) & (water_counts == 0)
    code[incomplete_absence] = 4 + terrain[incomplete_absence].astype("uint8")
    code[~state] = 255
    return code


def _read_grid(path, profile):
    with rasterio.open(path) as src:
        if (src.transform != profile["transform"] or
                src.shape != (profile["height"], profile["width"]) or
                src.crs != profile["crs"]):
            raise ValueError(f"Grid is not congruent: {path.name}")
        return src.read()


def _mosaic_block(vrts, window, shape, maximum):
    fine = np.full(shape, 255, dtype="uint8")
    for vrt in vrts:
        tile = vrt.read(1, window=window)
        valid = tile != 255
        if (tile[valid] > maximum).any():
            raise ValueError("Unexpected JRC value; source review required")
        fine[valid] = tile[valid]
    return fine


def process_surfacewater(state, profile, masks):
    """Sample only the corrected northern-hemisphere tile selection."""
    outdir = processed_dir("surfacewater")
    outdir.mkdir(parents=True, exist_ok=True)
    resolution = float(cfg("surfacewater.subgrid_resolution_m", 30))
    ratio_float = abs(profile["transform"].a) / resolution
    ratio = int(round(ratio_float))
    if not np.isclose(ratio, ratio_float) or ratio * ratio > 254:
        raise ValueError("Historical-water subgrid must divide the analysis grid")
    thresholds = [int(t) for t in cfg("surfacewater.occurrence_thresholds_pct", [1, 50, 90])]
    if len(set(thresholds)) != len(thresholds) or any(t < 1 or t > 100 for t in thresholds):
        raise ValueError("Occurrence thresholds must be unique percentages in 1-100")
    paths = {
        product: sorted(raw_dir("surfacewater").glob(f"{product}_*10Nv1_3_2020.tif"))
        for product in ["occurrence", "seasonality"]
    }
    if any(len(items) != 2 for items in paths.values()):
        raise FileNotFoundError("Expected the two correct 10N tiles for each JRC product")
    bands = ["occurrence_valid"] + [f"occurrence_ge_{t}pct" for t in thresholds]
    bands += ["seasonality_valid", "seasonality_1_to_11_months", "seasonality_12_months"]
    band_index = {name: index for index, name in enumerate(bands)}
    fine_transform = profile["transform"] * Affine.scale(1 / ratio, 1 / ratio)
    count_profile = profile.copy()
    count_profile.update(count=len(bands), dtype="uint8", nodata=255, predictor=2)
    target = outdir / "jrc_v1_3_subcell_counts_90m_from_30m.tif"
    block = 128
    with ExitStack() as stack:
        vrts = {}
        for product, items in paths.items():
            vrts[product] = []
            for path in items:
                src = stack.enter_context(rasterio.open(path))
                if src.crs is None:
                    raise ValueError(f"JRC CRS is missing: {path.name}")
                vrts[product].append(stack.enter_context(WarpedVRT(
                    src, crs=ANALYSIS_CRS, transform=fine_transform,
                    width=profile["width"] * ratio, height=profile["height"] * ratio,
                    src_nodata=255, nodata=255, dtype="uint8",
                    resampling=Resampling.nearest, warp_mem_limit=128,
                )))
        dst = stack.enter_context(rasterio.open(target, "w", **count_profile))
        dst.update_tags(source="EC JRC/Google GSW v1.3", subgrid_resolution_m=resolution,
                        subcells_per_analysis_cell=ratio * ratio, raw_modified="false",
                        occurrence_period="1984-2020", seasonality_year="2020",
                        interpretation="historical context, not 2022 flood extent",
                        provider_caveat=JRC_CAVEAT)
        for band, name in enumerate(bands, 1):
            dst.set_band_description(band, name)
        for row in range(0, profile["height"], block):
            height = min(block, profile["height"] - row)
            for col in range(0, profile["width"], block):
                width = min(block, profile["width"] - col)
                local_state = state[row:row + height, col:col + width]
                window = Window(col, row, width, height)
                if not local_state.any():
                    dst.write(np.full((len(bands), height, width), 255, dtype="uint8"), window=window)
                    continue
                fine_window = Window(col * ratio, row * ratio, width * ratio, height * ratio)
                shape = (height * ratio, width * ratio)
                occurrence = _mosaic_block(vrts["occurrence"], fine_window, shape, 100)
                seasonality = _mosaic_block(vrts["seasonality"], fine_window, shape, 12)
                occurrence_valid = occurrence != 255
                seasonality_valid = seasonality != 255
                fine_masks = [occurrence_valid]
                fine_masks += [occurrence_valid & (occurrence >= t) for t in thresholds]
                fine_masks += [seasonality_valid, seasonality_valid & (seasonality >= 1) & (seasonality <= 11),
                               seasonality_valid & (seasonality == 12)]
                counts = np.stack([count_subcells(mask, ratio) for mask in fine_masks])
                counts[:, ~local_state] = 255
                dst.write(counts, window=window)
            if row % (block * 6) == 0:
                print(f"[historical water] row {row:,}/{profile['height']:,}")

    counts = _read_grid(target, profile)
    subcell_area = resolution ** 2 / 1e6
    cell_area = abs(profile["transform"].a * profile["transform"].e) / 1e6
    state_rows = []
    for name, index in band_index.items():
        state_rows.append({"evidence": name, "sampled_area_km2": float(counts[index, state].sum(dtype="int64") * subcell_area)})
    pd.DataFrame(state_rows).to_csv(outdir / "historical_water_state_summary.csv", index=False)
    rows = []
    water_bands = [name for name in bands if name not in {"occurrence_valid", "seasonality_valid"}]
    for rise, wet in masks.items():
        area = float(wet.sum() * cell_area)
        for name in water_bands:
            index = band_index[name]
            coverage_index = band_index["occurrence_valid" if name.startswith("occurrence") else "seasonality_valid"]
            overlap = float(counts[index, wet].sum(dtype="int64") * subcell_area)
            water_total = float(counts[index, state].sum(dtype="int64") * subcell_area)
            covered = float(counts[coverage_index, wet].sum(dtype="int64") * subcell_area)
            rows.append({"rise_m": rise, "evidence": name, "scenario_footprint_km2": area,
                         "historical_water_area_in_state_km2": water_total,
                         "historical_water_overlap_km2": overlap,
                         "overlap_pct_of_scenario_footprint": 100 * overlap / area,
                         "historical_water_captured_pct": 100 * overlap / water_total if water_total else np.nan,
                         "covered_scenario_area_km2": covered, "unavailable_scenario_area_km2": max(0., area - covered),
                         "interpretation": "historical overlap, not flood-validation accuracy"})
    overlap_table = pd.DataFrame(rows)
    overlap_table.to_csv(outdir / "scenario_historical_water_overlap.csv", index=False)
    meta = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": "EC JRC/Google GSW v1.3", "source_paths": {k: [str(p.name) for p in v] for k, v in paths.items()},
            "area_crs": ANALYSIS_CRS, "subgrid_resolution_m": resolution,
            "subcells_per_analysis_cell": ratio * ratio, "band_indices_1based": {k: i + 1 for k, i in band_index.items()},
            "occurrence_period": "1984-2020", "seasonality_year": 2020,
            "raw_modified": False, "provider_caveat": JRC_CAVEAT, "reference": JRC_REFERENCE,
            "occurrence_unavailable_state_km2": float(state.sum() * cell_area - counts[0, state].sum(dtype="int64") * subcell_area),
            "seasonality_unavailable_state_km2": float(state.sum() * cell_area - counts[band_index['seasonality_valid'], state].sum(dtype="int64") * subcell_area),
            "not_event_validation": True, "zero_level": "zero-HAND reference, not observed river extent"}
    (outdir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return counts, band_index, meta, overlap_table


def process_evidence(state, profile, masks, counts, bands, water_meta):
    """Retain disagreement instead of hiding it inside a weighted score."""
    outdir = processed_dir("hazard")
    outdir.mkdir(parents=True, exist_ok=True)
    rises = [float(v) for v in cfg("river_rise_scenarios_m", [1, 2, 3])]
    main_rise = max(rises)
    main_threshold = int(cfg("hazard_evidence.main_occurrence_threshold_pct", 1))
    thresholds = [int(t) for t in cfg("surfacewater.occurrence_thresholds_pct", [1, 50, 90])]
    if main_threshold not in thresholds:
        raise ValueError("Main historical-water threshold is absent from sensitivity cases")
    total_subcells = water_meta["subcells_per_analysis_cell"]
    valid_counts = counts[bands["occurrence_valid"]]
    population = _read_grid(processed_dir("scenarios") / "population_2025_90m.tif", profile)[0]
    cell_area = abs(profile["transform"].a * profile["transform"].e) / 1e6
    labels = {
        0: "Outside terrain screen; no historical water detected",
        1: "Terrain screen only; no historical water detected",
        2: "Historical water only; outside terrain screen",
        3: "Terrain screen and historical water",
        4: "Outside terrain screen; historical water incomplete",
        5: "Terrain screen; historical water incomplete",
    }
    sensitivity = []
    main_code = None
    for rise in rises:
        for threshold in thresholds:
            code = evidence_classes(masks[rise], counts[bands[f"occurrence_ge_{threshold}pct"]], valid_counts, state, total_subcells)
            if rise == main_rise and threshold == main_threshold:
                main_code = code
            for value, label in labels.items():
                zone = state & (code == value)
                sensitivity.append({"terrain_rise_m": rise, "occurrence_threshold_pct": threshold,
                                    "evidence_code": value, "evidence_class": label,
                                    "grid_area_km2": float(zone.sum() * cell_area),
                                    "population_2025": float(population[zone].sum(dtype="float64"))})
    if main_code is None:
        raise ValueError("Main evidence combination is missing")
    sensitivity = pd.DataFrame(sensitivity)
    sensitivity.to_csv(outdir / "evidence_sensitivity.csv", index=False)
    main = sensitivity[(sensitivity.terrain_rise_m == main_rise) &
                       (sensitivity.occurrence_threshold_pct == main_threshold)].copy()
    study = processed_dir("study_area") / "benue_study_area.gpkg"
    state_polygon = gpd.read_file(study, layer="state").to_crs(ANALYSIS_CRS)
    lgas = gpd.read_file(study, layer="lgas").to_crs(ANALYSIS_CRS).sort_values("lga_name").reset_index(drop=True)
    lga_codes = rasterize([(geom, i + 1) for i, geom in enumerate(lgas.geometry)],
                          out_shape=state.shape, transform=profile["transform"], fill=0, dtype="int16")
    names = ["Unassigned boundary sliver"] + lgas.lga_name.tolist()
    points = _water_points(state_polygon)
    main["water_points"] = [int(_sample_mask(main_code == code, points, profile["transform"]).sum()) for code in main.evidence_code]
    main.to_csv(outdir / "evidence_state_summary.csv", index=False)
    lga_rows = []
    for code, label in labels.items():
        zone = state & (main_code == code)
        sizes = np.bincount(lga_codes[zone], minlength=len(names))
        residents = np.bincount(lga_codes[zone], weights=population[zone], minlength=len(names))
        for li, name in enumerate(names):
            lga_rows.append({"lga_name": name, "evidence_code": code, "evidence_class": label,
                             "grid_area_km2": float(sizes[li] * cell_area), "population_2025": float(residents[li])})
    pd.DataFrame(lga_rows).to_csv(outdir / "evidence_lga_summary.csv", index=False)
    if not np.isclose(main.grid_area_km2.sum(), state.sum() * cell_area):
        raise ValueError("Evidence classes must partition the state grid")
    if not np.isclose(main.population_2025.sum(), population[state].sum(dtype="float64")):
        raise ValueError("Evidence population totals do not conserve the state total")
    out_profile = profile.copy()
    out_profile.update(dtype="uint8", nodata=255, predictor=2)
    with rasterio.open(outdir / "terrain_historical_water_evidence_90m.tif", "w", **out_profile) as dst:
        dst.write(main_code, 1)
        dst.update_tags(interpretation="unweighted evidence combinations, not ordinal hazard classes",
                        terrain_rise_m=main_rise, occurrence_threshold_pct=main_threshold,
                        historical_water_presence="at least one valid 30 m sample in a 90 m cell",
                        provider_caveat=JRC_CAVEAT, raw_modified="false")
    meta = {"phase": 7, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "method": "unweighted evidence combinations; not an ordinal hazard index",
            "terrain_rise_m": main_rise, "occurrence_threshold_pct": main_threshold,
            "water_presence": "at least one qualifying 30 m UTM sample per 90 m cell",
            "class_areas": "whole 90 m cells, not fractional historical-water area",
            "classes": labels, "water_provider_caveat": JRC_CAVEAT,
            "rainfall": "separate native-grid hydroclimate context; not resampled into a 90 m score",
            "area_crs": ANALYSIS_CRS, "raw_modified": False,
            "safe_zone_claims": False, "flood_probability_claims": False}
    (outdir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return main, meta


def main() -> int:
    scenario_dir = processed_dir("scenarios")
    with rasterio.open(scenario_dir / "hand_main_90m.tif") as src:
        profile = src.profile.copy()
        hand = src.read(1)
        state = hand != src.nodata
    rises = [float(v) for v in cfg("river_rise_scenarios_m", [1, 2, 3])]
    masks = {0.: state & (hand == 0)}
    for rise in rises:
        suffix = f"{rise:g}".replace(".", "p")
        masks[rise] = _read_grid(scenario_dir / f"river_rise_{suffix}m_90m.tif", profile)[0] == 1
        if not np.array_equal(masks[rise], state & (hand >= 0) & (hand <= rise)):
            raise ValueError("Scenario mask is not the documented HAND terrain screen")
    counts, bands, water_meta, overlap = process_surfacewater(state, profile, masks)
    evidence, evidence_meta = process_evidence(state, profile, masks, counts, bands, water_meta)
    lines = ["# Phases 7–8 — Terrain and historical-water evidence", "",
             f"_Generated {water_meta['generated_utc']}_", "", "## Historical-water method", "",
             "The corrected **10N** tile selection is used. The earlier 0N tiles are preserved but excluded. "
             "JRC v1.3 occurrence describes 1984–2020; its seasonality layer describes 2020, not 2022. "
             "Nearest-neighbour sampling on a 30 m UTM Zone 32N subgrid gives nine samples per 90 m scenario cell. "
             "Historical-water overlap uses these fractions, not a majority-class water mask.", "",
             f"**Provider caveat:** {JRC_CAVEAT}", "", "## Scenario overlap", "",
             "These are historical overlap statistics, **not validation accuracy**. A terrain footprint includes "
             "river-reference terrain and potentially wet ground; historical permanent water is not newly inundated land.", "",
             "| Terrain level | ≥1% occurrence overlap (km²) | ≥50% overlap (km²) | ≥90% overlap (km²) |",
             "|---|---:|---:|---:|"]
    for rise in [0.] + rises:
        values = overlap[overlap.rise_m == rise].set_index("evidence")
        entries = [f"{values.loc[f'occurrence_ge_{t}pct', 'historical_water_overlap_km2']:,.2f}" for t in [1, 50, 90]]
        lines.append(f"| {'Zero-HAND reference' if rise == 0 else f'+{rise:g} m'} | " + " | ".join(entries) + " |")
    lines += ["", "## Transparent evidence screen", "",
              f"The main combination is the +{evidence_meta['terrain_rise_m']:g} m terrain screen and "
              f"≥{evidence_meta['occurrence_threshold_pct']}% historical occurrence in at least one 30 m sample. "
              "The six codes retain agreement, disagreement and incomplete historical-water coverage. "
              "They are **not ranked high/medium/low hazard classes**. Areas below describe whole screening grid cells, "
              "not the fractional area of historical water. Rainfall remains separate native-resolution context: "
              "a coarse rainfall cell is not transformed into precise 90 m flood likelihood.", "",
              "| Evidence combination | Grid area (km²) | Modelled 2025 population | GRID3 points |",
              "|---|---:|---:|---:|"]
    for row in evidence.itertuples():
        lines.append(f"| {row.evidence_class} | {row.grid_area_km2:,.2f} | {row.population_2025:,.0f} | {row.water_points} |")
    lines += ["", "## Sensitivity and interpretation", "",
              "The evidence table tests all configured +1/+2/+3 m levels against 1/50/90% occurrence thresholds. "
              "These are screening choices, not flood-frequency thresholds or confidence intervals. "
              "Terrain-only locations are candidates for checking, not confirmed floods. Historical-water-only "
              "locations flag disagreement with this terrain/drainage definition. Neither indicator being present "
              "does not prove safety: pluvial, flash and urban drainage flooding are not resolved by this screen.", "",
              "Data tables and labelled GIS rasters are in `data/processed/surfacewater/` and `data/processed/hazard/`. "
              "No additional presentation map is generated.", "", "## Reference", "", f"- {JRC_REFERENCE}"]
    (docs_dir() / "phase7_8_water_evidence.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(evidence.to_string(index=False))
    print(json.dumps(water_meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
