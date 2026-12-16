import pandas as pd
import pytest

from csst.config import Basin, SnotelSite, UsgsGauge
from csst.headline import headline

AS_OF = pd.Timestamp("2026-12-14")  # water year 2027, dowy 75


def _basin(seasonal=False):
    return Basin("b", "Test", "0", SnotelSite("1:CO:SNTL", "Snow site", 1, "2000-10-01"),
                 UsgsGauge("USGS-1", "Gauge", "2000-10-01", seasonal))


def _normals(kind="swe", median=5.0, p10=3.0, p90=8.0, peak=20.0):
    n = pd.DataFrame({"kind": kind, "basin": "b", "dowy": range(1, 366),
                      "p10": p10, "median": median, "p90": p90})
    n.loc[n["dowy"] == 200, "median"] = peak
    return n


def _tidy(values, end=AS_OF, quality="ok"):
    dates = pd.Series(pd.date_range(end=end, periods=len(values), freq="D"))
    dowy = (dates - pd.Timestamp("2026-10-01")).dt.days + 1
    return pd.DataFrame({"basin": "b", "date": dates, "water_year": 2027, "dowy": dowy,
                         "value": values, "quality": quality, "provisional": True})


@pytest.mark.parametrize("value, standing, pct", [(2.0, "below", 40.0), (5.0, "within", 100.0), (9.0, "above", 180.0)])
def test_percent_of_median_and_standing(value, standing, pct):
    h = headline("swe", _basin(), _tidy([1.0, value]), _normals(), AS_OF)
    assert h.pct_of_median == pytest.approx(pct)
    assert h.standing == standing
    assert h.value == value and h.date == AS_OF
    assert h.summary.startswith(f"{pct:.0f}% of median")


def test_snow_reports_share_of_typical_peak():
    h = headline("swe", _basin(), _tidy([4.0]), _normals(peak=20.0), AS_OF)
    assert h.pct_of_median_peak == pytest.approx(20.0)


def test_percent_is_rounded_once():
    # 4.1 / 5.9 = 69.49%: must read 69%, not 70% from rounding twice.
    h = headline("swe", _basin(), _tidy([4.1]), _normals(median=5.9, p10=4.2, p90=9.9), AS_OF)
    assert h.summary.startswith("69% of median")


def test_no_percentage_when_normal_snow_is_near_zero():
    h = headline("swe", _basin(), _tidy([0.3]), _normals(median=0.1, p10=0.0, p90=0.4), AS_OF)
    assert h.pct_of_median is None
    assert "normal on this date" in h.summary


def test_seasonal_gauge_off_season():
    h = headline("flow", _basin(seasonal=True), _tidy([None]), _normals("flow"), AS_OF)
    assert h.value is None and h.pct_of_median is None
    assert h.summary.startswith("Off season")


def test_suspect_values_are_skipped_and_old_readings_marked_stale():
    tidy = pd.concat([_tidy([5.0], end=AS_OF - pd.Timedelta(days=5)), _tidy([50.0], quality="suspect")])
    h = headline("swe", _basin(), tidy, _normals(), AS_OF)
    assert h.value == 5.0 and h.stale
    assert "as of Dec 9" in h.summary


def test_readings_after_as_of_are_ignored():
    tidy = _tidy([5.0, 99.0], end=AS_OF + pd.Timedelta(days=1))
    assert headline("swe", _basin(), tidy, _normals(), AS_OF).value == 5.0
