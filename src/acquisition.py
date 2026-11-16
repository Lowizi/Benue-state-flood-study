"""Data acquisition helpers with a mandatory download manifest.

Every download performed through this module is recorded in
``docs/download_manifest.csv``: dataset, provider, URL, access mode,
timestamp, bytes, licence and outcome (ok/failed/skipped).

Access modes follow §4 of the revised brief:
    API | OPENEO | HDA | PORTAL_MANUAL | DIRECT_DOWNLOAD |
    USER_SUPPLIED | DATA_REQUEST | NOT_AVAILABLE

Rules:
  * raw files are never overwritten (re-download is skipped if file exists);
  * failed downloads are logged honestly, never silently swallowed;
  * no credentials are ever written into the manifest or logs.
"""
from __future__ import annotations

import csv
import hashlib
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import requests

from .config import PROJECT_ROOT, docs_dir, raw_dir

MANIFEST_PATH = docs_dir() / "download_manifest.csv"
MANIFEST_FIELDS = [
    "dataset",
    "provider",
    "access_mode",
    "url",
    "destination",
    "timestamp_utc",
    "bytes",
    "sha256_12",
    "licence",
    "status",
    "notes",
]

_UA = {"User-Agent": "benue-flood-screening/1.0 (research; polite download)"}


# --------------------------------------------------------------------------- #
# Manifest
# --------------------------------------------------------------------------- #
def _manifest_append(row: dict) -> None:
    docs_dir().mkdir(parents=True, exist_ok=True)
    new = not MANIFEST_PATH.exists()
    with open(MANIFEST_PATH, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in MANIFEST_FIELDS})


@dataclass
class DownloadResult:
    dataset: str
    provider: str
    access_mode: str
    url: str
    destination: str
    timestamp_utc: str
    bytes: int
    sha256_12: str
    licence: str
    status: str
    notes: str


def _log(result: DownloadResult) -> DownloadResult:
    _manifest_append(asdict(result))
    return result


