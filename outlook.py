import streamlit as st

from analysis import fill_signal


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
    direction = "were flat"
    if trend:
        direction = f"{'fell' if trend < 0 else 'rose'} {abs(trend):.1f}¢"

    st.badge(advice, color="green" if gap <= -3 else "blue")
    st.write(f"The latest price is {position}. Prices {direction} per gallon over two weeks.")
    with st.expander("How the signal works"):
        st.write(
            "At least 3¢ below the 4-week average counts as a good price. "
            "Otherwise, a drop of 2¢ or more over two weeks suggests waiting if you can. "
            "A rise of 2¢ or more suggests filling soon. For smaller moves, keep your routine."
        )
        st.caption("This is a rule of thumb. Check the local pump price and your fuel gauge first.")
