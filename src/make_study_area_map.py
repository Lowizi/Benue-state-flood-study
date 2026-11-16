"""Create the presentation study-area map requested by the project owner."""
from __future__ import annotations

import json

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as path_effects
from matplotlib.patches import ConnectionPatch, Patch, Rectangle
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
from shapely.geometry import LineString

from .config import ANALYSIS_CRS, GEO_CRS, outputs_dir, processed_dir, raw_dir


AUTHOR = "Louis Micheal Obam"
INK = "#1F2933"
MUTED = "#66727A"
LAND = "#F5F2EA"
HIGHLIGHT = "#E76F51"
MAKURDI = "#F3D1A8"
RIVER = "#1677A8"
TRIBUTARY = "#459BB9"
STREAM = "#A7CBD5"

# Display correction only: preserve the downloaded boundary attribute.
LGA_DISPLAY_NAMES = {"Oturkpo": "Otukpo"}
LGA_WRAPPED_NAMES = {"Gwer West": "Gwer\nWest", "Gwer East": "Gwer\nEast"}


def _label_lgas(ax, lgas: gpd.GeoDataFrame) -> list[str]:
    """Label every LGA at an interior point; do not obscure the boundaries."""
    if len(lgas) != 23 or lgas["lga_name"].nunique() != 23:
        raise RuntimeError("Expected 23 uniquely named Benue LGAs")
    names = []
    for row in lgas.sort_values("lga_name").itertuples():
        name = LGA_DISPLAY_NAMES.get(row.lga_name, row.lga_name)
        point = row.geometry.representative_point()
        label = ax.text(
            point.x, point.y, LGA_WRAPPED_NAMES.get(name, name),
            ha="center", va="center", fontsize=9.2,
            fontweight="bold" if name == "Makurdi" else "normal",
            color=INK if name == "Makurdi" else "#657078", linespacing=1.05, zorder=9,
        )
        label.set_path_effects([
            path_effects.Stroke(linewidth=2.8, foreground="white", alpha=0.94),
            path_effects.Normal(),
        ])
        names.append(name)
    if len(set(names)) != 23:
        raise RuntimeError("Display names must remain unique")
    return names


def _degree_e(value, _position) -> str:
    return f"{value:.1f}°E"


def _degree_n(value, _position) -> str:
    return f"{value:.1f}°N"


def _osm_waterways(state_geom) -> gpd.GeoDataFrame:
    """Supplement the reference network with mapped OSM rivers/streams.

    Only source line geometry is used, not invented drainage or point-based
    connections. OSM coverage is incomplete and does not establish flow dates.
    """
    source = raw_dir("osm") / "benue_waterways_geom.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    rows = []
    for element in data.get("elements", []):
        tags = element.get("tags", {})
        coordinates = element.get("geometry", [])
        if tags.get("waterway") not in {"river", "stream"} or len(coordinates) < 2:
            continue
        rows.append({"osm_id": element["id"], "waterway": tags["waterway"],
                     "name": tags.get("name", ""),
                     "geometry": LineString([(point["lon"], point["lat"]) for point in coordinates])})
    waterways = gpd.GeoDataFrame(rows, geometry="geometry", crs=GEO_CRS)
    waterways = waterways[waterways.intersects(state_geom)].copy()
    waterways["geometry"] = waterways.geometry.intersection(state_geom)
    return waterways[waterways.geom_type.isin(["LineString", "MultiLineString"]) & ~waterways.is_empty]


def _load() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame]:
    state = gpd.read_file(
        processed_dir("study_area") / "benue_study_area.gpkg", layer="state"
    ).to_crs(GEO_CRS)
    lgas = gpd.read_file(
        processed_dir("study_area") / "benue_study_area.gpkg", layer="lgas"
    ).to_crs(GEO_CRS)
    nigeria = gpd.read_file(raw_dir("admin") / "geoboundaries_Nigeria_ADM1.geojson")
    if nigeria.crs is None:
        nigeria = nigeria.set_crs(GEO_CRS)
    nigeria = nigeria.to_crs(GEO_CRS)

    state_geom = state.geometry.union_all()
    river_path = raw_dir("hydrology") / "HydroRIVERS_v10_af.gdb"
    rivers = gpd.read_file(
        river_path, layer="HydroRIVERS_v10_af", bbox=state_geom.bounds
    ).to_crs(GEO_CRS)
    rivers = rivers[rivers.intersects(state_geom)].copy()
    rivers["geometry"] = rivers.geometry.intersection(state_geom)
    rivers = rivers[rivers.geom_type.isin(["LineString", "MultiLineString"]) & ~rivers.is_empty]
    if "ORD_STRA" not in rivers.columns or rivers.ORD_STRA.isna().any():
        raise ValueError("The river-size legend requires the source Strahler orders")
    return state, lgas, nigeria, rivers, _osm_waterways(state_geom)


