"""Acquire Makurdi wards from GRID3's official v4.0 FeatureServer.

The state ZIP omits the five legacy states, including Benue, despite national
catalogue coverage. The official FeatureServer includes Makurdi's 11 wards.
An attribute-filtered, ungeneralised GeoJSON response is preserved unchanged;
no national download or made-up neighbourhood partition is needed.
"""
from __future__ import annotations

import argparse
import io
import json
import zipfile
from datetime import datetime, timezone

import requests

from .acquisition import DownloadResult, _log, _sha12
from .config import PROJECT_ROOT, interim_dir, raw_dir


PACKAGE_URL = "https://data.humdata.org/api/3/action/package_show?id=grid3-nga-operational-wards-v4-0"
LANDING_URL = "https://data.humdata.org/dataset/grid3-nga-operational-wards-v4-0"
PROVIDER = "CIESIN / GRID3, Columbia University"
LICENCE = "CC BY-SA 4.0; credit CIESIN / GRID3 and identify adaptations"
ITEM_ID = "74cf76766bec4481aa03523e0e1fdddc"
ITEM_URL = f"https://www.arcgis.com/sharing/rest/content/items/{ITEM_ID}"
LAYER_URL = ("https://services3.arcgis.com/BU6Aadhn6tbBEdyk/arcgis/rest/services/"
             "GRID3_NGA_operational_wards_v4_0/FeatureServer/0")
WHERE = "state = 'Benue' AND lga = 'Makurdi'"


class HTTPRangeReader(io.RawIOBase):
    """Read bounded ranges; never fall back to a full national download."""

    def __init__(self, url, max_transfer=32 * 1024 * 1024):
        self.session = requests.Session()
        response = self.session.head(url, allow_redirects=True, timeout=60)
        if response.status_code != 200 or not response.headers.get("Content-Length"):
            raise ValueError(f"Ward ZIP HEAD check failed (HTTP {response.status_code})")
        self.size = int(response.headers["Content-Length"])
        if response.headers.get("Accept-Ranges", "").lower() != "bytes":
            raise ValueError("Ward ZIP does not advertise byte-range access")
        # HDX signs HEAD and GET redirects separately. A HEAD-signed S3 URL
        # cannot be reused for GET, even when its size/range check succeeds.
        self._url = url
        self._position = 0
        self.transferred = 0
        self.max_transfer = max_transfer

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self._position

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_CUR:
            offset += self._position
        elif whence == io.SEEK_END:
            offset += self.size
        elif whence != io.SEEK_SET:
            raise ValueError("Invalid seek mode")
        if offset < 0:
            raise ValueError("Negative HTTP file offset")
        self._position = offset
        return offset

    def read(self, size=-1):
        size = self.size - self._position if size < 0 else min(size, self.size - self._position)
        if size <= 0:
            return b""
        if self.transferred + size > self.max_transfer:
            raise ValueError("Ward subset exceeded the reviewed 32 MiB transfer cap")
        end = self._position + size - 1
        with self.session.get(self._url, headers={"Range": f"bytes={self._position}-{end}"},
                              stream=True, timeout=90) as response:
            if response.status_code != 206:
                raise ValueError(f"Ward byte-range request failed (HTTP {response.status_code}); no full download")
            expected_range = f"bytes {self._position}-{end}/{self.size}"
            if response.headers.get("Content-Range") != expected_range:
                raise ValueError("Unexpected ward ZIP byte range")
            # Reuse only the successful GET redirect, in memory; never log it.
            self._url = response.url
            content = response.content
        if len(content) != size:
            raise ValueError("Truncated ward ZIP byte range")
        self._position += size
        self.transferred += size
        return content

    def close(self):
        if not self.closed:
            self.session.close()
        super().close()


def _catalogue_json(session, url, params=None):
    response = session.get(url, params=params, timeout=60)
    if response.status_code != 200:
        raise ValueError(f"Ward metadata/query failed (HTTP {response.status_code})")
    result = response.json()
    if "error" in result:
        raise ValueError("Ward service returned an API error")
    return result


