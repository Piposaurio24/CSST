"""Download or refresh every station, then rebuild the tidy tables.

    python scripts/update_data.py          # first run: full record; later: quick refresh
    python scripts/update_data.py --full   # re-download everything
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from csst.update import run_update  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--full", action="store_true", help="re-download every station's whole record")
    args = parser.parse_args()

    result = run_update(full=args.full)
    as_of, baseline = result.as_of, result.baseline

    print(f"\nTidy tables (data through {as_of:%Y-%m-%d}):")
    for p in result.paths.values():
        print(f"  {p.relative_to(p.parents[2])}  {sum(1 for _ in p.open()) - 1:,} rows")

    print(
        f"\nBaseline water years {baseline.first_water_year}-{baseline.last_water_year}, "
        f">= {baseline.min_pct_complete:g}% complete:"
    )
    for (kind, basin), g in result.years_used.groupby(["kind", "basin"]):
        wanted = set(range(baseline.first_water_year, baseline.last_water_year + 1))
        left_out = sorted(wanted - set(g["water_year"]))
        print(f"  {kind:<4} {basin:<13} {len(g):>2} years" + (f"  (left out: {_ranges(left_out)})" if left_out else ""))

    print(f"\nWhere each basin stands on {as_of:%b} {as_of.day}, {as_of.year}:")
    for h in result.headlines:
        reading = f"{h.value:,.1f} {h.unit}" if h.value is not None else "–"
        extra = f"  ({h.pct_of_median_peak:.0f}% of a typical peak)" if h.pct_of_median_peak is not None else ""
        flag = "  [provisional]" if h.provisional else ""
        print(f"  {h.basin_name:<13} {h.kind:<4} {reading:>10}  {h.summary}{extra}{flag}")
    print(f"\nDone in {result.seconds:.1f}s.")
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
