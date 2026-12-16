# Colorado Snowpack & Streamflow Tracker

How does this winter's snowpack compare with normal, and what does that mean for the rivers it feeds? This project tracks three basins that supply Colorado's Front Range every day: Clear Creek, the Big Thompson and the South Platte. Each is compared against 30 years of record, using public data from the NRCS and the USGS.

![Snowpack and streamflow for Clear Creek, Big Thompson and South Platte, this water year against the 1997–2026 normal range](figures/overview.png)

*Water year 2027 through December 14, 2026. Blue: this season. Dashed: the 1997–2026 median. Gray band: the middle 80% of those years. [Interactive version](figures/overview.html) (download and open in a browser).*

**Where things stand on December 14, 2026:**

- Snowpack is below the median at all three stations: 61% at Bear Lake, 69% at Loveland Basin and 85% at Hoosier Pass.
- Only 15–24% of a typical season's peak is on the ground so far.

The full walkthrough is in the [project guide (PDF)](docs/CSST_project_guide.pdf): goals, terms, how it works, how each step was built, and limitations.

## Why snowmelt matters

Most of the Front Range's water falls as snow in the mountains between October and April and stays there until it melts. This project's own records show how concentrated that is. In a typical year, 72% of Clear Creek's annual flow at Lawson and 79% of the Big Thompson's below Moraine Park passes in just three months, May to July. Both rivers peak in the second week of June, at 25 to 85 times their winter flow, within days of the snow melting out at the stations above them. The snowpack acts as a natural reservoir: it holds the winter's precipitation and lets it go as summer demand climbs.

That is why water managers watch it so closely. Reservoirs can only store what the melt delivers. So the NRCS's monthly water-supply forecasts, and the utilities and irrigators who rely on them, lean on snowpack readings from January through spring to judge how much water the summer will bring. A poor winter shows up downstream in amplified form. In 2002, the driest year in this record, peak snowpack reached only about half of normal (46–55% at the three stations). Yet May–July flow fell to about a third: 33% on Clear Creek and 38% on the Big Thompson, partly because dry soils soaked up melt before it reached the rivers. Water year 2026 came close on Clear Creek, with 60% of normal peak snowpack and 34% of normal summer flow (provisional data). Following snowpack against normal through the winter gives the earliest warning of a year like that.

## What it does

