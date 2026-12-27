from datetime import date

import pandas as pd
import pytest

from analysis import area_history, average, is_stale, price_frame, weekly_change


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