def _probe_archive(session):
    """Optional, bounded reproduction of the state ZIP's missing-Benue check."""
    package = _catalogue_json(session, PACKAGE_URL)["result"]
    resource = next(r for r in package["resources"] if r["name"].lower().startswith("state_grid3"))
    with HTTPRangeReader(resource["url"]) as reader, zipfile.ZipFile(reader) as archive:
        members = [info.filename for info in archive.infolist() if not info.is_dir()]
        report = {"checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "stable_archive_url": resource["url"], "archive_bytes": reader.size,
                  "members": members, "http_bytes_transferred": reader.transferred,
                  "benue_member_present": any("benue" in name.lower() for name in members)}
    folder = interim_dir("acquisition")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "grid3_v4_state_archive_review.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"State archive: {len(members)} GeoPackages; Benue member present: {report['benue_member_present']}.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe-state-archive", action="store_true", help="also reproduce the small ZIP-directory check")
    args = parser.parse_args()
    target = raw_dir("admin") / "grid3_operational_wards_v4_makurdi.geojson"
    target.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    dataset = "GRID3 operational wards v4.0, Makurdi API subset"
    if target.exists():
        _log(DownloadResult(dataset, PROVIDER, "API", LAYER_URL + "/query",
                            str(target.relative_to(PROJECT_ROOT)), now, target.stat().st_size,
                            _sha12(target), LICENCE, "skipped-exists", "original GeoJSON response preserved"))
        print(target)
        return 0
    try:
        with requests.Session() as session:
            if args.probe_state_archive:
                _probe_archive(session)
            item = _catalogue_json(session, ITEM_URL, {"f": "json"})
            layer = _catalogue_json(session, LAYER_URL, {"f": "json"})
            if item.get("owner") != "mlukang_GRID3" or layer.get("serviceItemId") != ITEM_ID:
                raise ValueError("Ward service does not match the verified official GRID3 item")
            if "by-sa/4.0" not in item.get("licenseInfo", ""):
                raise ValueError("The reviewed ward licence was not confirmed")
            count = _catalogue_json(session, LAYER_URL + "/query",
                                    {"where": WHERE, "returnCountOnly": "true", "f": "json"})["count"]
            if not 1 <= count <= 100:
                raise ValueError("Makurdi ward count is missing or exceeds the reviewed subset cap")
            params = {"where": WHERE, "outFields": "*", "outSR": "4326", "returnGeometry": "true",
                      "orderByFields": "OBJECTID", "resultRecordCount": count, "f": "geojson"}
            temporary = target.with_suffix(".geojson.part")
            transferred = 0
            with session.get(LAYER_URL + "/query", params=params, stream=True, timeout=90) as response:
                if response.status_code != 200:
                    raise ValueError(f"Ward GeoJSON request failed (HTTP {response.status_code})")
                with temporary.open("wb") as destination:
                    for chunk in response.iter_content(chunk_size=1 << 20):
                        transferred += len(chunk)
                        if transferred > 16 * 1024 * 1024:
                            raise ValueError("Makurdi ward response exceeds the reviewed 16 MiB cap")
                        destination.write(chunk)
            body = json.loads(temporary.read_bytes())
            if body.get("type") != "FeatureCollection" or len(body.get("features", [])) != count:
                raise ValueError("Ward response is incomplete or not a GeoJSON feature collection")
            properties = [feature["properties"] for feature in body["features"]]
            if any(p.get("state") != "Benue" or p.get("lga") != "Makurdi" or not p.get("ward") for p in properties):
                raise ValueError("Ward response fails the reviewed administrative scope")
            if len({p["OBJECTID"] for p in properties}) != count:
                raise ValueError("Duplicate ward source identifiers")
            temporary.replace(target)
            meta = {"dataset": item["title"], "provider": PROVIDER, "landing_url": LANDING_URL,
                    "official_arcgis_item": ITEM_URL, "query_url": LAYER_URL + "/query", "query_parameters": params,
                    "query_feature_count": count, "licence": LICENCE,
                    "licence_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                    "licence_and_limitations_html": item["licenseInfo"], "provider_notes_html": item["description"],
                    "layer_metadata": layer, "downloaded_utc": now, "bytes": transferred,
                    "geometry_generalisation_requested": False, "original_api_response_modified": False,
                    "ward_names": [p["ward"] for p in properties],
                    "caveat": "Operational, not fully government-validated. Benue retains legacy v1.0 geometry in this release; the 2026 publication date does not mean Benue geometry was updated."}
        (target.parent / "grid3_operational_wards_v4_makurdi_source.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        _log(DownloadResult(dataset, PROVIDER, "API", LAYER_URL + "/query",
                            str(target.relative_to(PROJECT_ROOT)), now, target.stat().st_size, _sha12(target),
                            LICENCE, "ok", f"{count} wards, where {WHERE}; source GeoJSON response unchanged. "
                            "State ZIP omits Benue; official national FeatureServer supplies legacy v1.0 geometry, not gazetted boundaries."))
        print(target)
        print(f"{count} Makurdi wards; {transferred / 1e6:.2f} MB; original API response preserved.")
        return 0
    except Exception as exc:
        # Do not stringify HTTP exceptions: they can contain signed URLs.
        _log(DownloadResult(dataset, PROVIDER, "API", LAYER_URL + "/query",
                            str(target.relative_to(PROJECT_ROOT)), now, 0, "", LICENCE, "failed",
                            f"{type(exc).__name__}; subset acquisition failed; raw originals not replaced"))
        print(f"Ward subset acquisition failed ({type(exc).__name__}); see the manual download queue.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
