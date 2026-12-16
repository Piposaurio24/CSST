import pandas as pd

from csst.charts import basin_chart, build_season, post_chart
from csst.config import Baseline, Basin, SnotelSite, UsgsGauge


def _basin(seasonal=False):
    return Basin("b", "Test", "0", SnotelSite("1:CO:SNTL", "Snow", 1, "2000-10-01"),
                 UsgsGauge("USGS-1", "Gauge", "2000-10-01", seasonal))


def _normals():
    return pd.DataFrame({"kind": "flow", "basin": "b", "dowy": range(1, 366),
                         "p10": 1.0, "median": 2.0, "p90": 3.0})


def _tidy(values):
    dates = pd.Series(pd.date_range("2026-10-01", periods=len(values), freq="D"))
    return pd.DataFrame({"basin": "b", "date": dates, "water_year": 2027, "dowy": range(1, len(values) + 1),
                         "leap_day": False, "value": values, "quality": "ok", "provisional": True})


def test_season_covers_the_whole_year_and_finds_latest_value():
    s = build_season("flow", _basin(), _tidy([5.0, 6.0, None]), _normals(), 2027)
    assert len(s.frame) == 365
    assert s.latest["value"] == 6.0
    assert s.latest["date"] == pd.Timestamp("2026-10-02")


def test_seasonal_gauge_with_no_data_is_off_season():
    s = build_season("flow", _basin(seasonal=True), _tidy([None]), _normals(), 2027)
    assert s.latest is None and s.off_season


def test_basin_chart_renders():
    s = build_season("flow", _basin(), _tidy([5.0]), _normals(), 2027)
    b = Baseline(1997, 2026, 90, 7, 10)
    fig = basin_chart(s, pd.Timestamp("2026-10-01"), b)
    assert "Test streamflow" in fig.layout.title.text


def test_post_chart_is_portrait_with_one_panel_per_basin():
    basins = [_basin()]
    seasons = {("flow", "b"): build_season("flow", basins[0], _tidy([5.0]), _normals(), 2027)}
    fig = post_chart(seasons, basins, "flow", pd.Timestamp("2026-10-01"), Baseline(1997, 2026, 90, 7, 10),
                     title="A title")
    assert (fig.layout.width, fig.layout.height) == (1080, 1350)
    assert "A title" in fig.layout.title.text
    assert any("Test" in a.text for a in fig.layout.annotations)
