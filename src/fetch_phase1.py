"""Phase 1 automated acquisition driver.

Runs every *automated* download approved for the audit stage:

  1. geoBoundaries Nigeria ADM1 (Benue) + ADM2 (LGAs)  -> data/raw/admin/
  2. Africa Groundwater Atlas Nigeria GIS (if direct)  -> data/raw/geology/
  3. OSM mining/quarry + waterways (Benue bbox only)   -> data/raw/osm/
  4. CHIRPS-2.0 Africa annual (recent years)           -> data/raw/chirps/
  5. HDA: Copernicus DEM, ESA WorldCover, ERA5-Land    -> data/raw/{dem,landcover,wapor}/

Everything is logged to docs/download_manifest.csv. Failures do not abort the
run; they are recorded and the next source is attempted (§10.17).

Usage (from project root, venv active):
    python -m src.fetch_phase1                 # everything
    python -m src.fetch_phase1 --skip-hda      # open data only (no credentials)
    python -m src.fetch_phase1 --only admin,osm
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .acquisition import (
    DownloadResult,
    chirps_annual_africa,
    fetch_geoboundaries,
    fetch_osm_mining,
    fetch_osm_waterways,
)
from .config import BENUE_BBOX, PROJECT_ROOT, raw_dir

# Africa Groundwater Atlas Nigeria GIS - URL verified from the official
# download page (2026-11-15): https://africagroundwateratlas.org/downloadGIS.html
# Contains geology + hydrogeology attributes in one country shapefile (1:5M).
AGA_LANDING = "https://africagroundwateratlas.org/downloadGIS.html"
AGA_CANDIDATES = [
    ("nigeria_aga_hydrogeology_geology.zip",
     "https://africagroundwateratlas.org/downloads/Nigeria.zip"),
]

CHIRPS_YEARS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]  # flood series 2015-2025


def _print_result(r: DownloadResult) -> None:
    mark = {"ok": "✓", "failed": "✗", "skipped-exists": "=",
            "dry-run": "~"}.get(r.status, "?")
    print(f"  [{mark}] {r.dataset}: {r.status}"
          + (f" ({r.bytes/1e6:.1f} MB)" if r.bytes else "")
          + (f" — {r.notes[:120]}" if r.status == "failed" and r.notes else ""))


# --------------------------------------------------------------------------- #
def step_admin() -> list[DownloadResult]:
    print("\n[1/5] Administrative boundaries (geoBoundaries)")
    out = []
    for adm in (1, 2):
        try:
            out.append(fetch_geoboundaries("NGA", adm))
        except Exception as exc:  # noqa: BLE001
            from .acquisition import _log
            from datetime import datetime, timezone
            out.append(_log(DownloadResult(
                f"geoBoundaries NGA ADM{adm}", "geoBoundaries", "DIRECT_DOWNLOAD",
                "https://www.geoboundaries.org/api/current/gbOpen/NGA/"
                f"ADM{adm}/",
                str((raw_dir('admin')).relative_to(PROJECT_ROOT)),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                0, "", "CC BY 4.0", "failed",
                f"{type(exc).__name__}: {exc}")))
        time.sleep(1)
    for r in out:
        _print_result(r)
    return out


def step_geology() -> list[DownloadResult]:
    print("\n[2/5] Geology (Africa Groundwater Atlas)")
    from .acquisition import download_file

    out = []
    for name, url in AGA_CANDIDATES:
        r = download_file(
            url, raw_dir("geology") / name,
            dataset=f"Africa Groundwater Atlas {name}",
            provider="Africa Groundwater Atlas (BGS/UAL/ARUA)",
            licence="CC BY-SA 4.0 - credit BGS/Africa Groundwater Atlas; "
                    "state adaptations if modified",
            notes=f"landing page: {AGA_LANDING}; scale 1:5M, v1.0",
        )
        if r.status == "failed":
            r.notes += f" | manual fallback: {AGA_LANDING}"
        _print_result(r)
        out.append(r)
    return out


def step_osm() -> list[DownloadResult]:
    print("\n[3/5] OSM mining + waterways (Benue bbox only, Overpass)")
    out = []
    for fn in (fetch_osm_mining, fetch_osm_waterways):
        r = fn()
        _print_result(r)
        out.append(r)
        time.sleep(5)  # polite gap between heavy Overpass queries
    return out


def step_chirps() -> list[DownloadResult]:
    print(f"\n[4/5] CHIRPS-2.0 Africa annual {CHIRPS_YEARS}")
    out = chirps_annual_africa(CHIRPS_YEARS)
    for r in out:
        _print_result(r)
    return out


def step_hda() -> list[DownloadResult]:
    print("\n[5/5] WEkEO HDA: DEM, land cover, ERA5-Land (search first!)")
    out: list[DownloadResult] = []
    try:
        from .hda_access import (
            KNOWN_DATASET_CANDIDATES,
            build_query,
            discover_datasets,
            download_matches,
            get_hda_client,
            probe_dataset,
            search,
            volume_report,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"  ✗ hda module unavailable: {exc}")
        return out

    try:
        client = get_hda_client()
    except Exception as exc:  # noqa: BLE001
        print(f"  ✗ HDA authentication failed: {type(exc).__name__}: {exc}")
        print("    -> queued in manual_download_queue.md (HDA entry)")
        return out

    # Never assume dataset ids: verify candidates, and list what exists.
    verified: dict[str, str] = {}
    for key, dsid in KNOWN_DATASET_CANDIDATES.items():
        if probe_dataset(client, dsid):
            verified[key] = dsid
            print(f"  ✓ verified {key}: {dsid}")
        else:
            print(f"  ✗ not available: {key} ({dsid})")

    if not verified:
        listing = discover_datasets(client, limit=30)
        print(f"  ! no candidate verified; first dataset ids on backend: {listing[:8]}")

    # All queries verified against live metadata (src/probe_hda.py, 2026-11-15).
    # DEM: single epoch (multiple epochs tripled the volume to 9.8 GB;
    #       single epoch = 12 tiles / 1.2 GB at GLO-30).
    # Land cover: ESA WorldCover is NOT on HDA -> CLMS 10 m global substitute.
    # ERA5-Land: required params product_type/variable/year/month/time/format.
    plan: list[tuple[str, str, str, dict]] = [
        ("copernicus_dem_30m", "dem", "Copernicus DEM GLO-30-DGED 2023_1 (Benue)", {
            "extra": {"datasetFull": "COP-DEM_GLO-30-DGED",
                      "dataset": "COP-DEM_GLO-30-DGED/2023_1"},
            "max_items": 20,
        }),
        ("clms_landcover_10m", "landcover",
         "CLMS Land Cover 10m yearly v1 2020 (Benue)", {
            "extra": {}, "max_items": 5,
        }),
        ("era5_land_precip_monthly", "wapor",
         "ERA5-Land monthly total_precipitation 2020-2024 (Benue)", {
            "extra": {
                "product_type": ["monthly_averaged_reanalysis"],
                "variable": ["total_precipitation"],
                "year": [str(y) for y in range(2020, 2025)],
                "month": [f"{m:02d}" for m in range(1, 13)],
                "time": ["00:00"],
                "data_format": "netcdf",
                "download_format": "unarchived",
            },
            "paging": False,
            "max_items": 5,
        }),
    ]

    for key, subdir, label, spec in plan:
        q: dict = {"dataset_id": ""}
        if key not in verified:
            from .acquisition import _log
            from datetime import datetime, timezone
            out.append(_log(DownloadResult(
                label, "WEkEO HDA", "HDA", KNOWN_DATASET_CANDIDATES.get(key, ""),
                str(raw_dir(subdir).relative_to(PROJECT_ROOT)),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                0, "", "", "failed", "dataset id not verified on backend")))
            continue
        try:
            extra = spec.get("extra", {})
            q = build_query(verified[key], bbox=BENUE_BBOX,
                            paging=spec.get("paging", True))
            q.update(extra)
            matches = search(client, q)
            print(f"  ~ {label}: {volume_report(matches)}")
            # FIRST a dry run (records the volume), then download capped items.
            out.append(download_matches(matches, label, dest_subdir=subdir,
                                        dry_run=True))
            r = download_matches(matches, label, dest_subdir=subdir,
                                 max_items=spec.get("max_items"))
            _print_result(r)
            out.append(r)
        except Exception as exc:  # noqa: BLE001
            from .acquisition import _log
            from datetime import datetime, timezone
            out.append(_log(DownloadResult(
                label, "WEkEO HDA", "HDA", q.get("dataset_id", ""),
                str(raw_dir(subdir).relative_to(PROJECT_ROOT)),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                0, "", "", "failed", f"{type(exc).__name__}: {exc}")))
            print(f"  ✗ {label}: {type(exc).__name__}: {exc}")
        time.sleep(3)
    return out


# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    # Windows consoles default to cp1252; force UTF-8 so status marks render.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass

    ap = argparse.ArgumentParser(description="Phase 1 automated downloads")
    ap.add_argument("--skip-hda", action="store_true",
                    help="skip authenticated HDA downloads")
    ap.add_argument("--only", type=str, default="",
                    help="comma list: admin,geology,osm,chirps,hda")
    args = ap.parse_args(argv)

    wanted = (set(args.only.split(",")) - {""}
              if args.only else {"admin", "geology", "osm", "chirps", "hda"})
    if args.skip_hda:
        wanted.discard("hda")

    print("Phase 1 acquisition | Benue bbox:", BENUE_BBOX)
    results: list[DownloadResult] = []
    steps = [("admin", step_admin), ("geology", step_geology),
             ("osm", step_osm), ("chirps", step_chirps), ("hda", step_hda)]
    for name, fn in steps:
        if name in wanted:
            try:
                results.extend(fn())
            except Exception as exc:  # noqa: BLE001
                print(f"  ✗ step {name} crashed: {type(exc).__name__}: {exc}")

    ok = sum(r.status == "ok" for r in results)
    fail = sum(r.status == "failed" for r in results)
    skip = sum(r.status.startswith("skipped") for r in results)
    print(f"\nDone: {ok} ok, {fail} failed, {skip} skipped "
          f"(manifest: docs/download_manifest.csv)")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
