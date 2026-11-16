"""Phase 1 data audit.

Scans ``data/raw/`` (including files inside ZIP archives), inventories every
vector/raster/tabular dataset it can open, checks schemas for the fields the
research questions need, and - when a Benue boundary is available - counts
records intersecting the study area.

Outputs (written by ``generate_audit``):
  * docs/data_catalogue.csv   - one row per dataset/file
  * docs/data_audit.md        - human-readable report + gap analysis
  * outputs/maps/00_data_coverage.png - initial coverage map

Rules honoured here (brief §6 and §10):
  * nothing is invented; unreadable files are recorded as such;
  * raw data is only ever read, never modified;
  * missingness is reported per key field, not silently filled;
  * access mode is recorded for every dataset (§4).
"""
from __future__ import annotations

import io
import json
import os
import re
import zipfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from .config import (
    ANALYSIS_CRS,
    BENUE_BBOX,
    GEO_CRS,
    PROJECT_ROOT,
    cfg,
    docs_dir,
    outputs_dir,
    raw_dir,
)

# --------------------------------------------------------------------------- #
# Field detection patterns (research-question driven, §11 items 8-9)
# --------------------------------------------------------------------------- #
FIELD_PATTERNS: dict[str, re.Pattern] = {
    "coordinate_lon": re.compile(
        r"^(lon|lng|long|longitude|x_coord|x|west|easting|utm_e|easting_m)$", re.I),
    "coordinate_lat": re.compile(
        r"^(lat|latitude|y_coord|y|north|northing|utm_n|northing_m)$", re.I),
    "water_level": re.compile(
        r"(water.?level|static.?level|wl_depth|depth.?to.?water|hydraulic.?head"
        r"|groundwater.?level|swl|dynamic.?level)", re.I),
    "well_depth": re.compile(r"(depth|borehole.?depth|well.?depth|total.?depth)", re.I),
    "elevation": re.compile(r"(elev|altitude|asl|above.?sea|ground.?elev|masl)", re.I),
    "date": re.compile(r"(date|year|month|sample.?date|measur|survey|observed|time)", re.I),
    "chemistry": re.compile(
        r"^(ph|ec|conduct|tds|turbid|hardness|cl|f|no3|so4|nh4|na|k|ca|mg|hco3"
        r"|fe|mn|as|pb|cd|cr|hg|zn|cu|ni|coliform|bacteria|colour|taste"
        r"|analyte|contaminant|metal|ion|result|conc|value|mg_l|ppm|ug_l)$", re.I),
    "water_type": re.compile(
        r"(water_?typ|water_?type|water.?point.?type|^type$|^kind$"
        r"|src.?type|feature.?type)", re.I),
    "status": re.compile(r"(status|active|function|abandon|operat|condition)", re.I),
    "commodity": re.compile(
        r"(commodity|commod|mineral|litholog|rock|material|crop|product)", re.I),
    "name": re.compile(r"(name|site|id|uid|point|well_id|bhid|title)", re.I),
}

# Sidecar files that must travel with a shapefile (§11 item 4: files inside
# archives must be discoverable; a .shp without .shx is unreadable).
SHAPEFILE_SIDECARS = {".shx", ".prj", ".cpg", ".sbn", ".sbx", ".qmd", ".qpj",
                      ".fix", ".xml", ".shp.xml"}

# Theme guesses for data/raw subfolders (access-mode routing §4)
THEME_ACCESS = {
    "admin": ("DIRECT_DOWNLOAD", "Administrative boundary"),
    "groundwater": ("PORTAL_MANUAL", "Groundwater points/levels"),
    "mining": ("PORTAL_MANUAL", "Mining/quarry records"),
    "water_quality": ("DATA_REQUEST", "Laboratory water chemistry"),
    "hydrology": ("DIRECT_DOWNLOAD", "Drainage/hydrography"),
    "dem": ("HDA", "Elevation"),
    "landcover": ("HDA", "Land cover"),
    "chirps": ("DIRECT_DOWNLOAD", "Rainfall"),
    "wapor": ("API", "Rainfall/ET (WaPOR)"),
    "soils": ("API", "Soil properties"),
    "geology": ("DIRECT_DOWNLOAD", "Geology/hydrogeology"),
    "sentinel": ("HDA", "Optical/radar imagery"),
    "osm": ("API", "Supplementary OSM features"),
}


@dataclass
class FileRecord:
    """One row of the data catalogue."""
    dataset: str = ""
    provider: str = ""
    theme: str = ""
    access_mode: str = ""
    path: str = ""
    format: str = ""
    inside_archive: str = ""
    layer: str = ""
    geometry_type: str = ""
    crs: str = ""
    n_features: str = ""
    n_records: str = ""
    extent: str = ""
    fields: str = ""
    key_fields_found: str = ""
    missingness_key_fields: str = ""
    date_range: str = ""
    resolution_or_scale: str = ""
    bbox_intersect_benue: str = ""
    n_intersect_benue: str = ""
    licence: str = ""
    download_date: str = ""
    evidence_type: str = ""
    limitations: str = ""
    notes: str = ""


# --------------------------------------------------------------------------- #
# Discovery
# --------------------------------------------------------------------------- #
VECTOR_EXT = {".shp", ".geojson", ".json", ".gpkg", ".gml", ".kml", ".csv",
              ".geojsonl", ".fgb", ".tab"}
RASTER_EXT = {".tif", ".tiff", ".nc", ".img", ".asc", ".vrt", ".grd"}
TABLE_EXT = {".xlsx", ".xls", ".xlsb", ".parquet", ".feather", ".dbf"}
ARCHIVE_EXT = {".zip", ".gz", ".tar"}


def discover_files(root: Path | None = None) -> list[tuple[Path, str]]:
    """Return (path, inside_archive) for every candidate data file.

    Files inside ZIP archives are listed too (§11 item 4) without extracting
    over the originals; temporary extraction happens only into memory or
    ``data/interim/`` when the content must be inspected.
    """
    root = root or raw_dir()
    found: list[tuple[Path, str]] = []
    if not root.exists():
        return found
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if p.name.startswith("~$") or p.name.startswith("."):
            continue
        ext = p.suffix.lower()
        if ext in ARCHIVE_EXT:
            found.append((p, ""))
            try:
                with zipfile.ZipFile(p) as zf:
                    for info in zf.infolist():
                        if info.is_dir():
                            continue
                        inner_ext = Path(info.filename).suffix.lower()
                        if (inner_ext in VECTOR_EXT | RASTER_EXT | TABLE_EXT
                                or inner_ext == ".xml" or inner_ext == ".prj"):
                            # synthetic path for nested inspection
                            fake = Path(str(p) + "!" + info.filename)
                            found.append((fake, str(p.relative_to(PROJECT_ROOT))))
            except zipfile.BadZipFile:
                continue
        elif ext in VECTOR_EXT | RASTER_EXT | TABLE_EXT:
            found.append((p, ""))
    return found


