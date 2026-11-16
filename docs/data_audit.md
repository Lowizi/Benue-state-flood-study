# Data Audit Report — Phase 1

_Generated 2026-11-15 15:57 | 351 catalogue rows_

## 1. What was scanned

- Root: `data/raw/` (found)
- Benue boundary used for intersection: `C:\Users\lowizi\Desktop\flood project\data\raw\admin\geoboundaries_Nigeria_ADM1.geojson`

## 2. Inventory by theme

| theme | distinct files | catalogue rows | access modes |
|---|---|---|---|
| admin | 2 | 2 | DIRECT_DOWNLOAD |
| chirps | 10 | 10 | DIRECT_DOWNLOAD |
| dem | 168 | 168 | HDA |
| era5hourly | 132 | 132 | USER_SUPPLIED |
| exposure | 1 | 1 | USER_SUPPLIED |
| floodevents | 1 | 1 | USER_SUPPLIED |
| geology | 2 | 2 | DIRECT_DOWNLOAD |
| glofas | 11 | 11 | USER_SUPPLIED |
| groundwater | 5 | 5 | PORTAL_MANUAL |
| landcover | 2 | 2 | HDA |
| osm | 1 | 1 | API |
| rainfall | 11 | 11 | USER_SUPPLIED |
| surfacewater | 4 | 4 | USER_SUPPLIED |
| wapor | 1 | 1 | API |

## 3. Dataset catalogue (summary)

