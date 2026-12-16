"""Colorado Snowpack & Streamflow Tracker: the web app.

    streamlit run app.py

Shows where each basin's snowpack and streamflow stand against normal,
with a button to pull the latest data. On first run (no data yet) it
downloads everything, which takes about 30 seconds; it also refreshes by
itself when the data are more than STALE_HOURS old.
"""

from __future__ import annotations

import threading
import time

import pandas as pd
import streamlit as st

from csst.charts import BAND, INK_2, KINDS, SEASON, basin_chart, build_season, format_value
from csst.config import load_baseline, load_basins
from csst.headline import Headline, headlines
from csst.pipeline import TIDY_DIR, load_tidy
from csst.update import run_update

REPO = "https://github.com/Piposaurio24/CSST"
GUIDE = f"{REPO}/blob/main/docs/CSST_project_guide.pdf"
STALE_HOURS = 12
NEEDED = ("swe.csv", "flow.csv", "normals.csv")

st.set_page_config(page_title="Colorado Snowpack & Streamflow", page_icon="🏔️", layout="wide")


# --- data -----------------------------------------------------------------

@st.cache_resource
def _update_lock() -> threading.Lock:
    """One update at a time, even with several people on the app."""
    return threading.Lock()


def data_stamp() -> float | None:
    """When the tidy tables were last written (epoch seconds), or None if missing."""
    paths = [TIDY_DIR / name for name in NEEDED]
    if not all(p.exists() for p in paths):
        return None
    return min(p.stat().st_mtime for p in paths)


