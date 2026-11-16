"""Download ERA5-Land hourly total precipitation for Benue bbox, year by year.

    python -m src.fetch_era5_hourly
Uses ecmwf-datastores-client (licences must be accepted on CDS).
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from .acquisition import DownloadResult, _log, _sha12, raw_dir
from .config import CDS_API_URL, get_datastore_client

COLLECTION = "reanalysis-era5-land"
CDS = CDS_API_URL
BBOX = [8.75, 7.4, 6.2, 10.1]  # N, W, S, E
YEARS = list(range(2015, 2026))
TIMES = [f"{h:02d}:00" for h in range(24)]
MONTHS = [f"{m:02d}" for m in range(1, 13)]
DAYS = [f"{d:02d}" for d in range(1, 32)]


def fetch_boundary_hour() -> int:
    """Complete the final study day, without requesting 2026 rainfall.

    The field valid at 2026-01-01 00 UTC contains the accumulated rainfall
    for 2025-12-31. One field over 728 cells is only about 3 kB unpacked
    (plus NetCDF metadata); the server costing endpoint is checked first.
    """
    import xarray as xr

    target = raw_dir("era5hourly") / "reanalysis-era5-land_tp_20260101_00_benue.nc"
    if target.exists():
        print(f"[boundary] already present: {target.name}")
        return 0
    client = get_datastore_client("cds")
    request = {
        "product_type": ["reanalysis"], "variable": ["total_precipitation"],
        "year": ["2026"], "month": ["01"], "day": ["01"], "time": ["00:00"],
        "area": BBOX, "data_format": "netcdf", "download_format": "unarchived",
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    notes = "one boundary field: valid 2026-01-01 00 UTC, accumulation for 2025-12-31"
    try:
        costs = client.estimate_costs(COLLECTION, request)
        print(f"[boundary] server cost estimate: {costs}")
        client.retrieve(COLLECTION, request, target=str(target))
        with xr.open_dataset(target) as ds:
            if ds.sizes.get("valid_time") != 1 or "tp" not in ds:
                raise ValueError("Boundary response has unexpected schema")
            if str(ds.valid_time.values[0])[:19] != "2026-01-01T00:00:00":
                raise ValueError("Boundary response has unexpected timestamp")
        _log(DownloadResult(
            "ERA5-Land boundary hour completing 2015-2025 rainfall", "ECMWF / Copernicus CDS",
            "API", f"{CDS}/retrieve/v1/processes/{COLLECTION}",
            str(target.relative_to(Path(__file__).resolve().parents[1])),
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            target.stat().st_size, _sha12(target), "Copernicus C3S licence (attribution)",
            "ok", notes,
        ))
    except Exception as exc:
        # Do not echo authentication-bearing exceptions or request headers.
        _log(DownloadResult(
            "ERA5-Land boundary hour completing 2015-2025 rainfall", "ECMWF / Copernicus CDS",
            "API", f"{CDS}/retrieve/v1/processes/{COLLECTION}",
            str(target.relative_to(Path(__file__).resolve().parents[1])),
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            target.stat().st_size if target.exists() else 0, "", "Copernicus C3S licence (attribution)",
            "failed", f"{type(exc).__name__}; {notes}",
        ))
        print(f"[boundary] failed: {type(exc).__name__}; final day must remain incomplete")
        return 1
    print(f"[boundary] verified: {target.name} ({target.stat().st_size:,} bytes)")
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundary-hour", action="store_true",
                        help="request only the field completing 31 December 2025")
    args = parser.parse_args()
    if args.boundary_hour:
        return fetch_boundary_hour()
    client = None
    outdir = raw_dir("era5hourly")
    outdir.mkdir(parents=True, exist_ok=True)
    for year in YEARS:
        for month in MONTHS:
            target = outdir / f"reanalysis-era5-land_tp_{year}{month}_benue.nc"
            if target.exists():
                print(f"[skip] {target.name}")
                continue
            req = {
                "product_type": ["reanalysis"],
                "variable": ["total_precipitation"],
                "year": [str(year)],
                "month": [month],
                "day": DAYS,
                "time": TIMES,
                "area": BBOX,
                "data_format": "netcdf",
                "download_format": "unarchived",
            }
            print(f"[{year}-{month}] submitting...")
            try:
                if client is None:
                    client = get_datastore_client("cds")
                client.retrieve(COLLECTION, req, target=str(target))
                size = target.stat().st_size
                print(f"[{year}-{month}] ok {size:,} bytes")
                _log(DownloadResult(
                    f"ERA5-Land hourly total_precipitation {year}-{month} (Benue bbox)",
                    "ECMWF / Copernicus CDS", "API",
                    f"{CDS}/retrieve/v1/processes/{COLLECTION}",
                    str(target.relative_to(Path(__file__).resolve().parents[1])),
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    size, "", "Copernicus C3S licence (attribution)", "ok",
                    "reanalysis, tp hourly, area [8.75,7.4,6.2,10.1], netcdf (monthly chunk)",
                ))
            except Exception as e:  # noqa: BLE001
                print(f"[{year}-{month}] FAILED {type(e).__name__}")
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
