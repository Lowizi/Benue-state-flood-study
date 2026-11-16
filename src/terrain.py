"""Phase 4 terrain, drainage and HAND preparation.

The source DEM remains untouched in its ZIP archives. A 90 m working grid is
used for reproducible state-scale screening; the source is nominally 30 m.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import numpy as np
import pyflwdir
import rasterio
from pyflwdir import dem as flw_dem
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import binary_erosion

from .config import ANALYSIS_CRS, cfg, docs_dir, interim_dir, processed_dir, raw_dir


NODATA = -9999.0


def _dem_members() -> list[tuple[Path, str]]:
    members: list[tuple[Path, str]] = []
    for archive in sorted(raw_dir("dem").glob("*.zip")):
        with ZipFile(archive) as zf:
            names = [
                name for name in zf.namelist()
                if "/DEM/" in name and name.endswith("_DEM.tif")
            ]
        if len(names) != 1:
            raise RuntimeError(f"Expected one DEM in {archive.name}; found {len(names)}")
        members.append((archive, names[0]))
    if not members:
        raise FileNotFoundError("No Copernicus DEM archives found")
    return members


def _grid(bounds: tuple[float, float, float, float], resolution: float):
    minx, miny, maxx, maxy = bounds
    left = math.floor(minx / resolution) * resolution
    bottom = math.floor(miny / resolution) * resolution
    right = math.ceil(maxx / resolution) * resolution
    top = math.ceil(maxy / resolution) * resolution
    width = int(round((right - left) / resolution))
    height = int(round((top - bottom) / resolution))
    return from_origin(left, top, resolution, resolution), width, height


def _profile(transform, width: int, height: int, dtype: str = "float32") -> dict:
    return {
        "driver": "GTiff",
        "width": width,
        "height": height,
        "count": 1,
        "dtype": dtype,
        "crs": ANALYSIS_CRS,
        "transform": transform,
        "nodata": NODATA if dtype.startswith("float") else 255,
        "compress": "deflate",
        "predictor": 3 if dtype.startswith("float") else 2,
        "tiled": True,
        "blockxsize": 256,
        "blockysize": 256,
        "BIGTIFF": "IF_SAFER",
    }


def _write(path: Path, data: np.ndarray, profile: dict, *, nodata=NODATA) -> None:
    p = profile.copy()
    p.update(dtype=str(data.dtype), nodata=nodata)
    if not str(data.dtype).startswith("float"):
        p["predictor"] = 2
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", **p) as dst:
        dst.write(data, 1)


def _mosaic_dem(context: gpd.GeoDataFrame, resolution: float):
    transform, width, height = _grid(tuple(context.total_bounds), resolution)
    destination = np.full((height, width), NODATA, dtype="float32")
    temporary = np.empty_like(destination)

    for archive, member in _dem_members():
        temporary.fill(NODATA)
        uri = f"zip://{archive.resolve().as_posix()}!{member}"
        with rasterio.open(uri) as src:
            reproject(
                source=rasterio.band(src, 1),
                destination=temporary,
                src_transform=src.transform,
                src_crs=src.crs,
                src_nodata=src.nodata,
                dst_transform=transform,
                dst_crs=ANALYSIS_CRS,
                dst_nodata=NODATA,
                resampling=Resampling.bilinear,
                init_dest_nodata=True,
            )
        valid = temporary != NODATA
        destination[valid] = temporary[valid]

    context_mask = rasterize(
        [(context.geometry.union_all(), 1)],
        out_shape=destination.shape,
        transform=transform,
        fill=0,
        dtype="uint8",
    ).astype(bool)
    destination[~context_mask] = NODATA
    return destination, transform


def _state_mask(state: gpd.GeoDataFrame, shape, transform) -> np.ndarray:
    return rasterize(
        [(state.geometry.union_all(), 1)],
        out_shape=shape,
        transform=transform,
        fill=0,
        dtype="uint8",
    ).astype(bool)


def main() -> int:
    resolution = float(cfg("terrain.analysis_resolution_m", 90))
    threshold = float(cfg("terrain.drainage_threshold_km2", 100))
    gpkg = processed_dir("study_area") / "benue_study_area.gpkg"
    state = gpd.read_file(gpkg, layer="state").to_crs(ANALYSIS_CRS)
    context = gpd.read_file(gpkg, layer="context_25km").to_crs(ANALYSIS_CRS)

    interim = interim_dir("terrain")
    processed = processed_dir("terrain")
    interim.mkdir(parents=True, exist_ok=True)
    processed.mkdir(parents=True, exist_ok=True)

    print(f"[terrain] mosaicking source DEM to {resolution:g} m working grid")
    dem, transform = _mosaic_dem(context, resolution)
    profile = _profile(transform, dem.shape[1], dem.shape[0])
    _write(interim / "dem_90m_context.tif", dem, profile)

    valid = dem != NODATA
    print(f"[terrain] conditioning {valid.sum():,} valid cells")
    filled, d8 = flw_dem.fill_depressions(
        dem, outlets="edge", nodata=NODATA, max_depth=-1.0
    )
    flw = pyflwdir.from_array(
        d8, ftype="d8", check_ftype=False, mask=valid,
        transform=transform, latlon=False,
    )
    upstream = flw.upstream_area(unit="km2").astype("float32")
    upstream[~valid] = NODATA
    drainage = (upstream >= threshold) & valid
    hand = flw.hand(drainage, filled).astype("float32")
    hand[(~valid) | (hand < 0)] = NODATA

    # Slope from the conditioned terrain; erode the valid mask by one cell so
    # the context edge cannot create false steep slopes.
    work = filled.astype("float32", copy=True)
    work[~valid] = np.nan
    dzdy, dzdx = np.gradient(work, resolution, resolution)
    slope = np.degrees(np.arctan(np.hypot(dzdx, dzdy))).astype("float32")
    slope[~binary_erosion(valid)] = NODATA

    state_mask = _state_mask(state, dem.shape, transform)
    arrays = {
        "elevation_90m.tif": dem.copy(),
        "elevation_conditioned_90m.tif": filled.astype("float32"),
        "slope_degrees_90m.tif": slope,
        "upstream_area_km2_90m.tif": upstream,
        "hand_90m.tif": hand,
    }
    for name, array in arrays.items():
        array[~state_mask] = NODATA
        _write(processed / name, array.astype("float32"), profile)

    drainage_state = (drainage & state_mask).astype("uint8")
    drainage_profile = profile.copy()
    drainage_profile.update(dtype="uint8", nodata=255, predictor=2)
    drainage_out = drainage_state.copy()
    drainage_out[~state_mask] = 255
    _write(
        processed / "drainage_network_90m.tif",
        drainage_out,
        drainage_profile,
        nodata=255,
    )

    state_hand = hand[(hand != NODATA) & state_mask]
    state_elev = dem[(dem != NODATA) & state_mask]
    state_slope = slope[(slope != NODATA) & state_mask]
    metadata = {
        "phase": 4,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "Copernicus DEM GLO-30 archives in data/raw/dem",
        "source_resolution_m_nominal": 30,
        "working_resolution_m": resolution,
        "analysis_crs": ANALYSIS_CRS,
        "drainage_threshold_km2": threshold,
        "drainage_threshold_basis": (
            "screening network; HydroRIVERS order-3 reaches have median upstream "
            "area about 259 km2 and minimum about 28 km2"
        ),
        "state_valid_cells": int(state_mask.sum()),
        "state_elevation_m_min": round(float(np.nanmin(state_elev)), 2),
        "state_elevation_m_median": round(float(np.nanmedian(state_elev)), 2),
        "state_elevation_m_max": round(float(np.nanmax(state_elev)), 2),
        "state_slope_deg_median": round(float(np.nanmedian(state_slope)), 3),
        "state_hand_median": round(float(np.nanmedian(state_hand)), 3),
        "raw_modified": False,
    }
    (processed / "metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    report = docs_dir() / "phase4_terrain.md"
    report.write_text(
        "\n".join([
            "# Phase 4 — Terrain and drainage",
            "",
            f"_Generated {metadata['generated_utc']}_",
            "",
            "## Method",
            "",
            "- Copernicus GLO-30 tiles were read directly from the raw ZIP archives.",
            f"- A **{resolution:g} m** UTM Zone 32N working grid was used for state-scale screening.",
            "- Depressions were filled with the Wang–Liu priority-flood method implemented by pyflwdir.",
            "- D8 flow directions and upstream area were derived from the conditioned DEM.",
            f"- Drainage cells were defined at upstream area ≥ **{threshold:g} km²**.",
            "- HAND is vertical height above the nearest downstream drainage cell along D8 flow paths.",
            "",
            "## Important interpretation",
            "",
            "These are terrain-screening derivatives, not observed flood depths. The 90 m working "
            "resolution and DEM vertical uncertainty limit interpretation of small level changes. "
            "The drainage threshold is tested at 50/100/200 km² in scenario sensitivity analysis.",
            "",
            "## Summary",
            "",
            f"- Elevation range: {metadata['state_elevation_m_min']:,.1f}–{metadata['state_elevation_m_max']:,.1f} m.",
            f"- Median elevation: {metadata['state_elevation_m_median']:,.1f} m.",
            f"- Median slope: {metadata['state_slope_deg_median']:,.2f}°.",
            f"- Median HAND: {metadata['state_hand_median']:,.2f} m.",
        ]),
        encoding="utf-8",
    )

    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
