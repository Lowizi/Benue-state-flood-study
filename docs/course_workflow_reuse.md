# Course Workflow Reuse

_Assesses which supplied course materials are reusable for the Benue project
(revised brief §3.1, §11 item 2). Updated by `notebooks/00_course_material_audit.ipynb`._

## Materials found in the workspace

These user-supplied references remain local and are excluded from Git; their
presence in this table does not grant redistribution rights.

| File | Type | Reusable? |
|---|---|---|
| `OpenEo access.md` | WEkEO **HDA** package documentation (note: filename says "openEO", content is HDA — different protocols) | ✅ primary |
| `how-to-get-data-using-harmonized-data-access.ipynb` | Official WEkEO HDA example notebook (metadata → query → search → filtered download) | ✅ primary |
| WaPOR v3 `L1-PCP-M` notebook (referenced in brief §3.1) | — | ❌ **not present in workspace** (see gap below) |

## Workflow A — WEkEO HDA search & download ✅ adopted

**What the course material shows:** install `hda` → configure credentials →
`client.metadata(dataset_id)` to discover valid query parameters → build a
JSON query (bbox order `[lon_min, lat_min, lon_max, lat_max]`) →
`client.search(query)` → **inspect item count + total volume** →
`matches[i].download(dir)` for a controlled subset.

**What we reuse:**

- the whole sequence, implemented as `src/hda_access.py`
  (`get_hda_client` → `probe_dataset` → `build_query` → `search` →
  `volume_report` → `download_matches(dry_run=…)`), so notebooks stay thin;
- the **search-before-download volume check** — directly serves the brief's
  "avoid downloading very large datasets" rule (§10.19);
- `metadata()`-driven query building instead of hard-coding dataset IDs
  (brief §3.A: "list available collections rather than assuming an identifier");
- slice-based selective download (`matches[:n]`) to cap transfer sizes.

**Adaptations:**

- credentials are read from the environment or git-ignored `.env` via
  `src/config.py` and passed to HDA in memory — never typed into notebook cells;
- the example's Spain bbox / `CLMS_HRVPP_VPP` dataset are replaced with the
  Benue bbox from `config/project.yaml` and project-relevant datasets
  (Copernicus DEM, ESA WorldCover, ERA5-Land precipitation);
- every call appends to `docs/download_manifest.csv`.

**Limits of HDA (documented):** it is a search/download interface, not a
processing service — no map algebra or clipping happens server-side. Spatial
subsetting is done locally after download. openEO (Copernicus Data Space)
remains the *separate* option if backend processing is later needed; it
requires its own browser-based authentication, which would be a manual handoff
(brief §4.1).

## Workflow B — openEO ⏸ not adopted yet

The brief §3.A describes the openEO Python client (list collections → inspect
→ load AOI → process graph → export). No openEO course notebook is present,
and HDA already covers our download needs for Phase 1–3. Revisit only if we
need server-side processing (e.g. large Sentinel-2 mosaics). Prerequisite:
free Copernicus Data Space account, created by the project owner in a browser.

## Workflow C — FAO WaPOR `L1-PCP-M` ⛔ blocked (material missing)

The brief references a working WaPOR v3 precipitation notebook using the
GISMGR catalogue and the `L1-PCP-M` monthly precipitation mapset.

**Gap:** the notebook/HTML export is not in the workspace, so its
authentication steps and catalogue-query pattern cannot be reused yet.

**Interim:** rainfall is covered by CHIRPS (automated, Africa extent) and
ERA5-Land (via HDA). The brief's requirement to *compare two independent
rainfall sources* is met by those two.

**To unblock:** drop the course notebook into the project root (queue item 7
in `docs/manual_download_queue.md`) and re-run
`00_course_material_audit.ipynb` — this document updates automatically.

## Reuse summary

| Course workflow | Status | Where it lands |
|---|---|---|
| HDA search/download with volume check | ✅ implemented | `src/hda_access.py`, audit/acquisition notebooks |
| In-memory credential configuration (`.env` / environment) | ✅ implemented | `src/config.py`, `src/hda_access.py` |
| openEO processing backend | ⏸ deferred | revisit for Sentinel-2 processing only |
| WaPOR GISMGR `L1-PCP-M` query | ⛔ notebook absent | rain check currently CHIRPS vs ERA5-Land |
