from contextlib import closing

import streamlit as st

from analysis import area_history, is_stale, trip_cost
from database import connect
from eia_client import AREAS
from fuel_log import fill_history, overall_efficiency
from personal import personal_path
from settings import api_key
from ui import about_prices, dollars, load_history, pick_area, price_note

with st.container():
    st.title("Trip cost")
    price_note()

frame = load_history()
with closing(connect(personal_path())) as db:
    logged_mpg, _ = overall_efficiency(fill_history(db))

with st.container(border=True):
    st.subheader("Fuel price")
    current = None
    if not frame.empty:
        area = pick_area(frame)
        history = area_history(frame, area)
        week = history.index[-1].date()
        current = float(history.iloc[-1])
        st.write(f"**{dollars(current)}/gal** · {AREAS[area]} average for {week:%b %d, %Y}")
        if api_key() and is_stale(week):
            st.warning("The last report is out of date. Check your local pump price.")
    else:
        st.info("No area prices are saved. Enter a pump price to estimate the trip.")
    if current is None or st.toggle("Enter a different pump price"):
        current = st.number_input(
            "Pump price ($/gal)", min_value=0.001, max_value=100.0,
            value=current, step=0.001, format="%.3f",
        )

with st.container(border=True):
    st.subheader("Trip details")
    from_log = logged_mpg is not None and st.toggle(f"Use my logged fuel economy ({logged_mpg:.1f} MPG)")
    with st.container(horizontal=True):
        miles = st.number_input("One-way miles", min_value=0.0, max_value=100000.0, value=120.0, step=5.0)
        mpg = st.number_input(
            "Fuel economy (MPG)", min_value=None if from_log else 0.1,
            value=float(logged_mpg) if from_log else 28.0,
            disabled=from_log, step=1.0, format="%.1f",
        )
        travelers = st.number_input("Travelers", min_value=1, max_value=100, value=1, step=1)
    round_trip = st.toggle("Include the return trip")

if current is not None:
    distance = miles * (2 if round_trip else 1)
    gallons = distance / mpg
    total = trip_cost(distance, mpg, current)
    with st.container(horizontal=True):
        st.metric("Fuel cost", f"${total:,.2f}", border=True)
        st.metric("Gallons needed", f"{gallons:,.2f}", border=True)
        st.metric("Per traveler", f"${total / travelers:,.2f}", border=True)
    st.caption(
        f"{distance:,.1f} miles ÷ {mpg:.1f} MPG × {dollars(current)}/gal. "
        f"A 10¢ increase per gallon would add ${gallons * 0.10:,.2f} to the trip."
    )

about_prices()
