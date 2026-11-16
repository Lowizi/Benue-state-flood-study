# Repository preparation

## Publication scope

The planned initial commit contains source code, pinned dependencies, configuration,
project notebooks, documentation, `.env.example` and the **two final presentation
assets** with their rendering metadata. Raw/interim/processed datasets, the local
virtual environment, credentials, caches and other generated outputs are not published.

Git ignore rules explicitly allow the final PNG/GIF and metadata, not arbitrary
files subsequently added to `outputs/presentation/`.

## Credential handling

- Root `.env` is private and loaded automatically by `src/config.py`.
- `.env.example` contains variable names and public service URLs only.
- Process environment variables override `.env` values.
- HDA uses in-memory user/password configuration; CDS/EWDS use explicit,
  store-specific API keys. Downloaders no longer depend on `accesstoken.md`
  or machine-specific credential files.
- Existing credentials were migrated privately to `.env`; recognised legacy
  values were preserved before the old `accesstoken.md` was deleted.
- Credentials must never be echoed, copied into source/notebook outputs, staged
  or committed. Ignore rules also cover legacy credential filenames.

## Cleanup policy

The 25 unused discovery/authentication probe modules were removed after checking
that the retained code and notebooks did not reference them. Generated Python
caches and five empty output/data scaffolds were removed; actual datasets and final outputs
were preserved. Existing tests remain in the repository, but **no tests were run**
during this preparation.

The user-supplied HDA guide and example notebook remain local and ignored rather
than being deleted or redistributed without a confirmed licence.

## Current project status

The terrain/scenario, hydroclimate, exposure, historical-water and event-context
outputs exist locally. The presentation PNG/GIF are finished. This does **not**
mean all documentation close-out is finished:

- The final consolidated report has not yet been written.
- `src/audit.py` retains legacy readiness logic and needs a flood-focused refresh.
- `docs/data_audit.md` and `docs/data_catalogue.csv` have not been refreshed for
  all completed acquisitions, including corrected water tiles and Makurdi wards.
- Legacy methodology, limitations and manual-queue documents need reconciliation
  with the completed phase reports. Previously reported token blockers are resolved.
- GloFAS's missing 2024-12-31 field and absent independent Benue 2022 event
  validation remain genuine limitations, not acquisition tasks to silently fill.

Refer to the phase reports and presentation metadata for current decisions.
Repository preparation does not rerun analysis, audits, downloads or test suites.

No remote is configured and no commit or push is made until the repository
destination is supplied and the initial commit is authorised.
