"""Central configuration and credential handling.

All notebooks/scripts should import from here instead of hard-coding paths,
CRSs or credentials.

Security rules enforced here:
  * credentials come from the environment or the git-ignored ``.env``;
  * they are never written to source code, logs, notebook output or Git;
  * ``repr``/``str`` of :class:`Credentials` never exposes the secret values.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "config" / "project.yaml"
ENV_PATH = PROJECT_ROOT / ".env"

# Do not replace explicitly exported variables or interpolate secret values.
load_dotenv(ENV_PATH, override=False, interpolate=False, encoding="utf-8-sig")

CDS_API_URL = (os.environ.get("CDSAPI_URL") or "https://cds.climate.copernicus.eu/api").rstrip("/")
EWDS_API_URL = (os.environ.get("EWDS_API_URL") or "https://ewds.climate.copernicus.eu/api").rstrip("/")


def load_config(path: Path | str = CONFIG_PATH) -> dict[str, Any]:
    """Load ``config/project.yaml``."""
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


CONFIG = load_config()


def cfg(key_path: str, default: Any = None) -> Any:
    """Get a nested config value, e.g. ``cfg("crs.analysis")``."""
    node: Any = CONFIG
    for part in key_path.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node


def raw_dir(sub: str = "") -> Path:
    p = PROJECT_ROOT / cfg("paths.raw", "data/raw")
    return p / sub if sub else p


def interim_dir(sub: str = "") -> Path:
    p = PROJECT_ROOT / cfg("paths.interim", "data/interim")
    return p / sub if sub else p


def processed_dir(sub: str = "") -> Path:
    p = PROJECT_ROOT / cfg("paths.processed", "data/processed")
    return p / sub if sub else p


def outputs_dir(sub: str = "") -> Path:
    p = PROJECT_ROOT / cfg("paths.outputs", "outputs")
    return p / sub if sub else p


def docs_dir() -> Path:
    return PROJECT_ROOT / cfg("paths.docs", "docs")


BENUE_BBOX: list[float] = list(cfg("study_area.bbox_wgs84", [7.4, 6.2, 10.1, 8.75]))
GEO_CRS: str = cfg("crs.geographic", "EPSG:4326")
ANALYSIS_CRS: str = cfg("crs.analysis", "EPSG:32632")
RANDOM_SEED: int = int(cfg("random_seed", 42))


# --------------------------------------------------------------------------- #
# Credentials
# --------------------------------------------------------------------------- #
@dataclass
class Credentials:
    """WEkEO/HDA credentials loaded from the environment or local ``.env``.

    The dataclass hides its values from ``repr``/``str`` so they can never
    leak into logs or notebook output.
    """

    username: str | None = field(default=None, repr=False)
    password: str | None = field(default=None, repr=False)
    token: str | None = field(default=None, repr=False)
    source: str = "not-found"

    # -- representation safety ------------------------------------------------
    def __repr__(self) -> str:  # pragma: no cover - trivial
        return (
            "Credentials(source="
            f"{self.source}, username_set={bool(self.username)}, "
            f"password_set={bool(self.password)}, token_set={bool(self.token)})"
        )

    __str__ = __repr__

    def mask(self) -> str:
        """Return a masked one-line summary safe for reports."""
        def m(v: str | None) -> str:
            return ("<set>" if v else "<missing>")
        return f"user:{m(self.username)} password:{m(self.password)} token:{m(self.token)}"


def get_credentials() -> Credentials:
    """Read WEkEO variables; process environment takes precedence over ``.env``."""
    return Credentials(
        username=os.environ.get("WEKEO_USER") or None,
        password=os.environ.get("WEKEO_PASSWORD") or None,
        token=os.environ.get("WEKEO_TOKEN") or None,
        source="environment / .env",
    )


def get_datastore_client(store: str):
    """Create a CDS/EWDS client with explicit, store-specific credentials.

    Called only when a download is requested. No home-directory credential
    file is required, and no key is included in error messages.
    """
    if store == "cds":
        url, key_name = CDS_API_URL, "CDSAPI_KEY"
    elif store == "ewds":
        url, key_name = EWDS_API_URL, "EWDS_API_KEY"
    else:
        raise ValueError("Store must be 'cds' or 'ewds'")
    key = os.environ.get(key_name)
    if not key:
        raise RuntimeError(f"Set {key_name} in your local .env or process environment before downloading.")

    from ecmwf.datastores import Client

    return Client(url=url, key=key)


if __name__ == "__main__":  # pragma: no cover
    c = get_credentials()
    print("config loaded:", CONFIG_PATH)
    print("bbox:", BENUE_BBOX, "| analysis CRS:", ANALYSIS_CRS)
    print("credentials:", c)          # masked by design
