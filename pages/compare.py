import streamlit as st

from analysis import common_prices, comparison
from charts import comparison_chart
from eia_client import AREAS
from ui import about_prices, available_areas, date_window, download_prices, load_history, price_note


def show_comparison(histories):
    window = date_window(histories.index.min().date(), histories.index.max().date(), "Weekly prices")
    if not window:
        return
    first, last = window
    shown = histories.loc[str(first):str(last)]
    if shown.dropna(how="all").empty:
        st.info("No surveys fall within these dates. Try a longer interval.")
        return

    named = shown.rename(columns=AREAS)
    st.altair_chart(comparison_chart(named), width="stretch")
    download_prices(shown)
    result = common_prices(named)
    if result is None:
        st.info("The areas don't share a survey week in this range.")
        return

    week, prices = result
    st.subheader(f"Week of {week:%b %d, %Y}")
    st.caption("Latest shared report in this range. The gap is measured from the lowest area average.")
    st.dataframe(
        prices.rename_axis("Area").reset_index(),
        column_config={
            "price": st.column_config.NumberColumn("Price/gal", format="$%.3f"),
            "difference": st.column_config.NumberColumn("Gap/gal", format="$%.3f"),
            "tank": st.column_config.NumberColumn("12 gal", format="$%.2f"),
        },
        hide_index=True, width="stretch",
    )


with st.container():
    st.title("Compare areas")
    price_note()

frame = load_history()
options = available_areas(frame)
if len(options) < 2:
    st.info("At least two areas need saved prices to make a comparison.")
    about_prices()
    st.stop()

preferred = st.session_state.get("selected_area", "R1Z")
order = dict.fromkeys([preferred, "NUS", "R30", *options])
selected = st.multiselect(
    "Areas to compare", options, format_func=AREAS.get,
    default=[code for code in order if code in options][:3],
    max_selections=6, help="Pick two to six areas. For North Carolina, use Lower Atlantic.",
)
if len(selected) < 2:
    st.info("Select at least two areas to see their prices together.")
else:
    with st.container(border=True):
        show_comparison(comparison(frame, selected))

about_prices()
