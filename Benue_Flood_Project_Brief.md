# Benue State Flood Risk and River-Level-Rise Screening
## Project brief and implementation instructions for the VS Code coding agent

**Working title:** GIS-Based Screening of Flood Hazard, Exposure and River-Level-Rise Scenarios in Benue State, Nigeria
**Study area:** Benue State, Nigeria
**Main environment:** VS Code, Python and Jupyter
**GIS:** QGIS
**Earth observation access:** Copernicus DEM (GLO-30), WEkEO HDA, Copernicus/CDS stores, CHIRPS, JRC Global Surface Water, DFO Flood Observatory, WorldPop

> **Current status:** analysis outputs and the study-area PNG/Makurdi 3D GIF
> have been generated. Approval to proceed beyond the initial audit was resolved.
> The consolidated final report and legacy audit/documentation refresh remain
> pending. Credentials now use the git-ignored `.env`; see `.env.example`.
> Presentation scope is one static map and one GIF, not an A–D panel figure.

> **Supersedes:** `Benue_Groundwater_Project_Brief_Revised.md` (groundwater version, 2026-11-15).
> The pivot was made because credible groundwater-level and water-quality
> records for Benue remain inaccessible through open or documented channels,
> while flood-relevant data (terrain, rainfall, river discharge, water extent,
> population) are openly available at global scale. All prior audit
> infrastructure, configuration and reusable downloads are carried over.

---

# 1. Project purpose

Investigate where Benue State is flood-prone, what is exposed, and how a rise
in the River Benue and tributary water levels would translate into inundation.

The project examines the spatial relationship between:

- terrain (elevation, slope, drainage accumulation, height-above-nearest-drainage);
- river networks and observed water extent;
- rainfall extremes and seasonality;
- river discharge from GloFAS (when CDS access is restored) or DFO;
- exposed population, settlements, land cover and water points;
- historical flood events (DFO records, 2022 Nigeria flood).

This is a **data-led, screening-level project**. The first task was to
establish what reliable data exist for Benue State, their coverage,
attributes, completeness, licence and access conditions. Do not begin with
arbitrary weights or a final risk map.

## Main research question

Where in Benue State is flood hazard highest, what population and
infrastructure is exposed, and how would +1/+2/+3 m rises in river level
translate into inundated area and affected people?

## Supporting questions

1. What does the terrain say about where water would pond or spread?
2. Where are the rivers and where has water actually occurred historically?
3. What are the rainfall extremes and their seasonal pattern (2015–2025)?
4. What does the river-discharge record show (peaks, trends, 2022 event)?
5. If river levels rise +1/+2/+3 m, what area, population, LGAs and assets
   are inundated?
6. Where do hazard and exposure overlap most?
7. Do the screening results agree with documented flood events?

---

# 2. Scientific scope: keep these concepts separate

## 2.1 Flood hazard
The relative propensity of an area to be inundated, based on terrain
(HAND, flow accumulation, slope), proximity to rivers and observed water
occurrence. It is a screening indicator, not a probability.

## 2.2 River-level-rise scenario
A deterministic bathtub-style scenario: raise the water surface along the
river network by +1/+2/+3 m above local channel elevation and report what
becomes inundated. It is **not a prediction** and assumes no defences,
no flow routing and no temporal dynamics.

## 2.3 Exposure
People, settlements, land cover and assets located in hazard-prone or
scenario-inundated areas. Exposure counts describe what *could* be affected
under the scenario assumptions, not actual damage.

## 2.4 Observed flooding
Documented flood events (DFO records) and remotely sensed water extent.
Use them for validation/context only; do not treat model output as observed
flooding.

**Do not describe an area as flooded solely because it is low-lying or near a
river.** Terrain propensity is a screening indicator, not proof of inundation.

---

# 3. Data acquisition strategy

Reuse what is already downloaded (Phase 1 groundwater audit) wherever the
coverage, date, resolution, licence and quality suit flood analysis:

| Layer | Source (already downloaded) | Use |
|---|---|---|
| DEM | Copernicus GLO-30-DGED 2023_1 (12 tiles) | elevation, slope, flow accumulation, HAND, bathtub scenarios |
| Land cover | CLMS Land Cover 10 m 2020 (2 tiles) | exposure land-cover context |
| Rainfall (context) | CHIRPS-2.0 annual 2015–2025 | annual totals/trends |
| Rainfall (extremes) | CHIRPS-2.0 daily 0.25° 2015–2025 | max daily, heavy-rain days; ERA5-Land hourly to be added when CDS access is restored |
| Admin | geoBoundaries ADM1/ADM2 | study extent, LGA summaries |
| Rivers | OSM waterways (Benue, with geometry) | river network; HydroRIVERS queued as upgrade |
| Assets | GRID3 water points (1,117 in Benue) | assets at risk in scenarios |
| Geology | Africa Groundwater Atlas Nigeria | infiltration/drainage context |

