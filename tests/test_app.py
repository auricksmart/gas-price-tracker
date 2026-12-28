from datetime import date, timedelta

import pytest
from streamlit.testing.v1 import AppTest


def run_app():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    return app


def test_no_key_uses_labeled_sample():
    app = run_app()
    assert any("Sample data" in c.value and "Missing EIA_API_KEY" in c.value
               and ".env" in c.value for c in app.caption)


def test_dashboard_uses_mock_eia_and_caches(api, monkeypatch):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    app = run_app()
    assert not app.warning
    assert all("Sample data" not in item.value for item in app.caption)
    app.run()
    api.assert_called_once()
    next(button for button in app.button if button.label == "Refresh data").click().run()
    assert not app.exception and api.call_count == 2


@pytest.mark.parametrize("status, reason", [(401, "rejected"), (403, "rejected"), (429, "limit")])
def test_failed_first_request_labels_samples_and_explains_why(monkeypatch, api, status, reason):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    api.return_value.status_code = status
    app = run_app()
    warning = app.warning[0].value
    assert reason in warning and str(status) in warning and "sample data" in warning
    assert "test-only" not in warning
    assert any("Sample data" in c.value for c in app.caption)
    assert app.metric[0].value == "$2.800"
    api.return_value.status_code = 200
    next(button for button in app.button if button.label == "Refresh data").click().run()
    assert not app.exception and not app.warning
    assert app.metric[0].value == "$3.050"
    assert any("[EIA]" in c.value for c in app.caption)


def test_fresh_session_retries_cached_failure_in_public_demo(monkeypatch, api):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    monkeypatch.setenv("PUBLIC_DEMO", "true")
    api.return_value.status_code = 403
    assert run_app().warning
    api.return_value.status_code = 200
    app = run_app()
    assert not app.warning and api.call_count == 2
    assert app.metric[0].value == "$3.050"


def test_dashboard_area_and_time_filters():
    app = run_app()
    assert app.metric[0].value == "$2.800"
    assert app.metric[1].value == "-1.9¢"
    assert len(app.dataframe[0].value) == 52
    app.selectbox[0].select("NUS").run()
    assert app.metric[0].value != "$2.800"
    app.segmented_control(key="price_range").set_value("13 weeks").run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 13


def test_api_dashboard_math(api, monkeypatch):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    app = run_app()
    assert app.metric[0].value == "$3.050"
    assert app.metric[1].value == "+0.5¢"
    assert len(app.metric) >= 4


def test_custom_range_can_be_incomplete_or_empty():
    app = run_app()
    app.segmented_control(key="price_range").set_value("Custom").run()
    start = date(2026, 11, 3)
    app.date_input[0].set_value((start,)).run()
    assert not app.exception and "end date" in app.info[0].value
    app.date_input[0].set_value((start, date(2026, 11, 5))).run()
    assert not app.exception and "no survey" in app.info[0].value
    app.date_input[0].set_value((start, date(2026, 11, 25))).run()
    assert len(app.dataframe[0].value) == 3
    assert app.metric[0].value == "$2.800"


def test_single_report_still_displays_a_price(api, monkeypatch):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    payload = api.return_value.json.return_value["response"]
    payload.update(total="1", data=payload["data"][:1])
    app = run_app()
    assert app.metric[0].value == "$3.300"
    assert all(m.value == "—" for m in list(app.metric)[1:4])


def test_comparison_and_empty_selection():
    app = run_app().switch_page("pages/compare.py").run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 3
    app.multiselect[0].set_value(["NUS"]).run()
    assert "at least two" in app.info[0].value
    app.multiselect[0].set_value(["SCA", "STX"]).run()
    assert not app.exception
    assert set(app.dataframe[0].value.Area) == {"California", "Texas"}


def test_comparison_in_api_mode(api, monkeypatch):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    app = run_app().switch_page("pages/compare.py").run()
    assert not app.exception
    assert app.dataframe[0].value.iloc[0]["Area"] == "Gulf Coast"
    api.assert_called_once()


def test_signal_uses_latest_week_even_on_a_short_chart():
    app = run_app()
    app.segmented_control(key="price_range").set_value("13 weeks").run()
    assert any("Good time to fill up" in item.value for item in app.subheader)
    assert any("4-week average" in item.value for item in app.markdown)


def test_old_api_data_does_not_offer_advice(api, monkeypatch):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    for row in api.return_value.json.return_value["response"]["data"]:
        row["period"] = (date.fromisoformat(row["period"]) - timedelta(weeks=4)).isoformat()
    app = run_app()
    assert any("out of date" in item.value for item in app.warning)
    assert all("Good time" not in item.value for item in app.subheader)


