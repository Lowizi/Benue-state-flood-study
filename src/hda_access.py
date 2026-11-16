"""WEkEO HDA (Harmonized Data Access) client wrapper.

Course workflow reused (see docs/course_workflow_reuse.md):
    install hda -> configure credentials -> metadata(dataset_id) ->
    build query -> search() -> check item count + volume -> download subset.

Safety rules built in:
  * credentials come from src.config.get_credentials(); they are never
    printed, logged or written into notebooks;
  * ``search``/``download_matches`` always report item count and total
    volume BEFORE any transfer (``volume_report``, ``dry_run=True``) -
    nothing downloads implicitly;
  * downloads are restricted to an explicit destination under data/raw/,
    and every request is recorded in the download manifest.

Note: HDA serves WEkEO's catalogue (Copernicus & more). It is not openEO;
openEO remains a separate processing backend per the brief.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Iterable

from .acquisition import _log, DownloadResult, _sha12
from .config import BENUE_BBOX, PROJECT_ROOT, get_credentials, raw_dir

# Dataset IDs must never be assumed (brief §3.A: "list available collections
# rather than assuming a collection identifier"). These ids were DISCOVERED
# from the live catalogue (1421 datasets, 2026-11-15) via Client.datasets()
# and confirmed with Client.metadata(); they are re-verified at runtime by
# probe_dataset() before any search runs.
#
# Note: ESA WorldCover is NOT on the WEkEO HDA catalogue. The closest
# global 10 m land-cover product available is the CLMS Land Cover 10 m
# yearly v1 (Sentinel-2 based) - documented as a substitution.
KNOWN_DATASET_CANDIDATES: dict[str, str] = {
    "copernicus_dem_30m": "EO:ESA:DAT:COP-DEM",
    "clms_landcover_10m": "EO:CLMS:DAT:LCM_10M_YEARLY_V1",
    "era5_land_precip_monthly": "EO:ECMWF:DAT:REANALYSIS_ERA5_LAND_MONTHLY_MEANS",
}


def get_hda_client():
    """Return an HDA client using in-memory environment/``.env`` credentials."""
    from hda import Client, Configuration

    creds = get_credentials()
    if not (creds.username and creds.password):
        raise RuntimeError(
            "Set WEKEO_USER and WEKEO_PASSWORD in your local .env or process environment."
        )
    conf = Configuration(user=creds.username, password=creds.password)
    return Client(config=conf)


def probe_dataset(client, dataset_id: str) -> dict[str, Any] | None:
    """Fetch metadata for a dataset id; return None if it does not exist."""
    try:
        return client.metadata(dataset_id=dataset_id)
    except Exception as exc:  # noqa: BLE001
        print(f"  metadata unavailable for {dataset_id}: {type(exc).__name__}")
        return None


def build_query(
    dataset_id: str,
    bbox: Iterable[float] | None = None,
    start: str | None = None,
    end: str | None = None,
    extra: dict[str, Any] | None = None,
    paging: bool = True,
) -> dict[str, Any]:
    """Build an HDA query dict. bbox order: [lon_min, lat_min, lon_max, lat_max].

    ``paging=False`` omits itemsPerPage/startIndex for datasets whose schema
    does not accept them (e.g. ERA5-Land monthly means).
    """
    query: dict[str, Any] = {"dataset_id": dataset_id,
                             "bbox": list(bbox or BENUE_BBOX)}
    if paging:
        query["itemsPerPage"] = 200
        query["startIndex"] = 0
    if start:
        query["start"] = start
    if end:
        query["end"] = end
    if extra:
        query.update(extra)
    return query


def search(client, query: dict[str, Any], retries: int = 3) -> Any:
    """Search with polite retry; returns hda SearchResults."""
    last: Exception | None = None
    for attempt in range(retries):
        try:
            return client.search(query)
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"HDA search failed after {retries} attempts ({type(last).__name__})") from None


def volume_report(matches: Any) -> str:
    """Human-readable item count + volume (the pre-download check)."""
    try:
        return str(matches)
    except Exception:  # noqa: BLE001
        return "<unavailable>"


def download_matches(
    matches: Any,
    dataset: str,
    provider: str = "WEkEO HDA",
    dest_subdir: str = "sentinel",
    indices: slice | None = None,
    max_items: int | None = None,
    licence: str = "Copernicus/WEkEO licence - see dataset metadata",
    notes: str = "",
    dry_run: bool = False,
) -> DownloadResult:
    """Download selected matches into data/raw/<dest_subdir>/.

    *  ``dry_run=True`` records the volume report without transferring bytes.
    *  ``indices`` selects a slice of results; ``max_items`` caps the count.
    *  Every call is written to the download manifest.
    """
    from datetime import datetime, timezone

    dest = raw_dir(dest_subdir)
    dest.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    report = volume_report(matches)

    if dry_run:
        return _log(DownloadResult(
            dataset, provider, "HDA", "search-only",
            str(dest.relative_to(PROJECT_ROOT)), now, 0, "", licence,
            "dry-run", f"not downloaded; search result: {report} {notes}".strip(),
        ))

    selection = matches if indices is None else matches[indices]
    if max_items is not None:
        selection = selection[:max_items]

    try:
        selection.download(str(dest))
        files = sorted(p for p in dest.rglob("*") if p.is_file())
        nbytes = sum(p.stat().st_size for p in files)
        digest = _sha12(files[-1]) if files else ""
        status, note = "ok", f"downloaded; search result: {report} {notes}".strip()
    except Exception as exc:  # noqa: BLE001 - honest failure logging §10.17
        status, note, nbytes, digest = (
            "failed", f"{type(exc).__name__}; {notes}".strip(), 0, "",
        )

    return _log(DownloadResult(
        dataset, provider, "HDA", "hda-search",
        str(dest.relative_to(PROJECT_ROOT)), now, nbytes, digest, licence,
        status, note,
    ))


def query_of(matches: Any) -> dict[str, Any]:
    """Best effort: recover the query used for a search result."""
    return getattr(matches, "query", {}) or {}


def discover_datasets(client, limit: int = 50) -> list[str]:
    """List dataset ids available on the backend (never assume ids)."""
    try:
        items = client.datasets(limit)
    except Exception as exc:  # noqa: BLE001
        print(f"dataset listing failed: {type(exc).__name__}")
        return []
    ids: list[str] = []
    for it in items:
        if isinstance(it, dict):
            did = it.get("dataset_id") or it.get("id")
            if did:
                ids.append(str(did))
        else:
            ids.append(str(it))
    return ids