@st.cache_data(show_spinner=False)
def load_data(stamp: float) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Tidy tables; `stamp` makes the cache reload after every update."""
    return load_tidy("swe"), load_tidy("flow"), pd.read_csv(TIDY_DIR / "normals.csv")


def refresh(label: str) -> bool:
    """Run the update with live progress. Returns False if it failed."""
    lock = _update_lock()
    with st.status(label, expanded=False) as status:
        if not lock.acquire(blocking=False):
            status.write("Someone else is updating the data; waiting for it to finish…")
            lock.acquire()
            lock.release()
            status.update(label="Data updated", state="complete")
            return True
        try:
            result = run_update(log=lambda line: status.write(" ".join(line.split())))
        except Exception as exc:  # network or service trouble: keep showing what we have
            status.update(label="Could not reach the data services", state="error")
            st.warning(f"The update failed ({type(exc).__name__}: {exc}). Showing the last saved data instead.")
            return False
        finally:
            lock.release()
        status.update(label=f"Data updated in {result.seconds:.0f}s", state="complete")
    st.cache_data.clear()
    return True


# --- page -----------------------------------------------------------------

def key_html() -> str:
    """The chart key, drawn once for the whole page."""
    def line(color: str, dashed: bool) -> str:
        style = "stroke-width='1.5' stroke-dasharray='6 4'" if dashed else "stroke-width='2.5'"
        return (f"<svg width='26' height='10' aria-hidden='true'><line x1='1' y1='5' x2='25' y2='5' "
                f"stroke='{color}' {style} stroke-linecap='round'/></svg>")

    band = f"<svg width='26' height='12' aria-hidden='true'><rect width='26' height='12' rx='2' fill='{BAND}'/></svg>"
    item = "<span style='display:inline-flex;align-items:center;gap:6px;margin-right:18px'>{}{}</span>"
    return (
        f"<div style='color:{INK_2};font-size:0.9rem;margin:0.25rem 0 0.5rem'>"
        + item.format(line(SEASON, False), "This water year")
        + item.format(line(INK_2, True), "Median")
        + item.format(band, "Normal range (10–90% of years)")
        + "</div>"
    )


def tile(h: Headline) -> None:
    spec = KINDS[h.kind]
    if h.value is None:
        st.metric(f"{spec['title']} · {h.station}", "–", border=True, help=h.note)
        st.caption(h.note)
        return
    value = format_value(h.kind, h.value)
    if h.pct_of_median is not None:
        delta, description = f"{h.pct_of_median:.0f}% of median", f"{h.standing} normal range"
    else:
        delta, description = None, h.note
    st.metric(
        f"{spec['title']} · {h.station}", value,
        delta=delta, delta_color="off", delta_arrow="off", delta_description=description,
        border=True,
        help=(f"Median for this date {h.median:{spec['fmt']}} {h.unit}; normal range "
              f"{h.p10:{spec['fmt']}}–{h.p90:{spec['fmt']}} {h.unit}.") if h.median is not None else None,
    )
    notes = []
    if h.pct_of_median_peak is not None:
        notes.append(f"{h.pct_of_median_peak:.0f}% of a typical season's peak is on the ground")
    if h.stale:
        notes.append(f"latest reading {h.date:%b} {h.date.day}")
    if h.provisional:
        notes.append("provisional data")
    if notes:
        text = " · ".join(notes)
        st.caption(text[0].upper() + text[1:])


def main() -> None:
    stamp = data_stamp()
    if stamp is None:
        st.info("First visit: downloading every station's full history. This takes about 30 seconds.")
        if not refresh("Downloading data…"):
            st.error("No data yet, and the data services could not be reached. Try again in a few minutes.")
            st.stop()
        st.rerun()
    elif time.time() - stamp > STALE_HOURS * 3600 and not st.session_state.get("auto_refreshed"):
        st.session_state["auto_refreshed"] = True  # once per visit, even if it fails
        if refresh("Fetching the latest data…"):
            st.rerun()

    basins, baseline = load_basins(), load_baseline()
    swe, flow, normals = load_data(data_stamp())
    tidy = {"swe": swe, "flow": flow}
    as_of = max(t.loc[t["value"].notna(), "date"].max() for t in tidy.values())
    water_year = as_of.year + (as_of.month >= 10)
    heads = {(h.kind, h.basin): h for h in headlines(basins, tidy, normals, as_of)}

    head_col, button_col = st.columns([5, 1], vertical_alignment="bottom")
    with head_col:
        st.title("Colorado snowpack and streamflow")
        updated_min = (time.time() - data_stamp()) / 60
        updated = f"{updated_min:.0f} min ago" if updated_min < 90 else f"{updated_min / 60:.0f} h ago"
        st.caption(
            f"Water year {water_year} through {as_of:%b} {as_of.day}, {as_of.year}, against the "
            f"{baseline.first_water_year}–{baseline.last_water_year} normal · data updated {updated}"
        )
    with button_col:
        if st.button("Refresh data", icon=":material/refresh:", width="stretch"):
            if refresh("Updating data…"):
                st.rerun()

    st.markdown(key_html(), unsafe_allow_html=True)

    for b in basins:
        st.subheader(b.name, divider="gray")
        cols = st.columns(2, gap="large")
        for col, kind in zip(cols, ("swe", "flow")):
            with col:
                h = heads[(kind, b.key)]
                tile(h)
                season = build_season(kind, b, tidy[kind], normals, water_year)
                fig = basin_chart(season, as_of, baseline, height=300, compact=True)
                st.plotly_chart(
                    fig, theme=None, width="stretch", config={"displayModeBar": False},
                    alt=f"{b.name} {KINDS[kind]['title'].lower()} this water year against the normal range. "
                        f"{h.summary}.",
                )

    with st.expander("Table view and downloads"):
        st.dataframe(
            pd.DataFrame([{
                "Basin": h.basin_name,
                "Measure": KINDS[h.kind]["title"],
                "Station": h.station,
                "Date": h.date.date() if h.date is not None else None,
                "Reading": None if h.value is None else round(h.value, 1),
                "Unit": h.unit,
                "Median": None if h.median is None else round(h.median, 1),
                "Normal range": None if h.p10 is None else f"{h.p10:,.1f}–{h.p90:,.1f}",
                "% of median": None if h.pct_of_median is None else round(h.pct_of_median),
                "Standing": h.standing or h.note,
            } for h in heads.values()]),
            hide_index=True, width="stretch",
        )
        dl = st.columns(3)
        for c, name, label in zip(dl, ("swe", "flow", "normals"), ("Daily snowpack", "Daily streamflow", "Daily normals")):
            c.download_button(f"{label} (CSV)", (TIDY_DIR / f"{name}.csv").read_bytes(),
                              file_name=f"csst_{name}.csv", mime="text/csv", width="stretch")

    with st.expander("About the data"):
        st.markdown(
            f"""
Each basin pairs one NRCS **SNOTEL** station, which weighs the snow and reports its water content
(**snow-water equivalent**, in inches), with one **USGS** stream gauge (daily mean flow, in cubic feet per second).

**Normal** is the {baseline.first_water_year}–{baseline.last_water_year} record for the same day of the water year
(which starts October 1): the dashed line is the median, and the gray band holds the middle 80% of years.
A station's year counts only if it is at least {baseline.min_pct_complete:g}% complete.

Things to keep in mind:
- Recent values are **provisional** and can be revised, especially winter flows affected by ice.
- The South Platte gauge (above Cheesman Lake) reports **April–September only** and sits below three reservoirs.
- One station stands in for each basin, so NRCS's official basin percentages, which average several sites, will differ.
- In winter, rivers run low, so a small rise in flow can read as a large percentage of the median.

Code and method: [GitHub repository]({REPO}) · [project guide (PDF)]({GUIDE})

Data: [NRCS Air and Water Database](https://wcc.sc.egov.usda.gov/awdbRestApi/) and the [USGS Water Data API](https://api.waterdata.usgs.gov/).
"""
        )


main()
