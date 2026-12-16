import pandas as pd
import pytest

from csst.waterdates import day_of_water_year, is_leap_day, water_year


def _s(*dates):
    return pd.Series(pd.to_datetime(list(dates)))


def test_water_year_rolls_over_on_october_1():
    assert water_year(_s("2026-09-30", "2026-10-01", "2027-01-15")).tolist() == [2026, 2027, 2027]


@pytest.mark.parametrize(
    "day, expected",
    [
        ("2026-10-01", 1),
        ("2026-12-31", 92),
        ("2027-02-28", 151),
        ("2027-03-01", 152),
        ("2027-09-30", 365),
    ],
)
def test_day_of_water_year_normal_year(day, expected):
    assert day_of_water_year(_s(day)).item() == expected


def test_leap_year_is_folded_so_calendar_days_line_up():
    # Water year 2024 contains Feb 29, 2024.
    got = day_of_water_year(_s("2024-02-28", "2024-02-29", "2024-03-01", "2024-09-30")).tolist()
    assert got == [151, 151, 152, 365]


def test_october_dates_in_leap_calendar_year_are_not_shifted():
    # Oct 2024 starts water year 2025 (not a leap water year).
    assert day_of_water_year(_s("2024-10-01")).item() == 1


def test_is_leap_day():
    assert is_leap_day(_s("2024-02-28", "2024-02-29")).tolist() == [False, True]


@pytest.mark.parametrize("wy", [2024, 2027])
def test_dowy_to_date_inverts_day_of_water_year(wy):
    dates = pd.Series(pd.date_range(f"{wy - 1}-10-01", f"{wy}-09-30", freq="D"))
    dates = dates[~is_leap_day(dates)].reset_index(drop=True)
    from csst.waterdates import dowy_to_date
    assert (dowy_to_date(day_of_water_year(dates), wy) == dates).all()