| dataset | theme | access_mode | format | crs | n_features | n_records | key_fields_found | bbox_intersect_benue | n_intersect_benue |
|---|---|---|---|---|---|---|---|---|---|
| geoboundaries_Nigeria_ADM1 | admin | DIRECT_DOWNLOAD | geojson | EPSG:4326 | 37 |  | coordinate | yes | 1 |
| geoboundaries_Nigeria_ADM2 | admin | DIRECT_DOWNLOAD | geojson | EPSG:4326 | 774 |  | coordinate | yes | 23 |
| chirps-v2.0.2015 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| chirps-v2.0.2016 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| chirps-v2.0.2017 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| chirps-v2.0.2018 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| chirps-v2.0.2019 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| chirps-v2.0.2020 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| chirps-v2.0.2021 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| chirps-v2.0.2022 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| chirps-v2.0.2023 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| chirps-v2.0.2024 | chirps | DIRECT_DOWNLOAD | tif | EPSG:4326 |  | 14400000 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N06_00_E010_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E010_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N06_00_E010_00_SRC | dem | HDA | kml | EPSG:4326 | 118 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N06_00_E010_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N07_00_E010_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E010_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N07_00_E010_00_SRC | dem | HDA | kml | EPSG:4326 | 100 |  | coordinate,elevation,date | yes | 1 |
| Copernicus_DSM_10_N07_00_E010_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | yes | 1 |
| Copernicus_DSM_10_N07_00_E008_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E008_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | yes | 5 |
| Copernicus_DSM_10_N07_00_E008_00_SRC | dem | HDA | kml | EPSG:4326 | 54 |  | coordinate,elevation,date | yes | 43 |
| Copernicus_DSM_10_N07_00_E008_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E008_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E008_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E008_00_SRC | dem | HDA | kml | EPSG:4326 | 57 |  | coordinate,elevation,date | yes | 8 |
| Copernicus_DSM_10_N08_00_E008_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E007_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E007_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E007_00_SRC | dem | HDA | kml | EPSG:4326 | 40 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E007_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N06_00_E008_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E008_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N06_00_E008_00_SRC | dem | HDA | kml | EPSG:4326 | 81 |  | coordinate,elevation,date | yes | 21 |
| Copernicus_DSM_10_N06_00_E008_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E009_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E009_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E009_00_SRC | dem | HDA | kml | EPSG:4326 | 43 |  | coordinate,elevation,date | yes | 2 |
| Copernicus_DSM_10_N08_00_E009_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E010_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N08_00_E010_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E010_00_SRC | dem | HDA | kml | EPSG:4326 | 61 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N08_00_E010_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N06_00_E007_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E007_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N06_00_E007_00_SRC | dem | HDA | kml | EPSG:4326 | 53 |  | coordinate,elevation,date | yes | 8 |
| Copernicus_DSM_10_N06_00_E007_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N07_00_E007_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E007_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | no | 0 |
| Copernicus_DSM_10_N07_00_E007_00_SRC | dem | HDA | kml | EPSG:4326 | 37 |  | coordinate,elevation,date | yes | 10 |
| Copernicus_DSM_10_N07_00_E007_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | yes | 1 |
| Copernicus_DSM_10_N07_00_E009_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N07_00_E009_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | yes | 5 |
| Copernicus_DSM_10_N07_00_E009_00_SRC | dem | HDA | kml | EPSG:4326 | 50 |  | coordinate,elevation,date | yes | 30 |
| Copernicus_DSM_10_N07_00_E009_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_ACM | dem | HDA | kml | EPSG:4326 | 1 |  | coordinate,elevation,date | yes | 1 |
| Copernicus_DSM_10_N06_00_E009_00_EDM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_FLM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_HEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_WBM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_DEM | dem | HDA | tif | EPSG:4326 |  | 12967201 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_DEM_ABS_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_DEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_EDM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_FLM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_HEM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| Copernicus_DSM_10_N06_00_E009_00_QL | dem | HDA | kml | EPSG:4326 | 5 |  | coordinate,elevation,date | yes | 5 |
| Copernicus_DSM_10_N06_00_E009_00_SRC | dem | HDA | kml | EPSG:4326 | 80 |  | coordinate,elevation,date | yes | 21 |
| Copernicus_DSM_10_N06_00_E009_00_WBM_QL | dem | HDA | tif | EPSG:4326 |  | 518400 px | n/a |  |  |
| reanalysis-era5-land_tp_201501_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201502_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201503_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201504_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201505_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201506_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201507_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201508_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201509_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201510_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201511_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201512_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201601_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201602_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201603_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201604_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201605_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201606_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201607_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201608_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201609_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201610_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201611_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201612_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201701_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201702_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201703_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201704_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201705_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201706_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201707_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201708_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201709_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201710_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201711_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201712_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201801_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201802_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201803_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201804_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201805_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201806_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201807_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201808_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201809_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201810_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201811_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201812_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201901_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201902_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201903_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201904_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201905_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201906_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201907_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201908_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201909_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201910_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201911_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_201912_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202001_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202002_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202003_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202004_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202005_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202006_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202007_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202008_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202009_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202010_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202011_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202012_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202101_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202102_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202103_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202104_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202105_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202106_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202107_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202108_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202109_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202110_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202111_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202112_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202201_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202202_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202203_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202204_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202205_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202206_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202207_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202208_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202209_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202210_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202211_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202212_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202301_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202302_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202303_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202304_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202305_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202306_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202307_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202308_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202309_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202310_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202311_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202312_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202401_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202402_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202403_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202404_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202405_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202406_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202407_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202408_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202409_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202410_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202411_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202412_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202501_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202502_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202503_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202504_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202505_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202506_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202507_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202508_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202509_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202510_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202511_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| reanalysis-era5-land_tp_202512_benue | era5hourly | USER_SUPPLIED | nc | MISSING |  | 728 px | n/a |  |  |
| nga_pop_2025_CN_100m_R2025A_v1 | exposure | USER_SUPPLIED | tif | EPSG:4326 |  | 166369302 px | n/a |  |  |
| dfo_flood_records | floodevents | USER_SUPPLIED | csv | n/a |  | 5514 | date |  |  |
| Nigeria_HG | geology | DIRECT_DOWNLOAD | dbf | n/a |  | 196 | NONE |  |  |
| Nigeria_HG | geology | DIRECT_DOWNLOAD | shp | EPSG:4326 | 196 |  | coordinate | yes | 5 |
| cems-glofas-historical_benue_2015 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2016 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2017 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2018 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2019 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2020 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2021 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2022 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2023 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2024 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| cems-glofas-historical_benue_2025 | glofas | USER_SUPPLIED | nc | MISSING |  | 2754 px | n/a |  |  |
| Water_points_in_Nigeria_-5607678253567755189 | groundwater | PORTAL_MANUAL | geojson | EPSG:4326 | 28967 |  | coordinate,date,water_type | yes | 1117 |
| grid3_nga_poi_water | groundwater | PORTAL_MANUAL | dbf | n/a |  | 28967 | date,water_type |  |  |
| grid3_nga_poi_water | groundwater | PORTAL_MANUAL | shp | EPSG:4326 | 28967 |  | coordinate,date,water_type | yes | 1117 |
| Water_points_in_Nigeria_-8754067715923038833 | groundwater | PORTAL_MANUAL | csv | coordinates present (assumed EPSG:4326, VERIFY) |  | 28967 | date,water_type |  |  |
| Water_points_in_Nigeria_-8965908392333722789 | groundwater | PORTAL_MANUAL | gpkg | EPSG:4326 | 28967 |  | coordinate,date,water_type | yes | 1117 |
| LCFM_LCM-10_V100_2020_N06E006_MAP | landcover | HDA | tif | EPSG:4326 |  | 1296000000 px | n/a |  |  |
| LCFM_LCM-10_V100_2020_N06E009_MAP | landcover | HDA | tif | EPSG:4326 |  | 1296000000 px | n/a |  |  |
| benue_waterways_geom | osm | API | json | EPSG:4326 | 2289 |  | coordinate,date | yes | 1728 |
| chirps-v2.0.2015.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2016.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2017.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2018.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2019.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2020.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2021.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2022.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2023.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2024.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| chirps-v2.0.2025.days_p25 | rainfall | USER_SUPPLIED | nc | MISSING |  | 576000 px | n/a |  |  |
| occurrence_0E_0Nv1_3_2020 | surfacewater | USER_SUPPLIED | tif | EPSG:4326 |  | 1600000000 px | n/a |  |  |
| occurrence_10E_0Nv1_3_2020 | surfacewater | USER_SUPPLIED | tif | EPSG:4326 |  | 1600000000 px | n/a |  |  |
| seasonality_0E_0Nv1_3_2020 | surfacewater | USER_SUPPLIED | tif | EPSG:4326 |  | 1600000000 px | n/a |  |  |
| seasonality_10E_0Nv1_3_2020 | surfacewater | USER_SUPPLIED | tif | EPSG:4326 |  | 1600000000 px | n/a |  |  |
| reanalysis-era5-land-monthly-means-9d3c9153c57c6a4b8c489f769 | wapor | API | nc | MISSING |  | 728 px | n/a |  |  |

