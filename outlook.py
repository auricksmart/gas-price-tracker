from datetime import timedelta

import streamlit as st

from analysis import fill_signal
from forecast import backtest, estimate
from ui import dollars


def show_signal(history):
    st.subheader("Good time to fill up?")
    result = fill_signal(history)
    if result is None:
        st.info("Four consecutive reports are needed for a recommendation.")
        return

    advice, gap, trend = result
    position = "at the 4-week average"
    if gap:
        side = "below" if gap < 0 else "above"
        position = f"{abs(gap):.2f}¢ {side} the 4-week average"
    direction = "held steady"
    if trend:
        direction = f"{'fell' if trend < 0 else 'rose'} {abs(trend):.1f}¢"

    st.badge(advice, color="green" if gap <= -3 else "blue")
    st.write(f"The latest price is {position}. Prices {direction} over two weeks.")
    with st.expander("How the signal works"):
        st.write(
            "At least 3¢ below the 4-week average counts as a good price. "
            "Otherwise, a drop of 2¢ or more over two weeks suggests waiting if you can. "
            "A rise of 2¢ or more suggests filling soon. For smaller moves, keep your routine."
        )
        st.caption("This is a rule of thumb. Check the local pump price and your fuel gauge first.")


def show_forecast(history):
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.subheader("Price estimate", width="content")
        weeks = st.segmented_control(
            "Weeks ahead", [1, 2, 3, 4], default=1, required=True, key="ahead",
            format_func=lambda n: f"{n}w", label_visibility="collapsed",
        )
    price = estimate(history, weeks)
    if price is None:
        st.info("An estimate needs eight consecutive reports with a usable trend.")
        return

    target = history.index[-1].date() + timedelta(weeks=weeks)
    st.write(f"**{dollars(price)}/gal** for the week of {target:%b %d, %Y}")
    st.caption("This extends the last eight weeks’ trend. Actual prices may differ.")
    with st.expander("Method and past accuracy"):
        st.write(
            "A straight line fitted to eight weekly prices gives an average change per week. "
            "Start at the latest price and add that change once per week ahead."
        )
        result = backtest(history, weeks)
        if result:
            count, trend_error, flat_error = result
            st.write(
                f"Over {count} past forecasts at this horizon, the average absolute error "
                f"was **{trend_error * 100:.1f}¢/gal**. Assuming prices stayed flat "
                f"gave **{flat_error * 100:.1f}¢/gal**. Lower is better."
            )
            st.caption("Each estimate uses only reports available at the time. We check up to 26 recent weeks.")
        else:
            st.caption("More weeks of history are needed to check past accuracy.")
