from contextlib import closing

import pandas as pd
import streamlit as st

from alerts import remove_target, save_target, targets
from database import connect
from eia_client import AREAS
from personal import personal_path
from settings import api_key, public_demo
from ui import dollars, load_history, price_note

with st.container():
    st.title("Price alerts")
    st.write("Save one target per area. An alert qualifies when the weekly average is at or below your target.")
    price_note()
    if public_demo():
        st.info("Public demo · Targets last for this session only. Email is disabled.")
    elif not api_key():
        st.info("Sample prices can preview targets. Only a fresh EIA report can trigger email.")

frame = load_history()
with closing(connect(personal_path())) as db:
    saved = {area: price for area, price, _ in targets(db)}
    options = list(AREAS)
    with st.container(border=True):
        default = st.session_state.get("selected_area", "R1Z")
        area = st.selectbox("Alert area", options, index=options.index(default), format_func=AREAS.get)
        reports = frame[frame.area == area]
        if not reports.empty:
            last = reports.iloc[-1]
            st.caption(f"{AREAS[area]} · {dollars(last.price)}/gal for {last.week:%b %d, %Y}")
        with st.form(f"target_{area}", border=False):
            with st.container(horizontal=True, vertical_alignment="bottom"):
                target = st.number_input(
                    "Target ($/gal)", min_value=0.001, max_value=100.0,
                    value=saved.get(area, 3.0), step=0.01, format="%.3f", key=f"target_price_{area}",
                )
                if st.form_submit_button("Save target", type="primary"):
                    save_target(db, area, target)
                    st.success(f"Target saved for {AREAS[area]}.")

    entries = targets(db)
    if entries:
        st.subheader("Saved targets")
        rows = []
        for code, threshold, sent in entries:
            reports = frame[frame.area == code]
            price = None if reports.empty else reports.iloc[-1].price
            status = "No report" if price is None else ("At target" if price <= threshold else "Above target")
            rows.append({
                "Area": AREAS[code], "Target": dollars(threshold),
                "Latest": dollars(price), "Status": status, "Last emailed week": sent or "—",
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        with st.expander("Remove a target"):
            choice = st.selectbox("Saved area", [row[0] for row in entries], format_func=AREAS.get)
            if st.button("Remove target"):
                remove_target(db, choice)
                st.rerun()
    else:
        st.info("No targets saved yet. Pick an area and price above.")

if not public_demo():
    with st.expander("How to receive email", icon=":material/mail:"):
        st.write(
            "The app saves your targets. Run the separate checker with Windows Task Scheduler. "
            "It sends one message for new matches and skips previously emailed survey weeks."
        )
        st.code("python check_alerts.py --dry-run", language="powershell")
        st.caption("Preview only. See the README for .env settings and Task Scheduler instructions.")