## 4. Key-field readiness (§11 item 9)

| required field category | found in N datasets | datasets |
|---|---|---|
| Coordinates (lon/lat) | 43 | Copernicus_DSM_10_N06_00_E007_00_ACM, Copernicus_DSM_10_N06_00_E007_00_QL, Copernicus_DSM_10_N06_00_E007_00_SRC, Copernicus_DSM_10_N06_00_E008_00_ACM, Copernicus_DSM_10_N06_00_E008_00_QL, Copernicus_DSM_10_N06_00_E008_00_SRC, Copernicus_DSM_10_N06_00_E009_00_ACM, Copernicus_DSM_10_N06_00_E009_00_QL |
| Water level | 0 |  |
| Depth to well/borehole | 0 |  |
| Elevation | 36 | Copernicus_DSM_10_N06_00_E007_00_ACM, Copernicus_DSM_10_N06_00_E007_00_QL, Copernicus_DSM_10_N06_00_E007_00_SRC, Copernicus_DSM_10_N06_00_E008_00_ACM, Copernicus_DSM_10_N06_00_E008_00_QL, Copernicus_DSM_10_N06_00_E008_00_SRC, Copernicus_DSM_10_N06_00_E009_00_ACM, Copernicus_DSM_10_N06_00_E009_00_QL |
| Date/time | 43 | Copernicus_DSM_10_N06_00_E007_00_ACM, Copernicus_DSM_10_N06_00_E007_00_QL, Copernicus_DSM_10_N06_00_E007_00_SRC, Copernicus_DSM_10_N06_00_E008_00_ACM, Copernicus_DSM_10_N06_00_E008_00_QL, Copernicus_DSM_10_N06_00_E008_00_SRC, Copernicus_DSM_10_N06_00_E009_00_ACM, Copernicus_DSM_10_N06_00_E009_00_QL |
| Chemistry | 0 |  |
| Water type/source | 5 | Water_points_in_Nigeria_-5607678253567755189, Water_points_in_Nigeria_-8754067715923038833, Water_points_in_Nigeria_-8965908392333722789, grid3_nga_poi_water |
| Status (well/mine) | 0 |  |
| Commodity/lithology | 0 |  |

## 5. Quality flags

