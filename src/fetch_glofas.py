"""Download GloFAS historical discharge for Benue bbox (ecmwf-datastores-client).

    python -m src.fetch_glofas
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from .acquisition import DownloadResult, _log, _sha12, raw_dir
from .config import EWDS_API_URL, get_datastore_client

COLLECTION = "cems-glofas-historical"
EWDS = EWDS_API_URL
BBOX = [8.75, 7.4, 6.2, 10.1]  # N, W, S, E
YEARS = list(range(2015, 2026))
MONTHS = [f"{m:02d}" for m in range(1, 13)]
DAYS = [f"{d:02d}" for d in range(1, 32)]


def fetch_2024_boundary() -> int:
    """Complete one missing study day without replacing the original annual file.

    The existing 2024 file represents Jan 1-Dec 30 only. One request for
    Dec 31 should yield the field valid at 2025-01-01 00 UTC. It is a
    version-matched v4.0 field, with server volume checked before retrieval.
    """
    import xarray as xr

    target = raw_dir("glofas") / "cems-glofas-historical_benue_20241231_boundary.nc"
    if target.exists():
        print(f"[boundary] already present: {target.name}")
        return 0
    client = get_datastore_client("ewds")
    request = {
        "system_version": ["version_4_0"], "hydrological_model": ["lisflood"],
        "product_type": ["consolidated"],
        "variable": ["average_river_discharge_in_the_last_24_hours"],
        "timespan": ["time_mean"], "year": ["2024"], "month": ["12"], "day": ["31"],
        "area": BBOX, "data_format": "netcdf", "download_format": "unarchived",
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    notes = "one missing day: represents 2024-12-31; original 2024 annual file preserved"
    try:
        costs = client.estimate_costs(COLLECTION, request)
        print(f"[boundary] server cost estimate: {costs}; one field over about 2,754 cells")
        if isinstance(costs, dict):
            if costs.get("request_is_valid") is False:
                raise ValueError("Requested v4.0 consolidated day is unavailable; no version substitution")
            if costs.get("cost", 0) > 100:
                raise ValueError("Unexpected request volume")
        client.retrieve(COLLECTION, request, target=str(target))
        with xr.open_dataset(target) as ds:
            if ds.sizes.get("valid_time") != 1 or "avg_dis" not in ds:
                raise ValueError("Boundary response has unexpected schema")
            if str(ds.valid_time.values[0])[:19] != "2025-01-01T00:00:00":
                raise ValueError("Boundary response has unexpected timestamp")
            if ds.avg_dis.attrs.get("GRIB_configuration") != "v4.0":
                raise ValueError("Boundary response is not version 4.0")
        _log(DownloadResult(
            "GloFAS v4.0 boundary day completing 2024 discharge", "CEMS GloFAS / ECMWF (EWDS)",
            "API", f"{EWDS}/retrieve/v1/processes/{COLLECTION}",
            str(target.relative_to(Path(__file__).resolve().parents[1])),
            datetime.now(timezone.utc).isoformat(timespec="seconds"), target.stat().st_size,
            _sha12(target), "Copernicus CEMS licence (attribution)", "ok", notes,
        ))
    except Exception as exc:
        _log(DownloadResult(
            "GloFAS v4.0 boundary day completing 2024 discharge", "CEMS GloFAS / ECMWF (EWDS)",
            "API", f"{EWDS}/retrieve/v1/processes/{COLLECTION}",
            str(target.relative_to(Path(__file__).resolve().parents[1])),
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            target.stat().st_size if target.exists() else 0, "", "Copernicus CEMS licence (attribution)",
            "failed", f"{type(exc).__name__}; {notes}",
        ))
        print(f"[boundary] failed: {type(exc).__name__}; the missing day must stay unfilled")
        return 1
    print(f"[boundary] verified {target.name} ({target.stat().st_size:,} bytes)")
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--complete-2024-boundary", action="store_true")
    args = parser.parse_args()
    if args.complete_2024_boundary:
        return fetch_2024_boundary()
    client = None
    outdir = raw_dir("glofas")
    outdir.mkdir(parents=True, exist_ok=True)

    for year in YEARS:
        out = outdir / f"cems-glofas-historical_benue_{year}.nc"
        if out.exists():
            print(f"[skip] {out.name}")
            continue
        request = {
            "system_version": ["version_4_0"],
            "hydrological_model": ["lisflood"],
            "product_type": ["consolidated"],
            "variable": ["average_river_discharge_in_the_last_24_hours"],
            "timespan": ["time_mean"],
            "year": [str(year)],
            "month": MONTHS,
            "day": DAYS,
            "area": BBOX,
            "data_format": "netcdf",
            "download_format": "unarchived",
        }
        print(f"[{year}] submitting...")
        try:
            if client is None:
                client = get_datastore_client("ewds")
            client.retrieve(COLLECTION, request, target=str(out))
            size = out.stat().st_size
            print(f"[{year}] ok {size:,} bytes")
            _log(DownloadResult(
                f"GloFAS historical river discharge {year} (Benue bbox)",
                "CEMS GloFAS / ECMWF (EWDS)",
                "API",
                f"{EWDS}/retrieve/v1/processes/{COLLECTION}",
                str(out.relative_to(Path(__file__).resolve().parents[1])),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                size, "", "Copernicus CEMS licence (attribution)", "ok",
                "v4.0 consolidated, lisflood, daily mean discharge (time_mean), "
                "area [8.75,7.4,6.2,10.1], netcdf",
            ))
        except Exception as e:  # noqa: BLE001
            print(f"[{year}] FAILED {type(e).__name__}")
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
