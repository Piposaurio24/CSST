# Colorado Snowpack & Streamflow Tracker

Compares this season's snowpack and streamflow with the historical median for three Front Range basins.

*Chart goes here once step 7 is done.*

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
streamlit run app.py
```

Streamflow comes from the USGS Water Data API through [`dataretrieval`](https://github.com/DOI-USGS/dataretrieval-python). Without a key it is rate limited. A free key from [api.waterdata.usgs.gov](https://api.waterdata.usgs.gov/signup/) set as `API_USGS_PAT` raises the limit.

## Data sources

- NRCS Air and Water Database (AWDB) REST API: daily snow-water equivalent
- USGS Water Data API: daily mean discharge