- **reanalysis-era5-land_tp_201501_benue** — nodata=nan
- **reanalysis-era5-land_tp_201502_benue** — nodata=nan
- **reanalysis-era5-land_tp_201503_benue** — nodata=nan
- **reanalysis-era5-land_tp_201504_benue** — nodata=nan
- **reanalysis-era5-land_tp_201505_benue** — nodata=nan
- **reanalysis-era5-land_tp_201506_benue** — nodata=nan
- **reanalysis-era5-land_tp_201507_benue** — nodata=nan
- **reanalysis-era5-land_tp_201508_benue** — nodata=nan
- **reanalysis-era5-land_tp_201509_benue** — nodata=nan
- **reanalysis-era5-land_tp_201510_benue** — nodata=nan
- **reanalysis-era5-land_tp_201511_benue** — nodata=nan
- **reanalysis-era5-land_tp_201512_benue** — nodata=nan
- **reanalysis-era5-land_tp_201601_benue** — nodata=nan
- **reanalysis-era5-land_tp_201602_benue** — nodata=nan
- **reanalysis-era5-land_tp_201603_benue** — nodata=nan
- **reanalysis-era5-land_tp_201604_benue** — nodata=nan
- **reanalysis-era5-land_tp_201605_benue** — nodata=nan
- **reanalysis-era5-land_tp_201606_benue** — nodata=nan
- **reanalysis-era5-land_tp_201607_benue** — nodata=nan
- **reanalysis-era5-land_tp_201608_benue** — nodata=nan
- **reanalysis-era5-land_tp_201609_benue** — nodata=nan
- **reanalysis-era5-land_tp_201610_benue** — nodata=nan
- **reanalysis-era5-land_tp_201611_benue** — nodata=nan
- **reanalysis-era5-land_tp_201612_benue** — nodata=nan
- **reanalysis-era5-land_tp_201701_benue** — nodata=nan
- **reanalysis-era5-land_tp_201702_benue** — nodata=nan
- **reanalysis-era5-land_tp_201703_benue** — nodata=nan
- **reanalysis-era5-land_tp_201704_benue** — nodata=nan
- **reanalysis-era5-land_tp_201705_benue** — nodata=nan
- **reanalysis-era5-land_tp_201706_benue** — nodata=nan
- **reanalysis-era5-land_tp_201707_benue** — nodata=nan
- **reanalysis-era5-land_tp_201708_benue** — nodata=nan
- **reanalysis-era5-land_tp_201709_benue** — nodata=nan
- **reanalysis-era5-land_tp_201710_benue** — nodata=nan
- **reanalysis-era5-land_tp_201711_benue** — nodata=nan
- **reanalysis-era5-land_tp_201712_benue** — nodata=nan
- **reanalysis-era5-land_tp_201801_benue** — nodata=nan
- **reanalysis-era5-land_tp_201802_benue** — nodata=nan
- **reanalysis-era5-land_tp_201803_benue** — nodata=nan
- **reanalysis-era5-land_tp_201804_benue** — nodata=nan
- **reanalysis-era5-land_tp_201805_benue** — nodata=nan
- **reanalysis-era5-land_tp_201806_benue** — nodata=nan
- **reanalysis-era5-land_tp_201807_benue** — nodata=nan
- **reanalysis-era5-land_tp_201808_benue** — nodata=nan
- **reanalysis-era5-land_tp_201809_benue** — nodata=nan
- **reanalysis-era5-land_tp_201810_benue** — nodata=nan
- **reanalysis-era5-land_tp_201811_benue** — nodata=nan
- **reanalysis-era5-land_tp_201812_benue** — nodata=nan
- **reanalysis-era5-land_tp_201901_benue** — nodata=nan
- **reanalysis-era5-land_tp_201902_benue** — nodata=nan
- **reanalysis-era5-land_tp_201903_benue** — nodata=nan
- **reanalysis-era5-land_tp_201904_benue** — nodata=nan
- **reanalysis-era5-land_tp_201905_benue** — nodata=nan
- **reanalysis-era5-land_tp_201906_benue** — nodata=nan
- **reanalysis-era5-land_tp_201907_benue** — nodata=nan
- **reanalysis-era5-land_tp_201908_benue** — nodata=nan
- **reanalysis-era5-land_tp_201909_benue** — nodata=nan
- **reanalysis-era5-land_tp_201910_benue** — nodata=nan
- **reanalysis-era5-land_tp_201911_benue** — nodata=nan
- **reanalysis-era5-land_tp_201912_benue** — nodata=nan
- **reanalysis-era5-land_tp_202001_benue** — nodata=nan
- **reanalysis-era5-land_tp_202002_benue** — nodata=nan
- **reanalysis-era5-land_tp_202003_benue** — nodata=nan
- **reanalysis-era5-land_tp_202004_benue** — nodata=nan
- **reanalysis-era5-land_tp_202005_benue** — nodata=nan
- **reanalysis-era5-land_tp_202006_benue** — nodata=nan
- **reanalysis-era5-land_tp_202007_benue** — nodata=nan
- **reanalysis-era5-land_tp_202008_benue** — nodata=nan
- **reanalysis-era5-land_tp_202009_benue** — nodata=nan
- **reanalysis-era5-land_tp_202010_benue** — nodata=nan
- **reanalysis-era5-land_tp_202011_benue** — nodata=nan
- **reanalysis-era5-land_tp_202012_benue** — nodata=nan
- **reanalysis-era5-land_tp_202101_benue** — nodata=nan
- **reanalysis-era5-land_tp_202102_benue** — nodata=nan
- **reanalysis-era5-land_tp_202103_benue** — nodata=nan
- **reanalysis-era5-land_tp_202104_benue** — nodata=nan
- **reanalysis-era5-land_tp_202105_benue** — nodata=nan
- **reanalysis-era5-land_tp_202106_benue** — nodata=nan
- **reanalysis-era5-land_tp_202107_benue** — nodata=nan
- **reanalysis-era5-land_tp_202108_benue** — nodata=nan
- **reanalysis-era5-land_tp_202109_benue** — nodata=nan
- **reanalysis-era5-land_tp_202110_benue** — nodata=nan
- **reanalysis-era5-land_tp_202111_benue** — nodata=nan
- **reanalysis-era5-land_tp_202112_benue** — nodata=nan
- **reanalysis-era5-land_tp_202201_benue** — nodata=nan
- **reanalysis-era5-land_tp_202202_benue** — nodata=nan
- **reanalysis-era5-land_tp_202203_benue** — nodata=nan
- **reanalysis-era5-land_tp_202204_benue** — nodata=nan
- **reanalysis-era5-land_tp_202205_benue** — nodata=nan
- **reanalysis-era5-land_tp_202206_benue** — nodata=nan
- **reanalysis-era5-land_tp_202207_benue** — nodata=nan
- **reanalysis-era5-land_tp_202208_benue** — nodata=nan
- **reanalysis-era5-land_tp_202209_benue** — nodata=nan
- **reanalysis-era5-land_tp_202210_benue** — nodata=nan
- **reanalysis-era5-land_tp_202211_benue** — nodata=nan
- **reanalysis-era5-land_tp_202212_benue** — nodata=nan
- **reanalysis-era5-land_tp_202301_benue** — nodata=nan
- **reanalysis-era5-land_tp_202302_benue** — nodata=nan
- **reanalysis-era5-land_tp_202303_benue** — nodata=nan
- **reanalysis-era5-land_tp_202304_benue** — nodata=nan
- **reanalysis-era5-land_tp_202305_benue** — nodata=nan
- **reanalysis-era5-land_tp_202306_benue** — nodata=nan
- **reanalysis-era5-land_tp_202307_benue** — nodata=nan
- **reanalysis-era5-land_tp_202308_benue** — nodata=nan
- **reanalysis-era5-land_tp_202309_benue** — nodata=nan
- **reanalysis-era5-land_tp_202310_benue** — nodata=nan
- **reanalysis-era5-land_tp_202311_benue** — nodata=nan
- **reanalysis-era5-land_tp_202312_benue** — nodata=nan
- **reanalysis-era5-land_tp_202401_benue** — nodata=nan
- **reanalysis-era5-land_tp_202402_benue** — nodata=nan
- **reanalysis-era5-land_tp_202403_benue** — nodata=nan
- **reanalysis-era5-land_tp_202404_benue** — nodata=nan
- **reanalysis-era5-land_tp_202405_benue** — nodata=nan
- **reanalysis-era5-land_tp_202406_benue** — nodata=nan
- **reanalysis-era5-land_tp_202407_benue** — nodata=nan
- **reanalysis-era5-land_tp_202408_benue** — nodata=nan
- **reanalysis-era5-land_tp_202409_benue** — nodata=nan
- **reanalysis-era5-land_tp_202410_benue** — nodata=nan
- **reanalysis-era5-land_tp_202411_benue** — nodata=nan
- **reanalysis-era5-land_tp_202412_benue** — nodata=nan
- **reanalysis-era5-land_tp_202501_benue** — nodata=nan
- **reanalysis-era5-land_tp_202502_benue** — nodata=nan
- **reanalysis-era5-land_tp_202503_benue** — nodata=nan
- **reanalysis-era5-land_tp_202504_benue** — nodata=nan
- **reanalysis-era5-land_tp_202505_benue** — nodata=nan
- **reanalysis-era5-land_tp_202506_benue** — nodata=nan
- **reanalysis-era5-land_tp_202507_benue** — nodata=nan
- **reanalysis-era5-land_tp_202508_benue** — nodata=nan
- **reanalysis-era5-land_tp_202509_benue** — nodata=nan
- **reanalysis-era5-land_tp_202510_benue** — nodata=nan
- **reanalysis-era5-land_tp_202511_benue** — nodata=nan
- **reanalysis-era5-land_tp_202512_benue** — nodata=nan
- **cems-glofas-historical_benue_2015** — nodata=nan
- **cems-glofas-historical_benue_2016** — nodata=nan
- **cems-glofas-historical_benue_2017** — nodata=nan
- **cems-glofas-historical_benue_2018** — nodata=nan
- **cems-glofas-historical_benue_2019** — nodata=nan
- **cems-glofas-historical_benue_2020** — nodata=nan
- **cems-glofas-historical_benue_2021** — nodata=nan
- **cems-glofas-historical_benue_2022** — nodata=nan
- **cems-glofas-historical_benue_2023** — nodata=nan
- **cems-glofas-historical_benue_2024** — nodata=nan
- **cems-glofas-historical_benue_2025** — nodata=nan
- **benue_waterways_geom** — OSM coverage may be incomplete/outdated; SUPPLEMENTARY discovery source only (brief §3.2B)
- **chirps-v2.0.2015.days_p25** — nodata=-9999.0
- **chirps-v2.0.2016.days_p25** — nodata=-9999.0
- **chirps-v2.0.2017.days_p25** — nodata=-9999.0
- **chirps-v2.0.2018.days_p25** — nodata=-9999.0
- **chirps-v2.0.2019.days_p25** — nodata=-9999.0
- **chirps-v2.0.2020.days_p25** — nodata=-9999.0
- **chirps-v2.0.2021.days_p25** — nodata=-9999.0
- **chirps-v2.0.2022.days_p25** — nodata=-9999.0
- **chirps-v2.0.2023.days_p25** — nodata=-9999.0
- **chirps-v2.0.2024.days_p25** — nodata=-9999.0
- **chirps-v2.0.2025.days_p25** — nodata=-9999.0
- **reanalysis-era5-land-monthly-means-9d3c9153c57c6a4b8c489f7698f80ab3** — nodata=nan

