from contextlib import closing
from datetime import date, timedelta

import streamlit as st

from charts import fuel_chart
from database import connect
from exports import fillups_csv
from fuel_log import fill_history, overall_efficiency, remove_fill, save_fill
from personal import personal_path
from settings import public_demo


def entry_form(db, entry=None):
    editing = entry is not None
    fill_id = entry.id if editing else None
    form_id = f"edit_{fill_id}" if editing else "new_fill"
    with st.form(form_id, clear_on_submit=not editing):
        with st.container(horizontal=True):
            day = st.date_input("Date", entry.day if editing else date.today(),
                                max_value=date.today(), format="MM/DD/YYYY")
            gallons = st.number_input("Gallons", min_value=0.001, max_value=1000.0,
                                      value=entry.gallons if editing else None, format="%.3f", step=0.1)
            price = st.number_input("Price ($/gal)", min_value=0.001, max_value=100.0,
                                    value=entry.price if editing else None, format="%.3f", step=0.001)
            odometer = st.number_input("Odometer (mi)", min_value=0, max_value=9999999,
                                       value=entry.odometer if editing else None, step=1)
        full = st.checkbox("Filled the tank completely", entry.full if editing else True)
        submitted = st.form_submit_button("Save changes" if editing else "Save fill-up", type="primary")
    if submitted:
        try:
            save_fill(db, day, gallons, price, odometer, full, fill_id)
        except ValueError as exc:
            st.warning(str(exc))
        else:
            st.session_state.fill_notice = "Changes saved." if editing else "Fill-up saved."
            st.rerun()


def show_log(log):
    mpg, cost = overall_efficiency(log)
    with st.container(horizontal=True):
        st.metric("Total spent", f"${log.cost.sum():,.2f}", border=True)
        st.metric("Average MPG", "—" if mpg is None else f"{mpg:.1f}", border=True)
        st.metric("Cost per mile", "—" if cost is None else f"${cost:.3f}", border=True)

    entries, trends = st.tabs(["Receipts", "Trends"])
    with entries:
        st.dataframe(
            log.iloc[::-1].drop(columns="id"), hide_index=True, width="stretch", placeholder="—",
            column_order=["day", "cost", "mpg", "per_mile", "gallons", "price", "odometer", "full", "miles"],
            column_config={
                "day": st.column_config.DateColumn("Date"),
                "gallons": st.column_config.NumberColumn("Gal", format="%.3f"),
                "price": st.column_config.NumberColumn("$/gal", format="$%.3f"),
                "odometer": "Odometer (mi)", "full": "Full",
                "cost": st.column_config.NumberColumn("Cost", format="$%.2f"),
                "miles": "Miles", "mpg": st.column_config.NumberColumn("MPG", format="%.1f"),
                "per_mile": st.column_config.NumberColumn("$/mi", format="$%.3f"),
            },
        )
        st.download_button(
            "Download fill-ups CSV", fillups_csv(log), file_name="fillups.csv",
            mime="text/csv", icon=":material/download:", on_click="ignore",
        )
    with trends:
        fields = {
            "Fill-up cost": ("cost", "Cost ($)", "$.2f"),
            "MPG": ("mpg", "Miles per gallon", ".1f"),
            "Cost per mile": ("per_mile", "Cost ($/mi)", "$.3f"),
        }
        metric = st.segmented_control("Measure", fields.keys(), default="Fill-up cost", required=True)
        field, label, fmt = fields[metric]
        points = log.dropna(subset=[field])
        if points.empty:
            st.info("Record two full tanks to see fuel economy and cost per mile.")
        else:
            st.altair_chart(fuel_chart(points, field, label, fmt), width="stretch")

    st.caption(
        "Mileage starts at the first full tank. At the next full tank, miles driven are divided "
        "by all gallons added since then, including partial stops. Cost per mile uses the same interval."
    )


with st.container():
    st.title("Fill-up log")
    st.caption("Track receipts and fuel economy for one vehicle. Use the odometer reading at the pump.")
    if public_demo():
        st.info("Public demo · Entries are private to this session and disappear when it ends.")
    if message := st.session_state.pop("fill_notice", None):
        st.success(message)

with closing(connect(personal_path())) as db:
    log = fill_history(db)
    entry_form(db)
    if log.empty:
        st.info("Save a receipt to see your spending. Two full tanks give you the first MPG reading.")
        if public_demo() and st.button("Try example receipts", icon=":material/receipt_long:"):
            today = date.today()
            save_fill(db, today - timedelta(days=10), 10, 3.20, 42000)
            save_fill(db, today - timedelta(days=5), 4, 3.30, 42120, full=False)
            save_fill(db, today, 6, 3.30, 42300)
            st.session_state.fill_notice = (
                "Example trip · 300 miles on 10 gallons, including a 4-gallon partial stop. "
                "Try using the resulting 30 MPG in Trip cost."
            )
            st.rerun()
    else:
        show_log(log)
        with st.expander("Edit or remove a receipt"):
            records = {r.id: r for r in log.iloc[::-1].itertuples()}
            selected = st.selectbox(
                "Receipt", records.keys(), index=None, placeholder="Choose a receipt",
                format_func=lambda i: f"{records[i].day} · {records[i].odometer:,} mi",
            )
            if selected is not None:
                entry_form(db, records[selected])
                confirm = st.checkbox("I want to delete this receipt.", key=f"confirm_{selected}")
                if st.button("Delete receipt", disabled=not confirm):
                    remove_fill(db, selected)
                    st.session_state.fill_notice = "Receipt removed."
                    st.rerun()