New flood data acquired 2026-11-15:

| Dataset | Provider | Access | Destination |
|---|---|---|---|
| Global Surface Water occurrence + seasonality tiles (v1_3_2020) | EC JRC | DIRECT_DOWNLOAD | `data/raw/surfacewater/` |
| WorldPop Nigeria 2025, 100 m constrained | WorldPop R2025A | DIRECT_DOWNLOAD | `data/raw/exposure/` |
| CHIRPS-2.0 daily 0.25° netCDF 2015–2025 | UCSB CHC | DIRECT_DOWNLOAD | `data/raw/rainfall/` |
| DFO flood records table (global) | DFO Flood Observatory | WEB_SCRAPE | `data/raw/floodevents/` |
| GloFAS historical daily river discharge 2015–2025 | CEMS/ECMWF via EWDS | API (acquired; v4.0, 2024-12-31 missing) | `data/raw/glofas/` |
| ERA5-Land hourly total precipitation 2015–2025 (bbox) | ECMWF via CDS | API (acquired) | `data/raw/era5hourly/` |
| HydroRIVERS Africa v10 | HydroSHEDS | PORTAL_MANUAL (acquired) | `data/raw/hydrology/` |

Before downloading anything new: search/volume-check (costing API or file
sizes), verify the URL with a HEAD request, and log every attempt.

---

# 4. Data acquisition modes

| Mode | When to use it | Agent action |
|---|---|---|
| `API` | Stable public API or documented service | Query metadata, download subset, log request and response |
| `DIRECT_DOWNLOAD` | Public file URL or static archive | Download with requests/HTTP; verify file and checksum |
| `WEB_SCRAPE` | Public tabular data rendered in a page (no API) | Parse to tidy CSV; record source URL and date; keep only derived copies in raw-adjacent folder |
| `PORTAL_MANUAL` | Interactive portal, account, map selection | Give user exact download steps and expected filename/format |
| `USER_SUPPLIED` | User already has a file | Inspect; never overwrite original |
| `DATA_REQUEST` | Data held by an agency | Draft a formal request for approval |
| `NOT_AVAILABLE` | No suitable source after documented search | Record gap and impact |

Never ask the user to paste passwords or private tokens into source code or
Git. Credentials live in the git-ignored `.env` or process environment;
`.env.example` contains placeholders only.

## 4.1 Manual download handoff
Same rules as the original brief: exact landing page, selection, format,
destination, suggested filename, licence, and what the agent will do next.
Maintained in `docs/manual_download_queue.md`.

---

# 5. Priority dataset matrix

| Theme | Candidate source | Access | Project use | Evidence type / caution |
|---|---|---|---|---|
| Benue/LGA boundaries | geoBoundaries (have) | Direct | Study extent, summaries | Verify version |
| Elevation | Copernicus GLO-30 (have) | HDA | HAND, flow accumulation, scenarios | DEM artefacts matter; fill sinks before routing |
| Rainfall | CHIRPS daily 0.25°; ERA5-Land hourly (both acquired) | Direct / CDS API | Extremes + seasonality | Gridded estimates, not gauges |
| River discharge | GloFAS historical v4.0 (acquired) | EWDS API | Peaks, trends, 2022 context | Modelled discharge, not observed stage; one missing 2024 day |
| Historical water | JRC Global Surface Water v1.3 (acquired) | Direct | Independent historical-water evidence | Occurrence 1984–2020 / seasonality 2020; not a 2022 footprint |
| Population | WorldPop 2025 (have) | Direct | Exposure | Gridded estimate; constrained variant preferred |
| Rivers | OSM waterways; HydroRIVERS v10 (both acquired) | API / manual | Network + presentation context | OSM coverage uneven; mapped channels do not establish observed flow |
| Land cover | CLMS 10 m 2020 (have) | HDA | Exposure context | — |
| Assets | GRID3 water points (have) | User-supplied | Points at risk | Locations only |
| Historical floods | DFO records (have); 2022 event | Scrape/portal | Validation + narrative | National-level records; no precise footprints |
| Geology | AGA Nigeria (have) | Direct | Infiltration context | Scale/age limits |

