import pandas as pd
import pytest

from csst.config import Baseline
from csst.stats import baseline_years, daily_normals
from csst.waterdates import day_of_water_year, is_leap_day, water_year


def _baseline(**kw):
    base = dict(first_water_year=2001, last_water_year=2010, min_pct_complete=90, window_days=1, min_years=1)
    return Baseline(**{**base, **kw})


def _tidy(values_by_wy: dict[int, float], quality="ok"):
    """A full daily record where every day of water year wy has the same value."""
    parts = []
    for wy, v in values_by_wy.items():
        dates = pd.Series(pd.date_range(f"{wy - 1}-10-01", f"{wy}-09-30", freq="D"))
        parts.append(pd.DataFrame({
            "basin": "b",
            "date": dates,
            "water_year": water_year(dates),
            "dowy": day_of_water_year(dates),
            "leap_day": is_leap_day(dates),
            "value": v,
            "quality": quality,
        }))
    return pd.concat(parts, ignore_index=True)


def _years(*wys):
    return pd.DataFrame({"basin": "b", "water_year": list(wys)})


def test_percentiles_across_years():
    tidy = _tidy({2001: 1.0, 2002: 2.0, 2003: 3.0, 2004: 4.0, 2005: 5.0})
    out = daily_normals(tidy, _years(2001, 2002, 2003, 2004, 2005), _baseline())
    assert len(out) == 365
    day = out.iloc[0]
    assert day["n_years"] == 5
    assert day["median"] == 3.0
    assert day["p10"] == pytest.approx(1.4)
    assert day["p90"] == pytest.approx(4.6)
    assert day["date_label"] == "Oct 01"
    assert out.iloc[-1]["date_label"] == "Sep 30"


def test_only_listed_years_and_usable_values_count():
    tidy = pd.concat([_tidy({2001: 1.0, 2002: 2.0}), _tidy({2003: 99.0}, quality="suspect")])
    out = daily_normals(tidy, _years(2001, 2003), _baseline())
    assert (out["median"] == 1.0).all()
    assert (out["n_years"] == 1).all()


def test_leap_day_counted_once():
    # Water year 2004 has Feb 29; Feb 28 and Feb 29 share dowy 151.
    out = daily_normals(_tidy({2004: 1.0}), _years(2004), _baseline())
    assert out.loc[out["dowy"] == 151, "n_values"].item() == 1


def test_window_pools_neighbouring_days_and_wraps_the_year():
    out = daily_normals(_tidy({2001: 1.0}), _years(2001), _baseline(window_days=7))
    assert (out["n_values"] == 7).all()


def test_days_below_min_years_are_left_out():
    tidy = _tidy({2001: 1.0, 2002: 2.0})
    tidy = tidy[~((tidy["water_year"] == 2002) & (tidy["dowy"] > 100))]
    out = daily_normals(tidy, _years(2001, 2002), _baseline(min_years=2))
    assert out["dowy"].max() == 100


def test_baseline_years_filters_range_and_completeness():
    cov = pd.DataFrame({
        "kind": ["swe", "swe", "swe", "flow"],
        "basin": ["b", "b", "b", "b"],
        "water_year": [2000, 2005, 2006, 2005],
        "pct_complete": [100, 100, 80, 100],
    })
    assert baseline_years(cov, "swe", _baseline())["water_year"].tolist() == [2005]


def test_even_window_rejected():
    with pytest.raises(ValueError):
        _baseline(window_days=6)