def _theme_of(path: Path) -> str:
    try:
        rel = path.relative_to(raw_dir())
        return rel.parts[0] if len(rel.parts) > 1 else ""
    except ValueError:
        return ""


# --------------------------------------------------------------------------- #
# Inspection helpers
# --------------------------------------------------------------------------- #
def _benue_geometry():
    """Load Benue boundary if a boundary file exists (admin theme)."""
    import geopandas as gpd

    admin = raw_dir("admin")
    if not admin.exists():
        return None, None
    for p in sorted(admin.glob("*")):
        if p.suffix.lower() in {".geojson", ".json", ".gpkg", ".shp"}:
            try:
                gdf = gpd.read_file(p)
                # keep only features whose name mentions Benue when possible
                name_cols = [c for c in gdf.columns
                             if re.search(r"name|title", str(c), re.I)]
                if name_cols:
                    mask = gdf[name_cols[0]].astype(str).str.contains(
                        "benue", case=False, na=False)
                    if mask.any():
                        gdf = gdf[mask]
                if gdf.crs is None:
                    gdf = gdf.set_crs(GEO_CRS)
                return gdf.to_crs(GEO_CRS).union_all(), p
            except Exception:  # noqa: BLE001
                continue
    return None, None


def study_area_geometry(buffer_km: float | None = None):
    """Benue boundary buffered by ``study_area.buffer_km`` (default 25 km).

    The buffer is computed in the PROJECTED analysis CRS (EPSG:32632),
    never in degrees (brief §10.12). Used to clip display/analysis layers
    so neighbouring-state data that we do not need is dropped, while a
    context margin remains for upstream catchments / border effects.
    Raw files are never modified - clipping happens in memory only.
    """
    benue, src = _benue_geometry()
    if benue is None:
        return None, None
    if buffer_km is None:
        buffer_km = float(cfg("study_area.buffer_km", 25))
    import geopandas as gpd

    gs = gpd.GeoSeries([benue], crs=GEO_CRS).to_crs(ANALYSIS_CRS)
    buffered = gs.buffer(buffer_km * 1000.0).to_crs(GEO_CRS).iloc[0]
    return buffered, src


def _find_coords(columns: Iterable[str]) -> tuple[str | None, str | None]:
    cols = list(columns)
    lon = lat = None
    for c in cols:
        if lon is None and FIELD_PATTERNS["coordinate_lon"].match(str(c).strip()):
            lon = c
        elif lat is None and FIELD_PATTERNS["coordinate_lat"].match(str(c).strip()):
            lat = c
    # paired fallback: any x/y naming
    if lon is None and lat is None:
        lower = {str(c).lower(): c for c in cols}
        for a, b in (("x", "y"), ("lng", "lat"), ("lon", "lat"), ("long", "lat")):
            if a in lower and b in lower:
                lon, lat = lower[a], lower[b]
                break
    return lon, lat


def _key_field_report(columns: Iterable[str]) -> tuple[str, str]:
    """Return (categories_found, per-category column names) for key fields."""
    cols = list(columns)
    found: list[str] = []
    detail: list[str] = []
    for cat in ("water_level", "well_depth", "elevation", "date", "chemistry",
                "water_type", "status", "commodity"):
        hits = [str(c) for c in cols if FIELD_PATTERNS[cat].search(str(c))]
        if hits:
            found.append(cat)
            detail.append(f"{cat}=[{', '.join(hits[:6])}]")
    return ",".join(found), "; ".join(detail)


def _missingness(df: "pd.DataFrame", columns: Iterable[str]) -> str:
    parts = []
    for c in columns:
        if c in df.columns:
            pct = 100.0 * df[c].isna().mean()
            # also treat empty strings as missing
            if df[c].dtype == object:
                empty = df[c].astype(str).str.strip().isin(
                    ["", "nan", "None", "NULL", "null", "-"])
                pct = 100.0 * (df[c].isna() | empty).mean()
            parts.append(f"{c}={pct:.1f}%")
    return "; ".join(parts)


def inspect_vector(path: Path, layer: str | None = None,
                   inside_archive: str = "") -> list[FileRecord]:
    import geopandas as gpd
    import pyogrio

    theme = _theme_of(path)
    access, provider_hint = THEME_ACCESS.get(theme, ("USER_SUPPLIED", ""))
    records: list[FileRecord] = []

    try:
        layers = [layer] if layer else pyogrio.list_layers(path)[:, 0].tolist()
    except Exception as exc:  # noqa: BLE001
        r = FileRecord(dataset=path.name, theme=theme, access_mode=access,
                       path=str(path.relative_to(PROJECT_ROOT)) if path.exists() else str(path),
                       format=path.suffix.lower().lstrip("."),
                       inside_archive=inside_archive,
                       notes=f"UNREADABLE layers: {type(exc).__name__}: {exc}")
        return [r]

    for lyr in layers:
        try:
            gdf = gpd.read_file(path, layer=lyr) if lyr else gpd.read_file(path)
        except Exception as exc:  # noqa: BLE001
            records.append(FileRecord(
                dataset=path.name, theme=theme, access_mode=access,
                path=str(path), format=path.suffix.lower().lstrip("."),
                inside_archive=inside_archive, layer=str(lyr),
                notes=f"UNREADABLE: {type(exc).__name__}: {exc}"))
            continue

        # A CSV or geometry-less layer reads back as a plain DataFrame:
        # route it to the table inspector instead of failing.
        if not isinstance(gdf, gpd.GeoDataFrame) or gdf.geometry.name not in gdf.columns:
            if path.suffix.lower() == ".csv":
                records.extend(inspect_table_csv(path, inside_archive=inside_archive))
            else:
                records.extend(inspect_table(path, inside_archive=inside_archive))
            continue
        if gdf.geometry.isna().all() and gdf.crs is None:
            records.extend(inspect_table_csv(path, inside_archive=inside_archive))
            continue

        cols = [str(c) for c in gdf.columns if c != "geometry"]
        lon, lat = _find_coords(cols)
        found, detail = _key_field_report(cols + (
            [lon, lat] if lon and lat else []))
        # Geometry-bearing layers carry their own coordinates (§11 item 6).
        if len(gdf) and gdf.geometry.notna().any():
            found = ("coordinate," + found) if found else "coordinate"
            detail = ("coordinate=[geometry column]; " + detail) if detail else \
                "coordinate=[geometry column]"

        key_missing_cols = [c for c in (lon, lat) if c]
        # include detected key fields in missingness check
        for cat in ("water_level", "date", "chemistry", "elevation"):
            hits = [c for c in cols if FIELD_PATTERNS[cat].search(c)]
            key_missing_cols.extend(hits[:2])

        rec = FileRecord(
            dataset=path.stem, provider=provider_hint or "unknown",
            theme=theme, access_mode=access,
            path=str(path.relative_to(PROJECT_ROOT)) if path.exists() else str(path),
            format=path.suffix.lower().lstrip("."),
            inside_archive=inside_archive, layer=str(lyr),
            geometry_type=", ".join(sorted(set(gdf.geom_type.dropna()))),
            crs=str(gdf.crs) if gdf.crs else "MISSING",
            n_features=str(len(gdf)),
            extent=_fmt_bounds(gdf.total_bounds) if len(gdf) else "",
            fields=", ".join(cols[:40]) + (" ..." if len(cols) > 40 else ""),
            key_fields_found=found or "NONE",
            missingness_key_fields=_missingness(gdf, key_missing_cols),
            notes=detail,
        )
        # coordinate plausibility check (Nigeria limits from config)
        lon_lim = cfg("audit.nigeria_lon_limits", [2.5, 14.7])
        lat_lim = cfg("audit.nigeria_lat_limits", [4.2, 14.0])
        if lon and lat and len(gdf):
            try:
                xs = pd.to_numeric(gdf[lon], errors="coerce")
                ys = pd.to_numeric(gdf[lat], errors="coerce")
                bad = ((xs < lon_lim[0]) | (xs > lon_lim[1]) |
                       (ys < lat_lim[0]) | (ys > lat_lim[1])).sum()
                if bad:
                    rec.limitations = f"{int(bad)}/{len(gdf)} coordinates outside Nigeria bounds"
            except Exception:  # noqa: BLE001
                pass
        records.append(rec)
    return records


