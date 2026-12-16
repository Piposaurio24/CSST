"""Draw this season against the normal range, from the tidy tables.

    python scripts/update_data.py   # first, to refresh the data
    python scripts/make_charts.py

Writes figures/overview.png (for the README and posts) and
figures/overview.html (interactive, with hover).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from csst.charts import build_season, overview_chart  # noqa: E402
from csst.config import ROOT, load_baseline, load_basins  # noqa: E402
from csst.headline import headlines  # noqa: E402
from csst.pipeline import TIDY_DIR, load_tidy  # noqa: E402

FIG_DIR = ROOT / "figures"


def main() -> int:
    basins, baseline = load_basins(), load_baseline()
    tidy = {"swe": load_tidy("swe"), "flow": load_tidy("flow")}
    normals = pd.read_csv(TIDY_DIR / "normals.csv")

    as_of = max(t.loc[t["value"].notna(), "date"].max() for t in tidy.values())
    water_year = as_of.year + (as_of.month >= 10)

    seasons = {
        (kind, b.key): build_season(kind, b, tidy[kind], normals, water_year)
        for b in basins for kind in ("swe", "flow")
    }
    heads = {(h.kind, h.basin): h for h in headlines(basins, tidy, normals, as_of)}
    fig = overview_chart(seasons, basins, as_of, baseline, headlines=heads)

    FIG_DIR.mkdir(exist_ok=True)
    png, html = FIG_DIR / "overview.png", FIG_DIR / "overview.html"
    fig.write_image(png, scale=2)
    fig.write_html(html, include_plotlyjs="cdn", full_html=True)
    print(f"Wrote {png.relative_to(ROOT)} and {html.relative_to(ROOT)} (data through {as_of:%Y-%m-%d})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
