"""Streamlit front end. Placeholder until the charts exist (step 9).

    streamlit run app.py
"""

import streamlit as st

from csst.config import load_basins

st.set_page_config(page_title="Colorado Snowpack & Streamflow", layout="wide")
st.title("Colorado snowpack and streamflow")
st.caption("This season against the historical median, Front Range basins.")

st.info("Charts coming soon. These are the stations being tracked.")
st.dataframe(
    [
        {
            "Basin": b.name,
            "SNOTEL site": f"{b.snotel.name} ({b.snotel.triplet})",
            "USGS gauge": f"{b.usgs.name} ({b.usgs.site})",
            "Flow season": "Apr-Sep" if b.usgs.seasonal else "Year-round",
        }
        for b in load_basins()
    ],
    hide_index=True,
)
