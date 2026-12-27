import csv
from datetime import date
from io import StringIO

from analysis import area_history, comparison, price_frame
from exports import fillups_csv, prices_csv
from fuel_log import fill_history, save_fill
from prices import sample_prices


def read_rows(content):
    return list(csv.DictReader(StringIO(content.decode("utf-8-sig"))))


def test_single_area_export_respects_filter_and_labels_samples():
    frame = price_frame(sample_prices())
    history = area_history(frame, "R1Z").tail(13).to_frame("R1Z")
    rows = read_rows(prices_csv(history, sample=True))
    assert len(rows) == 13
    assert rows[-1] == {
        "week": "2026-12-21", "area_code": "R1Z", "area": "Lower Atlantic",
        "usd_per_gallon": "2.800", "source": "Fictional sample",
    }


def test_comparison_export_omits_missing_reports():
    frame = price_frame([
        ("NUS", "2026-04-06", 3.333), ("R1Z", "2026-04-06", 3.012),
        ("NUS", "2026-04-13", 3.2),
    ])
    rows = read_rows(prices_csv(comparison(frame, ["R1Z", "NUS"]), sample=False))
    assert [row["area_code"] for row in rows] == ["NUS", "R1Z", "NUS"]
    assert rows[0]["source"] == "U.S. EIA"


def test_fillup_export_preserves_unknown_intervals_as_blanks(db):
    save_fill(db, date(2025, 1, 1), 10, 3.29, 500)
    first = read_rows(fillups_csv(fill_history(db)))[0]
    assert first["cost_usd"] == "32.90"
    assert first["usd_per_mile"] == first["mpg"] == first["interval_miles"] == ""
    assert "id" not in first
    save_fill(db, date(2025, 1, 8), 10, 3, 800)
    second = read_rows(fillups_csv(fill_history(db)))[1]
    assert second["mpg"] == "30.000"
    assert second["usd_per_mile"] == "0.100"
    assert second["interval_miles"] == "300"
