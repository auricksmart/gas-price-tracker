import pandas as pd
import pytest

from forecast import backtest, estimate


@pytest.mark.parametrize("weeks", range(1, 5))
def test_known_trend_and_flat_baseline(weeks):
    series = pd.Series([3.0 + i * 0.01 for i in range(50)])
    assert estimate(series, weeks) == pytest.approx(3.49 + 0.01 * weeks)
    n, error, flat = backtest(series, weeks)
    assert n == 26
    assert error == pytest.approx(0)
    assert flat == pytest.approx(0.01 * weeks)


def test_backtest_does_not_see_future_values():
    history = pd.Series([3.0] * 8 + [12, 3.25])
    assert backtest(history, 2) == (1, 0.25, 0.25)


def test_forecast_starts_at_actual_price_and_ignores_old_data():
    series = pd.Series([100.0, 3, 3, 3, 3, 3, 3, 3, 3.12])
    assert estimate(series, 1) == pytest.approx(3.13)
    assert estimate(series, 4) == pytest.approx(3.16)


def test_forecast_limits():
    assert estimate(pd.Series([3] * 7), 1) is None
    assert estimate(pd.Series([3] * 7 + [float("nan")]), 1) is None
    assert estimate(pd.Series(range(8, 0, -1)), 4) is None
    assert backtest(pd.Series([3] * 8), 1) is None
    with pytest.raises(ValueError):
        estimate(pd.Series([3] * 8), 5)
