"""Flood-data acquisition for the Benue flood project (non-CDS sources).

    python -m src.fetch_flood            # all steps
    python -m src.fetch_flood --only gsw,dfo

Steps:
  1. gsw       - JRC Global Surface Water tiles (occurrence + seasonality),
                 Benue-relevant 10-deg tiles, v1_3_2020 release
  2. worldpop  - WorldPop Nigeria 2025, 100 m constrained (exposure)
  3. chirps    - CHIRPS-2.0 daily 0.25-deg netCDF 2015-2025 (rainfall
                 extremes; ERA5-Land hourly via CDS pending token fix)
  4. dfo       - DFO Flood Observatory records table -> CSV (historical
                 flood events; no account needed)
"""
from __future__ import annotations

import argparse
import csv
import html
import re
import sys
from pathlib import Path

from .acquisition import download_file, raw_dir

GSW_BASE = ("https://storage.googleapis.com/global-surface-water/"
            "downloads2020")
GSW_TILES = [
    # JRC tile names use the north edge latitude. ``0N`` is 10S-0N;
    # Benue (about 6-8N) is in the ``10N`` row. Earlier 0N files are kept
    # in raw storage for provenance but are never used in analysis.
    ("occurrence_0E_10Nv1_3_2020.tif", "occurrence 0-10N 0-10E"),
    ("occurrence_10E_10Nv1_3_2020.tif", "occurrence 0-10N 10-20E (Benue sliver)"),
    ("seasonality_0E_10Nv1_3_2020.tif", "seasonality 0-10N 0-10E"),
    ("seasonality_10E_10Nv1_3_2020.tif", "seasonality 0-10N 10-20E (Benue sliver)"),
]
GSW_LICENCE = "JRC Global Surface Water Terms of Use (EU, free use w/ attribution)"

WORLDPOP_URL = (
    "https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/"
    "2025/NGA/v1/100m/constrained/nga_pop_2025_CN_100m_R2025A_v1.tif"
)
WORLDPOP_LICENCE = "WorldPop: CC BY 4.0"

CHIRPS_P25 = ("https://data.chc.ucsb.edu/products/CHIRPS/v2.0/"
              "global_daily/netcdf/p25/chirps-v2.0.{year}.days_p25.nc")
CHIRPS_YEARS = list(range(2015, 2026))

DFO_URL = "https://floodobservatory.colorado.edu/wiki/FloodRecords"
DFO_LICENCE = "DFO Flood Observatory (public data, cite as: DFO)"


def step_gsw() -> list:
    out = []
    for fname, note in GSW_TILES:
        kind = fname.split("_")[0]
        url = f"{GSW_BASE}/{kind}/{fname}"
        out.append(download_file(
            url, raw_dir("surfacewater") / fname,
            dataset=f"JRC GSW {kind} tile (Benue)",
            provider="EC JRC Global Surface Water (v1_3_2020)",
            licence=GSW_LICENCE, timeout=300,
            notes=f"{note}; 10-deg tile, clipped at processing time",
        ))
    return out


def step_worldpop() -> list:
    return [download_file(
        WORLDPOP_URL,
        raw_dir("exposure") / "nga_pop_2025_CN_100m_R2025A_v1.tif",
        dataset="WorldPop Nigeria 2025 100m constrained",
        provider="WorldPop (R2025A)",
        licence=WORLDPOP_LICENCE, timeout=600,
        notes="~500 MB; clipped to Benue + 25 km at processing time",
    )]


def step_chirps() -> list:
    out = []
    for year in CHIRPS_YEARS:
        url = CHIRPS_P25.format(year=year)
        out.append(download_file(
            url, raw_dir("rainfall") / url.rsplit("/", 1)[-1],
            dataset=f"CHIRPS-2.0 daily 0.25deg {year}",
            provider="UCSB Climate Hazards Center",
            licence="Public domain (CHIRPS terms of use)",
            timeout=300,
            notes="global daily netCDF (~71 MB/yr); clipped to Benue; "
                  "0.25-deg fallback pending ERA5-Land hourly (CDS token)",
        ))
    return out


def step_dfo() -> list:
    """Scrape the DFO FloodRecords table into a tidy CSV (honest derivative)."""
    import requests

    dest = raw_dir("floodevents") / "dfo_flood_records.csv"
    raw_dir("floodevents").mkdir(parents=True, exist_ok=True)
    r = requests.get(DFO_URL, timeout=60)
    r.raise_for_status()
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", r.text, re.S)
    table: list[list[str]] = []
    for row in rows:
        cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)
        clean = [re.sub(r"\s+", " ",
                        html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                 for c in cells]
        if clean and any(clean):
            table.append(clean)
    header = table[0]
    data = [row for row in table[1:] if len(row) == len(header)]
    with open(dest, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(data)
    nigeria = [r for r in data if "Nigeria" in r[4]]
    print(f"  DFO rows: {len(data)} total, {len(nigeria)} Nigeria -> {dest}")
    from .acquisition import DownloadResult, _log
    from datetime import datetime, timezone
    _log(DownloadResult(
        "DFO flood records (global table)", "DFO Flood Observatory",
        "WEB_SCRAPE", DFO_URL,
        str(dest.relative_to(Path(__file__).resolve().parents[1])),
        datetime.now(timezone.utc).isoformat(timespec="seconds"),
        dest.stat().st_size, "", DFO_LICENCE, "ok",
        f"derived tidy CSV from wiki table: {len(data)} events "
        f"({len(nigeria)} Nigeria); full archive kept",
    ))
    return []


STEPS = {
    "gsw": step_gsw,
    "worldpop": step_worldpop,
    "chirps": step_chirps,
    "dfo": step_dfo,
}


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", default="", help="comma list: gsw,worldpop,chirps,dfo")
    args = ap.parse_args(argv)
    wanted = (set(args.only.split(",")) - {""} if args.only else set(STEPS))
    for name, fn in STEPS.items():
        if name not in wanted:
            continue
        print(f"\n[{name}]")
        for res in fn():
            print(f"  {res.status:<8} {res.dataset} ({res.bytes:,} B)")
    print("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
