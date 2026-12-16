"""Water-year helpers.

A water year runs Oct 1 to Sep 30 and is named for the calendar year it
ends in: water year 2027 starts 2026-10-01.
"""

from __future__ import annotations

import pandas as pd

DAYS_IN_WATER_YEAR = 365


def water_year(dates: pd.Series) -> pd.Series:
    """Water year of each date."""
    return (dates.dt.year + (dates.dt.month >= 10)).astype("int64")


def water_year_start(wy: int) -> pd.Timestamp:
    return pd.Timestamp(year=wy - 1, month=10, day=1)


def water_year_end(wy: int) -> pd.Timestamp:
    return pd.Timestamp(year=wy, month=9, day=30)


def day_of_water_year(dates: pd.Series) -> pd.Series:
    """Day of the water year, 1 (Oct 1) to 365 (Sep 30), in every year.

    Leap years are folded so the same calendar day always gets the same
    number: Feb 29 shares Feb 28's number (151) and later days shift back
    by one. That lets daily medians line up across years; use the
    ``leap_day`` column to drop Feb 29 where a duplicate would matter.
    """
    wy = water_year(dates)
    start = pd.to_datetime((wy - 1).astype(str) + "-10-01")
    raw = (dates - start).dt.days + 1
    # Feb of water year `wy` falls in calendar year `wy`.
    is_leap = ((wy % 4 == 0) & (wy % 100 != 0)) | (wy % 400 == 0)
    after_feb28 = (dates.dt.month < 10) & (
        (dates.dt.month > 2) | ((dates.dt.month == 2) & (dates.dt.day == 29))
    )
    return (raw - (is_leap & after_feb28)).astype("int64")


def dowy_to_date(dowy: pd.Series, wy: int) -> pd.Series:
    """Calendar date of each folded day-of-water-year in water year `wy`.

    Inverse of day_of_water_year. In a leap water year Feb 29 has no number
    of its own, so days from 151 (Feb 28) on keep their calendar date by
    skipping it.
    """
    dates = water_year_start(wy) + pd.to_timedelta(dowy - 1, unit="D")
    is_leap = (wy % 4 == 0 and wy % 100 != 0) or wy % 400 == 0
    if is_leap:
        dates = dates.where(dowy <= 151, dates + pd.Timedelta(days=1))
    return pd.Series(dates, index=dowy.index)


def is_leap_day(dates: pd.Series) -> pd.Series:
    return (dates.dt.month == 2) & (dates.dt.day == 29)
