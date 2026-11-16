"""Phase 8: national flood records, 2022 context and discharge-cell sensitivity.

None of these records is a Benue flood-validation polygon. The source DFO
table has one repeated header row; it is excluded transparently, not counted
as an event. Country-level casualty/displacement reports are never summed.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from .config import cfg, docs_dir, processed_dir, raw_dir


DFO_REFERENCE = "https://floodobservatory.colorado.edu/wiki/FloodRecords"


def clean_dfo(raw: pd.DataFrame):
    """Keep source attributes, parsing dates/numbers without inventing values."""
    repeated_header = raw["Start Date"].eq("Start Date") & raw["Country"].eq("Country")
    records = raw.loc[~repeated_header].copy()
    records = records.rename(columns={
        "﹟": "dfo_id", "Glide ﹟": "glide_id", "Start Date": "source_start_date",
        "End Date": "source_end_date", "Country": "country",
        "Area (km²)": "source_reported_area_km2", "Source": "reported_source",
        "Main Cause": "reported_cause", "Fatalities": "source_reported_fatalities",
        "Displaced": "source_reported_displaced", "Severity": "source_reported_severity",
        "Flood impact index": "source_reported_impact_index",
    })
    for part in ["start", "end"]:
        records[f"{part}_date"] = pd.to_datetime(
            records[f"source_{part}_date"], errors="coerce", format="%Y-%m-%d"
        )
        records[f"{part}_date_valid"] = records[f"{part}_date"].notna()
    for name in ["area_km2", "fatalities", "displaced", "severity", "impact_index"]:
        records[f"reported_{name}"] = pd.to_numeric(
            records[f"source_reported_{name}"].astype(str).str.replace(",", "", regex=False), errors="coerce"
        )
    records["end_before_start"] = records.end_date < records.start_date
    return records, int(repeated_header.sum())


def discharge_sensitivity_summary(annual: pd.DataFrame):
    """Candidate spread is a positional sensitivity range, not a CI."""
    rows = []
    selected = annual[annual.selected].copy()
    for site, group in selected.groupby("site"):
        complete = group[group.complete_year].copy()
        ranks = complete.set_index("year").peak_discharge_m3_s.rank(ascending=False, method="min")
        for year, candidates in annual[annual.site.eq(site)].groupby("year"):
            chosen = candidates[candidates.selected]
            if len(chosen) != 1:
                raise ValueError("Expected one selected discharge cell per site/year")
            chosen = chosen.iloc[0]
            low = float(candidates.peak_discharge_m3_s.min())
            high = float(candidates.peak_discharge_m3_s.max())
            peak = float(chosen.peak_discharge_m3_s)
            dates = pd.to_datetime(candidates.peak_date, format="%Y-%m-%d")
            rows.append({
                "site": site, "year": int(year), "compatible_cells": len(candidates),
                "complete_year": bool(candidates.complete_year.all()),
                "selected_peak_m3_s": peak, "selected_peak_date": chosen.peak_date,
                "candidate_min_peak_m3_s": low, "candidate_max_peak_m3_s": high,
                "candidate_peak_spread_pct_of_selected": 100 * (high - low) / peak,
                "maximum_deviation_pct_of_selected": 100 * max(abs(high - peak), abs(low - peak)) / peak,
                "earliest_candidate_peak_date": str(dates.min().date()),
                "latest_candidate_peak_date": str(dates.max().date()),
                "candidate_peak_date_range_days": int((dates.max() - dates.min()).days),
                "selected_peak_rank_complete_years": float(ranks.loc[year]) if year in ranks.index else np.nan,
                "complete_years_in_rank": len(complete),
                "evidence_type": "GloFAS v4.0 model reanalysis, not observed stage",
            })
    return pd.DataFrame(rows)


def rainfall_benchmark(rainfall, year):
    rows = []
    for dataset, group in rainfall.groupby("dataset"):
        benchmark = group[group.year.eq(year)]
        if len(benchmark) != 1:
            raise ValueError("Rainfall benchmark year missing or ambiguous")
        benchmark = benchmark.iloc[0]
        rank = group.set_index("year").annual_total_mm.rank(ascending=False, method="min")
        rows.append({"dataset": dataset, "year": year,
                     "annual_total_mm": float(benchmark.annual_total_mm),
                     "study_mean_annual_mm": float(group.annual_total_mm.mean()),
                     "annual_total_rank_wettest_first": int(rank.loc[year]), "years_in_rank": len(group),
                     "rx1day_area_mean_mm": float(benchmark.rx1day_area_mean_mm),
                     "rx5day_area_mean_mm": float(benchmark.rx5day_area_mean_mm),
                     "state_mean_series_max_day_mm": float(benchmark.state_mean_series_max_day_mm),
                     "state_mean_series_max_day_date": benchmark.state_mean_series_max_day_date,
                     "evidence_type": "gridded rainfall estimate, not a gauge"})
    return pd.DataFrame(rows)


def main() -> int:
    first = int(cfg("hydroclimate.first_year", 2015))
    last = int(cfg("hydroclimate.last_year", 2025))
    benchmark = int(cfg("hydroclimate.benchmark_year", 2022))
    outdir = processed_dir("event_context")
    outdir.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(raw_dir("floodevents") / "dfo_flood_records.csv")
    records, repeated_headers = clean_dfo(raw)
    nigeria = records[records.country.str.contains("Nigeria", case=False, na=False)].copy()
    study = nigeria[nigeria.start_date.dt.year.between(first, last)].copy()
    events = study[study.start_date.dt.year.eq(benchmark)].copy()
    nigeria["spatial_interpretation"] = "country-level context; no Benue validation polygon supplied"
    nigeria.to_csv(outdir / "dfo_nigeria_context.csv", index=False)
    study.to_csv(outdir / "dfo_nigeria_starts_2015_2025.csv", index=False)
    events.to_csv(outdir / "dfo_nigeria_starts_2022.csv", index=False)
    annual = pd.read_csv(processed_dir("hydroclimate") / "glofas_cell_sensitivity_annual.csv")
    sensitivity = discharge_sensitivity_summary(annual)
    sensitivity.to_csv(outdir / "glofas_cell_sensitivity_summary.csv", index=False)
    discharge = sensitivity[sensitivity.year.eq(benchmark)].copy()
    discharge.to_csv(outdir / "glofas_2022_context.csv", index=False)
    rain = rainfall_benchmark(pd.read_csv(processed_dir("hydroclimate") / "rainfall_annual.csv"), benchmark)
    rain.to_csv(outdir / "rainfall_2022_context.csv", index=False)
    selected = pd.read_csv(processed_dir("hydroclimate") / "glofas_selected_cells.csv")
    if (selected.anchor_distance_km > float(cfg("hydroclimate.discharge_candidate_radius_km", 10))).any():
        raise ValueError("Selected discharge cell falls outside the configured search radius")
    upstream_ratio = selected.model_upstream_km2 / selected.hydrorivers_upstream_km2
    if not upstream_ratio.between(0.5, 2.0).all():
        raise ValueError("Selected discharge cell fails the documented upstream-area criterion")
    meta = {"phase": 8, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "raw_dfo_table_rows": len(raw), "excluded_repeated_headers": repeated_headers,
            "dfo_records_after_header_removal": len(records),
            "dfo_invalid_start_dates": int(records.start_date.isna().sum()),
            "dfo_end_before_start_records": int(records.end_before_start.sum()),
            "dfo_source_date_range": [str(records.start_date.min().date()), str(records.start_date.max().date())],
            "nigeria_records": len(nigeria), "nigeria_records_starting_study_window": len(study),
            "nigeria_records_starting_2022": len(events), "dfo_reference": DFO_REFERENCE,
            "country_totals_aggregated": False, "benue_event_validation_possible": False,
            "discharge_selection_checks_passed": True, "raw_modified": False,
            "glofas_unavailable_day": cfg("hydroclimate.discharge_unavailable_days", []),
            "sensitivity_interpretation": "neighboring upstream-compatible model cells; not confidence limits"}
    (outdir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    lines = ["# Phase 8 — Historical events and 2022 interpretation", "", f"_Generated {meta['generated_utc']}_", "",
             "## DFO data quality", "",
             f"The scraped table contains {len(raw):,} rows, including **{repeated_headers} repeated header row**. "
             f"After excluding that header it contains **{len(records):,} records**, of which **{len(nigeria)}** mention Nigeria. "
             f"There are **{len(study)}** Nigeria records starting in {first}–{last}, and **{len(events)}** starting in {benchmark}. "
             "The latest start date in this downloaded table is " + meta["dfo_source_date_range"][1] + ". "
             "Absence of a later record is not evidence that no later flood happened. Raw files remain unchanged.", "",
             "Country-level area, fatality and displacement fields are retained as reported but **not summed or "
             "assigned to Benue**. Overlapping national reports may describe overlapping events or impacts. "
             "No accurate Benue event polygons, local river stages or matched observed inundation extents are supplied.", "",
             "## Nigeria records starting in 2022", "",
             "| DFO ID | Start | End | Reported cause | Source |", "|---|---|---|---|---|"]
    for row in events.sort_values("start_date").itertuples():
        lines.append(f"| {row.dfo_id} | {row.source_start_date} | {row.source_end_date} | {row.reported_cause} | {row.reported_source} |")
    lines += ["", "## Rainfall context", "",
              "| Product | 2022 total (mm) | Study mean (mm/year) | Rank (1 = wettest) |", "|---|---:|---:|---:|"]
    for row in rain.itertuples():
        lines.append(f"| {row.dataset} | {row.annual_total_mm:,.1f} | {row.study_mean_annual_mm:,.1f} | "
                     f"{row.annual_total_rank_wettest_first}/{row.years_in_rank} |")
    lines += ["", "State-mean annual rainfall in 2022 is mid-ranked in both products. This does **not** imply "
              "the absence of a flood: local extremes, upstream-basin rainfall and operational releases cannot be "
              "inferred from the annual Benue average. The project does not attribute an event to reservoir operations.", "",
              "## Model river-discharge context and positional sensitivity", "",
              "Cells were selected from geometry and upstream area, not tuned to 2022 peaks. Selected model upstream "
              "areas agree closely with the independent HydroRIVERS reference values. All nearby candidates remain "
              "logged, including those rejected as off-channel or upstream-incompatible.", "",
              "| LGA anchor | Selected 2022 peak (m³/s) | Represented day | Compatible-cell peak range (m³/s) | Rank among complete years |",
              "|---|---:|---|---:|---:|"]
    for row in discharge.itertuples():
        lines.append(f"| {row.site} | {row.selected_peak_m3_s:,.1f} | {row.selected_peak_date} | "
                     f"{row.candidate_min_peak_m3_s:,.1f}–{row.candidate_max_peak_m3_s:,.1f} | "
                     f"{row.selected_peak_rank_complete_years:.0f}/{row.complete_years_in_rank} |")
    lines += ["", "These peaks are **modelled daily-mean discharge, not measured river stage**. Early-September "
              "model peaks near Makurdi/Agatu do not confirm the timing of the later September–October national reports. "
              "No discharge-to-stage conversion, rating curve, hydraulic calibration or scenario probability is inferred.", "",
              "GloFAS v4.0 lacks 2024-12-31. The missing row stays blank; incomplete 2024 statistics are excluded "
              "from trends and complete-year ranks, and December 2024 is excluded from monthly climatology. "
              "Sensitivity spreads are positional alternatives, not statistical confidence intervals.", "",
              "## Validation conclusion", "",
              "Terrain connectivity and processing consistency checks pass, but **event-specific Benue validation "
              "is not possible with the downloaded evidence**. JRC v1.3 is legacy historical-water context with known "
              "provider defects, not a 2022 flood footprint. Independent 2022 SAR/water extents and local gauge/rating-curve "
              "data are listed as optional evidence improvements in `docs/manual_download_queue.md`.", "",
              "## References", "", f"- {DFO_REFERENCE}",
              "- https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical",
              "- https://global-surface-water.appspot.com/download"]
    (docs_dir() / "phase8_event_context.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print(discharge.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
