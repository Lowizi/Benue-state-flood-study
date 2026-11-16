"""Fetch the version-matched upstream-area map used to locate GloFAS cells."""
from __future__ import annotations

import requests
import xarray as xr

from .acquisition import download_file
from .config import raw_dir


URL = (
    "https://confluence.ecmwf.int/download/attachments/242067380/"
    "uparea_glofas_v4_0.nc?version=2&modificationDate=1668604690076&api=v2"
)


def main() -> int:
    target = raw_dir("glofas") / "uparea_glofas_v4_0.nc"
    if target.exists():
        print(f"[auxiliary] already present: {target.name}")
        return 0
    head = requests.head(URL, timeout=60, allow_redirects=True)
    head.raise_for_status()
    size = int(head.headers.get("content-length", 0))
    if not size or size > 100 * 1024 * 1024:
        raise RuntimeError("Unexpected auxiliary size; not downloading without a volume check")
    print(f"[auxiliary] HEAD verified: {size:,} bytes; one static v4.0 map")
    result = download_file(
        URL, target, "GloFAS v4.0 upstream area (cell-selection reference)",
        "CEMS / ECMWF", licence="CEMS-FLOODS licence (attribution)",
        notes="version-matched static upstream area; official Auxiliary Data page; HEAD volume checked",
    )
    if result.status != "ok":
        print(f"[auxiliary] {result.status}; discharge-cell selection must remain pending")
        return 1
    with xr.open_dataset(target) as ds:
        if ds.sizes.get("latitude") != 3000 or ds.sizes.get("longitude") != 7200:
            raise RuntimeError("Unexpected upstream-area grid")
        if ds.uparea.attrs.get("units") != "m2":
            raise RuntimeError("Unexpected upstream-area units")
    print(f"[auxiliary] verified {target.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
