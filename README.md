# Colorado Snowpack & Streamflow Tracker

Compares this season's snowpack and streamflow with the historical median for three Front Range basins.

![Snowpack and streamflow for Clear Creek, Big Thompson and South Platte, this water year against the 1997–2026 normal range](figures/overview.png)

Blue: this season. Dashed: the 1997–2026 median. Gray band: the range of the middle 80% of those years. [Interactive version](figures/overview.html) (download and open in a browser).

A full walkthrough of the project (goals, terms, pipeline, how each step was built, limitations) is in the [project guide (PDF)](docs/CSST_project_guide.pdf). It is rebuilt with `python docs/build_guide.py`.

## Basins and stations

| Basin | Snowpack (NRCS SNOTEL) | Streamflow (USGS) |
|---|---|---|
| Clear Creek | Loveland Basin, 602:CO:SNTL, 11,410 ft | [Clear Creek near Lawson, 06716500](https://waterdata.usgs.gov/monitoring-location/06716500/) |
| Big Thompson | Bear Lake, 322:CO:SNTL, 9,490 ft | [Big Thompson below Moraine Park, 402114105350101](https://waterdata.usgs.gov/monitoring-location/402114105350101/) |
| South Platte | Hoosier Pass, 531:CO:SNTL, 11,600 ft | [South Platte above Cheesman Lake, 06700000](https://waterdata.usgs.gov/monitoring-location/06700000/) |

The station list lives in [config/sites.toml](config/sites.toml). Things to know about the data:

- The South Platte gauge reports April–September only, and its record since 2002 sits below three reservoirs.
- The Big Thompson gauge is missing water years 1998–2001.

## Why snowmelt matters

*Two paragraphs, step 10.*

## Run it

Needs Python 3.11 or newer.

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python scripts/check_sites.py # confirms every station still reports
python scripts/update_data.py # downloads the data (about 30 s the first time)
python scripts/make_charts.py # draws figures/overview.png and .html
streamlit run app.py
```

The app (`streamlit run app.py`) shows each basin's headline numbers and interactive charts. Its **Refresh data** button pulls the latest data, and it downloads everything by itself on a first run with no data. It also refreshes when the data are over 12 hours old.

`update_data.py` keeps each station's record in `data/raw/`. Later runs only re-download from the start of the previous water year, which picks up the agencies' corrections to provisional data. `--full` re-downloads everything. The script then writes three tables to `data/tidy/`:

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

Run the tests with `pip install -r requirements-dev.txt` then `pytest`.

Saving the PNG needs Google Chrome installed. Without it, run `plotly_get_chrome` once.

Streamflow comes from the USGS Water Data API through [`dataretrieval`](https://github.com/DOI-USGS/dataretrieval-python). Without a key it is rate limited. A free key from [api.waterdata.usgs.gov](https://api.waterdata.usgs.gov/signup/) set as `API_USGS_PAT` raises the limit.

## Data sources

- NRCS Air and Water Database (AWDB) REST API: daily snow-water equivalent
- USGS Water Data API: daily mean discharge
