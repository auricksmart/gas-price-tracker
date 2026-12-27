import streamlit as st

st.set_page_config(
    page_title="Gas Price Tracker", page_icon=":material/local_gas_station:", layout="wide"
)

page = st.navigation([
    st.Page("pages/dashboard.py", title="Dashboard", icon=":material/monitoring:"),
], position="top")

with st.container(horizontal_alignment="center"):
    with st.container(width=1160, gap="medium"):
        page.run()