1. **Downloads** each station's full daily record. Snow-water equivalent comes from the NRCS SNOTEL network; daily mean streamflow comes from the USGS.
2. **Cleans** it onto a complete daily calendar by water year, labelling every day's quality (ok, estimated, suspect, missing, off season).
3. **Works out normal:** the median and 10–90% range for each day of the water year over 1997–2026. Checked against NRCS's and USGS's published statistics.
4. **Sums up today:** each basin's latest snowpack and flow as a percentage of the median for that date, and whether it is below, within or above the normal range.
5. **Shows it** as the chart above and as a [Streamlit](https://streamlit.io) web app with headline tiles, interactive charts and a refresh button.

## Basins and stations

| Basin | Snowpack (NRCS SNOTEL) | Streamflow (USGS) |
|---|---|---|
| Clear Creek | Loveland Basin, 602:CO:SNTL, 11,410 ft | [Clear Creek near Lawson, 06716500](https://waterdata.usgs.gov/monitoring-location/06716500/) |
| Big Thompson | Bear Lake, 322:CO:SNTL, 9,490 ft | [Big Thompson below Moraine Park, 402114105350101](https://waterdata.usgs.gov/monitoring-location/402114105350101/) |
| South Platte | Hoosier Pass, 531:CO:SNTL, 11,600 ft | [South Platte above Cheesman Lake, 06700000](https://waterdata.usgs.gov/monitoring-location/06700000/) |

Each snow station sits in the same watershed as its gauge. The station list lives in [config/sites.toml](config/sites.toml).

- The South Platte gauge reports April–September only. Its record since 2002 sits below three reservoirs.
- The Big Thompson gauge is missing water years 1998–2001.

## Run it

Needs Python 3.11 or newer.

```bash
git clone https://github.com/Piposaurio24/CSST.git
cd CSST
python -m venv .venv
.venv/Scripts/activate        # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

streamlit run app.py          # the web app
```

On a first run with no data, the app downloads everything by itself, which takes about 25 seconds. Its **Refresh data** button pulls the latest readings, and it refreshes itself when the data are over 12 hours old.

The same steps run from the command line:

```bash
python scripts/check_sites.py # confirms every station still reports
python scripts/update_data.py # downloads, cleans, computes normals and headlines
python scripts/make_charts.py # draws figures/overview.png and .html
python scripts/make_post.py   # draws this month's post chart in figures/posts/
```

A monthly chart is posted on LinkedIn through July 2027. The routine is in [docs/monthly_post.md](docs/monthly_post.md); each month's post text and its sources are in [docs/posts/](docs/posts/).

- Saving the PNG needs Google Chrome installed. Without it, run `plotly_get_chrome` once.
- Run the tests with `pip install -r requirements-dev.txt` then `pytest`.
- Streamflow comes from the USGS Water Data API through [`dataretrieval`](https://github.com/DOI-USGS/dataretrieval-python). Without a key it is rate limited. A free key from [api.waterdata.usgs.gov](https://api.waterdata.usgs.gov/signup/) set as `API_USGS_PAT` raises the limit.

## How it works

`update_data.py` keeps each station's record in `data/raw/`. Later runs only re-download from the start of the previous water year, which picks up the agencies' corrections to provisional data. `--full` re-downloads everything. The script then writes these tables to `data/tidy/`:

| File | One row per | Columns |
|---|---|---|
| `swe.csv` | basin and day (inches) | `basin, station, date, water_year, dowy, leap_day, value, quality, provisional, source_flags` |
| `flow.csv` | basin and day (cfs) | same as above |
| `coverage.csv` | station and water year | expected, valid, estimated, suspect and provisional days, % complete |
| `normals.csv` | kind, basin and day of water year | `n_years, n_values, p10, median, p90` |
| `baseline_years.csv` | water year used in the normals | `kind, basin, water_year` |
| `headlines.csv` | basin and measure | latest `value`, `median`, `p10`, `p90`, `pct_of_median`, `standing` (below, within or above the normal range), `pct_of_median_peak` (snow), `summary` |

- `water_year` starts Oct 1 and is named for the year it ends in.
- `dowy` runs 1–365 in every year. Feb 29 shares Feb 28's number, so calendar days line up across years.
- `quality` is one of:
  - `ok`
  - `estimated`: USGS estimated, or NRCS edited or estimated
  - `suspect`: NRCS-flagged, or negative snow-water
  - `missing`
  - `off_season`: South Platte flow in Oct–Mar, when that gauge doesn't report
- `provisional` marks values the agency may still revise.

| Code | Does |
|---|---|
| [csst/sources.py](csst/sources.py) | Downloads from NRCS AWDB and the USGS Water Data API |
| [csst/pipeline.py](csst/pipeline.py) | Local cache, cleaning, quality labels, coverage |
| [csst/stats.py](csst/stats.py) | Daily normals |
| [csst/headline.py](csst/headline.py) | Today's percentage of median |
| [csst/charts.py](csst/charts.py) | Plotly charts for the README and the app |
| [csst/update.py](csst/update.py) | The full update, shared by the script and the app |
| [app.py](app.py) | The Streamlit app |

### What "normal" means here

The baseline is water years 1997–2026, the 30 most recent complete years. A station's year counts only if at least 90% of its expected days have a usable value. For each day of the water year, the normals take the median and the 10th and 90th percentiles of those years. Values are pooled over a 7-day window centred on the day to steady the percentiles. All of these settings are under `[baseline]` in [config/sites.toml](config/sites.toml).

| Station | Baseline years |
|---|---|
| All three SNOTEL sites | 30 |
| Clear Creek flow | 30 |
| Big Thompson flow | 26 (no record 1998–2001) |
| South Platte flow | 23, April–September only (record starts mid-2002; 2005 incomplete) |

Checked against the agencies' published statistics in December 2026:

- **Snow:** the medians are within 0.2–0.5 in of NRCS's 1991–2020 daily medians on average. Peak dates fall within a week, and peaks run up to 2 in lower, as expected from the drier recent years.
- **Flow:** the medians are within 3–7% of USGS's period-of-record daily medians on a typical day. The 7-day window lowers the median peak by about 4% (10% on the South Platte), in return for a much steadier curve.

## Limitations

- One station stands in for each basin. NRCS's official basin percentages average several sites, so they will differ.
- The South Platte gauge is seasonal and affected by the reservoirs upstream.
- Recent values are provisional and can be revised, especially winter flows affected by ice.
- In winter, rivers run low, so a small rise in flow can read as a large percentage of the median. The tiles always show the reading itself next to the percentage.

## Data sources

- [NRCS Air and Water Database (AWDB) REST API](https://wcc.sc.egov.usda.gov/awdbRestApi/): daily snow-water equivalent from SNOTEL
- [USGS Water Data API](https://api.waterdata.usgs.gov/): daily mean discharge

Both are public US government data.
