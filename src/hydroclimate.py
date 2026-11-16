"""Phase 3: auditable rainfall extremes, seasonality and model-discharge context.

Only native-grid rainfall values intersecting Benue are loaded. Spatial
statistics use polygon-overlap areas in EPSG:32632, not an unweighted mean of
grid centres. Extremes are calculated per cell before spatial averaging.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr
from scipy.stats import kendalltau, theilslopes
from shapely.geometry import Point, box
from shapely.ops import nearest_points

from .config import ANALYSIS_CRS, GEO_CRS, cfg, docs_dir, interim_dir, processed_dir, raw_dir


ERA5_DOC = "https://confluence.ecmwf.int/spaces/CKB/pages/140385202/ERA5-Land+data+documentation"
GLOFAS_DOC = "https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical"
FIRST = int(cfg("hydroclimate.first_year", 2015))
LAST = int(cfg("hydroclimate.last_year", 2025))
YEARS = list(range(FIRST, LAST + 1))
EXPECTED_DAYS = pd.date_range(f"{FIRST}-01-01", f"{LAST}-12-31", freq="D").as_unit("ns")
HOUR_NS = 3_600_000_000_000
DAY_NS = 24 * HOUR_NS


def spatial_subset(ds: xr.Dataset, bounds) -> xr.Dataset:
    """Keep every native cell whose footprint can touch the state bounds."""
    minx, miny, maxx, maxy = bounds
    lat = ds.latitude.values
    lon = ds.longitude.values
    dy = float(np.median(np.abs(np.diff(lat))))
    dx = float(np.median(np.abs(np.diff(lon))))
    iy = np.flatnonzero((lat + dy / 2 >= miny) & (lat - dy / 2 <= maxy))
    ix = np.flatnonzero((lon + dx / 2 >= minx) & (lon - dx / 2 <= maxx))
    if not len(iy) or not len(ix):
        raise ValueError("Rainfall grid does not cover Benue")
    return ds.isel(latitude=slice(iy[0], iy[-1] + 1), longitude=slice(ix[0], ix[-1] + 1))


def grid_overlap_areas(lat, lon, state: gpd.GeoDataFrame):
    """Native cell/state overlap areas in square metres and a tidy cell table."""
    lat, lon = np.asarray(lat), np.asarray(lon)
    dy = float(np.median(np.abs(np.diff(lat))))
    dx = float(np.median(np.abs(np.diff(lon))))
    cells = gpd.GeoDataFrame(
        {"row": np.repeat(np.arange(len(lat)), len(lon)),
         "col": np.tile(np.arange(len(lon)), len(lat)),
         "latitude": np.repeat(lat, len(lon)), "longitude": np.tile(lon, len(lat))},
        geometry=[box(x - dx / 2, y - dy / 2, x + dx / 2, y + dy / 2)
                  for y in lat for x in lon], crs=GEO_CRS,
    ).to_crs(ANALYSIS_CRS)
    geom = state.to_crs(ANALYSIS_CRS).geometry.union_all()
    cells["overlap_m2"] = cells.geometry.intersection(geom).area
    areas = cells.overlap_m2.to_numpy().reshape(len(lat), len(lon))
    cells["state_weight"] = cells.overlap_m2 / cells.overlap_m2.sum()
    coverage = float(cells.overlap_m2.sum() / geom.area)
    if not 0.999 < coverage < 1.001:
        raise ValueError(f"Unexpected rainfall-grid overlap coverage: {coverage:.6f}")
    return areas, pd.DataFrame(cells.drop(columns="geometry")), coverage


def weighted_mean(values: np.ndarray, areas: np.ndarray) -> np.ndarray:
    """Require all positive-weight cells; never silently renormalize missing data."""
    values = np.asarray(values, dtype="float64")
    use = areas > 0
    selected = values[..., use]
    result = (np.where(np.isfinite(selected), selected, 0) * areas[use]).sum(axis=-1) / areas.sum()
    return np.where(np.isfinite(selected).all(axis=-1), result, np.nan)


def deaccumulate_era5(values, times, previous=None, previous_time=None):
    """Convert forecast cumulative metres into hour-ending increments.

    At 01 UTC a new forecast begins, so the value is already a one-hour
    accumulation. Other hours, including 00 UTC, are differenced from the
    preceding cumulative field. The first unavailable predecessor stays NaN.
    """
    times = pd.DatetimeIndex(times).as_unit("ns")
    values = np.asarray(values, dtype="float64")
    increments = np.full_like(values, np.nan)
    if len(values) > 1:
        contiguous = np.diff(times.asi8) == HOUR_NS
        increments[1:][contiguous] = np.diff(values, axis=0)[contiguous]
    if previous is not None and times.asi8[0] - pd.Timestamp(previous_time).value == HOUR_NS:
        increments[0] = values[0] - previous
    restart = times.hour == 1
    increments[restart] = values[restart]
    return increments


def _write_nc(ds: xr.Dataset, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    enc = {name: {"zlib": True, "complevel": 4} for name in ds.data_vars}
    ds.to_netcdf(target, engine="netcdf4", encoding=enc)


def _rainfall_statistics(label, data, times, areas, lat, lon, hourly_max=None):
    times = pd.DatetimeIndex(times).as_unit("ns")
    if times.has_duplicates or not times.equals(EXPECTED_DAYS):
        raise ValueError(f"{label}: daily dates must cover the complete study window exactly")
    data = np.asarray(data, dtype="float64")
    use = areas > 0
    invalid = int((~np.isfinite(data[:, use])).sum())
    negative = int((data[:, use] < 0).sum())
    if invalid or negative:
        raise ValueError(f"{label}: {invalid} missing and {negative} negative state cell-days")
    wet_day = float(cfg("hydroclimate.wet_day_mm", 1))
    percentile = float(cfg("hydroclimate.wet_day_percentile", 95))
    threshold = np.nanpercentile(np.where(data >= wet_day, data, np.nan), percentile, axis=0)
    state_daily = weighted_mean(data, areas)
    series = pd.Series(state_daily, index=times, name="rainfall_mm")
    # Rolling maxima use complete five-day windows, including adjacent years.
    rolling5 = pd.DataFrame(data.reshape(len(data), -1), index=times).rolling(5).sum().to_numpy()
    rolling5 = rolling5.reshape(data.shape)
    rows, grids = [], []
    for year in YEARS:
        select = times.year == year
        annual = data[select]
        total = annual.sum(axis=0)
        rx1 = annual.max(axis=0)
        rx5 = np.nanmax(rolling5[select], axis=0)
        r95 = np.where(annual > threshold, annual, 0).sum(axis=0)
        grid = {"annual_total_mm": total, "rx1day_mm": rx1, "rx5day_mm": rx5,
                "wet_days": (annual >= wet_day).sum(axis=0), "study_window_r95p_mm": r95}
        for cutoff in cfg("hydroclimate.heavy_day_mm", [10, 20]):
            grid[f"r{float(cutoff):g}_days"] = (annual >= cutoff).sum(axis=0)
        row = {"dataset": label, "year": year, "days": int(select.sum()),
               "annual_total_mm": float(weighted_mean(total, areas)),
               "rx1day_area_mean_mm": float(weighted_mean(rx1, areas)),
               "rx5day_area_mean_mm": float(weighted_mean(rx5, areas)),
               "wet_days_area_mean": float(weighted_mean(grid["wet_days"], areas)),
               "study_window_r95p_area_mean_mm": float(weighted_mean(r95, areas)),
               "state_mean_series_max_day_mm": float(series[select].max()),
               "state_mean_series_max_day_date": str(series[select].idxmax().date())}
        for key in grid:
            if key.startswith("r") and key.endswith("_days"):
                row[key + "_area_mean"] = float(weighted_mean(grid[key], areas))
        if hourly_max is not None:
            row["rx1hour_area_mean_mm"] = float(weighted_mean(hourly_max[year], areas))
        rows.append(row)
        grids.append(grid)

    annual_grid = xr.Dataset(
        {key: (("year", "latitude", "longitude"), np.stack([g[key] for g in grids]).astype("float32"))
         for key in grids[0]}, coords={"year": YEARS, "latitude": lat, "longitude": lon},
        attrs={"source": label, "analysis": "native-grid cell statistics, not gauge observations",
               "study_window": f"{FIRST}-{LAST}", "percentile_reference": f"wet days in {FIRST}-{LAST}",
               "wet_day_threshold_mm": wet_day, "area_crs": ANALYSIS_CRS},
    )
    annual_grid["state_overlap_m2"] = (("latitude", "longitude"), areas)
    annual_grid["wet_day_p95_mm"] = (("latitude", "longitude"), threshold.astype("float32"))
    for name in annual_grid:
        annual_grid[name].attrs["units"] = "m2" if name == "state_overlap_m2" else (
            "days" if name.endswith("days") else "mm")
    outdir = processed_dir("hydroclimate")
    _write_nc(annual_grid, outdir / f"{label.lower()}_annual_grid.nc")
    daily = pd.DataFrame({"date": times.strftime("%Y-%m-%d"), "dataset": label,
                          "state_mean_rainfall_mm": state_daily})
    monthly = series.resample("MS").sum().rename("rainfall_total_mm").to_frame()
    monthly["dataset"] = label
    monthly["year"] = monthly.index.year
    monthly["month"] = monthly.index.month
    monthly["days"] = series.resample("MS").count()
    monthly.index.name = "month_start"
    return pd.DataFrame(rows), daily, monthly.reset_index(), {
        "dataset": label, "daily_records": len(times), "missing_state_cell_days": invalid,
        "negative_state_cell_days": negative, "weighted_cells": int(use.sum()),
        "wet_day_p95_area_mean_mm": float(weighted_mean(threshold, areas)),
    }


def process_chirps(state):
    parts, times = [], []
    outdir = processed_dir("hydroclimate")
    bounds = state.to_crs(GEO_CRS).total_bounds
    areas = cells = lat = lon = None
    for year in YEARS:
        path = raw_dir("rainfall") / f"chirps-v2.0.{year}.days_p25.nc"
        with xr.open_dataset(path) as ds:
            sub = spatial_subset(ds, bounds)
            if ds.precip.attrs.get("units") != "mm/day":
                raise ValueError("CHIRPS units are not mm/day")
            if lat is None:
                lat, lon = sub.latitude.values, sub.longitude.values
                areas, cells, coverage = grid_overlap_areas(lat, lon, state)
            else:
                np.testing.assert_array_equal(lat, sub.latitude.values)
                np.testing.assert_array_equal(lon, sub.longitude.values)
            parts.append(sub.precip.transpose("time", "latitude", "longitude").values)
            times.extend(pd.DatetimeIndex(sub.time.values))
        print(f"[rainfall] CHIRPS {year}: {len(parts[-1])} days")
    cells.to_csv(outdir / "chirps_grid_weights.csv", index=False)
    data = np.concatenate(parts, axis=0).astype("float32")
    clean = xr.Dataset({"rainfall_mm": (("time", "latitude", "longitude"), data)},
                       coords={"time": times, "latitude": lat, "longitude": lon},
                       attrs={"source": "CHIRPS v2.0 daily 0.25 degree", "raw_modified": "false"})
    _write_nc(clean, interim_dir("hydroclimate") / "chirps_daily_benue_2015_2025.nc")
    annual, daily, monthly, qc = _rainfall_statistics("CHIRPS", data, times, areas, lat, lon)
    qc["grid_overlap_fraction"] = coverage
    return annual, daily, monthly, qc


def process_era5(state):
    paths = [raw_dir("era5hourly") / f"reanalysis-era5-land_tp_{year}{month:02d}_benue.nc"
             for year in YEARS for month in range(1, 13)]
    boundary = raw_dir("era5hourly") / "reanalysis-era5-land_tp_20260101_00_benue.nc"
    if not boundary.exists():
        raise FileNotFoundError("Need the 2026-01-01 00 UTC boundary field to complete 2025-12-31")
    paths.append(boundary)
    bounds = state.to_crs(GEO_CRS).total_bounds
    lat = lon = areas = previous = previous_time = None
    dates, daily_parts, hourly_rows = [], [], []
    hour_max = {}
    small_negative = large_negative = 0
    for path in paths:
        with xr.open_dataset(path) as ds:
            sub = spatial_subset(ds, bounds)
            if ds.tp.attrs.get("units") != "m" or ds.tp.attrs.get("GRIB_stepType") != "accum":
                raise ValueError("Unexpected ERA5-Land precipitation units/accumulation metadata")
            if lat is None:
                lat, lon = sub.latitude.values, sub.longitude.values
                areas, cells, coverage = grid_overlap_areas(lat, lon, state)
            else:
                np.testing.assert_array_equal(lat, sub.latitude.values)
                np.testing.assert_array_equal(lon, sub.longitude.values)
            times = pd.DatetimeIndex(sub.valid_time.values).as_unit("ns")
            if times.has_duplicates or (len(times) > 1 and not (np.diff(times.asi8) == HOUR_NS).all()):
                raise ValueError(f"Non-contiguous ERA5-Land timestamps: {path.name}")
            raw = sub.tp.transpose("valid_time", "latitude", "longitude").values.astype("float64")
        inc = deaccumulate_era5(raw, times, previous, previous_time)
        small = (inc < 0) & (inc >= -1e-7)
        large = inc < -1e-7
        small_negative += int(small[:, areas > 0].sum())
        large_negative += int(large[:, areas > 0].sum())
        # Only quantisation-scale negatives are set to zero; all larger
        # negatives invalidate their hours and are a fatal quality flag.
        inc[small] = 0
        inc[large] = np.nan
        previous, previous_time = raw[-1], times[-1]
        keep_daily = (times.hour == 0) & (times > pd.Timestamp(f"{FIRST}-01-01"))
        daily_parts.append(raw[keep_daily] * 1000)
        dates.extend(pd.DatetimeIndex(times.asi8[keep_daily] - DAY_NS))
        hour_date = pd.DatetimeIndex(times.asi8 - 1)
        keep_hour = (hour_date.asi8 >= EXPECTED_DAYS.asi8[0]) & (hour_date.asi8 < EXPECTED_DAYS.asi8[-1] + DAY_NS)
        mean_inc = weighted_mean(inc * 1000, areas)
        for time, value in zip(times[keep_hour], mean_inc[keep_hour]):
            hourly_rows.append({"interval_end_utc": time, "hourly_rainfall_mm": value})
        for year in np.unique(hour_date[keep_hour].year):
            subset = keep_hour & (hour_date.year == year)
            maximum = np.nanmax(inc[subset] * 1000, axis=0)
            hour_max[int(year)] = np.fmax(hour_max.get(int(year), np.full_like(maximum, np.nan)), maximum)
    if large_negative:
        raise ValueError(f"ERA5-Land has {large_negative} non-quantisation negative hour increments")
    data = np.concatenate(daily_parts, axis=0).astype("float32")
    cells.to_csv(processed_dir("hydroclimate") / "era5land_grid_weights.csv", index=False)
    daily_ds = xr.Dataset({"rainfall_mm": (("time", "latitude", "longitude"), data)},
                          coords={"time": dates, "latitude": lat, "longitude": lon},
                          attrs={"source": "ERA5-Land hourly cumulative precipitation",
                                 "daily_rule": "00 UTC accumulation assigned to previous calendar day; m x 1000",
                                 "documentation": ERA5_DOC, "raw_modified": "false"})
    _write_nc(daily_ds, interim_dir("hydroclimate") / "era5land_daily_benue_2015_2025.nc")
    annual, daily, monthly, qc = _rainfall_statistics("ERA5Land", data, dates, areas, lat, lon, hour_max)
    hourly = pd.DataFrame(hourly_rows).set_index("interval_end_utc")
    expected_hours = pd.date_range(f"{FIRST}-01-01 01:00", f"{LAST + 1}-01-01 00:00", freq="h").as_unit("ns")
    if not hourly.index.equals(expected_hours) or hourly.hourly_rainfall_mm.isna().any():
        raise ValueError("ERA5-Land deaccumulated hours are incomplete")
    hourly.to_csv(processed_dir("hydroclimate") / "era5land_hourly_state_mean.csv")
    sums = hourly.groupby(pd.DatetimeIndex(hourly.index.as_unit("ns").asi8 - 1).normalize()).hourly_rainfall_mm.sum()
    error = float(np.max(np.abs(sums.to_numpy() - daily.state_mean_rainfall_mm.to_numpy())))
    if error > 0.01:
        raise ValueError(f"ERA5-Land hourly/daily totals disagree by {error:.5f} mm")
    qc.update({"grid_overlap_fraction": coverage, "deaccumulated_hours": len(hourly),
               "quantisation_negative_increments_clamped": small_negative,
               "other_negative_increments": large_negative, "hourly_daily_max_abs_error_mm": error})
    # This supporting monthly product has a documented provider issue in
    # Sep 2022-Feb 2024. Compare it, but never use it to replace hourly totals.
    comparison = []
    for path in sorted(raw_dir("wapor").glob("*.nc")):
        with xr.open_dataset(path) as ds:
            if "tp" not in ds or "valid_time" not in ds:
                continue
            sub = spatial_subset(ds, bounds)
            monthly_values = weighted_mean(sub.tp.values * 1000, areas)
            for time, mean in zip(pd.DatetimeIndex(sub.valid_time.values), monthly_values):
                matches = monthly[(monthly.year == time.year) & (monthly.month == time.month)]
                if matches.empty:
                    continue
                correct = float(matches.rainfall_total_mm.iloc[0])
                product = float(mean * time.days_in_month)
                comparison.append({"month_start": str(time.date()), "hourly_derived_total_mm": correct,
                                   "supporting_monthly_product_total_mm": product,
                                   "difference_mm": product - correct,
                                   "provider_known_issue_window": pd.Timestamp("2022-09-01") <= time <= pd.Timestamp("2024-02-01")})
    pd.DataFrame(comparison).to_csv(processed_dir("hydroclimate") / "era5land_monthly_product_qc.csv", index=False)
    return annual, daily, monthly, qc


def select_discharge_cells(state):
    """Choose virtual model cells using geometry and model upstream area only.

    The nearest cell within 10 km of the river anchor whose model upstream
    area is between half and twice the HydroRIVERS area is selected. This
    avoids tiny off-channel cells without tuning to 2022 discharge peaks.
    All nearby alternatives are retained for positional sensitivity.
    """
    gpkg = processed_dir("study_area") / "benue_study_area.gpkg"
    lgas = gpd.read_file(gpkg, layer="lgas").to_crs(ANALYSIS_CRS)
    with xr.open_dataset(raw_dir("glofas") / f"cems-glofas-historical_benue_{FIRST}.nc") as ds:
        lat, lon = ds.latitude.values, ds.longitude.values
    with xr.open_dataset(raw_dir("glofas") / "uparea_glofas_v4_0.nc") as ds:
        upstream = ds.uparea.sel(latitude=lat, longitude=lon, method="nearest", tolerance=1e-5).values / 1e6
    xx, yy = np.meshgrid(lon, lat)
    centres = gpd.GeoDataFrame(
        {"row": np.repeat(np.arange(len(lat)), len(lon)), "col": np.tile(np.arange(len(lon)), len(lat)),
         "latitude": yy.ravel(), "longitude": xx.ravel(), "model_upstream_km2": upstream.ravel()},
        geometry=gpd.points_from_xy(xx.ravel(), yy.ravel()), crs=GEO_CRS,
    ).to_crs(ANALYSIS_CRS)
    rivers = gpd.read_file(raw_dir("hydrology") / "HydroRIVERS_v10_af.gdb",
                          layer="HydroRIVERS_v10_af", bbox=tuple(state.to_crs(GEO_CRS).total_bounds)).to_crs(ANALYSIS_CRS)
    selected, all_candidates = [], []
    radius = float(cfg("hydroclimate.discharge_candidate_radius_km", 10))
    for name in cfg("hydroclimate.discharge_lgas", ["Makurdi", "Katsina-Ala", "Agatu"]):
        lga = lgas[lgas.lga_name.eq(name)]
        if len(lga) != 1:
            raise ValueError(f"Discharge LGA missing or ambiguous: {name}")
        geom = lga.geometry.iloc[0]
        reaches = rivers[rivers.intersects(geom)].copy()
        reaches = reaches[reaches.ORD_STRA == reaches.ORD_STRA.max()]
        reference = geom.representative_point()
        reaches["distance_m"] = reaches.geometry.distance(reference)
        reach = reaches.sort_values(["distance_m", "HYRIV_ID"]).iloc[0]
        anchor = nearest_points(reference, reach.geometry.intersection(geom))[1]
        expected_upstream = float(reach.UPLAND_SKM)
        candidates = centres[centres.geometry.distance(anchor) <= radius * 1000].copy()
        candidates["site"] = name
        candidates["anchor_distance_km"] = candidates.geometry.distance(anchor) / 1000
        candidates["hydrorivers_distance_km"] = candidates.geometry.distance(reaches.geometry.union_all()) / 1000
        candidates["hydrorivers_upstream_km2"] = expected_upstream
        candidates["upstream_ratio"] = candidates.model_upstream_km2 / expected_upstream
        candidates["upstream_compatible"] = candidates.upstream_ratio.between(0.5, 2.0)
        compatible = candidates[candidates.upstream_compatible].sort_values(["anchor_distance_km", "row", "col"])
        if compatible.empty:
            raise ValueError(f"No upstream-area-compatible GloFAS cell near {name}; needs manual review")
        chosen = compatible.iloc[0]
        candidates["selected"] = (candidates.row == chosen.row) & (candidates.col == chosen.col)
        anchor_wgs = gpd.GeoSeries([anchor], crs=ANALYSIS_CRS).to_crs(GEO_CRS).iloc[0]
        selected.append({"site": name, "row": int(chosen.row), "col": int(chosen.col),
                         "latitude": float(chosen.latitude), "longitude": float(chosen.longitude),
                         "model_upstream_km2": float(chosen.model_upstream_km2),
                         "hydrorivers_upstream_km2": expected_upstream, "hydrorivers_id": int(reach.HYRIV_ID),
                         "hydrorivers_order": int(reach.ORD_STRA), "anchor_latitude": anchor_wgs.y,
                         "anchor_longitude": anchor_wgs.x, "anchor_distance_km": float(chosen.anchor_distance_km),
                         "hydrorivers_distance_km": float(chosen.hydrorivers_distance_km),
                         "evidence_type": "virtual GloFAS v4.0 model cell, not a gauge"})
        all_candidates.append(pd.DataFrame(candidates.drop(columns="geometry")))
    return pd.DataFrame(selected), pd.concat(all_candidates, ignore_index=True)


def check_discharge_calendar(days, expected, allowed_missing=()):
    """Accept only explicitly documented missing dates; never create values."""
    days = pd.DatetimeIndex(days).as_unit("ns")
    expected = pd.DatetimeIndex(expected).as_unit("ns")
    missing = expected.difference(days)
    allowed = pd.DatetimeIndex(allowed_missing).as_unit("ns")
    if days.has_duplicates or len(days.difference(expected)) or len(missing.difference(allowed)):
        raise ValueError("Unexpected GloFAS dates or gaps; source review required, never interpolated")
    return missing


def process_discharge(state):
    outdir = processed_dir("hydroclimate")
    selected, candidates = select_discharge_cells(state)
    selected.to_csv(outdir / "glofas_selected_cells.csv", index=False)
    candidates.to_csv(outdir / "glofas_candidate_cells.csv", index=False)
    compatible = candidates[candidates.upstream_compatible].reset_index(drop=True)
    allowed_missing = cfg("hydroclimate.discharge_unavailable_days", [])
    series_parts = []
    for year in YEARS:
        paths = [raw_dir("glofas") / f"cems-glofas-historical_benue_{year}.nc"]
        if year == 2024:
            boundary = raw_dir("glofas") / "cems-glofas-historical_benue_20241231_boundary.nc"
            if boundary.exists():
                paths.append(boundary)
        time_parts, value_parts = [], []
        for path in paths:
            with xr.open_dataset(path) as ds:
                if ds.avg_dis.attrs.get("GRIB_configuration") != "v4.0" or ds.avg_dis.attrs.get("GRIB_stepType") != "avg":
                    raise ValueError("GloFAS version or daily-mean semantics changed")
                time_parts.append(ds.valid_time.values.astype("datetime64[ns]"))
                value_parts.append(ds.avg_dis.isel(
                    latitude=xr.DataArray(compatible.row.to_numpy(), dims="cell"),
                    longitude=xr.DataArray(compatible.col.to_numpy(), dims="cell")
                ).transpose("valid_time", "cell").values)
        times = pd.DatetimeIndex(np.concatenate(time_parts)).as_unit("ns")
        vals = np.concatenate(value_parts, axis=0)
        order = np.argsort(times.asi8)
        times, vals = times[order], vals[order]
        # The timestamp ends the preceding 24-hour mean interval.
        days = pd.DatetimeIndex(times.asi8 - DAY_NS)
        expected = pd.date_range(f"{year}-01-01", f"{year}-12-31").as_unit("ns")
        missing = check_discharge_calendar(days, expected, allowed_missing)
        if len(missing):
            print(f"[discharge] {year}: documented missing days {missing.strftime('%Y-%m-%d').tolist()}; not filled")
        for index, candidate in compatible.iterrows():
            values = vals[:, index]
            if (~np.isfinite(values)).any() or (values < 0).any():
                raise ValueError(f"Missing/negative GloFAS discharge near {candidate.site}")
            series_parts.append(pd.DataFrame({"site": candidate.site, "latitude": candidate.latitude,
                                             "longitude": candidate.longitude, "selected": candidate.selected,
                                             "date": days, "interval_end_utc": times,
                                             "discharge_m3_s": values, "source_record_present": True}))
    all_series = pd.concat(series_parts, ignore_index=True)
    # An explicit calendar row represents the gap, but its discharge remains
    # NaN. Site metadata and interval dates are not measurements.
    calendar_parts = []
    for (site, latitude, longitude, chosen), group in all_series.groupby(["site", "latitude", "longitude", "selected"]):
        check_discharge_calendar(group.date, EXPECTED_DAYS, allowed_missing)
        calendar = group.set_index("date").reindex(EXPECTED_DAYS)
        calendar.index.name = "date"
        calendar["site"], calendar["latitude"], calendar["longitude"] = site, latitude, longitude
        calendar["selected"] = bool(chosen)
        calendar["source_record_present"] = calendar.discharge_m3_s.notna()
        calendar["interval_end_utc"] = pd.DatetimeIndex(EXPECTED_DAYS.asi8 + DAY_NS)
        calendar_parts.append(calendar.reset_index())
    all_series = pd.concat(calendar_parts, ignore_index=True)
    main = all_series[all_series.selected].copy().sort_values(["site", "date"])
    for _, group in main.groupby("site"):
        if not pd.DatetimeIndex(group.date).equals(EXPECTED_DAYS):
            raise ValueError("Selected GloFAS cell series is incomplete")
    main.to_csv(outdir / "glofas_daily_selected.csv", index=False)
    all_series.to_csv(outdir / "glofas_daily_compatible_candidates.csv", index=False)
    rows = []
    for (site, latitude, longitude), group in all_series.groupby(["site", "latitude", "longitude"]):
        for year, subset in group.groupby(group.date.dt.year):
            peak = subset.loc[subset.discharge_m3_s.idxmax()]
            rows.append({"site": site, "latitude": latitude, "longitude": longitude,
                         "selected": bool(subset.selected.iloc[0]), "year": int(year),
                         "days": int(subset.discharge_m3_s.count()), "expected_days": len(subset),
                         "missing_days": int(subset.discharge_m3_s.isna().sum()),
                         "complete_year": bool(subset.discharge_m3_s.notna().all()),
                         "mean_discharge_m3_s": float(subset.discharge_m3_s.mean()),
                         "peak_discharge_m3_s": float(peak.discharge_m3_s), "peak_date": str(peak.date.date())})
    sensitivity = pd.DataFrame(rows)
    sensitivity.to_csv(outdir / "glofas_cell_sensitivity_annual.csv", index=False)
    annual = sensitivity[sensitivity.selected].copy()
    annual.to_csv(outdir / "glofas_annual_selected.csv", index=False)
    monthly = main.assign(month_start=main.date.dt.to_period("M").dt.to_timestamp()).groupby(
        ["site", "month_start"]).agg(mean_discharge_m3_s=("discharge_m3_s", "mean"),
                                     max_discharge_m3_s=("discharge_m3_s", "max"),
                                     days=("discharge_m3_s", "count"), expected_days=("date", "size")).reset_index()
    monthly["missing_days"] = monthly.expected_days - monthly.days
    monthly["complete_month"] = monthly.missing_days == 0
    monthly["year"] = monthly.month_start.dt.year
    monthly["month"] = monthly.month_start.dt.month
    monthly.to_csv(outdir / "glofas_monthly_selected.csv", index=False)
    return annual, monthly, {"dataset": "GloFAS v4.0", "selected_sites": len(selected),
                             "calendar_days_per_site": len(EXPECTED_DAYS),
                             "valid_daily_records_per_site": int(main.groupby("site").discharge_m3_s.count().min()),
                             "missing_selected_values": int(main.discharge_m3_s.isna().sum()),
                             "unavailable_days": sorted(main.loc[main.discharge_m3_s.isna(), "date"].dt.strftime("%Y-%m-%d").unique().tolist()),
                             "interval_rule": "valid_time - 1 day labels the preceding 24-hour mean",
                             "selection": "nearest upstream-area-compatible cell to HydroRIVERS/LGA anchor",
                             "candidate_cells": len(candidates), "compatible_candidate_cells": len(compatible)}


def trend_table(rain, discharge):
    rows = []
    groups = [(label, frame, "annual_total_mm", "mm/year per calendar year")
              for label, frame in rain.groupby("dataset")]
    groups += [("GloFAS " + label, frame, "peak_discharge_m3_s", "m3/s per calendar year")
               for label, frame in discharge.groupby("site")]
    for label, frame, metric, unit in groups:
        if "complete_year" in frame:
            frame = frame[frame.complete_year].copy()
        frame = frame.sort_values("year")
        slope, intercept, lower, upper = theilslopes(frame[metric], frame.year, alpha=0.95)
        tau, p = kendalltau(frame.year, frame[metric])
        rows.append({"series": label, "metric": metric, "years": len(frame),
                     "theil_sen_slope": slope, "slope_lower_95": lower, "slope_upper_95": upper,
                     "kendall_tau": tau, "kendall_p_exploratory": p, "slope_units": unit,
                     "caution": "short-record descriptive trend; incomplete years excluded; autocorrelation limits inference"})
    return pd.DataFrame(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=["rainfall", "discharge"])
    parser.add_argument("--reuse-rainfall", action="store_true",
                        help="use already checked rainfall tables while completing discharge/reporting")
    args = parser.parse_args()
    outdir = processed_dir("hydroclimate")
    outdir.mkdir(parents=True, exist_ok=True)
    state = gpd.read_file(processed_dir("study_area") / "benue_study_area.gpkg", layer="state")
    quality = []
    if args.only != "discharge":
        if args.reuse_rainfall:
            rain = pd.read_csv(outdir / "rainfall_annual.csv")
            monthly_rain = pd.read_csv(outdir / "rainfall_monthly.csv", parse_dates=["month_start"])
            quality.extend(json.loads((outdir / "metadata_rainfall.json").read_text(encoding="utf-8"))["quality_checks"])
        else:
            chirps = process_chirps(state)
            era5 = process_era5(state)
            rain = pd.concat([chirps[0], era5[0]], ignore_index=True)
            rain.to_csv(outdir / "rainfall_annual.csv", index=False)
            pd.concat([chirps[1], era5[1]], ignore_index=True).to_csv(outdir / "rainfall_daily_state_mean.csv", index=False)
            monthly_rain = pd.concat([chirps[2], era5[2]], ignore_index=True)
            monthly_rain.to_csv(outdir / "rainfall_monthly.csv", index=False)
            quality.extend([chirps[3], era5[3]])
            joined = chirps[1].state_mean_rainfall_mm.to_frame("chirps").join(
                era5[1].state_mean_rainfall_mm.to_frame("era5land"))
            quality.append({"check": "rainfall product comparison", "daily_state_mean_correlation": float(joined.corr().iloc[0, 1]),
                            "era5land_minus_chirps_mean_annual_mm": float(era5[0].annual_total_mm.mean() - chirps[0].annual_total_mm.mean()),
                            "caution": "agreement between gridded estimates is not gauge validation"})
    if args.only != "rainfall":
        discharge, monthly_discharge, qc = process_discharge(state)
        quality.append(qc)
    if args.only is None:
        trend_table(rain, discharge).to_csv(outdir / "descriptive_trends.csv", index=False)
        climate = monthly_rain.groupby(["dataset", "month"]).rainfall_total_mm.agg(["mean", "min", "max"]).reset_index()
        climate.to_csv(outdir / "rainfall_monthly_climatology.csv", index=False)
        monthly_discharge[monthly_discharge.complete_month].groupby(["site", "month"]).mean_discharge_m3_s.agg(["mean", "min", "max", "count"]).reset_index().to_csv(
            outdir / "glofas_monthly_climatology.csv", index=False)
    meta = {"phase": 3, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "study_window": f"{FIRST}-{LAST}", "area_crs": ANALYSIS_CRS, "raw_modified": False, "quality_checks": quality,
            "references": [ERA5_DOC, GLOFAS_DOC]}
    suffix = "" if args.only is None else "_" + args.only
    (outdir / f"metadata{suffix}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    if args.only is None:
        lines = ["# Phase 3 — Rainfall and discharge evidence", "", f"_Generated {meta['generated_utc']}_", "",
                 "## Scope", "", "Complete 2015–2025 native-grid daily rainfall and virtual river-discharge context. "
                 "CHIRPS and ERA5-Land are gridded rainfall estimates; GloFAS is a model reanalysis, not an observed stage gauge.", "",
                 "GloFAS has **4,017 available days per site** and one explicit gap, **31 December 2024**. "
                 "A version-matched single-day request was rejected by the store, while both adjacent dates passed its "
                 "cost/validity check. No interpolation or model-version substitution was used. The missing calendar row "
                 "is retained with blank discharge. Incomplete 2024 annual statistics are flagged and excluded from trends; "
                 "December 2024 is excluded from the monthly climatology.", "",
                 "## Timing and units", "", "- CHIRPS daily precipitation: mm/day, retained on source dates.",
                 "- ERA5-Land: daily total is the following day's 00 UTC accumulation multiplied by 1000. Hourly "
                 "increments are differenced within each forecast; 01 UTC resets the accumulation. The boundary field "
                 "valid at 2026-01-01 00 UTC completes rainfall for 2025-12-31 only.",
                 "- GloFAS: the stored valid time ends the last-24-hour mean. The analysis date is valid time minus one day; "
                 "discharge is m³/s. No discharge-to-stage conversion is attempted without a rating curve.", "",
                 "## Spatial and extreme statistics", "", "Cell/state overlaps are calculated in UTM Zone 32N. Cell extremes "
                 "are calculated first, then overlap-area averaged. The maximum of the state-mean daily series is a separate column. "
                 "Wet days are ≥1 mm; heavy-day counts use ≥10 and ≥20 mm. R95p-style totals use cell wet-day 95th percentiles "
                 "from the short 2015–2025 study window, not a standard 30-year climate-normal reference.", "",
                 "## Mean annual rainfall", "", "| Product | 2015–2025 mean (mm) | 2022 total (mm) | 2022 rank (1 = wettest) |",
                 "|---|---:|---:|---:|"]
        for label, group in rain.groupby("dataset"):
            benchmark = group[group.year == 2022].iloc[0]
            rank = int(group.annual_total_mm.rank(ascending=False, method="min")[group.year == 2022].iloc[0])
            lines.append(f"| {label} | {group.annual_total_mm.mean():,.1f} | {benchmark.annual_total_mm:,.1f} | {rank}/11 |")
        lines += ["", "## Selected model river cells", "", "| LGA anchor | 2022 peak mean discharge (m³/s) | Date of represented day |",
                  "|---|---:|---|"]
        for _, row in discharge[discharge.year == 2022].iterrows():
            lines.append(f"| {row.site} | {row.peak_discharge_m3_s:,.1f} | {row.peak_date} |")
        lines += ["", "Cell coordinates, reference river IDs, upstream areas, all candidates and neighboring-cell "
                  "sensitivity are in `data/processed/hydroclimate/`. Selection uses geometry and upstream area, "
                  "not the magnitude of a particular flood peak.", "", "## Supporting ERA5 monthly product caveat", "",
                  "ECMWF documents incorrect monthly averaged accumulated fields for September 2022–February 2024. "
                  "The existing supporting monthly file is preserved and compared in `era5land_monthly_product_qc.csv`, "
                  "but hourly-derived totals are the primary ERA5-Land evidence.", "", "## Limits", "",
                  "The short-record trend statistics are descriptive, not evidence of a stable long-term climate trend. "
                  "No flood probability, return period, river stage or scenario calibration is inferred from these series.", "",
                  "## References", "", f"- {ERA5_DOC}", f"- {GLOFAS_DOC}"]
        (docs_dir() / "phase3_hydroclimate.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