def test_four_week_forecast_in_api_mode(api, monkeypatch):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    app = run_app()
    app.segmented_control(key="ahead").set_value(4).run()
    assert not app.exception
    assert any("$3.070/gal" in m.value for m in app.markdown)
    assert any("26 past forecasts" in m.value for m in app.markdown)


def enter_receipt(app, gallons, price, odometer):
    app.number_input[0].set_value(gallons)
    app.number_input[1].set_value(price)
    app.number_input[2].set_value(odometer)
    app.button[0].click().run()
    assert not app.exception


def test_two_fillups_and_an_edit():
    app = run_app().switch_page("pages/fillups.py").run()
    assert not app.exception and not app.dataframe
    enter_receipt(app, 12.0, 3.0, 1000)
    assert app.metric[0].value == "$36.00"
    assert app.metric[1].value == "—"
    enter_receipt(app, 10.0, 3.3, 1300)
    assert app.metric[1].value == "30.0"
    assert app.metric[2].value == "$0.110"
    app.segmented_control[0].set_value("MPG").run()
    app.selectbox[0].select(2).run()
    assert not app.exception
    app.number_input[-1].set_value(1330)
    app.button[1].click().run()
    assert not app.exception and app.metric[1].value == "33.0"


def test_demo_records_are_private_to_each_visitor(monkeypatch):
    monkeypatch.setenv("PUBLIC_DEMO", "true")
    alice = run_app().switch_page("pages/fillups.py").run()
    enter_receipt(alice, 10.0, 2.5, 500)
    bob = run_app().switch_page("pages/fillups.py").run()
    assert not bob.exception and not bob.dataframe
    assert alice.metric[0].value == "$25.00"
    assert alice.session_state.private_dir.name != bob.session_state.private_dir.name


def test_trip_return_split_and_price_override():
    app = run_app().switch_page("pages/trip.py").run()
    assert not app.exception
    assert app.metric[0].value == "$12.00"
    app.number_input[0].set_value(150.0)
    app.number_input[1].set_value(30.0)
    app.number_input[2].set_value(4)
    app.toggle[-1].set_value(True).run()
    assert app.metric[0].value == "$28.00"
    assert app.metric[2].value == "$7.00"
    app.toggle[0].set_value(True).run()
    app.number_input[0].set_value(3.20).run()
    assert app.metric[0].value == "$32.00"


def test_trip_can_use_logged_mpg_in_api_mode(api, monkeypatch):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    app = run_app().switch_page("pages/fillups.py").run()
    enter_receipt(app, 10.0, 3.0, 100)
    enter_receipt(app, 10.0, 3.0, 400)
    app.switch_page("pages/trip.py").run()
    app.toggle[1].set_value(True).run()
    assert not app.exception
    assert app.metric[0].value == "$12.20"
    assert app.metric[1].value == "4.00"


def test_trip_works_without_saved_prices(api, monkeypatch):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    api.return_value.status_code = 429
    app = run_app().switch_page("pages/trip.py").run()
    assert not app.exception
    assert not app.metric
    app.number_input[0].set_value(3.50).run()
    assert app.metric[0].value == "$15.00"


def test_add_update_and_remove_alert_without_mail():
    app = run_app().switch_page("pages/targets.py").run()
    assert not app.exception and not app.dataframe
    app.number_input[0].set_value(3.100)
    app.button[0].click().run()
    assert not app.exception
    assert app.dataframe[0].value.iloc[0].Status == "At target"
    app.number_input[0].set_value(2.700)
    app.button[0].click().run()
    assert len(app.dataframe[0].value) == 1
    assert app.dataframe[0].value.iloc[0].Status == "Above target"
    app.button[1].click().run()
    assert not app.exception and not app.dataframe


def test_alerts_page_displays_mock_price(monkeypatch, api):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    app = run_app().switch_page("pages/targets.py").run()
    assert not app.exception
    assert any("$3.050/gal" in line.value for line in app.caption)


def test_downloads_appear_only_with_records():
    app = run_app()
    assert app.download_button[0].label == "Download prices CSV"
    app.switch_page("pages/compare.py").run()
    assert app.download_button[0].label == "Download prices CSV"
    app.switch_page("pages/fillups.py").run()
    assert not app.download_button
    enter_receipt(app, 10.6, 3.5, 250)
    assert app.download_button[0].label == "Download fill-ups CSV"
