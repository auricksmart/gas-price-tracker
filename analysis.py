from datetime import date
from math import isfinite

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


def comparison(frame, areas):
    histories = {area: area_history(frame, area) for area in areas}
    return pd.concat(histories, axis=1).sort_index()


def common_prices(histories):
    shared = histories.dropna()
    if shared.empty:
        return None
    latest = shared.iloc[-1].sort_values()
    table = latest.rename("price").to_frame()
    table["difference"] = latest - latest.min()
    table["tank"] = latest * 12
    return latest.name.date(), table


def fill_signal(series):
    recent = average(series, 4)
    if recent is None:
        return None

    # Work in cents. Round off floating-point noise at the decision boundaries.
    gap = round((float(series.iloc[-1]) - recent) * 100, 5)
    trend = round(float(series.iloc[-1] - series.iloc[-3]) * 100, 5)
    if gap <= -3:
        advice = "A good time to fill up"
    elif trend <= -2:
        advice = "Consider waiting if you have fuel to spare"
    elif trend >= 2:
        advice = "Fill up soon if you’re due"
    else:
        advice = "Stick to your usual schedule"
    return advice, gap, trend


def trip_cost(miles, mpg, price):
    if not all(isfinite(n) for n in (miles, mpg, price)) or miles < 0 or mpg <= 0 or price <= 0:
        raise ValueError("Enter a nonnegative distance and positive MPG and price.")
    return miles / mpg * price
