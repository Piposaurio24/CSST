"""Keep a local copy of each station's record and build tidy tables from it.

data/raw/<kind>_<basin>.csv   what the services returned, merged across runs
data/tidy/swe.csv             one row per basin and day, flagged
data/tidy/flow.csv
data/tidy/coverage.csv        completeness per station and water year
data/tidy/normals.csv         daily median and 10-90% range (see csst.stats)
data/tidy/baseline_years.csv  water years that went into the normals
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from csst.config import ROOT, Basin
from csst.sources import fetch_flow, fetch_swe
from csst.waterdates import day_of_water_year, is_leap_day, water_year, water_year_start

RAW_DIR = ROOT / "data" / "raw"
TIDY_DIR = ROOT / "data" / "tidy"

# Months a seasonal gauge reports (April-September).
SEASON_MONTHS = frozenset(range(4, 10))

TIDY_COLUMNS = [
    "basin", "station", "date", "water_year", "dowy", "leap_day",
    "value", "quality", "provisional", "source_flags",
]


# --- raw cache -------------------------------------------------------------

def raw_path(kind: str, basin: Basin) -> Path:
    return RAW_DIR / f"{kind}_{basin.key}.csv"


def read_raw(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"], keep_default_na=False, na_values=[""])
    for col in ("qc_flag", "qa_flag", "approval", "qualifier"):
        if col in df:
            df[col] = df[col].fillna("").astype(str)
    return df


def refresh_from(today: date) -> date:
    """Start of the previous water year.

    Re-pulling from here on every run picks up the revisions both agencies
    make while data are provisional, at the cost of about two years of rows.
    """
    current_wy = today.year + (today.month >= 10)
    return water_year_start(current_wy - 1).date()


def update_raw(basin: Basin, kind: str, today: date, full: bool = False) -> tuple[pd.DataFrame, str]:
    """Bring data/raw up to date for one station. Returns the record and what was done."""
    path = raw_path(kind, basin)
    cached = read_raw(path) if path.exists() and not full else None

    if cached is None:
        begin = None
        action = "downloaded full record"
    else:
        begin = refresh_from(today)
        action = f"refreshed from {begin}"

    if kind == "swe":
        start = begin or date.fromisoformat(basin.snotel.swe_record_start)
        fresh = fetch_swe(basin.snotel.triplet, start, today)
    else:
        fresh = fetch_flow(basin.usgs.site, begin, today if begin else None)

    if cached is not None:
        merged = pd.concat([cached[cached["date"] < pd.Timestamp(begin)], fresh], ignore_index=True)
    else:
        merged = fresh
    merged = merged.drop_duplicates("date", keep="last").sort_values("date", ignore_index=True)

    if merged.empty:
        raise RuntimeError(f"No {kind} data returned for {basin.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(path, index=False, date_format="%Y-%m-%d")
    return merged, action


# --- tidy tables -----------------------------------------------------------

def _full_daily_index(raw: pd.DataFrame) -> pd.DataFrame:
    """One row per day from first to last record, so gaps become rows."""
    days = pd.date_range(raw["date"].min(), raw["date"].max(), freq="D")
    return pd.DataFrame({"date": days}).merge(raw, on="date", how="left")


def _add_dates(df: pd.DataFrame) -> pd.DataFrame:
    df["water_year"] = water_year(df["date"])
    df["dowy"] = day_of_water_year(df["date"])
    df["leap_day"] = is_leap_day(df["date"])
    return df


def _drop_empty_water_years(df: pd.DataFrame) -> pd.DataFrame:
    """Water years with no values at all are outside the record, not gaps."""
    has_data = df.groupby("water_year")["value"].transform(lambda s: s.notna().any())
    return df[has_data].reset_index(drop=True)


# NRCS AWDB QC flags: V valid, E edited, K estimated, B back-estimated,
# S suspect. QA flags: A approved, P provisional, R raw (not reviewed);
# older values carry no QA flag and are treated as final.
SWE_ESTIMATED_QC = frozenset({"E", "K", "B"})
SWE_SUSPECT_QC = frozenset({"S"})
SWE_PROVISIONAL_QA = frozenset({"P", "R"})


def tidy_swe(raw: pd.DataFrame, basin: Basin) -> pd.DataFrame:
    df = _add_dates(_full_daily_index(raw))
    qc = df["qc_flag"].fillna("")
    qa = df["qa_flag"].fillna("")

    has_value = df["value"].notna()
    df["quality"] = "ok"
    df.loc[has_value & qc.isin(SWE_ESTIMATED_QC), "quality"] = "estimated"
    df.loc[has_value & ((df["value"] < 0) | qc.isin(SWE_SUSPECT_QC)), "quality"] = "suspect"
    df.loc[~has_value, "quality"] = "missing"

    df["provisional"] = has_value & qa.isin(SWE_PROVISIONAL_QA)
    df["source_flags"] = (qc + "/" + qa).where(qc.ne("") | qa.ne(""), "")
    df["basin"] = basin.key
    df["station"] = basin.snotel.triplet
    return _drop_empty_water_years(df)[TIDY_COLUMNS]


def tidy_flow(raw: pd.DataFrame, basin: Basin) -> pd.DataFrame:
    df = _add_dates(_full_daily_index(raw))
    qual = df["qualifier"].fillna("")

    df["quality"] = "ok"
    df.loc[qual.str.contains("ESTIMATED") & df["value"].notna(), "quality"] = "estimated"
    df.loc[df["value"].isna(), "quality"] = "missing"
    if basin.usgs.seasonal:
        off = df["value"].isna() & ~df["date"].dt.month.isin(SEASON_MONTHS)
        df.loc[off, "quality"] = "off_season"

    df["provisional"] = df["approval"].fillna("").eq("Provisional")
    df["source_flags"] = qual
    df["basin"] = basin.key
    df["station"] = basin.usgs.site
    return _drop_empty_water_years(df)[TIDY_COLUMNS]


def coverage(tidy: pd.DataFrame, kind: str, seasonal_basins: set[str], as_of: pd.Timestamp) -> pd.DataFrame:
    """Share of expected days with a usable value, per basin and water year.

    Expected days stop at `as_of` for the current water year. A seasonal
    gauge is only expected to report April-September.
    """
    rows = []
    for (basin, wy), g in tidy.groupby(["basin", "water_year"]):
        start = water_year_start(wy)
        end = min(pd.Timestamp(year=wy, month=9, day=30), as_of)
        expected_days = pd.date_range(start, end, freq="D")
        seasonal = kind == "flow" and basin in seasonal_basins
        if seasonal:
            expected_days = expected_days[expected_days.month.isin(SEASON_MONTHS)]
        in_scope = g[g["date"].isin(expected_days)]
        usable = in_scope["quality"].isin(["ok", "estimated"])
        rows.append({
            "kind": kind,
            "basin": basin,
            "water_year": wy,
            "expected_days": len(expected_days),
            "valid_days": int(usable.sum()),
            "pct_complete": round(100 * usable.sum() / len(expected_days), 1) if len(expected_days) else 0.0,
            "estimated_days": int(in_scope["quality"].eq("estimated").sum()),
            "suspect_days": int(in_scope["quality"].eq("suspect").sum()),
            "provisional_days": int(in_scope["provisional"].sum()),
        })
    return pd.DataFrame(rows)


def write_tidy(swe: pd.DataFrame, flow: pd.DataFrame, cov: pd.DataFrame, **extra: pd.DataFrame) -> dict[str, Path]:
    """Write the tidy tables; `extra` tables are written as <name>.csv."""
    TIDY_DIR.mkdir(parents=True, exist_ok=True)
    tables = {"swe": swe, "flow": flow, "coverage": cov, **extra}
    paths = {}
    for name, df in tables.items():
        paths[name] = TIDY_DIR / f"{name}.csv"
        df.to_csv(paths[name], index=False, date_format="%Y-%m-%d")
    return paths


def load_tidy(kind: str) -> pd.DataFrame:
    """Read a tidy table back (for the analysis and app steps)."""
    df = pd.read_csv(TIDY_DIR / f"{kind}.csv", parse_dates=["date"], keep_default_na=False, na_values=[""])
    df["source_flags"] = df["source_flags"].fillna("").astype(str)
    return df