def inspect_raster(path: Path, inside_archive: str = "") -> FileRecord:
    import rasterio

    theme = _theme_of(path)
    access, provider_hint = THEME_ACCESS.get(theme, ("USER_SUPPLIED", ""))
    try:
        with rasterio.open(path) as ds:
            b = ds.bounds
            return FileRecord(
                dataset=path.stem, provider=provider_hint or "unknown",
                theme=theme, access_mode=access,
                path=str(path.relative_to(PROJECT_ROOT)) if path.exists() else str(path),
                format=path.suffix.lower().lstrip("."),
                inside_archive=inside_archive,
                geometry_type="raster",
                crs=str(ds.crs) if ds.crs else "MISSING",
                n_records=str(ds.width * ds.height) + " px",
                extent=f"({b.left:.4f}, {b.bottom:.4f}, {b.right:.4f}, {b.top:.4f})",
                fields=f"bands={ds.count}; dtypes={','.join(map(str, ds.dtypes))}",
                key_fields_found="n/a",
                resolution_or_scale=f"{abs(ds.res[0]):.6f} {str(ds.crs)} units/px"
                                    if ds.crs else f"{abs(ds.res[0]):.6f} deg/px",
                notes=f"nodata={ds.nodata}",
            )
    except Exception as exc:  # noqa: BLE001
        return FileRecord(
            dataset=path.name, theme=theme, access_mode=access,
            path=str(path), format=path.suffix.lower().lstrip("."),
            inside_archive=inside_archive, geometry_type="raster",
            notes=f"UNREADABLE: {type(exc).__name__}: {exc}")


def inspect_table(path: Path, inside_archive: str = "") -> list[FileRecord]:
    theme = _theme_of(path)
    access, provider_hint = THEME_ACCESS.get(theme, ("USER_SUPPLIED", ""))
    records: list[FileRecord] = []
    ext = path.suffix.lower()
    try:
        if ext == ".dbf":
            # Standalone attribute table: pyogrio returns a plain DataFrame.
            import pyogrio
            sheets = {"": pyogrio.read_dataframe(path)}
        elif ext in {".xlsx", ".xls", ".xlsb"}:
            sheets = pd.read_excel(path, sheet_name=None)
        elif ext == ".parquet":
            sheets = {"": pd.read_parquet(path)}
        elif ext == ".feather":
            sheets = {"": pd.read_feather(path)}
        else:
            return [FileRecord(dataset=path.name, theme=theme, access_mode=access,
                               path=str(path), format=ext.lstrip("."),
                               inside_archive=inside_archive,
                               notes="table format not handled")]
    except Exception as exc:  # noqa: BLE001
        return [FileRecord(
            dataset=path.name, theme=theme, access_mode=access,
            path=str(path), format=ext.lstrip("."),
            inside_archive=inside_archive,
            notes=f"UNREADABLE: {type(exc).__name__}: {exc}")]

    for sheet, df in sheets.items():
        cols = [str(c) for c in df.columns]
        lon, lat = _find_coords(cols)
        found, detail = _key_field_report(cols)
        records.append(FileRecord(
            dataset=path.stem, provider=provider_hint or "unknown",
            theme=theme, access_mode=access,
            path=str(path.relative_to(PROJECT_ROOT)) if path.exists() else str(path),
            format=path.suffix.lower().lstrip("."),
            inside_archive=inside_archive, layer=str(sheet),
            geometry_type="table" + ("+coords" if lon and lat else ""),
            crs="coordinates present (CRS assumed EPSG:4326, VERIFY)" if lon and lat else "n/a",
            n_records=str(len(df)),
            fields=", ".join(cols[:40]) + (" ..." if len(cols) > 40 else ""),
            key_fields_found=found or "NONE",
            missingness_key_fields=_missingness(df, [c for c in (lon, lat) if c]),
            notes=detail,
        ))
    return records


def _fmt_bounds(bounds) -> str:
    try:
        return "(" + ", ".join(f"{v:.4f}" for v in bounds) + ")"
    except Exception:  # noqa: BLE001
        return str(bounds)


def _resolve_record_path(rec: FileRecord) -> Path | None:
    """Map a catalogue path back to a real file on disk.

    Handles two shapes:
      * ``data/raw/...``                -> PROJECT_ROOT / path
      * ``data/raw/x.zip!inner/file.shp`` -> data/interim/zipcache/<zip>/file.shp
        (the extraction location used by :func:`_inspect_archive`).
    Returns None when the path cannot be resolved.
    """
    raw = rec.path
    if not raw:
        return None
    p = Path(raw)
    if p.is_absolute():
        return p if p.exists() else None
    if "!" in raw:
        zip_part, inner = raw.split("!", 1)
        cache = (PROJECT_ROOT / "data" / "interim" / "zipcache"
                 / Path(zip_part).stem / Path(inner).name)
        return cache if cache.exists() else None
    cand = PROJECT_ROOT / p
    return cand if cand.exists() else None


