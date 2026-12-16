"""Load the basin list from config/sites.toml."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITES_FILE = ROOT / "config" / "sites.toml"


@dataclass(frozen=True)
class SnotelSite:
    triplet: str
    name: str
    elevation_ft: int
    swe_record_start: str


@dataclass(frozen=True)
class UsgsGauge:
    site: str
    name: str
    record_start: str
    seasonal: bool
    note: str = ""


@dataclass(frozen=True)
class Basin:
    key: str
    name: str
    huc8: str
    snotel: SnotelSite
    usgs: UsgsGauge


def load_basins(path: Path = SITES_FILE) -> list[Basin]:
    with path.open("rb") as f:
        raw = tomllib.load(f)
    basins = [
        Basin(
            key=b["key"],
            name=b["name"],
            huc8=b["huc8"],
            snotel=SnotelSite(**b["snotel"]),
            usgs=UsgsGauge(**b["usgs"]),
        )
        for b in raw["basin"]
    ]
    keys = [b.key for b in basins]
    if len(keys) != len(set(keys)):
        raise ValueError(f"Duplicate basin keys in {path}: {keys}")
    return basins
