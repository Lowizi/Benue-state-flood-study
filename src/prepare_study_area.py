"""Prepare analysis-ready Benue State and LGA boundaries (Phase 2).

Raw boundary files are only read. Derived layers are written in the analysis
CRS (UTM Zone 32N) to ``data/processed/study_area``.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import geopandas as gpd
import pandas as pd

from .config import ANALYSIS_CRS, GEO_CRS, cfg, docs_dir, processed_dir, raw_dir


def _name_column(gdf: gpd.GeoDataFrame) -> str:
    return next((c for c in gdf.columns if "name" in c.lower()), gdf.columns[0])


def main() -> int:
    adm1_path = raw_dir("admin") / "geoboundaries_Nigeria_ADM1.geojson"
    adm2_path = raw_dir("admin") / "geoboundaries_Nigeria_ADM2.geojson"
    outdir = processed_dir("study_area")
    outdir.mkdir(parents=True, exist_ok=True)

    adm1 = gpd.read_file(adm1_path)
    adm2 = gpd.read_file(adm2_path)
    if adm1.crs is None:
        adm1 = adm1.set_crs(GEO_CRS)
    if adm2.crs is None:
        adm2 = adm2.set_crs(GEO_CRS)
    adm1 = adm1.to_crs(ANALYSIS_CRS)
    adm2 = adm2.to_crs(ANALYSIS_CRS)

    state_name = _name_column(adm1)
    lga_name = _name_column(adm2)
    benue = adm1[
        adm1[state_name].astype(str).str.fullmatch("Benue", case=False, na=False)
    ].copy()
    if len(benue) != 1:
        raise RuntimeError(f"Expected one Benue State feature; found {len(benue)}")
    benue = benue.rename(columns={state_name: "state_name"})
    state_geom = benue.geometry.union_all()

    # ADM2 has no parent-state field. A representative point within Benue is
    # unambiguous here and correctly returns the state's 23 LGAs, avoiding the
    # neighbouring polygons that merely touch the state boundary.
    lgas = adm2[adm2.representative_point().within(state_geom)].copy()
    lgas = lgas.rename(columns={lga_name: "lga_name"})
    if len(lgas) != 23:
        raise RuntimeError(f"Expected 23 Benue LGAs; found {len(lgas)}")

    buffer_km = float(cfg("study_area.buffer_km", 25))
    context = gpd.GeoDataFrame(
        {"name": [f"Benue State + {buffer_km:g} km context"],
         "buffer_km": [buffer_km]},
        geometry=[state_geom.buffer(buffer_km * 1000)],
        crs=ANALYSIS_CRS,
    )

    benue["area_km2"] = benue.area / 1_000_000
    lgas["area_km2"] = lgas.area / 1_000_000
    lgas = lgas.sort_values("lga_name").reset_index(drop=True)

    gpkg = outdir / "benue_study_area.gpkg"
    if gpkg.exists():
        gpkg.unlink()
    benue.to_file(gpkg, layer="state", driver="GPKG")
    lgas.to_file(gpkg, layer="lgas", driver="GPKG")
    context.to_file(gpkg, layer="context_25km", driver="GPKG")

    # Exchange copy for plotting and interoperability.
    benue.to_crs(GEO_CRS).to_file(outdir / "benue_state_wgs84.geojson", driver="GeoJSON")
    lgas[["lga_name", "area_km2", "geometry"]].to_crs(GEO_CRS).to_file(
        outdir / "benue_lgas_wgs84.geojson", driver="GeoJSON"
    )
    lgas[["lga_name", "area_km2"]].to_csv(
        outdir / "lga_areas.csv", index=False, encoding="utf-8-sig"
    )

    bounds_wgs84 = benue.to_crs(GEO_CRS).total_bounds.tolist()
    state_area = float(benue["area_km2"].iloc[0])
    metadata = {
        "phase": 2,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_adm1": str(adm1_path),
        "source_adm2": str(adm2_path),
        "analysis_crs": ANALYSIS_CRS,
        "state_area_km2": round(state_area, 2),
        "lga_count": int(len(lgas)),
        "context_buffer_km": buffer_km,
        "state_bounds_wgs84": [round(v, 6) for v in bounds_wgs84],
        "lga_selection": "ADM2 representative point within Benue State polygon",
        "raw_modified": False,
    }
    (outdir / "metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    report = docs_dir() / "phase2_study_area.md"
    report.write_text(
        "\n".join([
            "# Phase 2 — Study-area preparation",
            "",
            f"_Generated {metadata['generated_utc']}_",
            "",
            "## Result",
            "",
            f"- Benue State area in `{ANALYSIS_CRS}`: **{state_area:,.1f} km²**.",
            f"- Benue LGAs retained: **{len(lgas)}**.",
            f"- Analysis context: state boundary plus **{buffer_km:g} km** buffer.",
            f"- WGS84 bounds: `{', '.join(f'{v:.4f}' for v in bounds_wgs84)}`.",
            "- Raw source files were not changed.",
            "",
            "## LGA selection",
            "",
            "The ADM2 source has no parent-state field. LGAs were selected where "
            "their representative point falls within the Benue polygon. This "
            "returns the official set of 23 LGAs and excludes neighbouring LGAs "
            "that only touch the border.",
            "",
            "## Derived outputs",
            "",
            "- `data/processed/study_area/benue_study_area.gpkg` (state, LGAs, context buffer)",
            "- `data/processed/study_area/benue_state_wgs84.geojson`",
            "- `data/processed/study_area/benue_lgas_wgs84.geojson`",
            "- `data/processed/study_area/lga_areas.csv`",
        ]),
        encoding="utf-8",
    )

    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
