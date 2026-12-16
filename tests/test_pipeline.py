from datetime import date

import pandas as pd

from csst.config import Basin, SnotelSite, UsgsGauge
from csst.pipeline import coverage, refresh_from, tidy_flow, tidy_swe


def _basin(seasonal=False):
    return Basin(
        key="test",
        name="Test",
        huc8="00000000",
        snotel=SnotelSite("1:CO:SNTL", "Snow site", 10000, "2000-10-01"),
        usgs=UsgsGauge("USGS-1", "Gauge", "2000-10-01", seasonal),
    )


def test_refresh_starts_at_previous_water_year():
    assert refresh_from(date(2026, 12, 15)) == date(2025, 10, 1)
    assert refresh_from(date(2026, 9, 30)) == date(2024, 10, 1)


def test_flow_gaps_become_missing_rows_and_estimates_are_marked():
    raw = pd.DataFrame({
        "date": pd.to_datetime(["2026-05-01", "2026-05-03"]),
        "value": [10.0, 12.0],
        "approval": ["Approved", "Provisional"],
        "qualifier": ["", "ESTIMATED"],
    })
    out = tidy_flow(raw, _basin())
    assert out["date"].dt.day.tolist() == [1, 2, 3]
    assert out["quality"].tolist() == ["ok", "missing", "estimated"]
    assert out["provisional"].tolist() == [False, False, True]


def test_seasonal_gauge_winter_gap_is_off_season_not_missing():
    raw = pd.DataFrame({
        "date": pd.to_datetime(["2025-09-30", "2026-04-01"]),
        "value": [50.0, 60.0],
        "approval": ["Approved", "Approved"],
        "qualifier": ["", ""],
    })
    out = tidy_flow(raw, _basin(seasonal=True)).set_index("date")["quality"]
    assert out["2025-12-01"] == "off_season"
    assert out["2026-03-31"] == "off_season"
    assert out["2026-04-01"] == "ok"


def test_swe_quality_and_provisional_flags():
    raw = pd.DataFrame({
        "date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04", "2026-01-05"]),
        "value": [5.0, -0.3, 5.2, 5.4, 5.5],
        "qc_flag": ["V", "V", "E", "V", "S"],
        "qa_flag": ["", "R", "A", "P", ""],
    })
    out = tidy_swe(raw, _basin())
    assert out["quality"].tolist() == ["ok", "suspect", "estimated", "ok", "suspect"]
    # No QA flag on older values means final, not provisional.
    assert out["provisional"].tolist() == [False, True, False, True, False]


def test_coverage_counts_only_season_for_seasonal_gauge():
    days = pd.date_range("2025-10-01", "2026-09-30", freq="D")
    raw = pd.DataFrame({
        "date": days[days.month.isin(range(4, 10))],
        "value": 1.0,
        "approval": "Approved",
        "qualifier": "",
    })
    tidy = tidy_flow(raw, _basin(seasonal=True))
    cov = coverage(tidy, "flow", {"test"}, as_of=pd.Timestamp("2026-09-30"))
    row = cov.iloc[0]
    assert row["expected_days"] == 183
    assert row["pct_complete"] == 100.0
