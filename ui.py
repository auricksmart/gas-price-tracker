"""Shared price controls for the Streamlit pages."""

from contextlib import closing
from datetime import timedelta

import streamlit as st

from analysis import price_frame
from database import connect
from eia_client import AREAS
from exports import prices_csv
from prices import live_prices, sample_prices
from settings import api_key, db_path


@st.cache_data(show_spinner=False, max_entries=1)
def sample_frame():
    return price_frame(sample_prices())


def load_history():
    key = api_key()
    if not key:
        return sample_frame()

    refresh = st.session_state.pop("refresh_prices", False)
    with closing(connect(db_path())) as db, st.spinner("Checking EIA prices…"):
        rows, error = live_prices(db, key, refresh=refresh)
    if error:
        st.warning(error + (" Showing saved EIA prices." if rows else ""))
    return price_frame(rows)


def price_note():
    if api_key():
        st.caption(":green-badge[EIA]  Weekly area averages for regular gasoline, including taxes.")
    else:
        st.caption(":orange-badge[Sample data]  Fictional weekly prices for regular gasoline.")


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
            st.caption("The app checks for new prices every six hours when in use.")
            if st.button("Refresh prices", icon=":material/refresh:"):
                st.session_state.refresh_prices = True
                st.rerun()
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


def download_prices(histories):
    sample = not api_key()
    prefix = "sample" if sample else "eia"
    st.download_button(
        "Download prices CSV", prices_csv(histories, sample),
        file_name=f"{prefix}_prices_{histories.index.max():%Y-%m-%d}.csv",
        mime="text/csv", icon=":material/download:", on_click="ignore",
        help="Exports the selected areas and dates. Choose All for the full available history.",
    )