# --------------------------------------------------------------------------- #
# Benue intersection counting
# --------------------------------------------------------------------------- #
def count_intersecting(rec: FileRecord, benue_geom, gdf) -> None:
    """Annotate *rec* with Benue intersection info (in-place)."""
    if benue_geom is None or gdf is None or not len(gdf):
        rec.bbox_intersect_benue = "no boundary/geometry"
        return
    try:
        import geopandas as gpd

        work = gdf if gdf.crs and gdf.crs.to_string() == GEO_CRS else gdf.set_crs(
            GEO_CRS, allow_override=True).to_crs(GEO_CRS)
        # quick bbox reject first
        minx, miny, maxx, maxy = work.total_bounds
        bx = benue_geom.bounds
        if maxx < bx[0] or minx > bx[2] or maxy < bx[1] or miny > bx[3]:
            rec.bbox_intersect_benue = "no"
            rec.n_intersect_benue = "0"
            return
        bnd = gpd.GeoSeries([benue_geom], crs=GEO_CRS)
        # Rule differs by geometry type:
        #  * points/lines: simple intersects (a border-touching line counts);
        #  * polygons (admin units): centroid inside Benue OR >50 % of the
        #    feature's area overlapping - so neighbouring states that merely
        #    touch the border are not counted (expected: 1 ADM1, 23 ADM2).
        # Centroid/area are computed in the PROJECTED analysis CRS
        # (EPSG:32632) - never in degrees (brief §10.12).
        geom_types = set(work.geom_type.dropna())
        if geom_types and geom_types <= {"Polygon", "MultiPolygon"}:
            proj = work.to_crs(ANALYSIS_CRS)
            bnd_proj = gpd.GeoSeries([benue_geom], crs=GEO_CRS).to_crs(
                ANALYSIS_CRS).iloc[0]
            cent = proj.geometry.centroid.to_crs(GEO_CRS)
            try:
                frac = (proj.geometry.intersection(bnd_proj).area
                        / proj.geometry.area.replace(0, pd.NA))
            except Exception:  # noqa: BLE001
                frac = pd.Series(pd.NA, index=work.index)
            inside = cent.within(bnd.iloc[0]) | (frac > 0.5)
            sel = work[inside.fillna(False)]
        else:
            sel = work[work.intersects(bnd.iloc[0])]
        rec.bbox_intersect_benue = "yes" if len(sel) else "no"
        rec.n_intersect_benue = str(len(sel))
    except Exception as exc:  # noqa: BLE001
        rec.bbox_intersect_benue = f"error: {type(exc).__name__}"


def _osm_gdf(path: Path):
    """Parse an Overpass API JSON export into a GeoDataFrame (or None).

    OSM JSON is not readable by OGR's GeoJSON driver (it has ``elements``,
    not ``features``), so we build the geometry ourselves: nodes -> points,
    ways with ``center`` -> centroid point, closed ways -> polygon,
    open ways -> linestring. Relations are skipped unless they carry a
    center (rare for our point/line queries).
    """
    import geopandas as gpd
    from shapely.geometry import LineString, Point, Polygon

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None

    rows, geoms = [], []
    for el in data.get("elements", []):
        tags = el.get("tags") or {}
        eltype = el.get("type")
        if eltype == "node" and "lat" in el and "lon" in el:
            geom = Point(el["lon"], el["lat"])
        elif eltype in ("way", "relation"):
            center = el.get("center") or {}
            if "lat" in center:
                geom = Point(center["lon"], center["lat"])
            elif eltype == "way" and el.get("geometry"):
                pts = [(p["lon"], p["lat"]) for p in el["geometry"]]
                if len(pts) >= 4 and pts[0] == pts[-1]:
                    geom = Polygon(pts)
                elif len(pts) >= 2:
                    geom = LineString(pts)
                else:
                    continue
            else:
                continue
        else:
            continue
        row = {"osm_id": el.get("id"), "osm_type": eltype}
        row.update(tags)  # pandas aligns missing keys across rows as NaN
        rows.append(row)
        geoms.append(geom)

    if not rows:
        return None

    df = pd.DataFrame(rows)
    keep = ["osm_id", "osm_type"] + [c for c in df.columns
                                     if c not in ("osm_id", "osm_type")
                                     and df[c].notna().any()]
    return gpd.GeoDataFrame(df[keep], geometry=geoms, crs=GEO_CRS)


def inspect_osm_json(path: Path, inside_archive: str = "") -> list[FileRecord]:
    """Catalogue an Overpass API JSON export (see :func:`_osm_gdf`)."""
    theme = _theme_of(path)
    access, provider_hint = THEME_ACCESS.get(theme, ("API", ""))
    gdf = _osm_gdf(path)
    if gdf is None:
        # distinguish "unreadable" from "genuinely empty result"
        try:
            json.loads(path.read_text(encoding="utf-8"))
            empty = True
        except Exception as exc:  # noqa: BLE001
            return [FileRecord(dataset=path.name, theme=theme,
                               access_mode=access, path=str(path),
                               format="json",
                               inside_archive=inside_archive,
                               notes=f"UNREADABLE: {type(exc).__name__}: {exc}")]
        if empty:
            return [FileRecord(dataset=path.stem, theme=theme,
                               access_mode=access, path=str(path),
                               format="json", inside_archive=inside_archive,
                               geometry_type="empty", n_features="0",
                               key_fields_found="NONE",
                               notes="Overpass returned 0 elements")]

    found, detail = _key_field_report([c for c in gdf.columns if c != "geometry"])
    found = ("coordinate," + found) if found else "coordinate"
    note_parts = [p for p in (detail, "Overpass JSON parsed natively") if p]
    rec = FileRecord(
        dataset=path.stem, provider=provider_hint or "OpenStreetMap (ODbL)",
        theme=theme, access_mode=access,
        path=str(path.relative_to(PROJECT_ROOT)) if path.exists() else str(path),
        format="json", inside_archive=inside_archive,
        geometry_type=", ".join(sorted(set(gdf.geom_type.dropna()))),
        crs=GEO_CRS,
        n_features=str(len(gdf)),
        extent=_fmt_bounds(gdf.total_bounds),
        fields=", ".join(c for c in gdf.columns if c != "geometry"),
        key_fields_found=found,
        notes="; ".join(note_parts),
        evidence_type="primary observation (voluntary OSM mapping)",
        limitations="OSM coverage may be incomplete/outdated; SUPPLEMENTARY "
                    "discovery source only (brief §3.2B)",
    )
    return [rec]


