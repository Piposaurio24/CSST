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

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from csst.config import load_basins  # noqa: E402
from csst.sources import fetch_flow, fetch_swe  # noqa: E402

COL = 52


def main() -> int:
    end = date.today()
    start = end - timedelta(days=14)
    problems = 0
    for b in load_basins():
        print(f"\n{b.name}")
        swe = fetch_swe(b.snotel.triplet, start, end).dropna(subset=["value"])
        if not swe.empty:
            last = swe.iloc[-1]
            print(f"  SWE   {b.snotel.name:<{COL}} {last['value']:>6.1f} in   ({last['date']:%Y-%m-%d})")
        else:
            print(f"  SWE   {b.snotel.name:<{COL}} NO DATA in the last 14 days")
            problems += 1
        flow = fetch_flow(b.usgs.site, start, end).dropna(subset=["value"])
        if not flow.empty:
            last = flow.iloc[-1]
            print(f"  Flow  {b.usgs.name:<{COL}} {last['value']:>6.1f} cfs  ({last['date']:%Y-%m-%d})")
        elif b.usgs.seasonal:
            print(f"  Flow  {b.usgs.name:<{COL}} off season (gauge reports Apr-Sep)")
        else:
            print(f"  Flow  {b.usgs.name:<{COL}} NO DATA in the last 14 days")
            problems += 1
    print(f"\n{problems} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
