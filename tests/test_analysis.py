from datetime import date

import pandas as pd
import pytest

from analysis import area_history, average, fill_signal, is_stale, price_frame, weekly_change


def test_weekly_summary_uses_full_calendar_windows():
    prices = pd.Series(list(range(1, 54)))
    assert average(prices, 4) == 51.5
    assert average(prices, 52) == 27.5
    assert weekly_change(prices) == 1
    assert weekly_change(pd.Series([3.301, 3.20])) == -0.101
    assert weekly_change(pd.Series([3.0])) is None
    assert average(prices.head(), 52) is None


def test_unsorted_mixed_areas_and_missing_week():
    frame = price_frame([
        ("NUS", "2025-01-20", 3.20), ("R1Z", "2025-01-13", 2.99),
        ("NUS", "2025-01-06", 3.10),
    ])
    weekly = area_history(frame, "NUS")
    assert weekly.iloc[0] == pytest.approx(3.10)
    assert len(weekly) == 3 and pd.isna(weekly.iloc[1])
    assert average(weekly, 2) is None
    assert weekly_change(weekly) is None


def test_staleness_includes_a_short_release_delay():
    ref = date(2026, 12, 21)
    assert not is_stale(ref, date(2026, 12, 31))
    assert is_stale(ref, date(2027, 1, 1))
    assert is_stale(ref, date(2026, 12, 20))


def test_common_week_and_cost_use_the_same_survey():
    from analysis import common_prices, comparison

    frame = price_frame([
        ("NUS", "2025-01-20", 3.20), ("R1Z", "2025-01-13", 2.99),
        ("NUS", "2025-01-13", 3.10),
    ])
    histories = comparison(frame, ["NUS", "R1Z"])
    day, table = common_prices(histories)
    assert day == date(2025, 1, 13)
    assert list(table.index) == ["R1Z", "NUS"]
    assert table.loc["R1Z", "tank"] == pytest.approx(35.88)
    assert table.loc["NUS", "difference"] == pytest.approx(0.11)
    assert common_prices(histories.tail(1)) is None


@pytest.mark.parametrize("values, expected, gap, trend", [
    ([3, 3, 3, 2.96], "A good time", -3, -4),
    ([3, 3, 3, 2.98], "Consider waiting", -1.5, -2),
    ([3, 3, 3, 3.02], "Fill up soon", 1.5, 2),
    ([3, 3, 3, 3], "Stick to", 0, 0),
    ([3, 3, 3, 2.99], "Stick to", -0.75, -1),
])
def test_fill_signal(values, expected, gap, trend):
    message, difference, change = fill_signal(pd.Series(values))
    assert message.startswith(expected)
    assert (difference, change) == (gap, trend)


def test_signal_requires_four_complete_weeks():
    assert fill_signal(pd.Series([3, 3, 3])) is None
    assert fill_signal(pd.Series([3.1, float("nan"), 3.1, 3.0])) is None


def test_trip_math_and_invalid_inputs():
    from analysis import trip_cost

    assert trip_cost(300, 30, 3.299) == pytest.approx(32.99)
    assert trip_cost(0, 20, 4.00) == 0
    for inputs in [(-1, 30, 3), (30, 0, 3), (2, 30, 0), (float("inf"), 30, 3)]:
        with pytest.raises(ValueError):
            trip_cost(*inputs)