def _label_named_river(ax, waterways, source_name, display_name, fraction):
    """Place a river label along its longest source segment, in projected units."""
    selected = waterways[waterways["name"].eq(source_name)].to_crs(ANALYSIS_CRS).explode(index_parts=False)
    if selected.empty:
        return
    line = selected.loc[selected.length.idxmax()].geometry
    point = gpd.GeoSeries([line.interpolate(fraction, normalized=True)], crs=ANALYSIS_CRS).to_crs(GEO_CRS).iloc[0]
    label = ax.annotate(display_name, (point.x, point.y), xytext=(0, 5), textcoords="offset points",
                        ha="center", va="bottom", fontsize=9.2, fontstyle="italic", color=RIVER, zorder=8)
    label.set_path_effects([path_effects.Stroke(linewidth=3, foreground="white", alpha=0.94),
                           path_effects.Normal()])


def main() -> int:
    state, lgas, nigeria, rivers, waterways = _load()
    outdir = outputs_dir("presentation")
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / "benue_study_area.png"

    fig = plt.figure(figsize=(14, 8.2), facecolor="white")
    outer = fig.add_gridspec(
        1, 2, width_ratios=(1.20, 4.25), left=0.055, right=0.955,
        top=0.835, bottom=0.145, wspace=0.11,
    )
    left = outer[0, 0].subgridspec(2, 1, height_ratios=(2.8, 1.65), hspace=0.10)
    locator = fig.add_subplot(left[0, 0])
    key_ax = fig.add_subplot(left[1, 0])
    main_ax = fig.add_subplot(outer[0, 1])

    # Main map: a visible geographic frame with longitude/latitude ticks.
    state.plot(ax=main_ax, facecolor=LAND, edgecolor="none", zorder=1)
    makurdi = lgas[lgas.lga_name.str.fullmatch("Makurdi", case=False, na=False)]
    if len(makurdi) != 1:
        raise RuntimeError("Expected one Makurdi LGA")
    makurdi.plot(ax=main_ax, facecolor=MAKURDI, edgecolor="none", zorder=1.5)
    lgas.boundary.plot(ax=main_ax, color="#BCC4C8", linewidth=0.65, zorder=2)
    # All reference orders are retained. The earlier order-4 cut removed
    # most tributaries/small channels; OSM adds locally mapped waterways.
    smaller = rivers[rivers.ORD_STRA <= 2]
    tributaries = rivers[rivers.ORD_STRA.between(3, 6)]
    main_river = rivers[rivers.ORD_STRA == 7]
    waterways.plot(ax=main_ax, color=STREAM, linewidth=0.38, alpha=0.85, zorder=2.5)
    smaller.plot(ax=main_ax, color=STREAM, linewidth=0.40, zorder=2.6)
    tributaries.plot(ax=main_ax, color=TRIBUTARY, linewidth=0.75, zorder=3)
    main_river.plot(ax=main_ax, color=RIVER, linewidth=1.8, zorder=4)
    state.boundary.plot(ax=main_ax, color=INK, linewidth=1.8, zorder=5)

    minx, miny, maxx, maxy = state.total_bounds
    main_ax.set_xlim(minx - 0.08, maxx + 0.08)
    main_ax.set_ylim(miny - 0.08, maxy + 0.08)
    main_ax.set_aspect("equal")
    main_ax.set_title("Benue State river network",
                      loc="left", fontsize=11.5, fontweight="bold", color=INK, pad=10)
    main_ax.xaxis.set_major_formatter(FuncFormatter(_degree_e))
    main_ax.yaxis.set_major_formatter(FuncFormatter(_degree_n))
    main_ax.set_xticks([7.5, 8.0, 8.5, 9.0, 9.5])
    main_ax.set_yticks([6.5, 7.0, 7.5, 8.0])
    main_ax.set_xlabel("Longitude", fontsize=9.5, color=MUTED, labelpad=7)
    main_ax.set_ylabel("Latitude", fontsize=9.5, color=MUTED, labelpad=7)
    main_ax.tick_params(labelsize=9, colors=MUTED, direction="out", length=4)
    main_ax.grid(color="#D7DDE0", linewidth=0.55, linestyle=(0, (2, 4)), zorder=0)
    for spine in main_ax.spines.values():
        spine.set_visible(True)
        spine.set_color(INK)
        spine.set_linewidth(1.15)
    labelled_names = _label_lgas(main_ax, lgas)
    _label_named_river(main_ax, waterways, "Benue", "River Benue", 0.55)
    _label_named_river(main_ax, waterways, "Katsina Ala", "Katsina-Ala River", 0.30)

    # Locator: Nigeria state boundaries with Benue highlighted.
    nigeria.plot(ax=locator, facecolor="#E7EAEC", edgecolor="white", linewidth=0.45)
    state_name = next(c for c in nigeria.columns if "name" in c.lower())
    locator_benue = nigeria[
        nigeria[state_name].astype(str).str.fullmatch("Benue", case=False, na=False)
    ]
    locator_benue.plot(ax=locator, facecolor=HIGHLIGHT, edgecolor=INK, linewidth=0.8)
    locator.set_aspect("equal")
    locator.set_axis_off()
    locator.set_title("Nigeria locator", fontsize=11, fontweight="bold", color=INK, pad=5)
    centroid = locator_benue.geometry.iloc[0].representative_point()
    locator.text(
        centroid.x, centroid.y, "BENUE", ha="center", va="center",
        fontsize=6.7, fontweight="bold", color="white", zorder=8,
    )

    # Start at the highlighted Benue inset, but end before the main frame.
    # The connector identifies the enlarged study area, not a river reach.
    fig.canvas.draw()
    left_box, main_box = locator.get_position(), main_ax.get_position()
    benue_figure_point = fig.transFigure.inverted().transform(
        locator.transData.transform((centroid.x, centroid.y))
    )
    arrow_y = benue_figure_point[1] + 0.035
    end_x = main_box.x0 - 0.025
    if end_x <= left_box.x1:
        raise RuntimeError("Locator connector needs a clear gutter")
    connector = ConnectionPatch(
        xyA=(centroid.x, centroid.y), coordsA=locator.transData,
        xyB=(end_x, arrow_y), coordsB=fig.transFigure,
        arrowstyle="-|>", mutation_scale=15, lw=1.4, color=HIGHLIGHT,
        connectionstyle="arc3,rad=-0.06", shrinkA=11, zorder=20,
    )
    fig.add_artist(connector)
    fig.text((left_box.x1 + end_x) / 2, arrow_y + 0.018, "Benue\nstudy area",
              ha="center", va="bottom", fontsize=8.5, color=MUTED, linespacing=1.1)

    key_ax.set_axis_off()
    handles = [
        Patch(facecolor=HIGHLIGHT, edgecolor=INK, label="Benue in Nigeria"),
        Patch(facecolor=MAKURDI, edgecolor="#AEB6BB", label="Makurdi LGA"),
        Line2D([0], [0], color=INK, lw=1.8, label="State boundary"),
        Line2D([0], [0], color=RIVER, lw=2.0, label="River Benue"),
        Line2D([0], [0], color=TRIBUTARY, lw=1.0, label="Tributary rivers"),
        Line2D([0], [0], color=STREAM, lw=0.9, label="Smaller mapped streams"),
        Line2D([0], [0], color="#BCC4C8", lw=0.9, label="LGA boundaries"),
    ]
    key_ax.legend(
        handles=handles, loc="upper center", frameon=False, fontsize=9.0,
        handlelength=2.5, borderaxespad=0, labelspacing=0.8,
    )

    # Presentation typography and full-page border.
    fig.text(0.055, 0.925, "Benue State Flood Study", fontsize=24, fontweight="bold",
             color=INK, ha="left", va="center")
    fig.text(0.055, 0.878, "Nigeria • Study area and river network", fontsize=12,
             color=MUTED, ha="left", va="center")
    fig.text(0.055, 0.100,
             "Sources: geoBoundaries, HydroRIVERS v10 and © OpenStreetMap contributors (ODbL)  |  WGS 84",
              fontsize=8.3, color=MUTED, ha="left", va="center")
    fig.text(0.055, 0.080, "Mapped rivers and streams; local coverage may be incomplete. Line width is not observed flow.",
             fontsize=7.8, color=MUTED, ha="left", va="center")
    fig.text(0.50, 0.058, AUTHOR, fontsize=10.5, fontweight="bold",
             color=INK, ha="center", va="center")
    fig.add_artist(Rectangle(
        (0.022, 0.025), 0.956, 0.95, transform=fig.transFigure,
        fill=False, edgecolor=INK, linewidth=1.05,
    ))

    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    (outdir / "study_area_map_metadata.json").write_text(json.dumps({
        "author": AUTHOR, "heading": "Benue State river network", "geographic_crs": GEO_CRS,
        "lga_display_names": labelled_names, "raw_lga_name_modified": False,
        "hydrorivers_version": "v10", "hydrorivers_reaches_by_strahler_order": {
            str(int(order)): int(count) for order, count in rivers.ORD_STRA.value_counts().sort_index().items()
        },
        "river_style": {"River Benue": "Strahler order 7 in the clipped reference network",
                        "Tributary rivers": "reference orders 3–6",
                        "Smaller mapped streams": "reference orders 1–2 and supplementary OSM rivers/streams"},
        "osm_mapped_waterway_features": len(waterways),
        "osm_source": "data/raw/osm/benue_waterways_geom.json", "osm_licence": "ODbL",
        "no_dem_inferred_streams_added": True, "not_complete_local_stream_inventory": True,
        "locator_connector_starts_at_benue": True, "locator_connector_ends_outside_main_frame": True,
    }, indent=2), encoding="utf-8")
    print(out)
    print(f"Labelled all {len(labelled_names)} LGAs: {', '.join(labelled_names)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
