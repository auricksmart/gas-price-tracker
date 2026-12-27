import streamlit as st

from analysis import area_history, average, is_stale, weekly_change
from charts import price_chart
from eia_client import AREAS
from outlook import show_forecast, show_signal
from settings import api_key
from ui import about_prices, date_window, dollars, download_prices, load_history, pick_area, price_note

frame = load_history()
heading, controls = st.columns([2, 1], vertical_alignment="center")
with heading:
    st.title("Gas Price Tracker")
    price_note()

if frame.empty:
    st.info("No saved prices yet. Check your connection or key, then refresh below.")
    about_prices()
    st.stop()

with controls:
    area = pick_area(frame)

history = area_history(frame, area)
week = history.index[-1].date()
change = weekly_change(history)
stale = bool(api_key()) and is_stale(week)
if stale:
    st.warning("These prices may be out of date. Check the survey date before using them.")

with st.container(gap="small"):
    st.caption(f"**{AREAS[area]}**  ·  {week:%b %d, %Y}  ·  Area average ($/gal)")
    with st.container(horizontal=True):
        st.metric("Latest price", dollars(history.iloc[-1]), border=True)
        st.metric("Weekly change", "—" if change is None else f"{change * 100:+.1f}¢", border=True)
        st.metric("4-week average", dollars(average(history, 4)), border=True)
        st.metric("52-week average", dollars(average(history, 52)), border=True)

    if average(history, 52) is None:
        st.caption("A dash means there are too few consecutive reports for that figure.")

if not stale:
    signal, forecast = st.columns(2, border=True)
    with signal:
        show_signal(history)
    with forecast:
        show_forecast(history)

with st.container(border=True):
    window = date_window(history.index[0].date(), week)
    if window:
        start, end = window
        shown = history.loc[str(start):str(end)]
        if shown.count() == 0:
            st.info("There are no survey dates in this range. Try a longer interval.")
        else:
            plot, table = st.tabs(["Chart", "Weekly prices"])
            with plot:
                st.altair_chart(price_chart(shown), width="stretch")
            with table:
                st.dataframe(
                    shown.sort_index(ascending=False).reset_index(),
                    column_config={
                        "week": st.column_config.DateColumn("Week of"),
                        "price": st.column_config.NumberColumn("Price ($/gal)", format="$%.3f"),
                    },
                    hide_index=True, width="stretch",
                )
            with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
                st.caption(f"{shown.count()} reports  ·  Low {dollars(shown.min())}  ·  High {dollars(shown.max())}")
                download_prices(shown.to_frame(area))

about_prices()
