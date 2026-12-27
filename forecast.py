from math import isfinite
from statistics import fmean, linear_regression

WINDOW = 8


def estimate(series, weeks):
    """Extend the recent fitted slope from the most recent actual price."""
    if weeks not in (1, 2, 3, 4):
        raise ValueError("Choose one to four weeks ahead.")
    values = series.tail(WINDOW)
    if len(values) < WINDOW or values.isna().any():
        return None
    slope, _ = linear_regression(range(WINDOW), values.tolist())
    projected = float(values.iloc[-1]) + slope * weeks
    return projected if projected > 0 else None


def backtest(series, weeks):
    """Predict past weeks using only prices known on each forecast date."""
    errors = []
    flat_errors = []
    first = max(WINDOW + weeks - 1, len(series) - 26)
    for target in range(first, len(series)):
        known = series.iloc[:target - weeks + 1]
        prediction = estimate(known, weeks)
        actual = series.iloc[target]
        if prediction is None or not isfinite(actual):
            continue
        errors.append(abs(actual - prediction))
        flat_errors.append(abs(actual - known.iloc[-1]))
    if not errors:
        return None
    return len(errors), fmean(errors), fmean(flat_errors)
