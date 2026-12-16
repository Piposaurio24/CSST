"""Charts of this season against the normal range.

One look throughout: the 10-90% range of the baseline years as a gray band,
the baseline median as a dashed gray line, and this season as the only
colored line, ending in a labelled dot. `basin_chart` draws one panel (for
the app); `overview_chart` lays every basin out as small multiples (for the
README and posts).
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from csst.config import Baseline, Basin
from csst.headline import Headline
from csst.stats import USABLE_QUALITY
from csst.waterdates import DAYS_IN_WATER_YEAR, dowy_to_date, water_year_end, water_year_start

# Chart tokens (light mode).
SURFACE = "#ffffff"
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SEASON = "#257de0"          # the one data color
BAND = "rgba(102, 102, 102, 0.14)"
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"

KINDS = {
    "swe": {"title": "Snowpack", "measure": "Snow-water equivalent", "unit": "in", "fmt": ".1f"},
    "flow": {"title": "Streamflow", "measure": "Daily mean flow", "unit": "cfs", "fmt": ",.0f"},
}


@dataclass
class Season:
    """Everything one panel needs."""
    kind: str
    basin: Basin
    water_year: int
    frame: pd.DataFrame          # date, dowy, p10, median, p90, value (NaN after today)
    latest: pd.Series | None     # last row with a value this season

    @property
    def station(self) -> str:
        return self.basin.snotel.name if self.kind == "swe" else self.basin.usgs.name

    @property
    def off_season(self) -> bool:
        return self.kind == "flow" and self.basin.usgs.seasonal and self.latest is None


def build_season(kind: str, basin: Basin, tidy: pd.DataFrame, normals: pd.DataFrame, water_year: int) -> Season:
    days = pd.DataFrame({"dowy": range(1, DAYS_IN_WATER_YEAR + 1)})
    days["date"] = dowy_to_date(days["dowy"], water_year)

    norm = normals[(normals["kind"] == kind) & (normals["basin"] == basin.key)][["dowy", "p10", "median", "p90"]]

    obs = tidy[
        (tidy["basin"] == basin.key)
        & (tidy["water_year"] == water_year)
        & tidy["quality"].isin(USABLE_QUALITY)
        & ~tidy["leap_day"]
    ][["dowy", "value", "provisional"]]

    frame = days.merge(norm, on="dowy", how="left").merge(obs, on="dowy", how="left")
    have = frame.dropna(subset=["value"])
    latest = have.iloc[-1] if not have.empty else None
    return Season(kind, basin, water_year, frame, latest)


def format_value(kind: str, v: float) -> str:
    """'4.1 in', '95 cfs', '4.7 cfs' (one decimal for flows under 10 cfs)."""
    fmt = ".1f" if kind == "flow" and abs(v) < 10 else KINDS[kind]["fmt"]
    return f"{v:{fmt}} {KINDS[kind]['unit']}"


def _fmt(season: Season, v: float) -> str:
    return format_value(season.kind, v)


def _add_panel(fig: go.Figure, season: Season, row: int | None = None, col: int | None = None, show_legend: bool = True,
               label_size: int = 13):
    f = season.frame
    unit = KINDS[season.kind]["unit"]
    fmt = KINDS[season.kind]["fmt"]
    loc = {"row": row, "col": col} if row else {}

    # Normal range: an invisible lower edge, then the upper edge filled down to it.
    fig.add_trace(go.Scatter(
        x=f["date"], y=f["p10"], mode="lines", line={"width": 0},
        hoverinfo="skip", showlegend=False, legendgroup="band",
    ), **loc)
    fig.add_trace(go.Scatter(
        x=f["date"], y=f["p90"], mode="lines", line={"width": 0},
        fill="tonexty", fillcolor=BAND, name="Normal range (10–90% of years)",
        legendgroup="band", showlegend=show_legend,
        customdata=f[["p10"]],
        hovertemplate=f"Normal range %{{customdata[0]:{fmt}}}–%{{y:{fmt}}} {unit}<extra></extra>",
    ), **loc)
    fig.add_trace(go.Scatter(
        x=f["date"], y=f["median"], mode="lines",
        line={"color": INK_2, "width": 1.5, "dash": "6px,4px"},
        name="Median", legendgroup="median", showlegend=show_legend,
        hovertemplate=f"Median %{{y:{fmt}}} {unit}<extra></extra>",
    ), **loc)
    fig.add_trace(go.Scatter(
        x=f["date"], y=f["value"], mode="lines",
        line={"color": SEASON, "width": 2.5 if label_size <= 13 else 3.5, "shape": "linear"},
        name=f"Water year {season.water_year}", legendgroup="season", showlegend=show_legend,
        connectgaps=False,
        hovertemplate=f"<b>This season %{{y:{fmt}}} {unit}</b><extra></extra>",
    ), **loc)

    if season.latest is not None:
        last = season.latest
        fig.add_trace(go.Scatter(
            x=[last["date"]], y=[last["value"]], mode="markers",
            marker={"color": SEASON, "size": 10 if label_size <= 13 else 14, "line": {"color": SURFACE, "width": 2}},
            hoverinfo="skip", showlegend=False,
        ), **loc)
        fig.add_annotation(
            x=last["date"], y=last["value"], text=f"<b>{_fmt(season, last['value'])}</b>",
            xanchor="left", yanchor="middle", xshift=9, showarrow=False,
            font={"color": INK, "size": label_size}, bgcolor="rgba(255,255,255,0.85)", **loc,
        )


def _style_axes(fig: go.Figure, water_year: int, **loc):
    fig.update_xaxes(
        range=[water_year_start(water_year), water_year_end(water_year) + pd.Timedelta(days=1)],
        dtick="M1", tickformat="%b", ticklabelmode="period",
        showgrid=False, showline=True, linecolor=AXIS, linewidth=1,
        ticks="", tickfont={"color": INK_2, "size": 11}, **loc,
    )
    fig.update_yaxes(
        rangemode="tozero", showgrid=True, gridcolor=GRID, gridwidth=1, zeroline=False,
        showline=False, ticks="", tickfont={"color": INK_2, "size": 11}, separatethousands=True,
        nticks=5, **loc,
    )


def _layout(fig: go.Figure, title: str, subtitle: str, height: int, width: int | None = None):
    fig.update_layout(
        title={
            "text": f"{title}<br><span style='font-size:13px;color:{INK_2}'>{subtitle}</span>",
            "x": 0, "xref": "paper", "xanchor": "left", "font": {"size": 20, "color": INK},
        },
        font={"family": FONT, "color": INK},
        paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
        height=height, width=width,
        hovermode="x unified",
        hoverlabel={"bgcolor": SURFACE, "bordercolor": AXIS, "font": {"color": INK}},
        legend={
            "orientation": "h", "x": 0, "xanchor": "left", "y": 1.0, "yanchor": "bottom",
            "font": {"color": INK_2, "size": 12}, "traceorder": "reversed",
        },
    )


def subtitle(as_of: pd.Timestamp, baseline: Baseline) -> str:
    return (
        f"Through {as_of.strftime('%b')} {as_of.day}, {as_of.year} · "
        f"normal = water years {baseline.first_water_year}–{baseline.last_water_year}"
    )


def basin_chart(season: Season, as_of: pd.Timestamp, baseline: Baseline, height: int = 360,
                headline: Headline | None = None, compact: bool = False) -> go.Figure:
    """One panel: one kind for one basin.

    compact: no title and no legend, for a page that names the chart and
    explains the key itself (the Streamlit app).
    """
    spec = KINDS[season.kind]
    fig = go.Figure()
    _add_panel(fig, season, show_legend=not compact)
    _style_axes(fig, season.water_year)
    if not compact:  # in the app the tile above names the unit
        fig.update_yaxes(title={"text": spec["unit"], "font": {"color": INK_2, "size": 11}})
    if season.off_season and not compact:  # the app says so beside the chart
        fig.add_annotation(
            x=0.01, xref="paper", y=1, yref="paper", xanchor="left", yanchor="top", showarrow=False,
            text="Gauge reports April–September only", font={"color": INK_2, "size": 12},
        )
    if compact:
        _layout(fig, "", "", height)
        fig.update_layout(title=None, showlegend=False, margin={"l": 50, "r": 70, "t": 12, "b": 30})
    else:
        _layout(fig, f"{season.basin.name} {spec['title'].lower()} · {season.station}",
                subtitle(as_of, baseline) + headline_text(headline), height)
        fig.update_layout(margin={"l": 50, "r": 70, "t": 100, "b": 40})
    return fig


def headline_text(h: Headline | None) -> str:
    """' · 69% of median · below normal range', for a panel subtitle.

    The number is bold ink, never the series color. Off-season panels get
    nothing here: the panel itself says so.
    """
    if h is None or h.value is None:
        return ""
    if h.pct_of_median is None:
        return f" · {h.note}"
    text = f" · <span style='color:{INK}'><b>{h.pct_of_median:.0f}% of median</b></span> · {h.standing} normal range"
    if h.stale:
        text += f" · as of {h.date:%b} {h.date.day}"
    return text


def overview_chart(seasons: dict[tuple[str, str], Season], basins: list[Basin], as_of: pd.Timestamp,
                   baseline: Baseline, width: int = 1200, height: int = 1100,
                   headlines: dict[tuple[str, str], Headline] | None = None) -> go.Figure:
    """Small multiples: one row per basin, snowpack left and streamflow right."""
    water_year = next(iter(seasons.values())).water_year
    heads = headlines or {}
    titles = []
    for b in basins:
        for kind in ("swe", "flow"):
            s = seasons[(kind, b.key)]
            titles.append(f"<b>{b.name}</b> · {KINDS[kind]['title'].lower()} ({KINDS[kind]['unit']})"
                          f"<br><span style='font-size:11px;color:{INK_2}'>{s.station}"
                          f"{headline_text(heads.get((kind, b.key)))}</span>")
    fig = make_subplots(
        rows=len(basins), cols=2, subplot_titles=titles,
        horizontal_spacing=0.09, vertical_spacing=0.11,
    )
    for i, b in enumerate(basins, start=1):
        for j, kind in enumerate(("swe", "flow"), start=1):
            s = seasons[(kind, b.key)]
            _add_panel(fig, s, row=i, col=j, show_legend=(i == 1 and j == 1))
            _style_axes(fig, water_year, row=i, col=j)
            if s.off_season:
                axis = (i - 1) * 2 + j
                suffix = "" if axis == 1 else str(axis)
                fig.add_annotation(
                    x=0.02, xref=f"x{suffix} domain", y=0.95, yref=f"y{suffix} domain",
                    xanchor="left", yanchor="top", showarrow=False,
                    text="Gauge reports April–September only;<br>no flow yet this water year",
                    align="left", font={"color": INK_2, "size": 12},
                )
    # Subplot titles sit at the left edge of their panel, not centred over it.
    for idx, ann in enumerate(fig.layout.annotations[: len(titles)]):
        left_edge = fig.layout[f"xaxis{'' if idx == 0 else idx + 1}"].domain[0]
        ann.update(x=left_edge, xanchor="left", align="left", font={"size": 14, "color": INK})

    _layout(
        fig,
        f"Front Range snowpack and streamflow, water year {water_year}",
        subtitle(as_of, baseline),
        height, width,
    )
    # Pixel layout from the top: title and subtitle, then the legend, then
    # the first row's panel titles, then the plots.
    top, bottom = 178, 70
    plot_h = height - top - bottom
    fig.update_layout(
        margin={"l": 60, "r": 80, "t": top, "b": bottom},
        title={"y": 1 - 30 / height, "yanchor": "top", "yref": "container"},
        legend={"y": 1 + 70 / plot_h, "yanchor": "bottom"},
    )
    fig.add_annotation(
        x=0, xref="paper", y=-45 / plot_h, yref="paper", xanchor="left", yanchor="top", showarrow=False,
        text="Data: NRCS SNOTEL (snow-water equivalent) and USGS (daily mean flow). "
             "Recent values are provisional and may be revised.",
        font={"color": INK_2, "size": 11},
    )
    return fig


def post_chart(seasons: dict[tuple[str, str], Season], basins: list[Basin], kind: str, as_of: pd.Timestamp,
               baseline: Baseline, headlines: dict[tuple[str, str], Headline] | None = None,
               title: str | None = None, width: int = 1080, height: int = 1350) -> go.Figure:
    """One measure for every basin, stacked, sized for a social post (4:5 portrait).

    Larger type than the overview so it reads on a phone. Snowpack posts
    stop the time axis in mid-July, when the snow has long melted out.
    """
    heads = headlines or {}
    water_year = next(iter(seasons.values())).water_year
    spec = KINDS[kind]
    titles = []
    for b in basins:
        s = seasons[(kind, b.key)]
        titles.append(f"<b>{b.name}</b>"
                      f"<br><span style='font-size:16px;color:{INK_2}'>{s.station}"
                      f"{headline_text(heads.get((kind, b.key)))}</span>")
    fig = make_subplots(rows=len(basins), cols=1, subplot_titles=titles, vertical_spacing=0.115)
    end = pd.Timestamp(year=water_year, month=7, day=16) if kind == "swe" else water_year_end(water_year) + pd.Timedelta(days=1)
    for i, b in enumerate(basins, start=1):
        s = seasons[(kind, b.key)]
        _add_panel(fig, s, row=i, col=1, show_legend=(i == 1), label_size=17)
        _style_axes(fig, water_year, row=i, col=1)
        fig.update_xaxes(range=[water_year_start(water_year), end], tickfont={"size": 15}, row=i, col=1)
        fig.update_yaxes(tickfont={"size": 15}, row=i, col=1)
        if s.off_season:
            fig.add_annotation(
                x=0.02, xref=f"x{'' if i == 1 else i} domain", y=0.95, yref=f"y{'' if i == 1 else i} domain",
                xanchor="left", yanchor="top", showarrow=False, align="left",
                text="Gauge reports April–September only", font={"color": INK_2, "size": 16},
            )
    for ann in fig.layout.annotations[: len(titles)]:
        ann.update(x=0, xanchor="left", align="left", font={"size": 21, "color": INK})

    top, bottom = 225, 95
    plot_h = height - top - bottom
    _layout(
        fig,
        title or f"Front Range {spec['title'].lower()}, water year {water_year}",
        f"{spec['measure']} ({spec['unit']}) through {as_of.strftime('%b')} {as_of.day}, {as_of.year}, "
        f"against {baseline.first_water_year}–{baseline.last_water_year}",
        height, width,
    )
    fig.update_layout(
        title={"y": 1 - 34 / height, "yanchor": "top", "yref": "container", "font": {"size": 31}},
        margin={"l": 70, "r": 90, "t": top, "b": bottom},
        legend={"y": 1 + 75 / plot_h, "yanchor": "bottom", "font": {"size": 16}},
    )
    fig.layout.title.text = fig.layout.title.text.replace("font-size:13px", "font-size:18px")
    fig.add_annotation(
        x=0, xref="paper", y=-48 / plot_h, yref="paper", xanchor="left", yanchor="top", showarrow=False,
        text=("Data: NRCS SNOTEL" if kind == "swe" else "Data: USGS") + " (provisional) · "
             "github.com/Piposaurio24/CSST",
        font={"color": INK_2, "size": 14},
    )
    return fig