---

# 6. Data acceptance and quality rules

For every dataset record: provider, URL, access mode, download date,
licence, original filename/format, CRS, coverage, counts, date range and
temporal resolution, units, missingness, limitations, and evidence type
(primary observation / administrative record / remotely sensed / modelled /
secondary). Do not silently fill missing values; preserve raw files and
create cleaned copies in `data/interim/`.

Minimum evidence per analysis:

| Analysis | Minimum useful evidence |
|---|---|
| Terrain flood propensity | DEM with documented resolution + river network |
| River-rise scenarios | DEM + channel elevations (HAND) |
| Rainfall extremes | Daily (or sub-daily) gridded rainfall ≥ 5 years |
| Discharge context | Daily discharge series with coordinates/node metadata |
| Exposure | Gridded population + asset points |
| Validation | Independent flood records or observed water extent |

If a minimum requirement is not met, report the gap; do not pretend.

---

# 7. Analytical workflow

## Phase 1 — Data audit (complete for the groundwater version; re-run for flood themes)
1. Inventory all files, courses, scripts, outputs.
2. Reuse audit engine; add flood folders (surfacewater, exposure, rainfall, floodevents, glofas, era5hourly).
3. Catalogue, audit report, coverage map, manual queue.
The initial stop/review was completed and approval to continue was resolved.
The legacy audit still needs reconciliation with the completed flood acquisitions.

## Phase 2 — Study-area preparation
Boundary, LGA layer, CRS note, study-area + 25 km clip policy (raw untouched).

## Phase 3 — Rainfall and discharge series
CHIRPS daily extremes (max day, heavy-rain days, R95p-style metric) +
seasonality; GloFAS v4.0 modelled discharge context. The unavailable
2024-12-31 field remains blank. DFO records provide separate national event context.

## Phase 4 — Terrain and drainage
Priority-flood conditioning, D8 flow accumulation, HAND and slope on a 90 m
working grid. HydroRIVERS v10 and supplementary OSM waterways provide mapped
river-network context; terrain-derived drainage thresholds are explicit.

## Phase 5 — River-level-rise scenarios
Use `HAND <= rise` for +1/+2/+3 m terrain screens, including the zero-HAND
reference; summarize km², modelled population, LGAs, land cover and water points.
These are year-independent terrain scenarios, not hydraulic predictions.

## Phase 6 — Exposure
WorldPop 2025 + GRID3 points + land cover within hazard/scenario zones;
LGA summary tables.

## Phase 7 — Separate hazard evidence
Unweighted, non-ordinal terrain/historical-water evidence combinations,
disagreement and unknown coverage. Rainfall remains separate context;
do not invent weights, probability classes or a combined forecast index.

## Phase 8 — Validation and uncertainty
Compare with DFO events and the 2022 flood; state where validation is not
possible; document positional/temporal/model uncertainty.

## Phase 9 — Presentation assets and report
One static study-area map, `outputs/presentation/benue_study_area.png`, headed
**Benue State river network**, and one GIF,
`outputs/presentation/makurdi_river_rise_3d.gif`, titled **River Benue at Makurdi**.
The map retains tributaries/smaller streams and faint LGA labels; the GIF chart
uses all 11 Makurdi wards and a camera-aligned north arrow. Both retain sources,
screening caveats and **Louis Micheal Obam**. Do not create the superseded A–D figure.
The consolidated report with limitations remains pending.

---

# 8. Python environment
Same venv (`.venv`) with pinned `requirements.txt`; new packages only if
needed (including `ecmwf-datastores-client` and `python-dotenv`). Record versions.

# 9. Repository structure
Same as before, with flood folders: `data/raw/{surfacewater, exposure,
rainfall, floodevents, glofas, era5hourly, hydrology}`.

# 10. Implementation rules
Carried over from the original brief (audit first; no invented data;
preserve raw; honest failure logging; projected CRS for distances/areas;
no arbitrary weights; screening labels; checkpoint discipline; never
commit credentials; careful, volume-checked downloads; stop for review).

# 11. Review status
The initial Phase 1 checkpoint and approval to model were resolved. Remaining
close-out work is documented in `docs/repository_preparation.md`. No further
tests are to be run during the requested presentation/repository cleanup.

# 12. Expected contribution
A transparent flood-hazard and river-rise screening for Benue State built
entirely on open/global data, honest about what terrain scenarios can and
cannot say, with reproducible code and professional maps.
