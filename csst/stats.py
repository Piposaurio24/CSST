"""Daily normals: the median and 10-90% range for each day of the water year.

For every basin and day of the water year (dowy 1-365) the normals take the
values from each baseline water year, pooled over a small window of days
around it, and report the 10th, 50th and 90th percentiles.

A water year joins the baseline only if it falls in the configured range
and is at least `min_pct_complete` complete in coverage.csv. Feb 29 is left
out so each year counts once per day.
"""

from __future__ import annotations

import pandas as pd

from csst.config import Baseline
from csst.waterdates import DAYS_IN_WATER_YEAR

USABLE_QUALITY = ("ok", "estimated")
PERCENTILES = {"p10": 0.10, "median": 0.50, "p90": 0.90}
# A non-leap water year, used only to label dowy with a calendar date.
_LABEL_YEAR_START = pd.Timestamp("2026-10-01")


def baseline_years(cov: pd.DataFrame, kind: str, baseline: Baseline) -> pd.DataFrame:
    """The (basin, water_year) pairs that make up the baseline for one kind."""
    keep = (
        cov["kind"].eq(kind)
        & cov["water_year"].between(baseline.first_water_year, baseline.last_water_year)
        & (cov["pct_complete"] >= baseline.min_pct_complete)
    )
    return cov.loc[keep, ["basin", "water_year"]].reset_index(drop=True)


def daily_normals(tidy: pd.DataFrame, years: pd.DataFrame, baseline: Baseline) -> pd.DataFrame:
    """Percentiles per basin and dowy from the baseline years.

    Returns basin, dowy, date_label, n_years (years with a value on that
    exact day), n_values (values in the pooled window), p10, median, p90.
    Days with fewer than `min_years` years are left out.
    """
    df = tidy[tidy["quality"].isin(USABLE_QUALITY) & ~tidy["leap_day"]]
    df = df.merge(years, on=["basin", "water_year"], how="inner")[["basin", "water_year", "dowy", "value"]]

    n_years = df.groupby(["basin", "dowy"])["water_year"].nunique().rename("n_years")

    half = baseline.window_days // 2
    pooled = pd.concat(
        [df.assign(dowy=(df["dowy"] - 1 + offset) % DAYS_IN_WATER_YEAR + 1) for offset in range(-half, half + 1)],
        ignore_index=True,
    )
    grouped = pooled.groupby(["basin", "dowy"])["value"]
    out = pd.concat(
        [grouped.size().rename("n_values")]
        + [grouped.quantile(q).rename(name) for name, q in PERCENTILES.items()],
        axis=1,
    )
    out = out.join(n_years, how="inner").reset_index()
    out = out[out["n_years"] >= baseline.min_years]

    out["date_label"] = (_LABEL_YEAR_START + pd.to_timedelta(out["dowy"] - 1, unit="D")).dt.strftime("%b %d")
    cols = ["basin", "dowy", "date_label", "n_years", "n_values", *PERCENTILES]
    return out[cols].sort_values(["basin", "dowy"], ignore_index=True)


def build_normals(swe: pd.DataFrame, flow: pd.DataFrame, cov: pd.DataFrame, baseline: Baseline) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Normals and the list of baseline years, for both SWE and flow."""
    normals, years_used = [], []
    for kind, tidy in (("swe", swe), ("flow", flow)):
        years = baseline_years(cov, kind, baseline)
        normals.append(daily_normals(tidy, years, baseline).assign(kind=kind))
        years_used.append(years.assign(kind=kind))
    normals_df = pd.concat(normals, ignore_index=True)
    normals_df = normals_df[["kind", *[c for c in normals_df.columns if c != "kind"]]]
    years_df = pd.concat(years_used, ignore_index=True)[["kind", "basin", "water_year"]]
    for col in PERCENTILES:
        normals_df[col] = normals_df[col].round(2)
    return normals_df, years_df
