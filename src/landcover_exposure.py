"""Phase 6 land-cover exposure, preserving minority classes within 90 m cells.

LCM-10 codes come from the embedded product legend, NOT the similar-looking
ESA WorldCover legend. A 10 m UTM subgrid is sampled with nearest-neighbour
resampling; 81 subcells are counted per 90 m scenario cell. Areas therefore
sum exactly to the tested scenario grid, without majority-class aggregation.
"""
from __future__ import annotations

import json
import re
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


def subcell_counts(classes: np.ndarray, code: int, ratio: int) -> np.ndarray:
    height, width = classes.shape
    if height % ratio or width % ratio:
        raise ValueError("Subgrid block is not aligned with the scenario grid")
    return (classes == code).reshape(height // ratio, ratio, width // ratio, ratio).sum(
        axis=(1, 3)).astype("uint8")


def product_legend(paths):
    legends = []
    for path in paths:
        with rasterio.open(path) as src:
            legend = {int(code): name.strip() for code, name in re.findall(
                r"^(\d+)\s*-\s*(.+)$", src.tags().get("legend", ""), flags=re.M)}
        if not legend:
            raise ValueError(f"Missing embedded land-cover legend in {path.name}")
        legends.append(legend)
    if any(legend != legends[0] for legend in legends[1:]):
        raise ValueError("Land-cover tiles have inconsistent legends")
    legend = legends[0].copy()
    legend[255] = "No data"
    if legend.get(90) != "Built-up" or legend.get(100) != "Permanent water bodies":
        raise ValueError("Unexpected LCM-10 class definitions")
    return legend


