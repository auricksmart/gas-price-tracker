from datetime import date

import pandas as pd


def price_frame(rows):
    frame = pd.DataFrame(rows, columns=["area", "week", "price"])
    frame["week"] = pd.to_datetime(frame["week"])
    return frame.sort_values("week")


def area_history(frame, area):
    series = frame.loc[frame.area == area].set_index("week")["price"]
    # Keep a missing Monday visible instead of silently jumping a week.
    return series.asfreq("7D")


def average(series, weeks):
    window = series.tail(weeks)
    if len(window) < weeks or window.isna().any():
        return None
    return float(window.mean())


def weekly_change(series):
    if len(series) < 2 or series.tail(2).isna().any():
        return None
    return round(float(series.iloc[-1] - series.iloc[-2]), 3)


def is_stale(week, today=None):
    days = ((today or date.today()) - week).days
    return days < 0 or days > 10
