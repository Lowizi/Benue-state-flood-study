"""Create a LinkedIn-ready 3D GIF for the Makurdi river corridor."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.colors import LightSource, LinearSegmentedColormap, to_rgba
from matplotlib.patches import ConnectionPatch, FancyArrowPatch, Patch, Rectangle
from matplotlib.ticker import FuncFormatter, MaxNLocator
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d import proj3d
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.windows import from_bounds
from shapely.geometry import Point, box

from .config import ANALYSIS_CRS, GEO_CRS, interim_dir, outputs_dir, processed_dir


AUTHOR = "Louis Micheal Obam"
INK = "#1F2933"
MUTED = "#66727A"
WATER = "#078BCC"
LOCATOR = "#E76F51"
NODATA = -9999.0
FPS = 4
LAND_CMAP = LinearSegmentedColormap.from_list(
    "makurdi_land", ["#E7E3C7", "#B8BE92", "#97976D", "#A28B68", "#C9BBA2"]
)


def _read_window(path, window):
    with rasterio.open(path) as src:
        return src.read(1, window=window), src.window_transform(window), src.nodata


def cell_vertices(transform, rows, cols, heights, widths, z, x_origin, y_origin):
    """Exact grid-cell/block corners in display kilometres, elevation in metres."""
    west = (transform.c + cols * transform.a - x_origin) / 1000
    east = west + widths * transform.a / 1000
    north = (transform.f + rows * transform.e - y_origin) / 1000
    south = north + heights * transform.e / 1000
    return np.stack([
        np.column_stack([west, north, z]), np.column_stack([east, north, z]),
        np.column_stack([east, south, z]), np.column_stack([west, south, z]),
    ], axis=1).astype("float32")


def terrain_faces(elevation, valid, refine, transform, colours, stride, x_origin, y_origin):
    """Coarse dry blocks and 90 m cells wherever scenario water can occur.

    Refining wet blocks prevents a coarsened terrain face from concealing a
    lower-elevation wet cell. Terrain and water later share ONE depth-sorted
    collection, so the renderer does not paint all water behind all terrain.
    """
    height, width = elevation.shape
    nr, nc = (height + stride - 1) // stride, (width + stride - 1) // stride
    padded_valid = np.zeros((nr * stride, nc * stride), dtype=bool)
    padded_valid[:height, :width] = valid
    padded_refine = np.zeros_like(padded_valid)
    padded_refine[:height, :width] = refine
    blocks_valid = padded_valid.reshape(nr, stride, nc, stride)
    refined_blocks = padded_refine.reshape(nr, stride, nc, stride).any(axis=(1, 3))
    refined_blocks |= ~blocks_valid.all(axis=(1, 3))
    fine = np.repeat(np.repeat(refined_blocks, stride, axis=0), stride, axis=1)[:height, :width] & valid
    row, col = np.nonzero(fine)
    fine_vertices = cell_vertices(transform, row, col, 1, 1, elevation[fine], x_origin, y_origin)
    fine_colours = colours[fine]
    br, bc = np.nonzero(~refined_blocks)
    # Shared corners interpolate centre elevations. Unlike separate flat
    # tiles, these form a continuous land surface without white side gaps.
    padded_z = np.pad(elevation, 1, mode="edge")
    corners = np.nanmean(np.stack([padded_z[:-1, :-1], padded_z[1:, :-1],
                                   padded_z[1:, 1:], padded_z[:-1, 1:]]), axis=0)
    for corner, rr, cc in [(0, row, col), (1, row, col + 1),
                           (2, row + 1, col + 1), (3, row + 1, col)]:
        fine_vertices[:, corner, 2] = corners[rr, cc]
    coarse_vertices = cell_vertices(transform, br * stride, bc * stride, stride, stride,
                                   elevation[br * stride, bc * stride], x_origin, y_origin)
    for corner, rr, cc in [(0, br * stride, bc * stride),
                           (1, br * stride, (bc + 1) * stride),
                           (2, (br + 1) * stride, (bc + 1) * stride),
                           (3, (br + 1) * stride, bc * stride)]:
        coarse_vertices[:, corner, 2] = corners[rr, cc]
    coarse_colours = colours[br * stride + stride // 2, bc * stride + stride // 2]
    return np.concatenate([coarse_vertices, fine_vertices]), np.concatenate([coarse_colours, fine_colours])


def projected_north_direction(ax, origin, north_xy):
    """True-north direction in screen pixels under the current 3D camera.

    Project a horizontal geographical north vector using the same matrix and
    axes transform as the terrain. A fixed page-up arrow would be misleading
    as the camera moves; a 2D overlay also avoids terrain occluding the arrow.
    """
    points = np.asarray([origin, np.asarray(origin) + [north_xy[0], north_xy[1], 0.0]])
    px, py, _ = proj3d.proj_transform(points[:, 0], points[:, 1], points[:, 2], ax.get_proj())
    screen = ax.transData.transform(np.column_stack([px, py]))
    delta = screen[1] - screen[0]
    length = np.linalg.norm(delta)
    if length <= 1e-10:
        raise ValueError("The camera collapses the north direction")
    return delta / length


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview-dir", type=Path, help="save four review frames only, outside presentation assets")
    args = parser.parse_args()
    study = processed_dir("study_area") / "benue_study_area.gpkg"
    lgas = gpd.read_file(study, layer="lgas").to_crs(ANALYSIS_CRS).sort_values("lga_name").reset_index(drop=True)
    makurdi = lgas[lgas["lga_name"].str.fullmatch("Makurdi", case=False, na=False)]
    if len(makurdi) != 1:
        raise RuntimeError(f"Expected one Makurdi LGA; found {len(makurdi)}")

    # LGA plus a small landscape context captures the River Benue corridor
    # without pretending to animate the whole state at city-scale detail.
    extent = makurdi.geometry.union_all().buffer(7_500).bounds
    # Terrain context is not cut at an administrative border. Benue-only
    # exposure counts remain separate from this rectangular display window.
    elev_path = interim_dir("terrain") / "elevation_conditioned_90m_context.tif"
    hand_path = interim_dir("terrain") / "hand_100km2_90m_context.tif"
    if not elev_path.exists() or not hand_path.exists():
        raise FileNotFoundError("Run src.terrain_qc before rendering the context-consistent animation")
    with rasterio.open(elev_path) as src:
        window = from_bounds(*extent, transform=src.transform).round_offsets().round_lengths()
        window = window.intersection(rasterio.windows.Window(0, 0, src.width, src.height))
        elevation = src.read(1, window=window)
        transform = src.window_transform(window)
        elev_nodata = src.nodata
    hand, hand_transform, hand_nodata = _read_window(hand_path, window)
    population, population_transform, _ = _read_window(
        processed_dir("scenarios") / "population_2025_90m.tif", window
    )
    if hand_transform != transform or population_transform != transform or population.shape != elevation.shape:
        raise ValueError("Terrain, HAND and population display grids must be congruent")
    if not np.isfinite(population).all() or (population < 0).any():
        raise ValueError("Population chart needs finite non-negative modelled counts")
    lga_codes = rasterize(
        [(geom, index + 1) for index, geom in enumerate(lgas.geometry)],
        out_shape=elevation.shape, transform=transform, fill=0, dtype="int16",
    )
    ward_path = processed_dir("exposure") / "makurdi_ward_population_by_rise.csv"
    ward_metadata = json.loads((processed_dir("exposure") / "makurdi_ward_metadata.json").read_text(encoding="utf-8"))
    ward_table = pd.read_csv(ward_path)
    if not ward_table.scope_lga.eq("Makurdi").all():
        raise ValueError("The animation chart must contain Makurdi-only exposure")
    named_wards = ward_table[ward_table.category.eq("operational ward")].copy()
    place_names = named_wards[named_wards.rise_m.eq(3)].sort_values(
        ["modelled_population_2025", "ward_name"], ascending=[False, True]
    ).ward_name.tolist()
    if len(place_names) != ward_metadata["ward_count"] or len(set(place_names)) != len(place_names):
        raise ValueError("The chart must show every uniquely named Makurdi ward")
    place_codes = np.arange(len(place_names))
    makurdi_code = int(makurdi.index[0]) + 1

    terrain_valid = elevation != elev_nodata
    valid = terrain_valid & (hand != hand_nodata)
    elevation = elevation.astype("float32")
    hand = hand.astype("float32")
    elevation[~terrain_valid] = np.nan
    hand[~valid] = np.nan

    # Dry terrain blocks may be coarsened. All terrain blocks touched by the
    # largest scenario, and every water cell, retain the exact 90 m grid.
    step = 3
    x_origin = float(transform.c)
    y_origin = float(transform.f + elevation.shape[0] * transform.e)
    x_span = elevation.shape[1] * abs(transform.a) / 1000
    y_span = elevation.shape[0] * abs(transform.e) / 1000
    zmin, zmax = float(np.nanmin(elevation)), float(np.nanmax(elevation))

    levels = [0] * 4 + [1] * 5 + [2] * 5 + [3] * 8 + [2] * 5 + [1] * 5 + [0] * 4
    nframes = len(levels)

    fig = plt.figure(figsize=(13.2, 7.5), facecolor="white")
    ax = fig.add_axes([0.305, 0.165, 0.66, 0.66], projection="3d")
    fig.text(0.055, 0.932, "River Benue at Makurdi",
             ha="left", va="center", fontsize=23, fontweight="bold", color=INK)
    fig.text(0.055, 0.883, "Benue State, Nigeria • Illustrative +1 / +2 / +3 m scenarios",
             ha="left", va="center", fontsize=11, color=MUTED)
    badge = fig.text(
        0.91, 0.930, "", ha="right", va="center", fontsize=13,
        fontweight="bold", color="white",
        bbox={"boxstyle": "round,pad=0.42", "facecolor": WATER,
              "edgecolor": "none"},
    )
    fig.text(
        0.055, 0.092,
        "Sources: Copernicus DEM, WorldPop, geoBoundaries and CIESIN/GRID3 wards (adapted; CC BY-SA 4.0)",
        ha="left", va="center", fontsize=8.3, color=MUTED,
    )
    fig.text(0.055, 0.122, "Terrain scenarios — not a forecast  |  Zero counts do not mean flood-free  |  0 m is not observed river extent  |  Height exaggerated",
             ha="left", va="center", fontsize=8.1, color=MUTED)
    fig.legend(handles=[Patch(facecolor="#B8BE92", label="Terrain"),
                        Patch(facecolor=WATER, label="Scenario water")],
                loc="upper right", bbox_to_anchor=(0.92, 0.878), frameon=False,
               ncol=2, fontsize=8.5, handlelength=1.5, columnspacing=1.5)
    fig.text(0.50, 0.052, AUTHOR, ha="center", va="center",
             fontsize=10.2, fontweight="bold", color=INK)
    fig.add_artist(Rectangle(
        (0.018, 0.022), 0.964, 0.956, transform=fig.transFigure,
        fill=False, edgecolor=INK, linewidth=1.0,
    ))

    # Benue locator makes the geographical focus explicit without adding
    # another presentation image. Makurdi is an LGA, not an invented city pin.
    state = gpd.read_file(study, layer="state").to_crs(GEO_CRS)
    state_lgas = lgas.to_crs(GEO_CRS)
    makurdi_geo = makurdi.to_crs(GEO_CRS)
    locator = fig.add_axes([0.055, 0.645, 0.215, 0.155])
    state.plot(ax=locator, facecolor="#EEF0EA", edgecolor=INK, linewidth=1.0)
    state_lgas.boundary.plot(ax=locator, color="#B9C1C4", linewidth=0.45)
    makurdi_geo.plot(ax=locator, facecolor=LOCATOR, edgecolor=INK, linewidth=0.8)
    view_box = gpd.GeoSeries([box(*extent)], crs=ANALYSIS_CRS).to_crs(GEO_CRS)
    view_box.boundary.plot(ax=locator, color=LOCATOR, linewidth=1.4, linestyle="--")
    marker = makurdi_geo.geometry.iloc[0].representative_point()
    locator.annotate("Makurdi LGA", xy=(marker.x, marker.y), xytext=(-7, 13),
                     textcoords="offset points", ha="center", color=INK,
                     fontsize=9, fontweight="bold",
                     bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.88, "pad": 2})
    locator.set_title("Benue State locator", loc="left", fontsize=12,
                      fontweight="bold", color=INK, pad=8)
    locator.set_axis_off()
    fig.text(0.055, 0.608, "Orange: Makurdi LGA  |  Box: area shown", fontsize=8.1, color=MUTED)
    fig.canvas.draw()
    locator_box, scene_box = locator.get_position(), ax.get_position()
    arrow_y = locator_box.y0 + 0.60 * locator_box.height
    arrow_start = locator_box.x1 + 0.012
    arrow_end = min(arrow_start + 0.055, scene_box.x0 - 0.014)
    if arrow_end <= arrow_start:
        raise RuntimeError("Locator connector needs a clear gutter")
    fig.add_artist(ConnectionPatch(
        xyA=(arrow_start, arrow_y), coordsA=fig.transFigure,
        xyB=(arrow_end, arrow_y), coordsB=fig.transFigure,
        arrowstyle="-|>", mutation_scale=14, lw=1.4, color=LOCATOR,
        connectionstyle="arc3,rad=0", zorder=20,
    ))
    fig.text((arrow_start + arrow_end) / 2, arrow_y + 0.016, "3D view",
             ha="center", va="bottom", fontsize=8.5, color=MUTED)
    ax.text2D(0.08, 0.99, "Benue corridor + tributary drainage", transform=ax.transAxes,
              ha="left", va="top", fontsize=11.5, fontweight="bold", color=INK)
    north_ax = fig.add_axes([0.875, 0.720, 0.072, 0.120], zorder=25)
    north_ax.set_axis_off()
    north_arrow = FancyArrowPatch((0.5, 0.3), (0.5, 0.7), transform=north_ax.transAxes,
                                  arrowstyle="-|>", mutation_scale=17, linewidth=1.6, color=INK)
    north_ax.add_patch(north_arrow)
    north_label = north_ax.text(0.5, 0.87, "N", transform=north_ax.transAxes,
                               ha="center", va="center", fontsize=12, fontweight="bold", color=INK)
    north_ax.text(0.5, 0.04, "North", transform=north_ax.transAxes,
                  ha="center", va="center", fontsize=8.5, color=MUTED)
    north_reference = makurdi_geo.geometry.iloc[0].representative_point()
    north_points = gpd.GeoSeries([north_reference, Point(north_reference.x, north_reference.y + 0.01)],
                                crs=GEO_CRS).to_crs(ANALYSIS_CRS)
    north_xy = np.array([north_points.iloc[1].x - north_points.iloc[0].x,
                         north_points.iloc[1].y - north_points.iloc[0].y]) / 1000

    colours = LightSource(azdeg=315, altdeg=45).shade(
        np.nan_to_num(elevation, nan=zmin), cmap=LAND_CMAP,
        vert_exag=2, dx=abs(transform.a), dy=abs(transform.e),
        blend_mode="soft", vmin=zmin, vmax=zmax,
    )
    terrain_vertices, terrain_colours = terrain_faces(
        elevation, terrain_valid, valid & (hand <= 3), transform, colours, step, x_origin, y_origin
    )
    scenes = {}
    wet_counts = {}
    population_by_level = {}
    makurdi_totals = {}
    unassigned_totals = {}
    for level in [0, 1, 2, 3]:
        wet = valid & (hand >= 0) & (hand <= level)
        row, col = np.nonzero(wet)
        # 0.15 m rendering offset prevents coplanar z-fighting only; it never
        # changes which cells satisfy the scenario or any reported footprint.
        water_z = elevation[wet] - hand[wet] + level + 0.15
        water_vertices = cell_vertices(transform, row, col, 1, 1, water_z, x_origin, y_origin)
        scenes[level] = (
            np.concatenate([terrain_vertices, water_vertices]),
            np.concatenate([terrain_colours, np.tile(to_rgba(WATER), (len(row), 1))]),
        )
        wet_counts[str(level)] = int(wet.sum())
        selected = named_wards[named_wards.rise_m.eq(level)].set_index("ward_name").reindex(place_names)
        population_by_level[level] = selected.modelled_population_2025.to_numpy(dtype="float64")
        if not np.isfinite(population_by_level[level]).all():
            raise ValueError("Incomplete Makurdi ward chart table")
        level_table = ward_table[ward_table.rise_m.eq(level)]
        makurdi_totals[level] = float(level_table.modelled_population_2025.sum())
        unassigned_totals[level] = float(level_table[~level_table.category.eq("operational ward")].modelled_population_2025.sum())
        grid_total = float(population[wet & (lga_codes == makurdi_code)].sum(dtype="float64"))
        if not np.isclose(makurdi_totals[level], grid_total, rtol=0, atol=0.001):
            raise ValueError("Makurdi ward counts differ from this terrain/population scenario grid")
    areas = [wet_counts[str(level)] * abs(transform.a * transform.e) / 1e6 for level in [0, 1, 2, 3]]
    # All named wards remain visible, including zero values. Surrounding
    # LGAs are landscape context only and never enter this Makurdi chart.
    chart = fig.add_axes([0.163, 0.217, 0.112, 0.273])
    bars = chart.barh(np.arange(len(place_codes)), population_by_level[0][place_codes],
                      color=WATER, height=0.62, zorder=3)
    fig.text(0.055, 0.565, "Potential exposure in Makurdi", fontsize=10.5,
             fontweight="bold", color=INK, ha="left")
    fig.text(0.055, 0.538, "Modelled residents by ward (2025)", fontsize=8.5, color=MUTED)
    chart_total = fig.text(0.055, 0.510, "", fontsize=10.0, fontweight="bold", color=INK)
    chart.set_yticks(np.arange(len(place_codes)), place_names)
    chart.invert_yaxis()
    chart.set_xlabel("Residents", fontsize=8.5, color=MUTED, labelpad=7)
    chart_max = float(population_by_level[3][place_codes].max())
    chart.set_xlim(0, chart_max * 1.35)
    chart.xaxis.set_major_locator(MaxNLocator(nbins=3))
    chart.xaxis.set_major_formatter(FuncFormatter(lambda value, _position: f"{value / 1000:g}k" if value >= 1000 else f"{value:g}"))
    chart.tick_params(labelsize=8.0, colors=MUTED, length=0)
    chart.set_axisbelow(True)
    chart.xaxis.grid(color="#E3E7E9", linewidth=0.6)
    chart.spines[["top", "right"]].set_visible(False)
    for spine in ["bottom", "left"]:
        chart.spines[spine].set_color("#C6CED2")
    number_padding = chart_max * 0.035
    bar_labels = [chart.text(float(value) + number_padding, index, f"{value:,.0f}",
                             ha="left", va="center", fontsize=8.0, color=INK)
                  for index, value in enumerate(population_by_level[0][place_codes])]
    fig.text(0.055, 0.162, "Makurdi only; small boundary gaps unassigned",
             fontsize=7.8, color=MUTED, va="top")
    collection = Poly3DCollection(scenes[0][0], facecolors=scenes[0][1], edgecolors="none",
                                 linewidths=0, antialiased=False, alpha=1.0, zsort="average")
    ax.add_collection3d(collection)
    ax.set_xlim(-0.1, x_span + 0.1)
    ax.set_ylim(-0.1, y_span + 0.1)
    ax.set_zlim(zmin, zmax + 4)
    ax.set_proj_type("ortho")
    ax.set_box_aspect((1.25, 1.0, 0.30), zoom=1.12)
    ax.set_xlabel("West–east (km)", fontsize=8.5, labelpad=7, color=MUTED)
    ax.set_ylabel("South–north (km)", fontsize=8.5, labelpad=7, color=MUTED)
    ax.set_zlabel("Elevation (m)", fontsize=8.5, labelpad=6, color=MUTED)
    ax.tick_params(labelsize=7.5, colors=MUTED, pad=1)
    ax.grid(False)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor((1, 1, 1, 0))
        axis.pane.set_edgecolor("#D9DEE1")

    current_level = [None]

    def draw(frame: int):
        level = levels[frame]
        if current_level[0] != level:
            collection.set_verts(scenes[level][0])
            collection.set_facecolors(scenes[level][1])
            current_level[0] = level
            for index, (bar, label) in enumerate(zip(bars, bar_labels)):
                value = float(population_by_level[level][place_codes[index]])
                bar.set_width(value)
                label.set_text(f"{value:,.0f}")
                label.set_position((value + number_padding, index))
        ax.view_init(elev=45, azim=-58 + 5 * np.sin(2 * np.pi * frame / nframes))
        direction = projected_north_direction(ax, [x_span / 2, y_span / 2, (zmin + zmax) / 2], north_xy)
        # Convert pixel direction to this overlay's axes units so unequal
        # panel dimensions do not skew the camera-aligned orientation.
        axes_delta = direction / [north_ax.bbox.width, north_ax.bbox.height]
        axes_delta /= np.linalg.norm(axes_delta)
        north_arrow.set_positions(np.array([0.5, 0.5]) - axes_delta * 0.22,
                                  np.array([0.5, 0.5]) + axes_delta * 0.24)
        north_label.set_position(np.array([0.5, 0.5]) + axes_delta * 0.37)
        badge.set_text("0 m reference" if level == 0 else f"+{level} m scenario")
        chart_total.set_text(f"Makurdi total: ~{makurdi_totals[level]:,.0f}")
        return []

    if args.preview_dir:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
        for level in [0, 1, 2, 3]:
            draw(levels.index(level))
            target = args.preview_dir / f"makurdi_depth_sorted_level_{level}.png"
            fig.savefig(target, dpi=120)
            print(target)
        plt.close(fig)
        return 0

    animation = FuncAnimation(fig, draw, frames=nframes, interval=1000 / FPS, blit=False)
    outdir = outputs_dir("presentation")
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / "makurdi_river_rise_3d.gif"
    animation.save(out, writer=PillowWriter(fps=FPS), dpi=120)
    plt.close(fig)
    (outdir / "animation_metadata.json").write_text(json.dumps({
        "author": AUTHOR, "levels_m": levels, "frames": nframes, "nominal_fps": FPS,
        "display_window": "Makurdi LGA bounding extent with 7.5 km context",
        "water_cells_per_level_in_display_window": wet_counts,
        "water_grid_resolution_m": abs(transform.a), "terrain_render_stride": step,
        "terrain_refined_at_scenario_water": True,
        "renderer": "single depth-sorted collection of terrain and exact water polygons",
        "terrain_corner_interpolation": "mean of adjacent 90 m centre-elevation samples, display only",
        "locator": "Benue State with Makurdi LGA highlighted and the display extent boxed",
        "title": "River Benue at Makurdi",
        "north_arrow": "true north at Makurdi, projected through the current 3D camera on every frame",
        "north_reference_lon_lat": [north_reference.x, north_reference.y],
        "landscape_scope": "River Benue corridor plus tributary drainage and surrounding terrain, not just the city or main river",
        "chart": "modelled 2025 residents potentially exposed within all named Makurdi wards; not observed impacts",
        "chart_scope": "Makurdi LGA only; neighbouring LGAs excluded",
        "chart_ward_names": place_names,
        "chart_population_2025_by_level_and_ward": {
            str(level): {name: float(population_by_level[level][code]) for name, code in zip(place_names, place_codes)}
            for level in [0, 1, 2, 3]
        },
        "chart_makurdi_total_population_by_level": {str(level): makurdi_totals[level] for level in [0, 1, 2, 3]},
        "chart_unassigned_makurdi_population_by_level": {str(level): unassigned_totals[level] for level in [0, 1, 2, 3]},
        "chart_boundary_caveat": ward_metadata["source_limitation"],
        "ward_component_licence": "CC BY-SA 4.0; CIESIN/GRID3 source geometry clipped to Makurdi, combined with terrain/WorldPop counts",
        "total_scenario_water_area_in_view_km2": dict(zip(["0", "1", "2", "3"], areas)),
        "water_mask_dilation": False, "vertical_scale_exaggerated": True,
        "water_render_offset_m": 0.15, "not_hydraulic_prediction": True,
        "zero_level": "zero-HAND terrain reference, not observed river extent",
    }, indent=2), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
