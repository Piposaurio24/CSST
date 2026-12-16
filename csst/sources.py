"""Download daily data from NRCS AWDB (snowpack) and USGS (streamflow)."""

from __future__ import annotations

from datetime import date

import pandas as pd
import requests
from dataretrieval import waterdata

AWDB_DATA = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"

SWE_COLUMNS = ["date", "value", "qc_flag", "qa_flag"]
FLOW_COLUMNS = ["date", "value", "approval", "qualifier"]


def fetch_swe(triplet: str, begin: date, end: date) -> pd.DataFrame:
    """Daily snow-water equivalent (inches) for one SNOTEL site.

    qc_flag: V valid, S suspect, E edited, ... ; qa_flag: A approved,
    P provisional, R raw (not yet reviewed).
    """
    r = requests.get(
        AWDB_DATA,
        params={
            "stationTriplets": triplet,
            "elements": "WTEQ",
            "duration": "DAILY",
            "beginDate": begin.isoformat(),
            "endDate": end.isoformat(),
            "returnFlags": "true",
        },
        timeout=300,
    )
    r.raise_for_status()
    rows = [
        {
            "date": v["date"],
            "value": v.get("value"),
            "qc_flag": v.get("qcFlag"),
            "qa_flag": v.get("qaFlag"),
        }
        for station in r.json()
        for series in station.get("data", [])
        for v in series.get("values", [])
    ]
    df = pd.DataFrame(rows, columns=SWE_COLUMNS)
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.sort_values("date", ignore_index=True)


def fetch_flow(site: str, begin: date | None = None, end: date | None = None) -> pd.DataFrame:
    """Daily mean discharge (cfs) for one USGS gauge. No dates: whole record."""
    kwargs = {}
    if begin or end:
        kwargs["time"] = f"{begin.isoformat() if begin else '..'}/{end.isoformat() if end else '..'}"
    df, _ = waterdata.get_daily(
        monitoring_location_id=site,
        parameter_code="00060",
        statistic_id="00003",
        properties=["time", "value", "approval_status", "qualifier"],
        skip_geometry=True,
        **kwargs,
    )
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(df["time"]).dt.normalize(),
            "value": pd.to_numeric(df["value"], errors="coerce"),
            "approval": df["approval_status"],
            "qualifier": df["qualifier"].map(_join_qualifiers),
        },
        columns=FLOW_COLUMNS,
    )
    return out.sort_values("date", ignore_index=True)


def _join_qualifiers(q) -> str:
    """USGS returns qualifiers as a list, e.g. ['ESTIMATED', 'ICE']."""
    if q is None or (isinstance(q, float) and pd.isna(q)):
        return ""
    if isinstance(q, str):
        return q
    return ";".join(str(x) for x in q)