def main() -> int:
    paths = sorted(raw_dir("landcover").glob("LCFM_LCM-10_*_MAP.tif"))
    if not paths:
        raise FileNotFoundError("No LCM-10 map tiles found")
    legend = product_legend(paths)
    codes = sorted(legend)
    outdir = processed_dir("exposure")
    outdir.mkdir(parents=True, exist_ok=True)
    scenario_dir = processed_dir("scenarios")
    with rasterio.open(scenario_dir / "hand_main_90m.tif") as src:
        profile = src.profile.copy()
        state = src.read(1) != src.nodata
    resolution = float(cfg("landcover_exposure.subgrid_resolution_m", 10))
    ratio_float = abs(profile["transform"].a) / resolution
    ratio = int(round(ratio_float))
    if ratio != ratio_float or ratio * ratio > 254:
        raise ValueError("Land-cover subgrid must divide the scenario resolution exactly")
    subcell_area_km2 = resolution ** 2 / 1e6
    lgas = gpd.read_file(processed_dir("study_area") / "benue_study_area.gpkg", layer="lgas").to_crs(ANALYSIS_CRS)
    lgas = lgas.sort_values("lga_name").reset_index(drop=True)
    lga_codes = rasterize([(geom, i + 1) for i, geom in enumerate(lgas.geometry)],
                          out_shape=state.shape, transform=profile["transform"], fill=0, dtype="int16")
    lga_names = ["Unassigned boundary sliver"] + lgas.lga_name.tolist()
    rises = [float(v) for v in cfg("river_rise_scenarios_m", [1, 2, 3])]
    masks = []
    for rise in rises:
        suffix = f"{rise:g}".replace(".", "p")
        with rasterio.open(scenario_dir / f"river_rise_{suffix}m_90m.tif") as src:
            if src.transform != profile["transform"] or src.shape != state.shape:
                raise ValueError("Scenario grids are not congruent")
            masks.append(src.read(1) == 1)
    totals = np.zeros((len(rises), len(codes)), dtype="int64")
    by_lga = np.zeros((len(rises), len(codes), len(lga_names)), dtype="int64")
    state_totals = np.zeros(len(codes), dtype="int64")
    count_path = outdir / "landcover_class_counts_90m_from_10m.tif"
    count_profile = profile.copy()
    count_profile.update(dtype="uint8", count=len(codes), nodata=None, predictor=2, compress="deflate")
    fine_transform = profile["transform"] * Affine.scale(1 / ratio, 1 / ratio)
    block = 128
    done = 0
    with ExitStack() as stack:
        vrts = []
        for path in paths:
            src = stack.enter_context(rasterio.open(path))
            vrts.append(stack.enter_context(WarpedVRT(
                src, crs=ANALYSIS_CRS, transform=fine_transform,
                width=profile["width"] * ratio, height=profile["height"] * ratio,
                resampling=Resampling.nearest, nodata=255, dtype="uint8", warp_mem_limit=128,
            )))
        dst = stack.enter_context(rasterio.open(count_path, "w", **count_profile))
        dst.update_tags(source="Copernicus LCM-10 v100, 2020", area_crs=ANALYSIS_CRS,
                        subgrid_resolution_m=resolution, subcells_per_scenario_cell=ratio * ratio,
                        raw_modified="false", interpretation="class counts, not a dominant-class map")
        for band, code in enumerate(codes, 1):
            dst.set_band_description(band, f"{code}: {legend[code]}")
            dst.update_tags(band, class_code=code, class_name=legend[code])
        for row in range(0, profile["height"], block):
            height = min(block, profile["height"] - row)
            for col in range(0, profile["width"], block):
                width = min(block, profile["width"] - col)
                state_block = state[row:row + height, col:col + width]
                window = Window(col, row, width, height)
                if not state_block.any():
                    dst.write(np.zeros((len(codes), height, width), dtype="uint8"), window=window)
                    continue
                fine_window = Window(col * ratio, row * ratio, width * ratio, height * ratio)
                fine = np.full((height * ratio, width * ratio), 255, dtype="uint8")
                for vrt in vrts:
                    tile = vrt.read(1, window=fine_window)
                    valid = tile != 255
                    fine[valid] = tile[valid]
                unknown = np.setdiff1d(np.unique(fine), codes)
                if len(unknown):
                    raise ValueError(f"Unknown LCM-10 codes: {unknown.tolist()}")
                counts = np.stack([subcell_counts(fine, code, ratio) for code in codes])
                if not np.all(counts[:, state_block].sum(axis=0) == ratio * ratio):
                    raise ValueError("Class counts do not cover all subcells")
                counts[:, ~state_block] = 0
                dst.write(counts, window=window)
                zones = lga_codes[row:row + height, col:col + width]
                state_totals += counts.sum(axis=(1, 2), dtype="int64")
                for si, mask in enumerate(masks):
                    wet = mask[row:row + height, col:col + width]
                    totals[si] += counts[:, wet].sum(axis=1, dtype="int64")
                    for ci in range(len(codes)):
                        by_lga[si, ci] += np.bincount(zones[wet], weights=counts[ci, wet],
                                                     minlength=len(lga_names)).astype("int64")
                done += 1
            if row % (block * 6) == 0:
                print(f"[land cover] row {row:,}/{profile['height']:,}; {done} nonempty blocks")
    rows, lga_rows = [], []
    for si, rise in enumerate(rises):
        expected_subcells = int(masks[si].sum()) * ratio * ratio
        if int(totals[si].sum()) != expected_subcells:
            raise ValueError("Land-cover exposure does not sum to the scenario footprint")
        for ci, code in enumerate(codes):
            area = float(totals[si, ci] * subcell_area_km2)
            rows.append({"rise_m": rise, "landcover_year": 2020, "class_code": code,
                         "class_name": legend[code], "area_km2": area,
                         "footprint_pct": 100 * totals[si, ci] / expected_subcells})
            for li, name in enumerate(lga_names):
                lga_rows.append({"rise_m": rise, "lga_name": name, "class_code": code,
                                 "class_name": legend[code], "area_km2": float(by_lga[si, ci, li] * subcell_area_km2)})
    summary = pd.DataFrame(rows)
    summary.to_csv(outdir / "landcover_scenario_summary.csv", index=False)
    pd.DataFrame(lga_rows).to_csv(outdir / "landcover_scenario_lga.csv", index=False)
    pd.DataFrame({"class_code": codes, "class_name": [legend[c] for c in codes],
                  "state_area_km2": state_totals * subcell_area_km2}).to_csv(outdir / "landcover_state_summary.csv", index=False)
    meta = {"phase": 6, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": "Copernicus LCM-10 v100", "landcover_year": 2020, "subgrid_m": resolution,
            "analysis_grid_m": abs(profile["transform"].a), "area_crs": ANALYSIS_CRS,
            "resampling": "nearest at 10 m, class counts aggregated into 90 m cells",
            "legend_source": "embedded raster metadata", "raw_modified": False,
            "scenario_area_checks_passed": True,
            "missing_landcover_in_state_km2": float(state_totals[codes.index(255)] * subcell_area_km2)}
    (outdir / "landcover_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    lines = ["# Phase 6 — Land-cover exposure", "", f"_Generated {meta['generated_utc']}_", "",
             "## Method", "", "The 2020 LCM-10 map is nearest-neighbour sampled on a 10 m UTM Zone 32N subgrid, "
             "with 81 subcells counted inside each 90 m scenario cell. This preserves small built-up, water and wetland "
             "fractions that a majority-class 90 m raster would discard. Raw source tiles remain unchanged.", "",
             "The embedded LCM-10 legend is used: **90 = built-up and 100 = permanent water bodies**. These codes "
             "must not be confused with ESA WorldCover codes.", "", "## Selected exposed classes", "",
             "| Scenario | Cropland (km²) | Built-up (km²) | Wetland (km²) | Permanent water (km²) |", "|---|---:|---:|---:|---:|"]
    for rise in rises:
        group = summary[summary.rise_m == rise].set_index("class_code")
        lines.append(f"| +{rise:g} m | {group.loc[40, 'area_km2']:,.2f} | {group.loc[90, 'area_km2']:,.2f} | "
                     f"{group.loc[50, 'area_km2']:,.2f} | {group.loc[100, 'area_km2']:,.2f} |")
    lines += ["", "## Interpretation", "", "Areas describe 2020 land-cover classes inside year-independent terrain "
              "scenario footprints. They are not documented crop losses, flooded buildings, or a 2022 event footprint. "
              "Permanent-water areas are reported separately; the total footprint must not be called newly inundated land.", "",
              "No-data and unclassifiable subcells are explicit categories. Full class tables and LGA tables are in "
              "`data/processed/exposure/`. Class areas sum exactly to each scenario's 90 m grid area."]
    (docs_dir() / "phase6_landcover.md").write_text("\n".join(lines), encoding="utf-8")
    print(summary[summary.class_code.isin([40, 50, 90, 100, 254, 255])].to_string(index=False))
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