## 6. Missing data & gaps (blocking analyses)

| analysis | minimum evidence | status | evidence at audit time |
|---|---|---|---|
| Mine-to-river proximity | credible mine/quarry locations + river network | ❌ gap | 0 mine points, 1728 river features in Benue |
| Mine-to-well proximity | mine/quarry locations + well locations | ❌ gap | 0 mine points, 1117 water points in Benue |
| Groundwater-level surface | multiple water-level obs with coords, dates, datum | ❌ gap | no water-level field found in any dataset |
| Groundwater chemistry map | georeferenced samples with analyte values, units, dates | ❌ gap | no chemistry field found in any dataset |
| Mining-related observed contamination comparison | chemistry + credible sources + temporal/spatial context | ❌ gap | requires chemistry data (absent) |
| Relative vulnerability screening | geology/hydrogeology + supporting environmental layers | ✅ possible | 5 geology units in Benue; DEM present: True |
| MODFLOW simulation | aquifer geometry, K/T, recharge, boundaries, stresses, calibration | ❌ gap | no aquifer parameter data identified |

_Status = features present in `data/raw/` and intersecting Benue at audit time; `✅ possible` still requires quality review before use. Proximity screening also depends on cadastre-quality mine locations (currently sparse OSM only — see `docs/manual_download_queue.md` item 3)._

## 7. Honest notes

- No values were imputed; unreadable files are reported as-is.
- Access modes and failures are logged in `download_manifest.csv`.
- Proximity is an exposure indicator, never proof of contamination.
