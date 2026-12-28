"""Shared price controls for the Streamlit pages."""

from contextlib import closing
from datetime import timedelta

import streamlit as st

from analysis import price_frame
from database import connect
from eia_client import AREAS
from exports import prices_csv
from prices import live_prices, sample_prices
from settings import api_key, db_path, public_demo


@st.cache_data(show_spinner=False, max_entries=1)
def sample_frame():
    return price_frame(sample_prices())


def load_history():
    """Label the data actually displayed, including fallback after an EIA failure."""
    key = api_key()
    if not key:
        if public_demo():
            st.caption(
                ":orange-badge[Sample data]  Explore 156 weeks of fictional gas prices across 29 U.S. areas."
            )
        else:
            st.caption(
                ":orange-badge[Sample data]  Fictional prices. Missing EIA_API_KEY. "
                "Set it in `.env` next to `app.py` and restart Streamlit."
            )
        return sample_frame(), True

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        note = st.empty()
        refresh = st.button("Refresh data", icon=":material/refresh:")
    # A previous failed check in SQLite must not hide a newly configured key.
    first_run = not st.session_state.get("checked_eia", False)
    with closing(connect(db_path())) as db, st.spinner("Checking EIA prices…"):
        rows, error = live_prices(db, key, refresh=first_run or refresh)
    st.session_state.checked_eia = True
    if not rows:
        note.caption(":orange-badge[Sample data]  Fictional weekly prices for regular gasoline.")
        st.warning(f"{error} No saved EIA prices are available. Showing sample data.")
        return sample_frame(), True

    note.caption(":green-badge[EIA]  Weekly area averages for regular gasoline, including taxes.")
    if error:
        st.warning(f"{error} Showing saved EIA prices.")
    return price_frame(rows), False


def about_prices():
    with st.expander("Where do these prices come from?", icon=":material/info:"):
        st.write(
            "EIA estimates the average price of regular gasoline across each area. "
            "Your station may charge a different price. North Carolina is part of "
            "**Lower Atlantic** and has no separate state series in this dataset."
        )
        st.markdown(
            "The [EIA weekly table](https://www.eia.gov/dnav/pet/"
            "pet_pri_gnd_a_epmr_pte_dpgal_w.htm) covers the U.S., regions, "
            "selected states and cities. Each week refers to Monday's survey."
        )
        if api_key():
            st.caption("The app checks EIA at the start of a session and every six hours while in use.")
        elif public_demo():
            st.caption(
                "This demo uses fictional data. "
                "[Run the tracker with live EIA prices](https://github.com/auricksmart/gas-price-tracker#live-prices-and-coverage)."
            )
        else:
            st.caption("For live prices, set EIA_API_KEY in .env and restart the app.")


def available_areas(frame):
    available = set(frame.area)
    return [code for code in AREAS if code in available]


def pick_area(frame):
    options = available_areas(frame)
    selected = st.session_state.get("selected_area", "R1Z")
    area = st.selectbox(
        "Price area", options, format_func=AREAS.get,
        index=options.index(selected) if selected in options else 0,
        help="Use Lower Atlantic for North Carolina. EIA reports area averages.",
    )
    st.session_state.selected_area = area
    return area


def date_window(first, last, title="Price history"):
    periods = {"13 weeks": 13, "26 weeks": 26, "52 weeks": 52, "All": None, "Custom": None}
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.subheader(title, width="content")
        choice = st.segmented_control(
            "History range", periods.keys(), default="52 weeks", required=True, key="price_range",
            format_func=lambda name: name.replace(" weeks", "w"),
            label_visibility="collapsed", wrap=True,
        )
    if choice == "Custom":
        limits = st.date_input(
            "Start and end dates", value=(first, last),
            min_value=first, max_value=last, format="MM/DD/YYYY",
        )
        if len(limits) != 2:
            st.info("Choose an end date to finish the range.")
            return None
        return limits
    weeks = periods[choice]
    start = max(first, last - timedelta(weeks=weeks - 1)) if weeks else first
    return start, last


def dollars(value):
    return "—" if value is None else f"${value:.3f}"


def download_prices(histories, sample):
    prefix = "sample" if sample else "eia"
    st.download_button(
        "Download prices CSV", prices_csv(histories, sample),
        file_name=f"{prefix}_prices_{histories.index.max():%Y-%m-%d}.csv",
        mime="text/csv", icon=":material/download:", on_click="ignore",
        help="Exports the selected areas and dates. Choose All for the full available history.",
    )
