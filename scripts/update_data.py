"""Download or refresh every station, then rebuild the tidy tables.

    python scripts/update_data.py          # first run: full record; later: quick refresh
    python scripts/update_data.py --full   # re-download everything
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from csst.config import load_basins  # noqa: E402
from csst.pipeline import coverage, tidy_flow, tidy_swe, update_raw, write_tidy  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--full", action="store_true", help="re-download every station's whole record")
    args = parser.parse_args()

    today = date.today()
    basins = load_basins()
    swe_parts, flow_parts = [], []

    for b in basins:
        for kind, station, tidy in (
            ("swe", b.snotel.name, tidy_swe),
            ("flow", b.usgs.name, tidy_flow),
        ):
            t = time.perf_counter()
            raw, action = update_raw(b, kind, today, full=args.full)
            part = tidy(raw, b)
            (swe_parts if kind == "swe" else flow_parts).append(part)
            print(
                f"{b.name:<13} {kind:<4} {station[:40]:<40} {action:<32} "
                f"{raw['date'].min():%Y-%m-%d} to {raw['date'].max():%Y-%m-%d}  "
                f"({time.perf_counter() - t:.1f}s)"
            )

    swe = pd.concat(swe_parts, ignore_index=True)
    flow = pd.concat(flow_parts, ignore_index=True)
    as_of = max(swe["date"].max(), flow["date"].max())
    seasonal = {b.key for b in basins if b.usgs.seasonal}
    cov = pd.concat(
        [coverage(swe, "swe", seasonal, as_of), coverage(flow, "flow", seasonal, as_of)],
        ignore_index=True,
    )
    paths = write_tidy(swe, flow, cov)

    print(f"\nTidy tables (data through {as_of:%Y-%m-%d}):")
    for name, p in paths.items():
        print(f"  {p.relative_to(p.parents[2])}  {sum(1 for _ in p.open()) - 1:,} rows")

    first_wy = as_of.year - 29
    print(f"\nComplete water years (>= 90% of expected days) since water year {first_wy}:")
    recent = cov[(cov["water_year"] >= first_wy) & (cov["pct_complete"] >= 90)]
    counts = recent.groupby(["basin", "kind"]).size().unstack(fill_value=0)
    print(counts.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