def _sha12(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


# --------------------------------------------------------------------------- #
# Direct HTTP download
# --------------------------------------------------------------------------- #
def download_file(
    url: str,
    dest: Path,
    dataset: str,
    provider: str,
    access_mode: str = "DIRECT_DOWNLOAD",
    licence: str = "",
    timeout: int = 180,
    overwrite: bool = False,
    notes: str = "",
) -> DownloadResult:
    """Download *url* to *dest* (raw data is preserved, not overwritten).

    Returns a :class:`DownloadResult` and appends it to the manifest.
    Network/HTTP failures are recorded as ``status=failed`` and re-raised
    only when ``notes`` is empty and the caller wants fail-fast behaviour;
    by default the failure is logged and the result returned so an audit
    can continue over multiple sources.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    if dest.exists() and not overwrite:
        return _log(DownloadResult(
            dataset, provider, access_mode, url, str(dest.relative_to(PROJECT_ROOT)),
            now, dest.stat().st_size, _sha12(dest), licence, "skipped-exists",
            notes or "file already present; raw data preserved",
        ))

    try:
        with requests.get(url, headers=_UA, timeout=timeout, stream=True,
                          allow_redirects=True) as r:
            r.raise_for_status()
            tmp = dest.with_suffix(dest.suffix + ".part")
            total = 0
            with open(tmp, "wb") as fh:
                for chunk in r.iter_content(1 << 16):
                    if chunk:
                        fh.write(chunk)
                        total += len(chunk)
            tmp.replace(dest)
        return _log(DownloadResult(
            dataset, provider, access_mode, url, str(dest.relative_to(PROJECT_ROOT)),
            now, total, _sha12(dest), licence, "ok", notes,
        ))
    except Exception as exc:  # noqa: BLE001 - honest failure logging per §10.17
        return _log(DownloadResult(
            dataset, provider, access_mode, url, str(dest.relative_to(PROJECT_ROOT)),
            now, 0, "", licence, "failed", f"{type(exc).__name__}: {exc} {notes}".strip(),
        ))


# --------------------------------------------------------------------------- #
# geoBoundaries admin boundaries
# --------------------------------------------------------------------------- #
def fetch_geoboundaries(iso3: str = "NGA", adm: int = 1) -> DownloadResult:
    """Fetch an admin boundary from the geoBoundaries current GBOpen API.

    Small GeoJSON (a few MB); used for Benue State (ADM1) and LGAs (ADM2).
    """
    api = f"https://www.geoboundaries.org/api/current/gbOpen/{iso3}/ADM{adm}/"
    meta = requests.get(api, headers=_UA, timeout=60).json()
    url = meta.get("simplifiedGeometryGeoJSON") or meta.get("gjDownloadURL")
    name = meta.get("boundaryName", f"{iso3}_ADM{adm}")
    licence = meta.get("licenseNote", "CC BY 4.0 (geoBoundaries)")
    dest = raw_dir("admin") / f"geoboundaries_{name}_ADM{adm}.geojson"
    return download_file(
        url, dest,
        dataset=f"geoBoundaries {name} ADM{adm}",
        provider="geoBoundaries (WmGEOLab)",
        licence=licence,
        notes=f"boundaryName={name}; retrieved via gbOpen API",
    )


# --------------------------------------------------------------------------- #
# Overpass (OpenStreetMap) - supplementary discovery source only
# --------------------------------------------------------------------------- #
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

# Mining/quarry related tags - kept as separate categories (§3.2B).
MINING_QUERY_TEMPLATE = """
[out:json][timeout:180];
(
  node["quarry"]{bbox};
  way["quarry"]{bbox};
  relation["quarry"]{bbox};
  node["landuse"="quarry"]{bbox};
  way["landuse"="quarry"]{bbox};
  node["man_made"="mine"]{bbox};
  way["man_made"="mine"]{bbox};
  node["man_made"="mineshaft"]{bbox};
  way["man_made"="mineshaft"]{bbox};
  node["resource"]{bbox};
  way["resource"]{bbox};
);
out body center;
"""

WATERWAY_QUERY_TEMPLATE = """
[out:json][timeout:180];
(
  way["waterway"~"^(river|stream|canal)$"]{bbox};
);
out geom;
"""


def _bbox_str(bbox: Iterable[float]) -> str:
    lon0, lat0, lon1, lat1 = bbox
    return f"({lat0},{lon0},{lat1},{lon1})"


def fetch_overpass(
    query_template: str,
    bbox: Iterable[float],
    dest: Path,
    dataset: str,
    notes: str = "",
    max_retries: int = 2,
) -> DownloadResult:
    """Run an Overpass QL query against Benue bbox, save raw JSON.

    Tries the official endpoint then a mirror, with a polite pause.
    OSM data is ODbL-licensed and *supplementary* (never sole authoritative
    mining inventory - §3.2B).
    """
    query = query_template.format(bbox=_bbox_str(bbox))
    dest.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    if dest.exists():
        return _log(DownloadResult(
            dataset, "OpenStreetMap (ODbL)", "API", "overpass", 
            str(dest.relative_to(PROJECT_ROOT)), now, dest.stat().st_size,
            _sha12(dest), "ODbL 1.0", "skipped-exists",
            notes or "raw OSM extract already present",
        ))

    last_err = ""
    for attempt in range(max_retries):
        for endpoint in OVERPASS_ENDPOINTS:
            try:
                r = requests.post(endpoint, data={"data": query},
                                  headers=_UA, timeout=300)
                r.raise_for_status()
                payload = r.content
                if len(payload) > 50_000_000:
                    raise RuntimeError(f"Overpass response too large ({len(payload)} bytes)")
                dest.write_bytes(payload)
                time.sleep(5)  # be polite to the shared endpoint
                return _log(DownloadResult(
                    dataset, "OpenStreetMap (ODbL)", "API", endpoint,
                    str(dest.relative_to(PROJECT_ROOT)), now, len(payload),
                    _sha12(dest), "ODbL 1.0", "ok", notes,
                ))
            except Exception as exc:  # noqa: BLE001
                last_err = f"{endpoint}: {type(exc).__name__}: {exc}"
                time.sleep(10)
    return _log(DownloadResult(
        dataset, "OpenStreetMap (ODbL)", "API", "overpass", 
        str(dest.relative_to(PROJECT_ROOT)), now, 0, "", "ODbL 1.0",
        "failed", f"{last_err} {notes}".strip(),
    ))


def fetch_osm_mining(bbox: Iterable[float] | None = None) -> DownloadResult:
    from .config import BENUE_BBOX

    return fetch_overpass(
        MINING_QUERY_TEMPLATE, bbox or BENUE_BBOX,
        dest=raw_dir("osm") / "benue_mining_quarry.json",
        dataset="OSM mining/quarry features (Benue bbox)",
        notes="SUPPLEMENTARY discovery source only; categories: quarry, "
              "landuse=quarry, man_made=mine/mineshaft, resource",
    )


def fetch_osm_waterways(bbox: Iterable[float] | None = None) -> DownloadResult:
    from .config import BENUE_BBOX

import utils.transport
import utils.session
    # v1 used `out body;` (ways without coordinates -> 0 geometries) and is
    # preserved as-is; v2 uses `out geom;` under a new name (raw never
    # overwritten, brief §10.2).
    return fetch_overpass(
        WATERWAY_QUERY_TEMPLATE, bbox or BENUE_BBOX,
        dest=raw_dir("osm") / "benue_waterways_geom.json",
        dataset="OSM waterways river/stream/canal with geometry (Benue bbox)",
        notes="v2 query with `out geom;` - corrected 2026-11-15; "
              "v1 (benue_waterways.json) lacked way coordinates; "
              "fallback drainage network, HydroRIVERS preferred",
    )


# --------------------------------------------------------------------------- #
# CHIRPS (Africa extent - small; never global daily files)
# --------------------------------------------------------------------------- #
# CHIRPS-2.0 (structure verified 2026-11-15 by directory probe):
#   /products/CHIRPS/v2.0/global_annual/tifs/chirps-v2.0.<year>.tif  (57.6 MB)
#   /products/CHIRPS/v2.0/africa_monthly/tifs/chirps-v2.0.<y>.<m>.tif.gz
# There is NO africa_annual product. Global annual is chosen over 24 regional
# monthly files: 2 files / ~115 MB total vs 24 files / ~240 MB; the global
# raster is clipped to Benue during processing (rule 19 - documented trade-off).
CHIRPS_BASE = "https://data.chc.ucsb.edu/products/CHIRPS/v2.0"


def chirps_annual(years: Iterable[int]) -> list[DownloadResult]:
    """Download CHIRPS-2.0 annual GeoTIFFs for *years* (one file per year)."""
    results = []
    for year in years:
        url = f"{CHIRPS_BASE}/global_annual/tifs/chirps-v2.0.{year}.tif"
        dest = raw_dir("chirps") / f"chirps-v2.0.{year}.tif"
        results.append(download_file(
            url, dest,
            dataset=f"CHIRPS-2.0 annual {year}",
            provider="UCSB Climate Hazards Center",
            licence="Public domain (CHIRPS terms of use)",
            notes="global annual file, ~58 MB; clipped to Benue at processing "
                  "time (no africa_annual product exists)",
        ))
    return results


# Backwards-compatible alias (old name referenced africa_annual which 404s)
chirps_annual_africa = chirps_annual


if __name__ == "__main__":  # pragma: no cover
    print("manifest:", MANIFEST_PATH)
