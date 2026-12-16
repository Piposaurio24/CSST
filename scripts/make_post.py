"""Draw the monthly post chart and print the numbers for the post text.

    python scripts/update_data.py                 # refresh first
    python scripts/make_post.py                   # snowpack (default)
    python scripts/make_post.py --kind flow       # streamflow, for runoff season
    python scripts/make_post.py --title "..."     # the chart's headline

Writes figures/posts/<year>-<month>-<kind>.png at 1080 x 1350 (shown on
LinkedIn at full width on a phone). See docs/monthly_post.md for the routine.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from csst.charts import KINDS, build_season, format_value, post_chart  # noqa: E402
from csst.config import ROOT, load_baseline, load_basins  # noqa: E402
from csst.headline import headlines  # noqa: E402
from csst.pipeline import TIDY_DIR, load_tidy  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--kind", choices=("swe", "flow"), default="swe")
    parser.add_argument("--title", help="headline for the chart (default: a plain description)")
    args = parser.parse_args()

    basins, baseline = load_basins(), load_baseline()
    tidy = {"swe": load_tidy("swe"), "flow": load_tidy("flow")}
    normals = pd.read_csv(TIDY_DIR / "normals.csv")
    as_of = max(t.loc[t["value"].notna(), "date"].max() for t in tidy.values())
    water_year = as_of.year + (as_of.month >= 10)

    seasons = {(args.kind, b.key): build_season(args.kind, b, tidy[args.kind], normals, water_year) for b in basins}
    heads = {(h.kind, h.basin): h for h in headlines(basins, tidy, normals, as_of)}
    fig = post_chart(seasons, basins, args.kind, as_of, baseline, heads, title=args.title)

    out = ROOT / "figures" / "posts" / f"{as_of:%Y-%m}-{args.kind}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.write_image(out, scale=2)
    print(f"Wrote {out.relative_to(ROOT)} (data through {as_of:%Y-%m-%d})\n")

    print("Numbers for the post:")
    for h in heads.values():
        if h.value is None:
            print(f"  {h.basin_name:<13} {KINDS[h.kind]['title']:<10} {h.note}")
            continue
        peak = f" · {h.pct_of_median_peak:.0f}% of a typical peak" if h.pct_of_median_peak is not None else ""
        print(f"  {h.basin_name:<13} {KINDS[h.kind]['title']:<10} {format_value(h.kind, h.value):>9} · "
              f"{h.summary}{peak} ({h.station})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
