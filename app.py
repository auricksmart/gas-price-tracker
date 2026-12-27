from contextlib import closing

import streamlit as st

from database import connect
from prices import live_prices, sample_prices
from settings import api_key, db_path

st.set_page_config(page_title="Gas Price Tracker", page_icon=":material/local_gas_station:", layout="wide")
st.title("Gas Price Tracker")
st.caption("Weekly regular gasoline prices in $/gal. Area averages can differ from pump prices.")

if key := api_key():
    refresh = st.button("Refresh prices")
    with closing(connect(db_path())) as db, st.spinner("Checking EIA prices…"):
        rows, error = live_prices(db, key, refresh=refresh)
    if error:
        st.warning(error)
        if rows:
            st.info("Showing the last saved EIA prices.")
else:
    st.info("Sample data · Fictional weekly prices. Add an EIA key for live data.")
    rows = sample_prices()

if rows:
    st.write(f"{len(rows):,} weekly prices available.")
else:
    st.info("No saved prices yet. Refresh when you're back online.")
