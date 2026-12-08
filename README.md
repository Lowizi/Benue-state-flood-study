# Benue State Flood-Hazard & River-Rise Screening

**Author: Louis Micheal Obam**

Open-data, screening-level assessment of terrain susceptibility and potential
exposure in **Benue State, Nigeria**, supported by **2015–2025** rainfall and
modelled discharge evidence and **2022** event context.

**Status:** analysis outputs and the two presentation assets have been generated.
The consolidated final report and legacy audit/catalogue refresh remain pending;
this is not an operational flood-warning system. See
[repository preparation notes](docs/repository_preparation.md) for publication scope.

## Presentation assets

### Benue State river network

River Benue, tributary rivers and smaller mapped streams, with all 23 LGA
boundaries/labels and a Nigeria locator inset. Local stream coverage is incomplete.

![Benue State river network](outputs/presentation/benue_study_area.png)

### River Benue at Makurdi

A nine-second 3D loop showing the zero-HAND reference and illustrative
**+1 / +2 / +3 m terrain scenarios**. The exposure chart covers all **11 named
Makurdi wards**, not neighbouring LGA totals. Its north arrow follows the camera.

![River Benue at Makurdi: illustrative terrain scenarios](outputs/presentation/makurdi_river_rise_3d.gif)

Rendering and source details:
[map metadata](outputs/presentation/study_area_map_metadata.json) ·
[animation metadata](outputs/presentation/animation_metadata.json).

## What the results mean

- Scenarios use a **90 m working grid**, conditioned terrain, D8 routing and
  height above nearest drainage (**HAND**), with a **100 km²** main drainage
  threshold and **50 / 100 / 200 km²** sensitivity cases.
- Each scenario contains cells where `HAND <= rise`. The included zero-HAND
  reference is **not an observed river footprint**.
- WorldPop 2025 residents and GRID3 water points describe **potential exposure**,
  not confirmed affected people or damaged assets.
- CHIRPS and ERA5-Land are gridded rainfall estimates. GloFAS v4.0 is modelled
  discharge, not measured river stage or a flood forecast.
- Distance/area analysis uses **EPSG:32632**; geographic exchange uses WGS 84.

| Main state-wide scenario | Terrain-screen footprint (km²) | Potentially exposed residents (modelled 2025) |
|---|---:|---:|
| +1 m | 1,075.1 | 35,852 |
| +2 m | 1,496.4 | 59,002 |
| +3 m | 1,880.7 | 86,641 |

These totals include the zero-HAND reference and are **not observed flood impacts**.

## Local environment

The local analysis environment uses **Python 3.12.10**. Dependencies are pinned
in `requirements.txt`; the existing `.venv` is local and is not published.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Do not copy over an existing `.env`. Edit it locally, without pasting credentials
into notebooks, source files, issues or Git.

### Environment variables

| Variable | Used for |
|---|---|
| `WEKEO_USER`, `WEKEO_PASSWORD` | WEkEO HDA source acquisition |
| `WEKEO_TOKEN` | Optional direct REST bearer token; not a substitute for HDA user/password |
| `CDSAPI_URL`, `CDSAPI_KEY` | CDS / ERA5-Land downloads |
| `EWDS_API_URL`, `EWDS_API_KEY` | EWDS / GloFAS downloads |

`src/config.py` loads the root `.env` automatically. Explicit process environment
variables take precedence. CDS and EWDS use separate settings; no home-directory
credential files are required. Accept the relevant provider licences before
requesting downloads. Existing downloaded data can be processed without credentials.

**Only `.env.example` belongs in Git. `.env` and credential files are ignored.**

## Data and reproduction

The repository contains source code, configuration, documentation, project
notebooks and the final presentation assets. **`data/` and other generated outputs
are kept locally and excluded from Git.** A clean clone does not include the
datasets needed to rerun the analysis.

Source families include geoBoundaries, Copernicus DEM GLO-30, HydroRIVERS v10,
OpenStreetMap waterways, CHIRPS daily rainfall, ERA5-Land hourly precipitation,
GloFAS v4.0, WorldPop 2025, CLMS 10 m land cover, GRID3 water points and wards,
legacy JRC Global Surface Water and DFO flood records.