def _points_from_records(records: list[FileRecord],
                         clip_geom=None) -> "dict[str, Any]":
    """Load geometries for coverage mapping (points + polygons + rasters bboxes).

    ``clip_geom`` (WGS84 shapely geometry): when given, every layer is
    clipped to it — neighbouring-state data we do not need is dropped
    while features crossing the border are trimmed, not deleted. Raw
    files are only read; the clip happens in memory.
    """
    import geopandas as gpd
    from shapely.geometry import Point, box

    layers: dict[str, Any] = {}
    seen: set[str] = set()
    for rec in records:
        if rec.geometry_type in ("",) or rec.notes.startswith("UNREADABLE"):
            continue
        key = f"{rec.path}::{rec.layer}"
        if key in seen:
            continue
        seen.add(key)
        p = _resolve_record_path(rec)
        if p is None:
            continue
        try:
            if rec.geometry_type == "raster":
                nums = re.findall(r"-?\d+\.?\d*", rec.extent or "")
                if len(nums) == 4:
                    g = gpd.GeoDataFrame(
                        {"name": [rec.dataset]},
                        geometry=[box(*map(float, nums))], crs=GEO_CRS)
                    if clip_geom is not None and not g.intersects(clip_geom).any():
                        continue  # raster extent wholly outside study area
                    layers[rec.dataset] = g
                continue
            if "table" in rec.geometry_type:
                continue
            # DEM metadata sidecars (accuracy/quality/source-footprint KMLs)
            # are rotated acquisition footprints, not coverage: plotting them
            # turns the map into a hatched mess. DEM coverage comes from the
            # raster extent boxes above.
            if rec.format == "kml" and rec.theme == "dem":
                continue
            if p.suffix.lower() == ".json" and _theme_of(p) == "osm":
                gdf = _osm_gdf(p)
                if gdf is None:
                    continue
            else:
                gdf = (gpd.read_file(p, layer=rec.layer)
                       if rec.layer and rec.layer != "None"
                       else gpd.read_file(p))
            if gdf.crs is None:
                gdf = gdf.set_crs(GEO_CRS)
            gdf = gdf.to_crs(GEO_CRS)
            # --- study-area clip (display/analysis only; raw untouched) ---
            if clip_geom is not None and len(gdf):
                if gdf.geometry.geom_type.isin(
                        ["Point", "MultiPoint"]).all():
                    gdf = gdf[gdf.intersects(clip_geom)]
                else:
                    # keep border-crossing features, trimmed to the window
                    gdf = gdf[gdf.intersects(clip_geom)].copy()
                    try:
                        gdf["geometry"] = gdf.geometry.intersection(clip_geom)
                        gdf = gdf[~gdf.geometry.is_empty]
                    except Exception:  # noqa: BLE001
                        pass
                if not len(gdf):
                    continue
            if gdf.geometry.geom_type.isin(["Point", "MultiPoint"]).all():
                layers[rec.dataset] = gdf
            elif len(gdf) <= 5000:
                # lines/polygons up to 5k render fine (ADM2=774,
                # waterways=2289 both included)
                layers[rec.dataset] = gdf
        except Exception:  # noqa: BLE001
            continue
    _ = Point
    return layers


# --------------------------------------------------------------------------- #
# Report generation
# --------------------------------------------------------------------------- #
def generate_audit(records: list[FileRecord],
                   benue_src: Path | None = None) -> Path:
    """Write docs/data_catalogue.csv and docs/data_audit.md; return md path."""
    docs_dir().mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([asdict(r) for r in records])
    cat = docs_dir() / "data_catalogue.csv"
    df.to_csv(cat, index=False, encoding="utf-8-sig")

    # ---- report ----
    lines: list[str] = []
    lines.append("# Data Audit Report — Phase 1")
    lines.append("")
    lines.append(f"_Generated {pd.Timestamp.now():%Y-%m-%d %H:%M} | "
                 f"{len(records)} catalogue rows_")
    lines.append("")
    lines.append("## 1. What was scanned")
    lines.append("")
    lines.append(f"- Root: `data/raw/` ({'found' if raw_dir().exists() else 'MISSING'})")
    if benue_src:
        lines.append(f"- Benue boundary used for intersection: `{benue_src}`")
    else:
        lines.append("- **No Benue boundary found** — intersection counts pending "
                     "(download `admin/` boundary to enable).")
    lines.append("")

    # theme summary
    lines.append("## 2. Inventory by theme")
    lines.append("")
    if len(df):
        by_theme = (df.assign(theme=df["theme"].replace("", "(root)"))
                    .groupby("theme")
                    .agg(files=("path", "nunique"),
                         rows=("path", "size"),
                         access=("access_mode", lambda s: ", ".join(sorted(set(s))))))
        lines.append("| theme | distinct files | catalogue rows | access modes |")
        lines.append("|---|---|---|---|")
        for th, row in by_theme.iterrows():
            lines.append(f"| {th} | {row['files']} | {row['rows']} | {row['access']} |")
    else:
        lines.append("**No data files found yet.** Drop downloads into `data/raw/"
                     "...` (see `docs/manual_download_queue.md`) and re-run the audit.")
    lines.append("")

    # per-dataset table
    lines.append("## 3. Dataset catalogue (summary)")
    lines.append("")
    if len(df):
        cols = ["dataset", "theme", "access_mode", "format", "crs",
                "n_features", "n_records", "key_fields_found",
                "bbox_intersect_benue", "n_intersect_benue"]
        cols = [c for c in cols if c in df.columns]
        show = df[cols].fillna("")
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("|" + "---|" * len(cols))
        for _, row in show.iterrows():
            lines.append("| " + " | ".join(str(v)[:60] for v in row) + " |")
    lines.append("")

    # key-field readiness
    lines.append("## 4. Key-field readiness (§11 item 9)")
    lines.append("")
    needs = {
        "Coordinates (lon/lat)": r"coordinate",
        "Water level": r"water_level",
        "Depth to well/borehole": r"well_depth",
        "Elevation": r"elevation",
        "Date/time": r"date",
        "Chemistry": r"chemistry",
        "Water type/source": r"water_type",
        "Status (well/mine)": r"status",
        "Commodity/lithology": r"commodity",
    }
    lines.append("| required field category | found in N datasets | datasets |")
    lines.append("|---|---|---|")
    for label, pat in needs.items():
        hits = [r.dataset for r in records if re.search(pat, r.key_fields_found or "")]
        lines.append(f"| {label} | {len(hits)} | {', '.join(sorted(set(hits))[:8])} |")
    lines.append("")

    # problems
    problems = [r for r in records
                if r.notes.startswith("UNREADABLE") or r.limitations
                or r.crs == "MISSING"]
    lines.append("## 5. Quality flags")
    lines.append("")
    if problems:
        for r in problems:
            why = r.notes if r.notes.startswith("UNREADABLE") else (
                r.limitations or r.notes or "CRS missing")
            lines.append(f"- **{r.dataset}**" +
                         (f" [{r.layer}]" if r.layer else "") +
                         f" — {why}")
    else:
        lines.append("- none detected")
    lines.append("")

    # gaps — require actual FEATURES intersecting Benue, not just a theme
    # folder existing (a 0-element OSM file must not read as "possible").
    lines.append("## 6. Missing data & gaps (blocking analyses)")
    lines.append("")
    has = lambda pat: any(re.search(pat, r.key_fields_found or "", re.I)  # noqa: E731
                          for r in records)
    themes_present = set(df["theme"].tolist()) if len(df) else set()

    def _n_benue(theme: str) -> int:
        """Distinct records intersecting Benue for a theme (0 if none).

        Deduplicates datasets supplied in several formats (e.g. GRID3 as
        .shp + .geojson + .gpkg are the SAME 1,117 points) by collapsing
        identical (n_features, n_intersect_benue) pairs.
        """
        if not len(df):
            return 0
        sub = df[(df["theme"] == theme)
                 & (df["bbox_intersect_benue"] == "yes")].copy()
        if not len(sub):
            return 0
        sub["n_int"] = pd.to_numeric(sub["n_intersect_benue"],
                                     errors="coerce").fillna(0)
        sub["n_all"] = pd.to_numeric(sub["n_features"], errors="coerce")
        uniq = sub.drop_duplicates(subset=["n_all", "n_int"])
        return int(uniq["n_int"].sum())

    n_mine = _n_benue("mining") + _n_benue("osm_mining")
    n_wells = _n_benue("groundwater")
    n_rivers = _n_benue("hydrology")
    # OSM theme mixes mining + waterways: count separately from osm rows
    if len(df):
        osm = df[df["theme"] == "osm"]
        n_mine += pd.to_numeric(
            osm[osm["dataset"].str.contains("mining", case=False, na=False)]
            ["n_intersect_benue"], errors="coerce").fillna(0).sum()
        n_rivers += pd.to_numeric(
            osm[osm["dataset"].str.contains("waterway", case=False, na=False)]
            ["n_intersect_benue"], errors="coerce").fillna(0).sum()
    n_mine, n_rivers = int(n_mine), int(n_rivers)
    n_geology = _n_benue("geology")

    gap_rows = [
        ("Mine-to-river proximity",
         "credible mine/quarry locations + river network",
         n_mine > 0 and n_rivers > 0,
         f"{n_mine} mine points, {n_rivers} river features in Benue"),
        ("Mine-to-well proximity",
         "mine/quarry locations + well locations",
         n_mine > 0 and n_wells > 0,
         f"{n_mine} mine points, {n_wells} water points in Benue"),
        ("Groundwater-level surface",
         "multiple water-level obs with coords, dates, datum",
         has("water_level") and has("date") and has("elevation"),
         "no water-level field found in any dataset"),
        ("Groundwater chemistry map",
         "georeferenced samples with analyte values, units, dates",
         has("chemistry") and has("date"),
         "no chemistry field found in any dataset"),
        ("Mining-related observed contamination comparison",
         "chemistry + credible sources + temporal/spatial context",
         has("chemistry"),
         "requires chemistry data (absent)"),
        ("Relative vulnerability screening",
         "geology/hydrogeology + supporting environmental layers",
         n_geology > 0 and "dem" in themes_present,
         f"{n_geology} geology units in Benue; "
         f"DEM present: {'dem' in themes_present}"),
        ("MODFLOW simulation",
         "aquifer geometry, K/T, recharge, boundaries, stresses, calibration",
         False,
         "no aquifer parameter data identified"),
    ]
    lines.append("| analysis | minimum evidence | status | evidence at audit time |")
    lines.append("|---|---|---|---|")
    for name, need, ok, evidence in gap_rows:
        lines.append(f"| {name} | {need} | "
                     f"{'✅ possible' if ok else '❌ gap'} | {evidence} |")
    lines.append("")
    lines.append("_Status = features present in `data/raw/` and intersecting "
                 "Benue at audit time; `✅ possible` still requires quality "
                 "review before use. Proximity screening also depends on "
                 "cadastre-quality mine locations (currently sparse OSM "
                 "only — see `docs/manual_download_queue.md` item 3)._")
    lines.append("")

    lines.append("## 7. Honest notes")
    lines.append("")
    lines.append("- No values were imputed; unreadable files are reported as-is.")
    lines.append("- Access modes and failures are logged in `download_manifest.csv`.")
    lines.append("- Proximity is an exposure indicator, never proof of contamination.")
    lines.append("")

    md = docs_dir() / "data_audit.md"
    md.write_text("\n".join(lines), encoding="utf-8")
    return md


