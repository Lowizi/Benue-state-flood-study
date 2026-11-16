"""Create a clean, presentation-ready river-network map for Benue State.

Run with::

    python -m src.make_river_map

Output: ``outputs/maps/benue_rivers_network.png``

The display is deliberately clipped to the state boundary.  The 25 km
context buffer remains available for later analysis, but is not shown here
because it can be mistaken for a second Benue boundary.
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .config import ANALYSIS_CRS, GEO_CRS, outputs_dir, raw_dir


# A restrained palette with strong differences in both colour and line width.
MAJOR = "#0067B1"
TRIBUTARY = "#3F9FCA"
LOCAL = "#B8DDEB"
BOUNDARY = "#25282B"
LAND = "#F6F5F1"
PANEL_BG = "#F4F6F7"


def _load_benue() -> gpd.GeoDataFrame:
    path = raw_dir("admin") / "geoboundaries_Nigeria_ADM1.geojson"
    states = gpd.read_file(path)
    name_col = next(
        (column for column in states.columns if "name" in column.lower()),
        states.columns[0],
    )
    benue = states[
        states[name_col].astype(str).str.contains("benue", case=False, na=False)
    ].copy()
    if benue.empty:
        raise RuntimeError(f"Benue State was not found in {path}")
    if benue.crs is None:
        benue = benue.set_crs(GEO_CRS)
    return benue.to_crs(ANALYSIS_CRS)


def _load_rivers(benue: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    path = raw_dir("hydrology") / "HydroRIVERS_v10_af.gdb"
    state_wgs84 = benue.to_crs(GEO_CRS).geometry.union_all()
    rivers = gpd.read_file(
        path,
        layer="HydroRIVERS_v10_af",
        bbox=state_wgs84.bounds,
    )
    if rivers.crs is None:
        rivers = rivers.set_crs(GEO_CRS)
    rivers = rivers.to_crs(ANALYSIS_CRS)

    # One display boundary only: trim every segment to Benue State itself.
    state_geom = benue.geometry.union_all()
    rivers = rivers[rivers.intersects(state_geom)].copy()
    rivers["geometry"] = rivers.geometry.intersection(state_geom)
    rivers = rivers[~rivers.geometry.is_empty & rivers.geometry.notna()].copy()
    rivers["ord"] = (
        rivers["ORD_STRA"].fillna(1).astype(float)
        if "ORD_STRA" in rivers.columns
        else 1.0
    )
    return rivers


def _north_arrow(ax) -> None:
    """Draw a compact north arrow in the map margin."""
    ax.annotate(
        "N",
        xy=(0.94, 0.88),
        xytext=(0.94, 0.79),
        xycoords="axes fraction",
        ha="center",
        va="center",
        fontsize=11,
        fontweight="bold",
        color=BOUNDARY,
        arrowprops={
            "arrowstyle": "-|>",
            "facecolor": BOUNDARY,
            "edgecolor": BOUNDARY,
            "lw": 1.4,
            "mutation_scale": 16,
        },
        zorder=20,
    )


def _scale_bar(ax, length_km: int = 50) -> None:
    """Draw an accurate scale bar; map coordinates are UTM metres."""
    minx, maxx = ax.get_xlim()
    miny, maxy = ax.get_ylim()
    width = maxx - minx
    height = maxy - miny
    x0 = minx + 0.065 * width
    y0 = miny + 0.075 * height
    length_m = length_km * 1000
    tick = 0.010 * height

    ax.plot([x0, x0 + length_m], [y0, y0], color=BOUNDARY, lw=2.2, zorder=20)
    ax.plot([x0, x0], [y0 - tick, y0 + tick], color=BOUNDARY, lw=1.5, zorder=20)
    ax.plot(
        [x0 + length_m, x0 + length_m],
        [y0 - tick, y0 + tick],
        color=BOUNDARY,
        lw=1.5,
        zorder=20,
    )
    ax.text(
        x0 + length_m / 2,
        y0 + 0.020 * height,
        f"{length_km} km",
        ha="center",
        va="bottom",
        fontsize=9,
        color=BOUNDARY,
        zorder=20,
    )


def _legend_line(ax, y: float, color: str, width: float, label: str) -> None:
    ax.plot(
        [0.10, 0.34],
        [y, y],
        transform=ax.transAxes,
        color=color,
        lw=width,
        solid_capstyle="round",
        clip_on=False,
    )
    ax.text(
        0.42,
        y,
        label,
        transform=ax.transAxes,
        ha="left",
        va="center",
        fontsize=10.5,
        color=BOUNDARY,
    )


def _draw_key(ax, rivers: gpd.GeoDataFrame) -> None:
    """Draw the key in its own panel so it never obscures the map."""
    ax.set_facecolor(PANEL_BG)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.text(
        0.10,
        0.91,
        "MAP KEY",
        transform=ax.transAxes,
        fontsize=10,
        fontweight="bold",
        color="#5A6268",
        ha="left",
    )
    _legend_line(ax, 0.82, MAJOR, 4.0, "Major rivers")
    _legend_line(ax, 0.73, TRIBUTARY, 2.2, "Tributaries")
    _legend_line(ax, 0.64, LOCAL, 1.2, "Local streams")
    _legend_line(ax, 0.55, BOUNDARY, 2.5, "State boundary")

    ax.plot(
        [0.10, 0.90],
        [0.46, 0.46],
        transform=ax.transAxes,
        color="#D5DADD",
        lw=1,
    )
    ax.text(
        0.10,
        0.39,
        "AT A GLANCE",
        transform=ax.transAxes,
        fontsize=10,
        fontweight="bold",
        color="#5A6268",
        ha="left",
    )
    ax.text(
        0.10,
        0.32,
        f"{len(rivers):,}",
        transform=ax.transAxes,
        fontsize=20,
        fontweight="bold",
        color=MAJOR,
        ha="left",
    )
    ax.text(
        0.10,
        0.275,
        "mapped river segments",
        transform=ax.transAxes,
        fontsize=9.5,
        color=BOUNDARY,
        ha="left",
    )


def main() -> int:
    outdir = outputs_dir("maps")
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / "benue_rivers_network.png"

    benue = _load_benue()
    rivers = _load_rivers(benue)

    fig = plt.figure(figsize=(13, 7.6), facecolor="white")
    grid = fig.add_gridspec(
        1,
        2,
        width_ratios=(4.7, 1.35),
        left=0.045,
        right=0.97,
        top=0.84,
        bottom=0.11,
        wspace=0.035,
    )
    ax = fig.add_subplot(grid[0, 0])
    key_ax = fig.add_subplot(grid[0, 1])

    # Land first, then the three deliberately broad river classes.
    benue.plot(ax=ax, facecolor=LAND, edgecolor="none", zorder=1)
    classes = [
        (rivers["ord"] <= 2, LOCAL, 0.42),
        ((rivers["ord"] >= 3) & (rivers["ord"] <= 4), TRIBUTARY, 0.95),
        (rivers["ord"] >= 5, MAJOR, 2.05),
    ]
    for mask, color, width in classes:
        selected = rivers[mask]
        if not selected.empty:
            selected.plot(
                ax=ax,
                color=color,
                linewidth=width,
                zorder=3,
            )

    # Plot exactly one Benue outline, last, so the edge stays crisp.
    benue.boundary.plot(ax=ax, color=BOUNDARY, linewidth=1.65, zorder=8)

    minx, miny, maxx, maxy = benue.total_bounds
    pad_x = (maxx - minx) * 0.045
    pad_y = (maxy - miny) * 0.055
    ax.set_xlim(minx - pad_x, maxx + pad_x)
    ax.set_ylim(miny - pad_y, maxy + pad_y)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_facecolor("white")

    _north_arrow(ax)
    _scale_bar(ax, 50)
    _draw_key(key_ax, rivers)

    fig.text(
        0.045,
        0.935,
        "Benue State River Network",
        ha="left",
        va="center",
        fontsize=22,
        fontweight="bold",
        color="#1F2933",
    )
    fig.text(
        0.045,
        0.887,
        "HydroRIVERS v10  •  Clipped to Benue State",
        ha="left",
        va="center",
        fontsize=11,
        color="#5A6268",
    )
    fig.text(
        0.045,
        0.045,
        "Source: HydroSHEDS HydroRIVERS v10; geoBoundaries ADM1  |  Projection: UTM Zone 32N",
        ha="left",
        va="center",
        fontsize=8.5,
        color="#6B737B",
    )

    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
