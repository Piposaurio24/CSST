"""One call that brings everything up to date: download, clean, normals, headlines.

Used by scripts/update_data.py and by the Streamlit app's refresh button.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from csst.config import Baseline, load_baseline, load_basins
from csst.headline import Headline, headlines, to_frame
from csst.pipeline import coverage, tidy_flow, tidy_swe, update_raw, write_tidy
from csst.stats import build_normals


@dataclass
class UpdateResult:
    as_of: pd.Timestamp
    baseline: Baseline
    paths: dict[str, Path]
    years_used: pd.DataFrame
    headlines: list[Headline]
    seconds: float


def run_update(full: bool = False, today: date | None = None, log: Callable[[str], None] = print) -> UpdateResult:
    """Refresh every station and rebuild every tidy table.

    `log` receives one line per station as it finishes, so a caller can
    show progress.
    """
    start = time.perf_counter()
    today = today or date.today()
    basins = load_basins()
    swe_parts, flow_parts = [], []

    for b in basins:
        for kind, station, tidy in (("swe", b.snotel.name, tidy_swe), ("flow", b.usgs.name, tidy_flow)):
            t = time.perf_counter()
            raw, action = update_raw(b, kind, today, full=full)
            (swe_parts if kind == "swe" else flow_parts).append(tidy(raw, b))
            log(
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
    return UpdateResult(as_of, baseline, paths, years_used, heads, time.perf_counter() - start)
