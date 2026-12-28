from math import log2

import pandas as pd
import pydeck as pdk
import streamlit as st

from settings import public_demo
from stations import StationError, nearby_stations, raleigh_example, zip_center


@st.cache_data(ttl="1h", max_entries=5, scope="session", show_spinner=False)
def search(lat, lon, miles):
    return nearby_stations(lat, lon, miles)


with st.container():
    st.title("Nearby stations")
    st.write("Find fuel stations around a ZIP code. The map shows locations only. Prices vary by station.")
    st.caption(
        "ZIP lookup runs locally. Search sends the approximate ZIP center and radius to "
        "Private.coffee’s Overpass service. Map tiles load from CARTO."
    )

demo = public_demo()
with st.form("station_search"):
    with st.container(horizontal=True, vertical_alignment="bottom"):
        code = st.text_input("U.S. ZIP code", value="27601" if demo else "", placeholder="Example 27601", max_chars=5)
        radius = st.selectbox("Search radius", [1, 2, 3, 5], index=0 if demo else 1,
                              format_func=lambda n: "1 mile" if n == 1 else f"{n} miles")
        submitted = st.form_submit_button("Search", icon=":material/search:", type="primary")

if not submitted and not demo:
    st.info("Enter a ZIP code to search. You can try 27601 for Raleigh, North Carolina.")
    st.stop()

# The opening demo is self-contained. A live lookup only follows a form submission.
example = not submitted
if submitted:
    try:
        city, lat, lon = zip_center(code)
        with st.spinner("Looking for stations on OpenStreetMap…"):
            results = search(lat, lon, radius)
    except StationError as exc:
        st.warning(str(exc))
        if not demo or code.strip() != "27601":
            st.stop()
        example = True

if example:
    code, radius = "27601", 1
    city, lat, lon = zip_center(code)
    results = raleigh_example()
    st.caption(
        ":blue-badge[Saved example]  Raleigh · 1 mile · OpenStreetMap, Dec 28, 2026. "
        "Choose Search for live results."
    )

if not results:
    st.info("No stations found in that radius. Try a wider search or a neighboring ZIP.")
    st.stop()

stations = pd.DataFrame(results)
st.subheader(f"{city} · {code}")
st.caption(
    f"{len(results)} locations. Distances are straight lines from the ZIP center. "
    "OpenStreetMap coverage may be incomplete."
)
markers = [
    {"latitude": s["latitude"], "longitude": s["longitude"], "color": [8, 118, 107],
     "label": f"{s['name']} · {s['miles']:.2f} mi"}
    for s in results
]
markers.append({"latitude": lat, "longitude": lon, "color": [202, 83, 22], "label": "ZIP center"})
layer = pdk.Layer(
    "ScatterplotLayer", data=markers, get_position=["longitude", "latitude"],
    get_fill_color="color", radius_min_pixels=7, radius_max_pixels=8, pickable=True,
    stroked=True, get_line_color=[255, 255, 255], line_width_min_pixels=1,
)
# Doubling the radius takes one step back on the map.
view = pdk.ViewState(latitude=lat, longitude=lon, zoom=12 - log2(radius))
deck = pdk.Deck(layers=[layer], initial_view_state=view, map_style=None, tooltip={"text": "{label}"})
st.pydeck_chart(deck, height=380, width="stretch", alt=f"Fuel stations near {city}")
st.caption(
    "Teal marks fuel stations. Orange marks the ZIP center. "
    "[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · "
    "[ZIP coordinates from GeoNames](https://www.geonames.org/) via zipcodes."
)
st.dataframe(
    stations[["name", "miles", "address", "link"]], hide_index=True, width="stretch",
    column_config={
        "name": "Station", "address": "Street",
        "miles": st.column_config.NumberColumn("Miles", format="%.2f"),
        "link": st.column_config.LinkColumn("Map", display_text="View"),
    },
)
