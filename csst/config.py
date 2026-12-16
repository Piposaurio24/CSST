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


@dataclass(frozen=True)
class Baseline:
    first_water_year: int
    last_water_year: int
    min_pct_complete: float
    window_days: int
    min_years: int

    def __post_init__(self):
        if self.first_water_year > self.last_water_year:
            raise ValueError("baseline first_water_year is after last_water_year")
        if self.window_days < 1 or self.window_days % 2 == 0:
            raise ValueError("baseline window_days must be a positive odd number")


def _read(path: Path) -> dict:
    with path.open("rb") as f:
        return tomllib.load(f)


def load_baseline(path: Path = SITES_FILE) -> Baseline:
    return Baseline(**_read(path)["baseline"])


def load_basins(path: Path = SITES_FILE) -> list[Basin]:
    raw = _read(path)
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
