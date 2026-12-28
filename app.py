import streamlit as st


def main():
    st.set_page_config(
        page_title="Gas Price Tracker", page_icon=":material/local_gas_station:", layout="wide"
    )
    page = st.navigation([
        st.Page("pages/dashboard.py", title="Dashboard", icon=":material/monitoring:"),
        st.Page("pages/compare.py", title="Compare", icon=":material/compare_arrows:"),
        st.Page("pages/fillups.py", title="Fill-up log", icon=":material/receipt_long:"),
        st.Page("pages/trip.py", title="Trip cost", icon=":material/route:"),
        st.Page("pages/targets.py", title="Price alerts", icon=":material/notifications:"),
        st.Page("pages/map.py", title="Stations", icon=":material/map:"),
    ], position="top")

    with st.container(horizontal_alignment="center"):
        with st.container(width=1160, gap="small"):
            page.run()


if __name__ == "__main__":
    main()
