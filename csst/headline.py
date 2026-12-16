"""Headline numbers: where each basin stands today against normal.

For each basin and measure, the latest reading of the current water year
as a percentage of the median for that day, and whether it sits below,
within or above the normal (10-90%) range. For snowpack, also the share of
a typical season's peak already on the ground.

No percentage is given when it would mislead: a seasonal gauge outside its
season, or a day when the normal snowpack is close to nothing (early
autumn, summer), where 0.2 in against a 0.1 in median would read 200%.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from csst.config import Basin
from csst.stats import USABLE_QUALITY

# Below this median a percentage of median says nothing useful.
MIN_MEDIAN = {"swe": 0.5, "flow": 0.1}
UNITS = {"swe": "in", "flow": "cfs"}
# A reading older than this (days before as_of) is flagged as stale.
STALE_AFTER_DAYS = 3


@dataclass
class Headline:
    kind: str
    basin: str
    basin_name: str
    station: str
    unit: str
    date: pd.Timestamp | None = None
    value: float | None = None
    median: float | None = None
    p10: float | None = None
    p90: float | None = None
    pct_of_median: float | None = None
    standing: str | None = None          # "below" | "within" | "above" the normal range
    pct_of_median_peak: float | None = None  # snowpack only
    provisional: bool = False
    stale: bool = False
    note: str = ""

    @property
    def summary(self) -> str:
        """Short text for a chart subtitle or a table cell."""
        if self.pct_of_median is None:
            return self.note
        text = f"{self.pct_of_median:.0f}% of median · {self.standing} normal range"
        if self.stale:
            text += f" · as of {self.date:%b} {self.date.day}"
        return text


def headline(kind: str, basin: Basin, tidy: pd.DataFrame, normals: pd.DataFrame, as_of: pd.Timestamp) -> Headline:
    station = basin.snotel.name if kind == "swe" else basin.usgs.name
    h = Headline(kind=kind, basin=basin.key, basin_name=basin.name, station=station, unit=UNITS[kind])
    water_year = as_of.year + (as_of.month >= 10)

    season = tidy[
        (tidy["basin"] == basin.key)
        & (tidy["water_year"] == water_year)
        & (tidy["date"] <= as_of)
        & tidy["quality"].isin(USABLE_QUALITY)
        & tidy["value"].notna()
    ].sort_values("date")
    if season.empty:
        seasonal = kind == "flow" and basin.usgs.seasonal
        h.note = "Off season: gauge reports April–September" if seasonal else "No readings yet this water year"
        return h

    last = season.iloc[-1]
    h.date, h.value, h.provisional = last["date"], float(last["value"]), bool(last["provisional"])
    h.stale = (as_of - h.date).days > STALE_AFTER_DAYS

    norm = normals[(normals["kind"] == kind) & (normals["basin"] == basin.key)]
    today = norm[norm["dowy"] == last["dowy"]]
    if today.empty:
        h.note = "No normal for this date"
        return h
    today = today.iloc[0]
    h.median, h.p10, h.p90 = float(today["median"]), float(today["p10"]), float(today["p90"])

    if kind == "swe":
        peak = float(norm["median"].max())
        h.pct_of_median_peak = 100 * h.value / peak if peak > 0 else None

    if h.median < MIN_MEDIAN[kind]:
        h.note = "Little or no snow is normal on this date" if kind == "swe" else "Median flow is near zero on this date"
        return h

    h.pct_of_median = 100 * h.value / h.median
    h.standing = "below" if h.value < h.p10 else "above" if h.value > h.p90 else "within"
    return h


def headlines(basins: list[Basin], tidy: dict[str, pd.DataFrame], normals: pd.DataFrame, as_of: pd.Timestamp) -> list[Headline]:
    return [headline(kind, b, tidy[kind], normals, as_of) for b in basins for kind in ("swe", "flow")]


def to_frame(items: list[Headline]) -> pd.DataFrame:
    """Percentages are kept exact on the Headline and rounded only here and in text."""
    df = pd.DataFrame([{**asdict(h), "summary": h.summary} for h in items])
    return df.round({"pct_of_median": 1, "pct_of_median_peak": 1})