# --------------------------------------------------------------------------- #
# Coverage map
# --------------------------------------------------------------------------- #
def _map_group(name: str) -> str:
    """Collapse near-duplicate layer names into one legend entry.

    Without this, ~90 DEM tile KMLs and 3 copies of the same GRID3
    water-point file flood the legend and make the map unreadable.
    """
    n = name.lower()
    if name.startswith("Copernicus_DSM_10"):
        return "Copernicus DEM GLO-30 tiles (extent)"
    if n.startswith("chirps"):
        return "CHIRPS annual rainfall (global extent)"
    if n.startswith("water_points_in_nigeria") or n.startswith("grid3"):
        return "GRID3 water points"
    if n.startswith("lcfm") or "lcm-10" in n or "lcm_10" in n:
        # CLMS Land Cover 10 m yearly tiles (ESA WorldCover substitute)
        return "CLMS land cover 10 m tiles (2020)"
    if n.startswith("reanalysis-era5") or "era5" in n:
        return "ERA5-Land monthly precipitation (2020-2024)"
    if "waterway" in n:
        return "OSM waterways"
    if "mining" in n or "quarry" in n:
        return "OSM mining/quarry"
    if n.startswith("geoboundaries_nigeria_adm1"):
        return "Benue State boundary (ADM1)"
    if n.startswith("geoboundaries_nigeria_adm2"):
        return "LGA boundaries (ADM2)"
    if n.startswith("nigeria_hg"):
        return "AGA geology/hydrogeology units"
    return name


