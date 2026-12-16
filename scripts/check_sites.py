"""Confirm every configured station still reports data.

Pulls the last two weeks of SWE (NRCS AWDB) and streamflow (USGS Water Data
API) for each basin and prints the latest value. Run it after editing
config/sites.toml:

    python scripts/check_sites.py
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import requests
from dataretrieval import waterdata

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from csst.config import load_basins  # noqa: E402

AWDB_DATA = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"


def latest_swe(triplet: str, start: date, end: date) -> tuple[str, float] | None:
    r = requests.get(
        AWDB_DATA,
        params={
            "stationTriplets": triplet,
            "elements": "WTEQ",
            "duration": "DAILY",
            "beginDate": start.isoformat(),
            "endDate": end.isoformat(),
        },
        timeout=60,
    )
    r.raise_for_status()
    values = [
        v
        for station in r.json()
        for series in station.get("data", [])
        for v in series.get("values", [])
        if v.get("value") is not None
    ]
    return (values[-1]["date"], values[-1]["value"]) if values else None


def latest_flow(site: str, start: date, end: date) -> tuple[str, float] | None:
    df, _ = waterdata.get_daily(
        monitoring_location_id=site,
        parameter_code="00060",
        statistic_id="00003",
        time=f"{start.isoformat()}/{end.isoformat()}",
        properties=["time", "value"],
        skip_geometry=True,
    )
    df = df.dropna(subset=["value"]).sort_values("time")
    if df.empty:
        return None
    last = df.iloc[-1]
    return str(last["time"])[:10], float(last["value"])


def main() -> int:
    end = date.today()
    start = end - timedelta(days=14)
    problems = 0
    for b in load_basins():
        print(f"\n{b.name}")
        swe = latest_swe(b.snotel.triplet, start, end)
        if swe:
            print(f"  SWE   {b.snotel.name:<52} {swe[1]:>6.1f} in   ({swe[0]})")
        else:
            print(f"  SWE   {b.snotel.name:<52} NO DATA in the last 14 days")
            problems += 1
        flow = latest_flow(b.usgs.site, start, end)
        if flow:
            print(f"  Flow  {b.usgs.name:<52} {flow[1]:>6.1f} cfs  ({flow[0]})")
        elif b.usgs.seasonal:
            print(f"  Flow  {b.usgs.name:<52} off season (gauge reports Apr-Sep)")
        else:
            print(f"  Flow  {b.usgs.name:<52} NO DATA in the last 14 days")
            problems += 1
    print(f"\n{problems} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
