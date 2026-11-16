# Makurdi ward exposure — terrain scenarios

_Generated 2026-11-15T19:44:43+00:00_

## Scope and boundary checks

The official GRID3 v4.0 service supplies **11 operational wards within Makurdi LGA**. The state ZIP omits Benue; an attribute-filtered GeoJSON service response is preserved unchanged. Benue retains legacy v1.0 geometry, despite the 2026 publication date. These are operational boundaries, not fully government-validated neighbourhood limits.

Clipped wards cover **99.895%** of the existing Makurdi polygon. The uncovered polygon area is **0.9317 km²**; 0.7210 km² of source ward geometry lies outside that LGA and is excluded. There are **0 positive-area overlap pairs**. The 90 m LGA grid contains **114 gap cells** and **0 overlapping ward cells**. Neither is assigned to a neighbouring LGA or guessed ward.

## Potentially exposed residents (modelled 2025)

| Makurdi ward | Zero reference | +1 m | +2 m | +3 m |
|---|---:|---:|---:|---:|
| Agan | 37 | 81 | 150 | 229 |
| Ankpa/Wadata | 0 | 0 | 6 | 16 |
| Bar | 80 | 188 | 364 | 597 |
| Central/South/Mission | 0 | 0 | 0 | 6 |
| Clerk/Market | 0 | 2 | 8 | 20 |
| Fiidi | 401 | 783 | 1,445 | 2,082 |
| Mbalagh | 17 | 125 | 253 | 351 |
| Modern Market | 19 | 56 | 139 | 223 |
| North Bank I | 59 | 248 | 443 | 587 |
| North Bank II | 3 | 7 | 8 | 10 |
| Wailomayo | 0 | 0 | 0 | 0 |
| **Makurdi total (including unassigned)** | **617** | **1,489** | **2,817** | **4,120** |

Values are rounded scenario estimates, not observed people affected or census counts. Unassigned exposure is less than one modelled resident at every shown rise level; exact fractions remain in the CSV. A displayed zero does **not** mean a ward is flood-free. The total includes the zero-HAND reference, not just land added above it.

The landscape window in the GIF includes the River Benue, tributary drainage and surrounding land, but its chart is strictly Makurdi-only. No chart value is allocated from neighbouring LGAs.

## Reproducibility and source licence

- `python -m src.fetch_makurdi_wards` — bounded, official API acquisition; raw response retained.
- `python -m src.makurdi_exposure` — clipping, unique grid membership and exposure reconciliation.
- `data/processed/exposure/makurdi_ward_population_by_rise.csv` — all wards and unassigned categories.
- CIESIN, Columbia University (2026), GRID3 NGA – Operational Wards v4.0, https://doi.org/10.7916/3v3g-f998. Accessed 15 November 2026.
- Ward data and derived ward components: **CC BY-SA 4.0**, https://creativecommons.org/licenses/by-sa/4.0/. Derived geometry is clipped; counts combine the ward scope with WorldPop 2025 and the project's terrain scenarios.
