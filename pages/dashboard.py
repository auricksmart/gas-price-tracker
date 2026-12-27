import streamlit as st

from analysis import area_history, average, is_stale, weekly_change
from charts import price_chart
from eia_client import AREAS
from outlook import show_forecast, show_signal
from settings import api_key
from ui import about_prices, date_window, dollars, download_prices, load_history, pick_area, price_note


def show_metrics(history):
    change = weekly_change(history)
    year = average(history, 52)
    week_delta = "—" if change is None else f"{change * 100:+.1f}¢"
    with st.container(horizontal=True):
        st.metric("Latest price", dollars(history.iloc[-1]), border=True, icon=":material/local_gas_station:")
        st.metric("Weekly change", week_delta, border=True, icon=":material/swap_vert:")
        st.metric("4-week average", dollars(average(history, 4)), border=True, icon=":material/date_range:")
        st.metric("52-week average", dollars(year), border=True, icon=":material/calendar_month:")
    if year is None:
        st.caption("A dash means there are too few consecutive reports for that figure.")


def show_history(history, area):
    window = date_window(history.index[0].date(), history.index[-1].date())
    if not window:
        return
    start, end = window
    shown = history.loc[str(start):str(end)]
    if shown.count() == 0:
        st.info("There are no survey dates in this range. Try a longer interval.")
        return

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
            hide_index=True, width="stretch", height=285, placeholder="—",
        )
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.caption(f"{shown.count()} reports  ·  Low {dollars(shown.min())}  ·  High {dollars(shown.max())}")
        download_prices(shown.to_frame(area))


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
st.caption(f"**{AREAS[area]}**  ·  {week:%b %d, %Y}  ·  Area average ($/gal)")
show_metrics(history)

if api_key() and is_stale(week):
    st.warning("These prices may be out of date. Check the survey date before using them.")
    with st.container(border=True):
        show_history(history, area)
else:
    chart, outlook = st.columns([1.6, 1])
    with chart.container(border=True):
        show_history(history, area)
    with outlook.container(border=True):
        show_signal(history)
    with outlook.container(border=True):
        show_forecast(history)

about_prices()
