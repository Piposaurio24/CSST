"""Build docs/CSST_project_guide.pdf, the project guide.

    python docs/build_guide.py

Needs reportlab (requirements-dev.txt). Reads figures/overview.png, so run
scripts/make_charts.py first if the chart should be current.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
    SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "CSST_project_guide.pdf"
CHART = ROOT / "figures" / "overview.png"
REPO = "https://github.com/Piposaurio24/CSST"

INK = colors.HexColor("#191919")
INK_2 = colors.HexColor("#666666")
RULE = colors.HexColor("#e7e7e7")
ACCENT = colors.HexColor("#257de0")
TINT = colors.HexColor("#f3f7fd")


# --- fonts -----------------------------------------------------------------

def _register_fonts() -> tuple[str, str, str]:
    fonts = Path("C:/Windows/Fonts")
    faces = {"Sans": "segoeui.ttf", "Sans-Bold": "segoeuib.ttf", "Sans-Italic": "segoeuii.ttf"}
    if all((fonts / f).exists() for f in faces.values()):
        for name, f in faces.items():
            pdfmetrics.registerFont(TTFont(name, str(fonts / f)))
        pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Italic", boldItalic="Sans-Bold")
        return "Sans", "Sans-Bold", "Sans-Italic"
    return "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"


REG, BOLD, ITAL = _register_fonts()

S = {
    "title": ParagraphStyle("title", fontName=BOLD, fontSize=26, leading=32, textColor=INK, spaceAfter=10),
    "subtitle": ParagraphStyle("subtitle", fontName=REG, fontSize=13, leading=18, textColor=INK_2, spaceAfter=4),
    "h1": ParagraphStyle("h1", fontName=BOLD, fontSize=17, leading=22, textColor=INK, spaceBefore=6, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName=BOLD, fontSize=12.5, leading=17, textColor=INK, spaceBefore=10, spaceAfter=4),
    "body": ParagraphStyle("body", fontName=REG, fontSize=10.5, leading=15, textColor=INK, spaceAfter=6),
    "small": ParagraphStyle("small", fontName=REG, fontSize=9, leading=12.5, textColor=INK_2, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName=REG, fontSize=9, leading=12, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName=BOLD, fontSize=9, leading=12, textColor=INK),
    "box": ParagraphStyle("box", fontName=REG, fontSize=8.5, leading=11, textColor=INK, alignment=TA_CENTER),
    "boxb": ParagraphStyle("boxb", fontName=BOLD, fontSize=9.5, leading=12, textColor=INK, alignment=TA_CENTER),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=8.8, leading=12, textColor=INK, leftIndent=8,
                           backColor=colors.HexColor("#f5f5f5"), borderPadding=(6, 6, 6, 6), spaceBefore=4, spaceAfter=10),
}


def P(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, S[style])


def bullets(items: list[str], style: str = "body") -> ListFlowable:
    return ListFlowable(
        [ListItem(P(i, style), leftIndent=12, bulletColor=INK_2) for i in items],
        bulletType="bullet", start="•", leftIndent=12, bulletFontName=REG, bulletFontSize=9,
    )


def table(rows: list[list[str]], widths: list[float], header: bool = True) -> Table:
    data = [[P(c, "cellb" if (header and r == 0) else "cell") for c in row] for r, row in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        style += [("LINEBELOW", (0, 0), (-1, 0), 1, INK_2)]
    t.setStyle(TableStyle(style))
    return t


def callout(text: str) -> Table:
    t = Table([[P(text, "body")]], colWidths=[6.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), TINT),
        ("LINEBEFORE", (0, 0), (0, -1), 3, ACCENT),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def step(number: int, title: str, what: str, details: list[str]) -> list:
    head = Table(
        [[P(f"<font color='#ffffff'><b>{number}</b></font>", "boxb"), P(title, "h2")]],
        colWidths=[0.32 * inch, 6.18 * inch],
    )
    head.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), ACCENT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (1, 0), (1, 0), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return [KeepTogether([head, Spacer(1, 4), P(what), bullets(details)]), Spacer(1, 6)]


def pipeline_diagram() -> Table:
    boxes = [
        ("Configure", "Stations and<br/>baseline settings"),
        ("Download", "NRCS + USGS<br/>daily records"),
        ("Clean", "Water years,<br/>quality labels"),
        ("Normals", "Median and<br/>10–90% range"),
        ("Charts", "This season vs<br/>normal"),
    ]
    row = []
    for i, (name, desc) in enumerate(boxes):
        row.append([P(name, "boxb"), P(desc, "box")])
        if i < len(boxes) - 1:
            row.append(P("<font size='14' color='#666666'>→</font>", "boxb"))
    widths = []
    for i in range(len(row)):
        widths.append(0.25 * inch if i % 2 else 1.1 * inch)
    t = Table([row], colWidths=widths, rowHeights=[0.8 * inch])
    style = [("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    for i in range(0, len(row), 2):
        style += [
            ("BOX", (i, 0), (i, 0), 0.8, INK_2),
            ("BACKGROUND", (i, 0), (i, 0), colors.HexColor("#fafafa")),
        ]
    t.setStyle(TableStyle(style))
    return t


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(REG, 8.5)
    canvas.setFillColor(INK_2)
    canvas.drawString(inch, 0.6 * inch, "Colorado Snowpack & Streamflow Tracker · project guide")
    canvas.drawRightString(letter[0] - inch, 0.6 * inch, f"Page {doc.page}")
    canvas.restoreState()


# --- content ---------------------------------------------------------------

def story() -> list:
    s: list = []

    # Cover
    s += [
        Spacer(1, 0.4 * inch),
        P("Colorado Snowpack &amp; Streamflow Tracker", "title"),
        P("A guide to what the project does, why, and how it was built", "subtitle"),
        P(f"Status: all 11 steps complete; monthly updates through July 2027 · {date.today():%B} {date.today().day}, {date.today().year}", "subtitle"),
        P(f"Code: <link href='{REPO}' color='#257de0'>{REPO}</link>", "subtitle"),
        Spacer(1, 0.2 * inch),
    ]
    if CHART.exists():
        s.append(Image(str(CHART), width=6.2 * inch, height=6.2 * inch * 2200 / 2400))
        s.append(P("This water year so far (blue) against the 1997–2026 median (dashed) and normal range (gray band), "
                   "for three Front Range basins. Data through December 14, 2026.", "small"))
    s.append(PageBreak())

    # 1. Objective
    s += [
        P("1. What this project is for", "h1"),
        P("Most of the water that Denver and the rest of Colorado's Front Range use starts as mountain snow. "
          "It piles up from October to April, then melts from May to July and runs down the rivers into "
          "reservoirs. How much snow is on the ground in winter is the best early signal of how much "
          "water the rivers will carry in summer."),
        P("This project's own records show how concentrated that is. In a typical year, 72% of Clear Creek's "
          "annual flow and 79% of the Big Thompson's passes in May, June and July. A poor winter hits harder "
          "still downstream. In 2002, the driest year on record here, peak snowpack reached about half of "
          "normal, but May–July flow only about a third (33% on Clear Creek, 38% on the Big Thompson)."),
        P("This project answers one question, every day of the season: <b>is this year's snowpack and "
          "streamflow normal, above normal or below normal, and by how much?</b> It does that for three "
          "basins that feed the Denver area:"),
        bullets([
            "<b>Clear Creek</b>, which drains the Continental Divide near Loveland Pass and flows through Golden.",
            "<b>Big Thompson</b>, which starts in Rocky Mountain National Park and flows through Estes Park to Loveland.",
            "<b>South Platte</b>, whose headwaters near Hoosier Pass supply Denver's reservoirs.",
        ]),
        P("For each basin it pairs one snow-measuring station with one river gauge. It downloads their "
          "full daily history from the two federal agencies that run them, cleans it, works out what a "
          "normal year looks like, and draws this year against that normal."),
        P("Who it is for", "h2"),
        P("It is a portfolio project aimed at water-resources roles in the Denver area. It shows the work "
          "such roles involve: finding the right public data, judging its quality, building a "
          "reproducible pipeline, and explaining the result in a chart someone can read in ten seconds. "
          "The finished project ends in a small web app and a monthly chart posted on LinkedIn through "
          "the snowmelt season."),
        P("What it found so far", "h2"),
        callout("As of December 14, 2026, snowpack is <b>below the median at all three sites</b>: 61% of "
                "normal at Bear Lake (Big Thompson), 69% at Loveland Basin (Clear Creek), where it sits just "
                "under the normal range, and 85% at Hoosier Pass (South Platte). Only 15–24% of a typical "
                "season's peak snowpack is on the ground so far, and most snow usually falls from January "
                "to April. Streamflow is near normal on the Big Thompson (80% of median); Clear Creek is "
                "running at 313% after a sudden mid-December rise (see step 8)."),
        PageBreak(),
    ]

    # 2. Key terms
    s += [
        P("2. Terms used in this guide", "h1"),
        table([
            ["Term", "Meaning"],
            ["Snow-water equivalent (SWE)", "How much water the snowpack holds: the depth of water, in inches, "
             "you would get if you melted the snow standing on that spot. 20 inches of SWE might be 5–6 feet of snow."],
            ["SNOTEL", "A network of about 900 automated mountain weather stations run by the USDA Natural Resources "
             "Conservation Service (NRCS). Each one weighs the snow on a pressure pillow and reports SWE daily."],
            ["Stream gauge", "A station run by the US Geological Survey (USGS) that measures how much water flows past a "
             "point in a river."],
            ["cfs", "Cubic feet per second, the unit of river flow. One cfs is about 7.5 gallons passing every second."],
            ["Water year", "October 1 to September 30, named for the year it ends in. Water year 2027 started on October 1, "
             "2026. Hydrologists use it because it starts before the snow does, so one winter and the runoff it "
             "produces fall in the same year."],
            ["Day of water year", "1 for October 1, 365 for September 30. In leap years February 29 shares February 28's "
             "number, so the same calendar day always has the same number."],
            ["Median", "The middle value: half of the past years were higher on that day, half lower."],
            ["Normal range (10–90%)", "The band that holds the middle 80% of past years on that day. A value below it "
             "happens in about 1 year in 10."],
            ["Baseline", "The past years that define normal. Here: water years 1997–2026."],
            ["Provisional data", "Recent values the agencies have not reviewed yet. They can change, sometimes a lot, "
             "for example when ice on a river disturbs a gauge in winter."],
        ], [1.7 * inch, 4.8 * inch]),
        Spacer(1, 10),
    ]

    # 3. How it works
    s += [
        KeepTogether([
            P("3. How the project works", "h1"),
            P("The work is a short pipeline. Each stage reads the previous stage's output from disk, so any stage "
              "can be rerun on its own."),
            Spacer(1, 4),
            pipeline_diagram(),
        ]),
        Spacer(1, 10),
        table([
            ["Stage", "What happens", "Code", "Output"],
            ["Configure", "The stations and the definition of normal live in one settings file, so swapping a "
             "station or changing the baseline needs no code change.", "config/sites.toml<br/>csst/config.py", "–"],
            ["Download", "Fetches each station's full daily record the first time (about 30 seconds). Later runs "
             "only re-fetch from the start of the previous water year, picking up the agencies' corrections "
             "(about 8 seconds).", "csst/sources.py<br/>csst/pipeline.py", "data/raw/"],
            ["Clean", "Puts every station on a complete daily calendar so gaps become visible rows, adds the water "
             "year and day of water year, and labels each day's quality.", "csst/pipeline.py", "data/tidy/swe.csv<br/>data/tidy/flow.csv<br/>data/tidy/coverage.csv"],
            ["Normals", "For each basin and day of the water year, takes the median and 10–90% range over the "
             "baseline years.", "csst/stats.py", "data/tidy/normals.csv<br/>data/tidy/baseline_years.csv"],
            ["Headline", "Today's reading per basin as a percentage of the median, and its place in the "
             "normal range.", "csst/headline.py", "data/tidy/headlines.csv"],
            ["Chart", "Draws this season over the normal band: one panel per basin and measure, with its "
             "headline.", "csst/charts.py", "figures/overview.png<br/>figures/overview.html"],
            ["App", "Shows the headlines and interactive charts, and runs the whole update from a button.",
             "app.py<br/>csst/update.py", "–"],
        ], [0.85 * inch, 2.85 * inch, 1.3 * inch, 1.5 * inch]),
        Spacer(1, 8),
        P("Two scripts run the whole thing: <font face='Courier'>scripts/update_data.py</font> (download, clean, "
          "normals) and <font face='Courier'>scripts/make_charts.py</font> (charts). "
          "<font face='Courier'>scripts/check_sites.py</font> is a quick health check that every station is still reporting."),
        P("Quality labels", "h2"),
        P("Every day of data carries one label, so later steps can decide what to trust:"),
        table([
            ["Label", "Meaning", "Used in normals?"],
            ["ok", "A normal reading.", "Yes"],
            ["estimated", "The agency filled in or corrected the value (USGS 'estimated'; NRCS 'edited' or 'estimated').", "Yes"],
            ["suspect", "NRCS flagged it as suspect, or snow-water came out negative.", "No"],
            ["missing", "No value on a day the station should have reported.", "No"],
            ["off_season", "South Platte flow from October to March, when that gauge does not report.", "No"],
        ], [1.0 * inch, 4.3 * inch, 1.2 * inch]),
        P("A separate <i>provisional</i> yes/no column marks values the agency may still revise.", "small"),
        Spacer(1, 6),
        KeepTogether([P("The stations", "h2"), table([
            ["Basin", "Snow station (NRCS SNOTEL)", "River gauge (USGS)", "Baseline years"],
            ["Clear Creek", "Loveland Basin, 11,410 ft<br/>daily since 1992", "Clear Creek near Lawson (06716500)<br/>year-round since 1946",
             "Snow 30, flow 30"],
            ["Big Thompson", "Bear Lake, 9,490 ft<br/>daily since 1980", "Big Thompson below Moraine Park (402114105350101)<br/>year-round since 1995",
             "Snow 30, flow 26"],
            ["South Platte", "Hoosier Pass, 11,600 ft<br/>daily since 1980", "South Platte above Cheesman Lake (06700000)<br/>April–September, since 2002",
             "Snow 30, flow 23"],
        ], [1.0 * inch, 1.65 * inch, 2.55 * inch, 1.3 * inch])]),
        Spacer(1, 14),
    ]

    # 4. Steps
    s += [
        P("4. How it was built, step by step", "h1"),
        P("The project follows an 11-step plan. All 11 steps are done; each is described below with what it "
          "involved, the decisions made and what turned up along the way."),
    ]
    s += step(1, "Pick the basins and their stations",
              "Choose three Front Range basins and, for each, one SNOTEL site and one USGS gauge that measure the "
              "same water.",
              [
                  "Stations were matched by watershed code (HUC), so each snow site sits in the same drainage as its gauge.",
                  "Candidates were checked against the agencies' services for how far back their daily records go and "
                  "whether they still report.",
                  "Gauges were preferred upstream of big reservoirs, where the river still reflects snowmelt rather than "
                  "reservoir releases. Lawson and Moraine Park both qualify.",
                  "<b>Trade-off:</b> no USGS gauge in the upper South Platte reports year-round. The Cheesman gauge "
                  "reports only April–September, has data only since 2002, and sits below three reservoirs. It was kept "
                  "anyway, and the charts show South Platte flow only in season.",
              ])
    s += step(2, "Set up the repository and environment",
              "Create the GitHub repository, a Python environment and the project skeleton.",
              [
                  "Python 3.15 with pandas, requests, dataretrieval (the USGS client), Plotly and Streamlit; versions "
                  "pinned in requirements.txt.",
                  "<b>Finding:</b> USGS is retiring its old data service, and the latest dataretrieval release has "
                  "already removed the module most tutorials use. The project uses the replacement, the USGS Water "
                  "Data API (the <font face='Courier'>waterdata</font> module), so it will keep working.",
                  "A placeholder Streamlit page and a station health check were added so the setup could be tested end to end.",
              ])
    s += step(3, "Download daily streamflow",
              "Pull the full daily mean flow record for each gauge from the USGS Water Data API.",
              [
                  "Each value comes with its approval status (approved or provisional) and qualifiers such as "
                  "'estimated' or 'ice', which are kept.",
                  "Records: Lawson from 1946 (with a gap 1987–1994), Moraine Park from 1995 (missing 1998–2001), "
                  "Cheesman 1925–1943 and 2002 on.",
              ])
    s += step(4, "Download daily snow-water equivalent",
              "Pull the daily SWE record for each SNOTEL site from the NRCS Air and Water Database (AWDB) web service.",
              [
                  "Each value comes with a quality-control flag (valid, edited, estimated, suspect) and a review flag "
                  "(approved, provisional, raw).",
                  "The snow records turned out to have no missing days. NRCS has filled or corrected about a third of "
                  "them, which is normal for SNOTEL.",
              ])
    s += step(5, "Clean the data and save tidy tables",
              "Turn the raw downloads into consistent tables that the later steps can rely on.",
              [
                  "Every station is laid on a complete daily calendar so gaps show up as rows labelled 'missing', not "
                  "silently skipped days.",
                  "Each row gets its water year and day of water year, a quality label and a provisional flag.",
                  "A coverage table records how complete each station is in each water year. It decides which years "
                  "can define normal.",
                  "Later runs re-download only from the previous October, which keeps updates fast while still "
                  "catching the agencies' revisions.",
                  "<b>Bug caught in review:</b> at first nearly every snow value was marked provisional, because older "
                  "SNOTEL values carry no review flag at all. Only values marked provisional or raw now count.",
                  "Two large flow spikes were checked by hand: the Big Thompson on September 12, 2013 is the real "
                  "Front Range flood; a one-day 3,650 cfs reading on the South Platte in 1927 is unflagged but falls "
                  "outside the baseline.",
                  "Covered by automated tests (pytest) for the water-year arithmetic and the labelling rules.",
              ])
    s += step(6, "Work out what normal looks like",
              "For each day of the water year, compute the median and the 10–90% range from the baseline years.",
              [
                  "<b>Baseline:</b> water years 1997–2026, the 30 most recent complete years. A station's year counts "
                  "only if at least 90% of its expected days have usable data. The official NRCS normals use 1991–2020, "
                  "but two of the gauges have large gaps in the 1990s.",
                  "<b>Smoothing:</b> with about 30 years, a single day's percentile jumps around. Each day pools the "
                  "three days either side (a 7-day window), which removes 30–65% of the day-to-day jitter in the flow "
                  "curves and lowers the peak median flow by about 4% (10% on the South Platte).",
                  "<b>Checked against the agencies:</b> the snow medians are within 0.2–0.5 inches of NRCS's published "
                  "1991–2020 medians on average, with peak dates within a week. The flow medians are within 3–7% of "
                  "USGS's own daily statistics on a typical day.",
                  "Median peak snow: Loveland Basin 21.4 in (May 8), Bear Lake 18.4 in (April 25), Hoosier Pass "
                  "16.4 in (April 24). Median peak flow arrives in June.",
              ])
    s += step(7, "Chart this season against normal",
              "Draw each basin's snowpack and streamflow for the current water year over the normal range.",
              [
                  "Six small charts, one row per basin, snowpack left and streamflow right, each on its own scale so units "
                  "are never mixed.",
                  "One color carries the data (this season, in blue). The median is a dashed gray line and the normal "
                  "range a light gray band, so the eye goes to this year first.",
                  "The full water year is shown, October to September, so the reader sees where the season is heading, "
                  "with today's value labelled at the end of the line.",
                  "The same chart code produces a static image for the README and posts, and interactive charts with "
                  "hover for the web app.",
              ])
    s += step(8, "Add a headline number per basin",
              "Sum up where each basin stands today in one line: the latest reading as a percentage of the median "
              "for that day, and whether it is below, within or above the normal range.",
              [
                  "For snowpack it also gives the share of a typical season's peak already on the ground, which "
                  "says how much of the winter is still to come.",
                  "The headline appears under each chart panel's title and in data/tidy/headlines.csv, and "
                  "update_data.py prints the table.",
                  "<b>No misleading percentages:</b> no percentage is shown when the normal snowpack for the date "
                  "is under 0.5 in (early autumn, summer), where 0.2 in against a 0.1 in median would read 200%; "
                  "nor for the South Platte gauge out of season. A reading more than 3 days old is marked with its date.",
                  "<b>Bug caught in review:</b> rounding twice (to one decimal, then to a whole number) turned "
                  "Loveland Basin's 69.49% into 70%. Percentages are now kept exact and rounded once, with a test.",
                  "<b>Checked by hand:</b> Clear Creek near Lawson jumped from 22 to 95 cfs on December 13–14, so it "
                  "reads 313% of median. USGS has not flagged it, and two gauges upstream rose on the same days "
                  "(Clear Creek above West Fork from 14 to 33 cfs; West Fork Clear Creek from 10 to 72 cfs, after "
                  "ice-affected days). So it is likely a real rise in the river, such as ice breaking up or a "
                  "warm spell, rather than one faulty reading. The data are provisional and may still change.",
              ])
    s += step(9, "Build the web app",
              "Turn the placeholder into a Streamlit page that shows every basin and refreshes the data on demand.",
              [
                  "Each basin gets two headline tiles (snowpack and streamflow: the reading, its percentage of "
                  "median and its place in the normal range) above two interactive charts with hover.",
                  "A <b>Refresh data</b> button runs the same update as the script (about 10 seconds) and shows "
                  "each station as it finishes. On a first visit with no data the app downloads everything by "
                  "itself (about 25 seconds), and it refreshes automatically when the data are over 12 hours old.",
                  "If the agencies' services cannot be reached, the app says so and keeps showing the last saved data. "
                  "A lock stops two visitors from updating at the same time.",
                  "Below the charts: a table view of the headline numbers, CSV downloads of the daily data and "
                  "normals, and an 'About the data' section with the caveats and links to the code and this guide.",
                  "The update logic moved into one function (csst/update.py) shared by the script and the app, so "
                  "there is only one copy of it.",
                  "Tested headless (Streamlit's AppTest) for a normal visit, the refresh button and a first visit "
                  "with no data, and checked visually in Chrome.",
              ])
    s += step(10, "Write the README",
              "Make the repository's front page explain the project to someone who lands on it cold.",
              [
                  "The chart comes first, then a dated snapshot of where things stand, then two paragraphs on why "
                  "snowmelt drives Colorado's water supply, then how to run it; the technical reference follows.",
                  "Every number in the 'why' paragraphs comes from this project's data, so a reader can check it: "
                  "the May–July share of annual flow (72% Clear Creek, 79% Big Thompson), the June peak at 25 to "
                  "85 times winter flow, and the 2002 drought (snowpack about half of normal, summer flow about a "
                  "third).",
                  "Water year 2026 turned out to be the second-worst year for Clear Creek in the record (60% of "
                  "normal peak snowpack, 34% of normal summer flow, on provisional data), and the lowest snowpack "
                  "peak at Hoosier Pass (46%).",
              ])
    s += step(11, "Post the first monthly chart",
              "Prepare a LinkedIn post with a chart that reads on a phone, and set up a routine to repeat it each month.",
              [
                  "A post-sized chart (1080 × 1350, portrait) shows one measure for all three basins, stacked, with "
                  "larger type than the overview. Snowpack posts end the time axis in mid-July, after the snow has "
                  "melted out. scripts/make_post.py draws it and prints the numbers to quote.",
                  "The December 2026 post (docs/posts/2026-12.md) leads with snowpack below the median at all three "
                  "stations, then gives the context: about two-thirds of a typical season's snow builds after "
                  "January 1, and the 2002 and 2026 droughts show why a poor winter matters.",
                  "Every number in the post traces to a file in data/tidy/, listed in a sources table under the "
                  "post. The image has alt text for screen readers.",
                  "docs/monthly_post.md is the routine: when to post snowpack or streamflow, what to check before "
                  "quoting a number (sudden jumps, provisional data, NRCS's own basin reports), and what to update.",
              ])
    s += [
        KeepTogether([P("What happens next", "h2"),
            P("One post a month through July 2027, following docs/monthly_post.md: refresh the data, draw the "
              "post chart (snowpack until April, streamflow from May), check the numbers, write the post, update "
              "the README snapshot."),
        ]),
        Spacer(1, 18),
    ]

    # 5. Running it
    s += [
        KeepTogether([P("5. Running it yourself", "h1"),
        P("You need Python 3.11 or newer and Git. To save the chart as an image, you also need Google Chrome "
          "(or run <font face='Courier'>plotly_get_chrome</font> once)."),
        Paragraph(
            "git clone https://github.com/Piposaurio24/CSST.git<br/>"
            "cd CSST<br/>"
            "python -m venv .venv<br/>"
            ".venv\\Scripts\\activate&nbsp;&nbsp;&nbsp;&nbsp;# macOS/Linux: source .venv/bin/activate<br/>"
            "pip install -r requirements.txt<br/><br/>"
            "python scripts/check_sites.py&nbsp;&nbsp;# is every station reporting?<br/>"
            "python scripts/update_data.py&nbsp;&nbsp;# download, clean, compute normals<br/>"
            "python scripts/make_charts.py&nbsp;&nbsp;# draw figures/overview.png<br/>"
            "streamlit run app.py",
            S["code"],
        )]),
        P("Add <font face='Courier'>--full</font> to <font face='Courier'>update_data.py</font> to re-download "
          "every station from scratch. For the tests, install <font face='Courier'>requirements-dev.txt</font> and "
          "run <font face='Courier'>pytest</font>."),
        P("Changing the stations or the baseline", "h2"),
        P("Everything is in <font face='Courier'>config/sites.toml</font>. Each basin lists its SNOTEL station "
          "(as an NRCS triplet such as <font face='Courier'>602:CO:SNTL</font>) and its USGS gauge (as "
          "<font face='Courier'>USGS-06716500</font>). The <font face='Courier'>[baseline]</font> section holds "
          "the first and last water year, the completeness rule, the smoothing window and the minimum number of "
          "years. After editing, run <font face='Courier'>check_sites.py</font>, then "
          "<font face='Courier'>update_data.py --full</font>."),
        P("Project layout", "h2"),
        table([
            ["Path", "Contents"],
            ["config/sites.toml", "Stations and baseline settings"],
            ["csst/", "The project's code: config, sources (downloads), pipeline (cleaning), stats (normals), "
             "headline, charts, waterdates (water-year arithmetic)"],
            ["scripts/", "check_sites.py, update_data.py, make_charts.py, make_post.py (monthly post chart)"],
            ["tests/", "Automated tests (pytest) for the date arithmetic, cleaning, normals, headlines and charts"],
            ["app.py", "The Streamlit web app; .streamlit/config.toml sets its light theme"],
            ["figures/", "The latest chart, as PNG and interactive HTML"],
            ["data/", "Downloaded and tidy data. Not stored in Git; the scripts rebuild it."],
            ["docs/", "This guide and the script that builds it"],
        ], [1.5 * inch, 5.0 * inch]),
        Spacer(1, 6),
    ]

    # 6. Limits
    s += [
        PageBreak(),
        P("6. Known limitations", "h1"),
        bullets([
            "<b>One station per basin.</b> A single SNOTEL site and a single gauge stand in for a whole basin. NRCS's "
            "official basin reports average several sites, so their percentages will differ from these.",
            "<b>South Platte flow is seasonal and managed.</b> The Cheesman gauge reports April–September only and "
            "sits below Antero, Spinney Mountain and Elevenmile reservoirs, so its flow partly reflects reservoir "
            "operations rather than snowmelt.",
            "<b>Shorter flow baselines.</b> Big Thompson flow has 26 baseline years and South Platte flow 23, "
            "against 30 for the rest.",
            "<b>Recent data are provisional.</b> The current season's values can be revised, especially winter "
            "flows affected by ice.",
            "<b>Smoothed normals.</b> The 7-day window steadies the normal range but slightly flattens the median at "
            "sharp flow peaks.",
            "<b>Percent of median can mislead at low flows.</b> In winter, when rivers run at a few dozen cfs, "
            "a modest rise of a few dozen cfs reads as hundreds of percent. The headline always shows the "
            "reading itself next to the percentage.",
            "<b>Recent baseline.</b> 1997–2026 includes the dry years of this century, so 'normal' here is a little "
            "lower than in the NRCS 1991–2020 normals.",
        ]),
        Spacer(1, 6),
        P("7. Data sources", "h1"),
        bullets([
            "NRCS Air and Water Database (AWDB) REST API: daily snow-water equivalent from SNOTEL. "
            "wcc.sc.egov.usda.gov/awdbRestApi",
            "USGS Water Data API, through the dataretrieval Python package: daily mean streamflow and the "
            "daily statistics used for checking. api.waterdata.usgs.gov",
            "Both are public US government data, free to use.",
        ]),
    ]
    return s


def main() -> None:
    OUT.parent.mkdir(exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT), pagesize=letter,
        leftMargin=inch, rightMargin=inch, topMargin=0.9 * inch, bottomMargin=0.9 * inch,
        title="Colorado Snowpack & Streamflow Tracker: project guide",
        author="CSST project", subject="How the project works and how it was built",
    )
    doc.build(story(), onFirstPage=_footer, onLaterPages=_footer)
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