def coverage_map(records: list[FileRecord],
                  benue_src: Path | None = None) -> Path | None:
    """Create a simple Phase 1 data-readiness map.

    A file-by-file footprint plot was technically complete but visually
    misleading: overlapping raster extents looked like extra state boundaries,
    repeated annual products flooded the legend, and exposure points hid the
    drainage pattern.  This presentation version therefore shows exactly one
    Benue outline, a restrained river reference, and a separate summary panel.
    Raw data and the detailed catalogue remain unchanged.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import geopandas as gpd
    from matplotlib.patches import FancyBboxPatch

    benue_geom, discovered = _benue_geometry()
    if benue_geom is None:
        return None

    boundary = gpd.GeoDataFrame(
        {"name": ["Benue State"]},
        geometry=[benue_geom],
        crs=GEO_CRS,
    ).to_crs(ANALYSIS_CRS)
    state_geom = boundary.geometry.union_all()

    # A single, quiet geographic reference layer. Only stream order 3+
    # is needed here; the complete network has its own dedicated map.
    rivers = None
    river_path = raw_dir("hydrology") / "HydroRIVERS_v10_af.gdb"
    if river_path.exists():
        try:
            state_wgs84 = boundary.to_crs(GEO_CRS).geometry.union_all()
            rivers = gpd.read_file(
                river_path,
                layer="HydroRIVERS_v10_af",
                bbox=state_wgs84.bounds,
            )
            if rivers.crs is None:
                rivers = rivers.set_crs(GEO_CRS)
            rivers = rivers.to_crs(ANALYSIS_CRS)
            rivers = rivers[rivers.intersects(state_geom)].copy()
            rivers["geometry"] = rivers.geometry.intersection(state_geom)
            if "ORD_STRA" in rivers.columns:
                rivers = rivers[rivers["ORD_STRA"].fillna(1).astype(float) >= 3]
            rivers = rivers[~rivers.geometry.is_empty & rivers.geometry.notna()]
        except Exception:  # noqa: BLE001
            rivers = None

    fig = plt.figure(figsize=(13, 7.4), facecolor="white")
    grid = fig.add_gridspec(
        1, 2, width_ratios=(4.7, 1.45), left=0.045, right=0.97,
        top=0.84, bottom=0.11, wspace=0.035,
    )
    ax = fig.add_subplot(grid[0, 0])
    panel = fig.add_subplot(grid[0, 1])

    boundary.plot(ax=ax, facecolor="#F6F5F1", edgecolor="none", zorder=1)
    if rivers is not None and not rivers.empty:
        rivers.plot(ax=ax, color="#2B8CBE", linewidth=0.75, zorder=3)
    # Exactly one visible state outline.
    boundary.boundary.plot(ax=ax, color="#25282B", linewidth=1.75, zorder=8)

    minx, miny, maxx, maxy = boundary.total_bounds
    pad_x = (maxx - minx) * 0.045
    pad_y = (maxy - miny) * 0.055
    ax.set_xlim(minx - pad_x, maxx + pad_x)
    ax.set_ylim(miny - pad_y, maxy + pad_y)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.text(
        0.50, 0.50, "BENUE STATE", transform=ax.transAxes,
        ha="center", va="center", fontsize=14, fontweight="bold",
        color="#35434C", alpha=0.78, zorder=10,
        bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.78,
              "pad": 3},
    )

    # Compact north arrow.
    ax.annotate(
        "N", xy=(0.94, 0.88), xytext=(0.94, 0.79),
        xycoords="axes fraction", ha="center", va="center",
        fontsize=11, fontweight="bold", color="#25282B",
        arrowprops={"arrowstyle": "-|>", "facecolor": "#25282B",
                    "edgecolor": "#25282B", "lw": 1.4,
                    "mutation_scale": 16},
        zorder=20,
    )

    # Accurate 50 km scale bar in projected metres.
    axis_minx, axis_maxx = ax.get_xlim()
    axis_miny, axis_maxy = ax.get_ylim()
    axis_width = axis_maxx - axis_minx
    axis_height = axis_maxy - axis_miny
    x0 = axis_minx + 0.065 * axis_width
    y0 = axis_miny + 0.052 * axis_height
    tick = 0.010 * axis_height
    length = 50_000
    ax.plot([x0, x0 + length], [y0, y0], color="#25282B", lw=2.2, zorder=20)
    ax.plot([x0, x0], [y0 - tick, y0 + tick], color="#25282B", lw=1.4, zorder=20)
    ax.plot([x0 + length, x0 + length], [y0 - tick, y0 + tick],
            color="#25282B", lw=1.4, zorder=20)
    ax.text(x0 + length / 2, y0 + 0.020 * axis_height, "50 km",
            ha="center", va="bottom", fontsize=9, color="#25282B")

    # Availability is summarized by theme, not repeated once per file/year.
    valid_themes = {
        record.theme for record in records
        if not record.notes.startswith("UNREADABLE")
    }
    readiness = [
        ("Terrain", "dem" in valid_themes),
        ("Rainfall", bool({"rainfall", "chirps", "era5hourly"} & valid_themes)),
        ("Rivers & flow", river_path.exists() and "glofas" in valid_themes),
        ("Surface water", "surfacewater" in valid_themes),
        ("Land cover", "landcover" in valid_themes),
        ("Population", "exposure" in valid_themes),
    ]

    panel.set_facecolor("#F4F6F7")
    panel.set_xticks([])
    panel.set_yticks([])
    for spine in panel.spines.values():
        spine.set_visible(False)
    panel.text(0.10, 0.91, "INPUT COVERAGE", transform=panel.transAxes,
               fontsize=10, fontweight="bold", color="#5A6268")

    y = 0.82
    for label, ready in readiness:
        card = FancyBboxPatch(
            (0.08, y - 0.040), 0.84, 0.072,
            boxstyle="round,pad=0.007,rounding_size=0.012",
            transform=panel.transAxes,
            facecolor="white", edgecolor="#DDE2E5", linewidth=0.8,
        )
        panel.add_patch(card)
        panel.text(0.15, y, "✓" if ready else "—", transform=panel.transAxes,
                   ha="center", va="center", fontsize=12, fontweight="bold",
                   color="#17865D" if ready else "#B26A00")
        panel.text(0.23, y, label, transform=panel.transAxes,
                   ha="left", va="center", fontsize=10.5, color="#25282B")
        y -= 0.092

    panel.plot([0.10, 0.90], [0.235, 0.235], transform=panel.transAxes,
               color="#D5DADD", lw=1)
    panel.text(0.10, 0.18, "TIME COVERAGE", transform=panel.transAxes,
               fontsize=10, fontweight="bold", color="#5A6268")
    panel.text(0.10, 0.125, "Rainfall   2015–2025", transform=panel.transAxes,
               fontsize=9.5, color="#25282B")
    panel.text(0.10, 0.080, "River flow  2015–2025", transform=panel.transAxes,
               fontsize=9.5, color="#25282B")

    fig.text(0.045, 0.935, "Benue State Data Coverage",
             ha="left", va="center", fontsize=22, fontweight="bold",
             color="#1F2933")
    fig.text(0.045, 0.887,
             "Phase 1 flood-screening data readiness",
             ha="left", va="center", fontsize=11, color="#5A6268")
    fig.text(0.045, 0.045,
             "Map reference: HydroRIVERS v10 and geoBoundaries ADM1  |  Full file inventory: docs/data_catalogue.csv",
             ha="left", va="center", fontsize=8.5, color="#6B737B")

    out = outputs_dir("maps") / "00_data_coverage.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    _ = benue_src, discovered
    return out


# --------------------------------------------------------------------------- #
# Orchestrator
# --------------------------------------------------------------------------- #
def run_audit(make_map: bool = True) -> dict[str, Any]:
    """Full Phase 1 audit: discover → inspect → count → report → map."""
    entries = discover_files()
    records: list[FileRecord] = []

    benue_geom, benue_src = _benue_geometry()

    for path, inside in entries:
        if inside:
            continue  # nested archive members handled below
        ext = path.suffix.lower()
        if ext in {".zip", ".gz", ".tar"}:
            records.extend(_inspect_archive(path))
        elif ext == ".csv":
            # CSVs may hold coordinates but no geometry: table reader first.
            records.extend(inspect_table_csv(path, inside_archive=inside))
        elif ext == ".json" and _theme_of(path) == "osm":
            # Overpass exports are not GeoJSON: native parser required.
            records.extend(inspect_osm_json(path, inside_archive=inside))
        elif ext in VECTOR_EXT:
            records.extend(inspect_vector(path, inside_archive=inside))
        elif ext in RASTER_EXT:
            records.append(inspect_raster(path, inside_archive=inside))
        elif ext in TABLE_EXT:
            records.extend(inspect_table(path, inside_archive=inside))
        else:
            records.append(FileRecord(dataset=path.name, path=str(path),
                                      format=ext.lstrip("."),
                                      notes="format not inspected yet"))

    # Benue intersection for vector layers
    for rec in records:
        if rec.geometry_type and rec.geometry_type not in ("raster",) \
                and "table" not in rec.geometry_type and rec.n_features:
            try:
                import geopandas as gpd
                p = _resolve_record_path(rec)
                if p is None or not p.exists():
                    continue
                if p.suffix.lower() == ".json" and _theme_of(p) == "osm":
                    gdf = _osm_gdf(p)
                else:
                    gdf = (gpd.read_file(p, layer=rec.layer)
                           if rec.layer and rec.layer != "None"
                           else gpd.read_file(p))
                if gdf is not None and len(gdf):
                    count_intersecting(rec, benue_geom, gdf)
            except Exception:  # noqa: BLE001
                continue

    md = generate_audit(records, benue_src)
    mp = coverage_map(records, benue_src) if make_map else None
    return {"n_records": len(records), "catalogue": docs_dir() / "data_catalogue.csv",
            "report": md, "map": mp}


def inspect_table_csv(path: Path, inside_archive: str = "") -> list[FileRecord]:
    """CSV inspection (semicolon/comma sniffing, low memory)."""
    theme = _theme_of(path)
    access, _ = THEME_ACCESS.get(theme, ("USER_SUPPLIED", ""))
    try:
        df = pd.read_csv(path, sep=None, engine="python", nrows=200_000)
    except Exception as exc:  # noqa: BLE001
        return [FileRecord(dataset=path.name, theme=theme, access_mode=access,
                           path=str(path), format="csv",
                           notes=f"UNREADABLE: {type(exc).__name__}: {exc}")]
    cols = [str(c) for c in df.columns]
    lon, lat = _find_coords(cols)
    found, detail = _key_field_report(cols)
    return [FileRecord(
        dataset=path.stem, theme=theme, access_mode=access,
        path=str(path.relative_to(PROJECT_ROOT)) if path.exists() else str(path),
        format="csv", inside_archive=inside_archive,
        geometry_type="table" + ("+coords" if lon and lat else ""),
        crs="coordinates present (assumed EPSG:4326, VERIFY)" if lon and lat else "n/a",
        n_records=str(len(df)) + ("" if len(df) < 200_000 else "+ (capped)"),
        fields=", ".join(cols[:40]),
        key_fields_found=found or "NONE",
        missingness_key_fields=_missingness(df, [c for c in (lon, lat) if c]),
        notes=detail)]


def _inspect_archive(zip_path: Path) -> list[FileRecord]:
    """Inspect supported members of a ZIP without overwriting anything.

    Vector/tabular members are extracted to data/interim/zipcache/ (a cache,
    never to data/raw/), then inspected normally. Raster members are listed
    but only inspected when small (<512 MB uncompressed).
    """
    import tempfile

    out: list[FileRecord] = []
    interim = PROJECT_ROOT / "data" / "interim" / "zipcache" / zip_path.stem
    try:
        zf = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile as exc:
        rel = (str(zip_path.relative_to(PROJECT_ROOT))
               if zip_path.is_absolute() else str(zip_path))
        return [FileRecord(dataset=zip_path.name, theme=_theme_of(zip_path),
                           access_mode=THEME_ACCESS.get(
                               _theme_of(zip_path), ("", ""))[0],
                           path=rel, format="zip",
                           notes=f"BAD ZIP: {exc} (file may still be "
                                 f"downloading or is corrupt)")]

    # A .shp is unreadable without its sidecars (.shx/.prj/...); and a
    # missing/corrupt .shx can be rebuilt by GDAL when this is set.
    os.environ.setdefault("SHAPE_RESTORE_SHX", "YES")

    with zf:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        # Pass 1: extract shapefile sidecars alongside their .shp so that
        # pass 2's inspection finds a complete shapefile set.
        shp_stems = {Path(i.filename).stem.lower() for i in infos
                     if Path(i.filename).suffix.lower() == ".shp"}
        for info in infos:
            inner = Path(info.filename)
            if (inner.suffix.lower() in SHAPEFILE_SIDECARS
                    and inner.stem.lower() in shp_stems):
                interim.mkdir(parents=True, exist_ok=True)
                target = interim / inner.name
                if not target.exists():
                    try:
                        with zf.open(info) as src, open(target, "wb") as dst:
                            while True:
                                chunk = src.read(1 << 20)
                                if not chunk:
                                    break
                                dst.write(chunk)
                    except Exception:  # noqa: BLE001 - best effort
                        pass

        # Pass 2: inspect supported members.
        for info in infos:
            ext = Path(info.filename).suffix.lower()
            if ext not in VECTOR_EXT | RASTER_EXT | TABLE_EXT:
                continue
            if ext in RASTER_EXT and info.file_size > 512 * 1024 * 1024:
                out.append(FileRecord(
                    dataset=Path(info.filename).name, path=str(zip_path),
                    inside_archive=str(zip_path.relative_to(PROJECT_ROOT)),
                    format=ext.lstrip("."), geometry_type="raster",
                    notes=f"listed only; {info.file_size/1e6:.0f} MB uncompressed "
                          f"(>512 MB cap, not extracted)"))
                continue
            try:
                interim.mkdir(parents=True, exist_ok=True)
                target = interim / Path(info.filename).name
                if not target.exists():
                    with zf.open(info) as src, open(target, "wb") as dst:
                        while True:
                            chunk = src.read(1 << 20)
                            if not chunk:
                                break
                            dst.write(chunk)
                inner_rel = f"{zip_path.relative_to(PROJECT_ROOT)}!{info.filename}"
                if ext in VECTOR_EXT:
                    recs = inspect_vector(target, inside_archive=inner_rel)
                elif ext in TABLE_EXT:
                    recs = inspect_table(target, inside_archive=inner_rel)
                else:
                    recs = [inspect_raster(target, inside_archive=inner_rel)]
                for r in recs:
                    r.path = inner_rel
                    r.inside_archive = str(zip_path.relative_to(PROJECT_ROOT))
                    # Theme/access come from the ZIP's location
                    # (data/raw/<theme>/), not the interim cache path:
                    # inspect_* saw the cache path and defaulted to
                    # USER_SUPPLIED, which would misreport HDA downloads.
                    if not r.theme or r.access_mode == "USER_SUPPLIED":
                        zip_theme = _theme_of(zip_path)
                        if zip_theme:
                            r.theme = zip_theme
                            access, provider = THEME_ACCESS.get(
                                zip_theme, ("USER_SUPPLIED", ""))
                            r.access_mode = access
                            if r.provider in ("", "unknown"):
                                r.provider = provider or r.provider
                out.extend(recs)
            except Exception as exc:  # noqa: BLE001
                out.append(FileRecord(
                    dataset=Path(info.filename).name, path=str(zip_path),
                    inside_archive=str(zip_path.relative_to(PROJECT_ROOT)),
                    format=ext.lstrip("."),
                    notes=f"UNREADABLE in archive: {type(exc).__name__}: {exc}"))
    _ = (io, tempfile)
    return out


if __name__ == "__main__":  # pragma: no cover
    result = run_audit()
    print(json.dumps({k: str(v) for k, v in result.items()}, indent=2))
