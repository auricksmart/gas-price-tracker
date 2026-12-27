from datetime import date, timedelta

import pandas as pd
import pytest

from fuel_log import fill_cost, fill_history, overall_efficiency, remove_fill, save_fill

DAY = date(2025, 6, 1)


def test_first_fill_has_cost_but_no_mpg(db):
    assert overall_efficiency(fill_history(db)) == (None, None)
    save_fill(db, DAY, 10, 3.456, 1234)
    log = fill_history(db)
    assert log.cost.iloc[0] == 34.56
    assert pd.isna(log.mpg.iloc[0])
    assert overall_efficiency(log) == (None, None)
    assert fill_cost(1, 3.005) == 3.01


def test_partial_and_full_tank_intervals(db):
    save_fill(db, DAY, 5, 3.20, 800, False)
    save_fill(db, DAY, 12, 3.70, 1000)
    save_fill(db, DAY, 4, 3.00, 1120, False)
    save_fill(db, DAY, 6, 3.50, 1300)
    save_fill(db, DAY, 20, 4.00, 1700)
    save_fill(db, DAY, 3, 3.00, 1710, False)
    log = fill_history(db)
    assert log.mpg.dropna().tolist() == [30, 20]
    assert log.miles.dropna().tolist() == [300, 400]
    assert log.per_mile.dropna().tolist() == pytest.approx([0.11, 0.20])
    mpg, cost = overall_efficiency(log)
    assert mpg == pytest.approx(700 / 30)
    assert cost == pytest.approx(113 / 700)
    assert log.cost.sum() == pytest.approx(182.4)


def test_backfill_correction_and_delete_recalculate_intervals(db):
    save_fill(db, DAY, 10, 3.5, 1000)
    save_fill(db, DAY + timedelta(days=2), 10, 3.0, 1600)
    save_fill(db, DAY + timedelta(days=1), 9, 3.1, 1270)
    middle = int(fill_history(db).id.iloc[1])
    assert fill_history(db).mpg.dropna().tolist() == [30, 33]
    save_fill(db, DAY + timedelta(days=1), 10, 3.1, 1300, fill_id=middle)
    assert fill_history(db).mpg.dropna().tolist() == [30, 30]
    remove_fill(db, middle)
    assert fill_history(db).mpg.dropna().tolist() == [60]
    with pytest.raises(ValueError, match="removed"):
        save_fill(db, DAY + timedelta(days=1), 10, 3.1, 1300, fill_id=middle)


@pytest.mark.parametrize("day, gallons, price, odo", [
    (DAY, 1, 1, 1000), (DAY, 10, 3, -1), (DAY, 0, 3, 1100), (DAY, 1, None, 1100),
    (DAY, 1, float("nan"), 1100), (DAY, 10, 3, None), (DAY, 1, 2, 1100.1),
    (DAY - timedelta(days=1), 10, 3, 1200), (DAY + timedelta(days=1), 1, 3, 900),
    (date.today() + timedelta(days=1), 1, 1, 1500),
])
def test_invalid_or_conflicting_receipts_do_not_change_log(db, day, gallons, price, odo):
    save_fill(db, DAY, 10, 3, 1000)
    with pytest.raises(ValueError):
        save_fill(db, day, gallons, price, odo)
    assert len(fill_history(db)) == 1
