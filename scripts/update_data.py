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
from csst.config import load_baseline, load_basins  # noqa: E402
from csst.pipeline import coverage, tidy_flow, tidy_swe, update_raw, write_tidy  # noqa: E402
from csst.headline import headlines, to_frame  # noqa: E402
from csst.stats import build_normals  # noqa: E402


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
    baseline = load_baseline()
    normals, years_used = build_normals(swe, flow, cov, baseline)
    heads = headlines(basins, {"swe": swe, "flow": flow}, normals, as_of)
    paths = write_tidy(swe, flow, cov, normals=normals, baseline_years=years_used, headlines=to_frame(heads))

    print(f"\nTidy tables (data through {as_of:%Y-%m-%d}):")
    for name, p in paths.items():
        print(f"  {p.relative_to(p.parents[2])}  {sum(1 for _ in p.open()) - 1:,} rows")

    print(
        f"\nBaseline water years {baseline.first_water_year}-{baseline.last_water_year}, "
        f">= {baseline.min_pct_complete:g}% complete:"
    )
    for (kind, basin), g in years_used.groupby(["kind", "basin"]):
        wanted = set(range(baseline.first_water_year, baseline.last_water_year + 1))
        left_out = sorted(wanted - set(g["water_year"]))
        print(f"  {kind:<4} {basin:<13} {len(g):>2} years" + (f"  (left out: {_ranges(left_out)})" if left_out else ""))

    print(f"\nWhere each basin stands on {as_of:%b} {as_of.day}, {as_of.year}:")
    for h in heads:
        reading = f"{h.value:,.1f} {h.unit}" if h.value is not None else "–"
        extra = f"  ({h.pct_of_median_peak:.0f}% of a typical peak)" if h.pct_of_median_peak is not None else ""
        flag = "  [provisional]" if h.provisional else ""
        print(f"  {h.basin_name:<13} {h.kind:<4} {reading:>10}  {h.summary}{extra}{flag}")
    return 0


def _ranges(years: list[int]) -> str:
    """[1998, 1999, 2000, 2005] -> '1998-2000, 2005'"""
    parts, start = [], None
    for i, y in enumerate(years):
        if start is None:
            start = y
        if i + 1 == len(years) or years[i + 1] != y + 1:
            parts.append(str(start) if start == y else f"{start}-{y}")
            start = None
    return ", ".join(parts)


if __name__ == "__main__":
    sys.exit(main())
