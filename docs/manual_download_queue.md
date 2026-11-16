# Manual Download Queue — Flood Project

Portal-only / account-gated datasets **you** download. After each file lands,
put it in the destination folder and re-run the audit (`python -m src.audit`)
— it picks it up automatically and updates `data_catalogue.csv`.

Status legend: ⬜ not started · ⏳ requested/started · ✅ received & audited · ⛔ blocked

---

## 1. ⬜ GloFAS historical river discharge (CDS) — HIGH PRIORITY

- **Why:** the "if river level rises / is rising" evidence (daily discharge
  peaks, trends, 2022 event) for Benue-relevant grid cells.
- **Dataset:** `cems-glofas-historical` (CEMS GloFAS), variable
  `average_river_discharge_in_the_last_24_hours`, v4.0, consolidated.
- **Store:** https://ewds.climate.copernicus.eu/ (your token URL points here)
- **Access:** free account required. I can submit the request programmatically
  once a working personal access token is configured; you only need to
  download if you prefer the web UI.
- **Selection:** 2015–2025, daily, Benue bbox [N 8.75, W 7.4, S 6.2, E 10.1],
  NetCDF.
- **Destination:** `data/raw/glofas/` (e.g. `cems-glofas-historical_benue_2015-2025.nc`)
- **Licence:** Copernicus CEMS (attribution)
- **Current blocker (2026-11-15):** the CDS/EWDS credentials in
  `accesstoken.md` were rejected on retrieve (401 "operation not allowed")
  while catalogue reads are public. Please verify you copied the **personal
  access token** shown on your CDS/EWDS profile page in the required format
  (`url` + `key` / `UID:APIKEY` as specified in the current docs). Once
  corrected in `accesstoken.md` I can fetch this automatically.
- **Fallback:** DFO satellite discharge (no account) — add as manual item 4
  if GloFAS remains blocked.

## 2. ⬜ ERA5-Land hourly precipitation (CDS) — rainfall extremes

- **Why:** sub-daily rainfall at ~0.1° for Benue (area-subsettable) to
  complement CHIRPS daily 0.25° in extreme-rainfall stats.
- **Dataset:** `reanalysis-era5-land`, variable `total_precipitation`,
  2015–2025, hourly, Benue bbox, NetCDF.
- **Store:** https://cds.climate.copernicus.eu/
- **Destination:** `data/raw/era5hourly/`
- **Note:** same token issue as item 1; CHIRPS daily 0.25° 2015–2025 is
  already being downloaded automatically as the working fallback.

## 3. ⬜ HydroRIVERS Africa — preferred river network

- **Why:** higher-quality, hydrologically consistent network than OSM for
  proximity/routing; OSM waterways (✅ already have) are the interim source.
- **Landing pages:** https://www.hydrosheds.org/products/hydrorivers and
  https://www.hydrosheds.org/hydrosheds-core-downloads
- **Selection:** Africa extent; I clip to Benue + 25 km buffer.
- **Format:** Shapefile/GeoPackage
- **Destination:** `data/raw/hydrology/`
- **Suggested filename:** `hydrorivers_africa.*`
- **Note:** download is account-gated.

## 4. ⬜ DFO satellite discharge / river station data (fallback)

- **Why:** fallback if GloFAS stays blocked — gives "river level/discharge"
  context with no account.
- **Landing page:** https://floodobservatory.colorado.edu/wiki/DischargeFromSpace
- **Selection:** stations on/near the Benue River and Niger confluence region.
- **Destination:** `data/raw/discharge/` (CSV/time series)
- **Note:** I already scraped DFO flood **event** records automatically
  (`data/raw/floodevents/dfo_flood_records.csv`); this item is the separate
  discharge time-series product.

## 5. ⬜ JRC Global Flood Hazard Map (100 m) — if direct download fails

- **Why:** ready-made hazard layer for comparison with our terrain-derived map.
- **Source:** EU JRC / data.jrc portals (return periods, 100 m)
- **Destination:** `data/raw/surfacewater/` or `data/raw/hazard/`
- **Note:** I will attempt a direct download first and only keep this queued
  if it turns out gated.

---

## Already automated (no action needed)

| Dataset | Mode | Destination | Status |
|---|---|---|---|
| Copernicus DEM GLO-30 (Benue) | HDA API | `data/raw/dem/` | ✅ 12 tiles |
| CLMS Land Cover 10 m 2020 | HDA API | `data/raw/landcover/` | ✅ 2 tiles |
| ERA5-Land monthly precip 2020-2024 | HDA API | `data/raw/wapor/` | ✅ |
| geoBoundaries NG ADM1/ADM2 | direct | `data/raw/admin/` | ✅ |
| CHIRPS-2.0 annual 2015–2025 | direct | `data/raw/chirps/` | ⏳ in progress |
| CHIRPS-2.0 daily 0.25° 2015–2025 | direct | `data/raw/rainfall/` | ⏳ in progress |
| JRC Global Surface Water tiles (occurrence, seasonality) | direct | `data/raw/surfacewater/` | ⏳ in progress |
| WorldPop Nigeria 2025 100 m | direct | `data/raw/exposure/` | ⏳ in progress |
| DFO flood event records | web scrape | `data/raw/floodevents/` | ✅ 5,514 rows |
| OSM waterways (Benue) | Overpass API | `data/raw/osm/` | ✅ |
| Africa Groundwater Atlas Nigeria GIS | direct | `data/raw/geology/` | ✅ |
| GRID3 water points (assets) | user-supplied | `data/raw/groundwater/` | ✅ |

Every download (automated or manual) is logged in `docs/download_manifest.csv`.
Mark items here ✅ once the audit confirms them in `data_catalogue.csv`.