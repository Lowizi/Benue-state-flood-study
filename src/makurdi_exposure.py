"""Makurdi-only ward exposure on the existing 90 m terrain/population grid.

GRID3 v4.0 carries legacy v1.0 Benue operational ward geometry. Derived wards
are clipped to the existing Makurdi LGA, with gaps and overlaps kept explicitly
unassigned. Source geometry and population observations are never invented.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import MergeAlg
from rasterio.features import rasterize
from rasterio.windows import from_bounds

from .config import ANALYSIS_CRS, cfg, docs_dir, processed_dir, raw_dir


def partition_ward_grid(scope, geometries, transform):
    """Assign unique cell-centre memberships; never resolve overlaps by order.

    Codes 1..N are wards, N+1 is a gap, N+2 is an overlap, and 0 is outside
    Makurdi. The LGA grid scope takes precedence over all source ward geometry.
    """
    nwards = len(geometries)
    shapes = [(geometry, 1) for geometry in geometries if not geometry.is_empty]
    coverage = rasterize(shapes, out_shape=scope.shape, transform=transform,
                         fill=0, dtype="uint16", merge_alg=MergeAlg.add)
    candidates = rasterize([(geometry, index + 1) for index, geometry in enumerate(geometries)
                            if not geometry.is_empty], out_shape=scope.shape, transform=transform,
                           fill=0, dtype="uint16")
    zones = np.zeros(scope.shape, dtype="uint16")
    unique = scope & (coverage == 1)
    zones[unique] = candidates[unique]
    zones[scope & (coverage == 0)] = nwards + 1
    zones[scope & (coverage > 1)] = nwards + 2
    return zones, coverage


def summarize_ward_levels(hand, population, zones, valid, nwards, levels):
    """Return per-zone cell counts and population, including both unknown zones."""
    if not (hand.shape == population.shape == zones.shape == valid.shape):
        raise ValueError("Ward exposure arrays are not congruent")
    if not np.isfinite(population).all() or (population < 0).any():
        raise ValueError("Ward counts require finite non-negative modelled population")
    result = {}
    for level in levels:
        wet = valid & (zones > 0) & (hand >= 0) & (hand <= level)
        counts = np.bincount(zones[wet], minlength=nwards + 3)
        residents = np.bincount(zones[wet], weights=population[wet], minlength=nwards + 3)
        if not np.isclose(residents.sum(), population[wet].sum(dtype="float64"), rtol=0, atol=1e-7):
            raise ValueError("Ward counts do not reconcile to the Makurdi total")
        result[float(level)] = {"cells": counts, "population": residents}
    return result


def main() -> int:
    source = raw_dir("admin") / "grid3_operational_wards_v4_makurdi.geojson"
    source_meta = json.loads(source.with_name("grid3_operational_wards_v4_makurdi_source.json").read_text(encoding="utf-8"))
    wards = gpd.read_file(source)
    if wards.crs is None:
        raise ValueError("Ward source CRS is missing")
    if not wards.state.eq("Benue").all() or not wards.lga.eq("Makurdi").all():
        raise ValueError("The ward source is not Makurdi-only")
    if wards.ward.isna().any() or not wards.ward.is_unique or not wards.OBJECTID.is_unique:
        raise ValueError("Ward names/identifiers are missing or duplicated")
    wards = wards.to_crs(ANALYSIS_CRS).sort_values("ward").reset_index(drop=True)
    lgas = gpd.read_file(processed_dir("study_area") / "benue_study_area.gpkg", layer="lgas")
    lgas = lgas.to_crs(ANALYSIS_CRS).sort_values("lga_name").reset_index(drop=True)
    makurdi_index = lgas.index[lgas.lga_name.eq("Makurdi")]
    if len(makurdi_index) != 1:
        raise ValueError("Expected exactly one existing Makurdi LGA")
    makurdi_index = int(makurdi_index[0])
    makurdi = lgas.geometry.iloc[makurdi_index]
    repaired = wards.geometry.make_valid()
    derived = wards.copy()
    derived["geometry"] = repaired.intersection(makurdi)
    if derived.is_empty.any() or not derived.is_valid.all():
        raise ValueError("Ward clipping produced empty/invalid geometry")
    if not derived.geom_type.isin(["Polygon", "MultiPolygon"]).all():
        raise ValueError("Ward clipping produced a non-polygon component")
    union = derived.geometry.union_all()
    gap = makurdi.difference(union)
    overlap_pairs = []
    for left in range(len(derived)):
        for right in range(left + 1, len(derived)):
            overlap = derived.geometry.iloc[left].intersection(derived.geometry.iloc[right])
            if overlap.area > 1e-6:
                overlap_pairs.append({"ward_left": derived.ward.iloc[left], "ward_right": derived.ward.iloc[right],
                                      "overlap_km2": overlap.area / 1e6})

    pop_path = processed_dir("scenarios") / "population_2025_90m.tif"
    hand_path = processed_dir("scenarios") / "hand_main_90m.tif"
    with rasterio.open(pop_path) as src:
        # Outward rounding guarantees the whole LGA is in the processing window.
        bounds_window = from_bounds(*makurdi.bounds, transform=src.transform)
        c0, r0 = int(np.floor(bounds_window.col_off)), int(np.floor(bounds_window.row_off))
        c1 = int(np.ceil(bounds_window.col_off + bounds_window.width))
        r1 = int(np.ceil(bounds_window.row_off + bounds_window.height))
        window = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
        population = src.read(1, window=window)
        transform = src.window_transform(window)
        profile = src.profile.copy()
        if str(src.crs) != ANALYSIS_CRS:
            raise ValueError("Ward grid must use the configured projected CRS")
    with rasterio.open(hand_path) as src:
        hand = src.read(1, window=window)
        if src.window_transform(window) != transform or hand.shape != population.shape or str(src.crs) != ANALYSIS_CRS:
            raise ValueError("Ward population/HAND grids are not congruent")
        valid = np.isfinite(hand) & (hand != src.nodata)
    lga_codes = rasterize([(geometry, index + 1) for index, geometry in enumerate(lgas.geometry)],
                          out_shape=hand.shape, transform=transform, fill=0, dtype="uint16")
    scope = lga_codes == makurdi_index + 1
    zones, coverage = partition_ward_grid(scope, derived.geometry.tolist(), transform)
    levels = [0.0] + [float(level) for level in cfg("river_rise_scenarios_m", [1, 2, 3])]
    summaries = summarize_ward_levels(hand, population, zones, valid, len(derived), levels)
    cell_area_km2 = abs(transform.a * transform.e) / 1e6
    all_population = np.bincount(zones[scope], weights=population[scope], minlength=len(derived) + 3)
    all_cells = np.bincount(zones[scope], minlength=len(derived) + 3)
    names = derived.ward.tolist() + ["Unassigned boundary gap", "Unassigned ward overlap"]
    categories = ["operational ward"] * len(derived) + ["boundary gap", "ward overlap"]
    identifiers = derived.OBJECTID.astype(int).tolist() + [None, None]
    rows, totals = [], []
    for level in levels:
        result = summaries[level]
        for code, (name, category, identifier) in enumerate(zip(names, categories, identifiers), start=1):
            rows.append({"rise_m": level, "scope_lga": "Makurdi", "ward_name": name, "category": category,
                         "source_objectid": identifier, "footprint_km2": float(result["cells"][code] * cell_area_km2),
                         "modelled_population_2025": float(result["population"][code]),
                         "population_2025_all_zone_cells": float(all_population[code]),
                         "grid_zone_area_km2": float(all_cells[code] * cell_area_km2)})
        totals.append({"rise_m": level, "scope_lga": "Makurdi",
                       "footprint_km2": float(result["cells"].sum() * cell_area_km2),
                       "modelled_population_2025": float(result["population"].sum()),
                       "unassigned_gap_population_2025": float(result["population"][-2]),
                       "unassigned_overlap_population_2025": float(result["population"][-1])})
    outdir = processed_dir("exposure")
    outdir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(outdir / "makurdi_ward_population_by_rise.csv", index=False)
    pd.DataFrame(totals).to_csv(outdir / "makurdi_population_by_rise.csv", index=False)
    pd.DataFrame(overlap_pairs, columns=["ward_left", "ward_right", "overlap_km2"]).to_csv(
        outdir / "makurdi_ward_overlap_review.csv", index=False)
    derived["clipped_area_km2"] = derived.area / 1e6
    derived.to_file(outdir / "makurdi_wards_clipped.gpkg", layer="wards", driver="GPKG")
    if not gap.is_empty:
        gpd.GeoDataFrame({"category": ["unassigned boundary gap"]}, geometry=[gap], crs=ANALYSIS_CRS).to_file(
            outdir / "makurdi_wards_clipped.gpkg", layer="unassigned_gaps", driver="GPKG")
    profile.update(height=zones.shape[0], width=zones.shape[1], transform=transform,
                   dtype="uint16", nodata=0, compress="deflate", predictor=2)
    with rasterio.open(outdir / "makurdi_ward_assignment_90m.tif", "w", **profile) as dst:
        dst.write(zones, 1)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    metadata = {"generated_utc": now, "scope": "Makurdi LGA only", "ward_count": len(derived),
                "ward_names": derived.ward.tolist(), "source": str(source.relative_to(raw_dir().parent.parent)),
                "source_url": source_meta["query_url"], "source_licence": source_meta["licence"],
                "source_limitation": source_meta["caveat"], "raw_modified": False,
                "geometry_invalid_before_repair": int((~wards.is_valid).sum()),
                "analysis_crs": ANALYSIS_CRS, "working_resolution_m": abs(transform.a),
                "makurdi_polygon_area_km2": float(makurdi.area / 1e6),
                "ward_union_clipped_area_km2": float(union.area / 1e6),
                "makurdi_uncovered_polygon_km2": float(gap.area / 1e6),
                "ward_source_outside_makurdi_km2": float(repaired.union_all().difference(makurdi).area / 1e6),
                "ward_polygon_overlap_pairs": len(overlap_pairs),
                "ward_sum_minus_union_km2": float(max(0, derived.area.sum() - union.area) / 1e6),
                "makurdi_grid_cells": int(scope.sum()), "unassigned_gap_cells": int((scope & (coverage == 0)).sum()),
                "unassigned_overlap_cells": int((scope & (coverage > 1)).sum()),
                "makurdi_invalid_hand_cells": int((scope & ~valid).sum()),
                "gap_population_2025_all_cells": float(all_population[-2]),
                "grid_assignment": "same cell-centre LGA scope as state summaries; uniquely covered ward cells only; gaps and overlaps explicitly unassigned",
                "zone_codes": {str(code): name for code, name in enumerate(names, start=1)},
                "zero_level": "zero-HAND terrain drainage reference, included in each higher scenario; not observed river extent",
                "totals_by_rise": totals, "counts_are_observed_affected_people": False}
    (outdir / "makurdi_ward_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    table = pd.DataFrame(rows)
    lines = ["# Makurdi ward exposure — terrain scenarios", "", f"_Generated {now}_", "",
             "## Scope and boundary checks", "",
             f"The official GRID3 v4.0 service supplies **{len(derived)} operational wards within Makurdi LGA**. "
             "The state ZIP omits Benue; an attribute-filtered GeoJSON service response is preserved unchanged. "
             "Benue retains legacy v1.0 geometry, despite the 2026 publication date. These are operational boundaries, "
             "not fully government-validated neighbourhood limits.", "",
             f"Clipped wards cover **{union.area / makurdi.area * 100:.3f}%** of the existing Makurdi polygon. "
             f"The uncovered polygon area is **{gap.area / 1e6:.4f} km²**; "
             f"{repaired.union_all().difference(makurdi).area / 1e6:.4f} km² of source ward geometry lies outside that LGA and is excluded. "
             f"There are **{len(overlap_pairs)} positive-area overlap pairs**. The 90 m LGA grid contains "
             f"**{metadata['unassigned_gap_cells']} gap cells** and **{metadata['unassigned_overlap_cells']} overlapping ward cells**. "
             "Neither is assigned to a neighbouring LGA or guessed ward.", "",
             "## Potentially exposed residents (modelled 2025)", "",
             "| Makurdi ward | Zero reference | +1 m | +2 m | +3 m |", "|---|---:|---:|---:|---:|"]
    for name in derived.ward:
        values = table[table.ward_name.eq(name)].set_index("rise_m").modelled_population_2025
        lines.append("| " + name + " | " + " | ".join(f"{values.loc[level]:,.0f}" for level in levels) + " |")
    lines += ["| **Makurdi total (including unassigned)** | " + " | ".join(
        f"**{row['modelled_population_2025']:,.0f}**" for row in totals) + " |", "",
              "Values are rounded scenario estimates, not observed people affected or census counts. "
              "Unassigned exposure is less than one modelled resident at every shown rise level; exact fractions "
              "remain in the CSV. A displayed zero does **not** mean a ward is flood-free. The total includes "
              "the zero-HAND reference, not just land added above it.", "",
              "The landscape window in the GIF includes the River Benue, tributary drainage and surrounding land, "
              "but its chart is strictly Makurdi-only. No chart value is allocated from neighbouring LGAs.", "",
              "## Reproducibility and source licence", "",
              "- `python -m src.fetch_makurdi_wards` — bounded, official API acquisition; raw response retained.",
              "- `python -m src.makurdi_exposure` — clipping, unique grid membership and exposure reconciliation.",
              "- `data/processed/exposure/makurdi_ward_population_by_rise.csv` — all wards and unassigned categories.",
              "- CIESIN, Columbia University (2026), GRID3 NGA – Operational Wards v4.0, "
              "https://doi.org/10.7916/3v3g-f998. Accessed 15 November 2026.",
              "- Ward data and derived ward components: **CC BY-SA 4.0**, "
              "https://creativecommons.org/licenses/by-sa/4.0/. Derived geometry is clipped; counts combine "
              "the ward scope with WorldPop 2025 and the project's terrain scenarios."]
    (docs_dir() / "makurdi_ward_exposure.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(pd.DataFrame(totals).to_string(index=False))
    print(f"Wards: {len(derived)}; clipped coverage: {union.area / makurdi.area * 100:.3f}%; "
          f"gap cells: {metadata['unassigned_gap_cells']}; overlapping cells: {metadata['unassigned_overlap_cells']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