Before rerunning, obtain the documented inputs under `data/raw/`; preserve original
files and use new names for corrections. Review source versions, query volumes
and the phase reports rather than running every acquisition script indiscriminately.
The retained `src/fetch_phase1.py` also supports legacy/supporting datasets.

With the required local inputs available, the main processing sequence is:

```powershell
.\.venv\Scripts\python.exe -m src.prepare_study_area
.\.venv\Scripts\python.exe -m src.hydroclimate
.\.venv\Scripts\python.exe -m src.terrain
.\.venv\Scripts\python.exe -m src.scenarios
.\.venv\Scripts\python.exe -m src.landcover_exposure
.\.venv\Scripts\python.exe -m src.surfacewater
.\.venv\Scripts\python.exe -m src.event_context
.\.venv\Scripts\python.exe -m src.fetch_makurdi_wards
.\.venv\Scripts\python.exe -m src.makurdi_exposure
.\.venv\Scripts\python.exe -m src.make_study_area_map
.\.venv\Scripts\python.exe -m src.make_3d_gif
```

These commands document the workflow; they were **not rerun during repository
preparation**. No further tests were run for this cleanup.

## Important limitations

- GloFAS v4.0 lacks **31 December 2024**. The gap stays blank; incomplete 2024
  is excluded from complete-year trends/ranks, with no interpolation or version mixing.
- HAND scenarios do not model channel capacity, levees, bridges, timing or 2D flow.
  Terrain conditioning and the finite context boundary introduce uncertainty.
- Independent Benue **2022** inundation/stage validation is unavailable. DFO is
  national event context; JRC v1.3 historical water is not a 2022 flood footprint.
- GRID3's Makurdi wards retain legacy geometry and are not fully government-validated.
  Boundary gaps/overlaps remain unassigned; zero exposure does not mean flood-free.
- Legacy `docs/data_audit.md`, `docs/data_catalogue.csv`, `docs/methodology.md`,
  `docs/limitations.md` and `docs/manual_download_queue.md` still need reconciliation.
  Use the completed phase reports and metadata for the current analysis decisions.

## Key reports

| Document | Contents |
|---|---|
| [Project brief](Benue_Flood_Project_Brief.md) | Scope and implementation decisions |
| [Hydroclimate](docs/phase3_hydroclimate.md) | Rainfall/discharge processing, timing and source gap |
| [Terrain](docs/phase4_terrain.md) | Conditioning, drainage and HAND |
| [Scenarios and exposure](docs/phase5_6_scenarios_exposure.md) | State-wide scenario results |
| [Terrain quality](docs/phase8_terrain_quality.md) | Existing connectivity/conditioning evidence and uncertainty |
| [Historical water](docs/phase7_8_water_evidence.md) | Separate, non-ordinal evidence combinations |
| [2022 context](docs/phase8_event_context.md) | Event evidence and validation limits |
| [Makurdi wards](docs/makurdi_ward_exposure.md) | Boundary scope, allocation and exposure totals |
| [Download manifest](docs/download_manifest.csv) | Acquisition provenance and outcomes |

## Attribution and licensing

### Attribution and licensing

The original Python code authored for this project is released under the MIT License. See `LICENSE-CODE` for the licence terms and scope.

The MIT License applies only to the original project code. It does not automatically extend to third-party datasets, derived materials, documentation, presentation assets or other repository contents.

Third-party datasets retain their respective licences and attribution requirements. GRID3 ward data and derived ward components are subject to CC BY-SA 4.0 requirements. OpenStreetMap-derived material is subject to the Open Database License (ODbL), with attribution to © OpenStreetMap contributors.

Users should consult the relevant source documentation and licences before reusing or redistributing third-party data or derived materials.

### Citation

If you use this project's code or analytical workflows, please cite the software using the information in `CITATION.cff`.

A permanent Zenodo DOI will be added after the software archive is published.
