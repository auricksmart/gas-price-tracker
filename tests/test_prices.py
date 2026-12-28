from collections import Counter
from datetime import date, timedelta
from pathlib import Path
import runpy
import sqlite3
import ssl

import pytest
import requests

from database import save_prices, saved_prices
from eia_client import AREAS, URL, EiaError, Price, fetch_prices, parse_prices
from http_client import WindowsTrustAdapter
from prices import REFRESH_AFTER, RETRY_AFTER, live_prices, sample_prices


def test_dotenv_is_loaded_beside_settings_from_any_directory(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    settings = project / "settings.py"
    settings.write_bytes((Path(__file__).resolve().parents[1] / "settings.py").read_bytes())
    (project / ".env").write_text("EIA_API_KEY=test-only\n", encoding="utf-8-sig")
    (tmp_path / ".env").write_text("EIA_API_KEY=wrong-folder\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("EIA_API_KEY")
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED")
    assert runpy.run_path(str(settings))["api_key"]() == "test-only"


def test_system_trust_keeps_tls_verification_and_explicit_bundles():
    request = requests.Request("GET", URL).prepare()
    adapter = WindowsTrustAdapter()
    _, options = adapter.build_connection_pool_key_attributes(request, True)
    assert options["ssl_context"].check_hostname
    assert options["ssl_context"].verify_mode == ssl.CERT_REQUIRED
    _, options = adapter.build_connection_pool_key_attributes(request, "custom.pem")
    assert options["ca_certs"] == "custom.pem" and "ssl_context" not in options


def test_sample_covers_all_areas_without_gaps():
    rows = sample_prices()
    assert len(AREAS) == 29
    assert AREAS["R1Z"] == "Lower Atlantic"
    assert "North Carolina" not in AREAS.values()
    assert Counter(row.area for row in rows) == {a: 156 for a in AREAS}
    assert all(0 < row.price < 10 for row in rows)
    for area in AREAS:
        weeks = [date.fromisoformat(r.week) for r in rows if r.area == area]
        assert all(b - a == timedelta(weeks=1) for a, b in zip(weeks, weeks[1:]))


def test_query_and_response(api):
    rows = fetch_prices("test-only")
    assert len(rows) == 180
    assert rows[1].area == "R1Z"
    assert rows[1].price == 3.05
    assert api.call_args.args[0] == "https://api.eia.gov/v2/petroleum/pri/gnd/data/"
    params = api.call_args.kwargs["params"]
    assert params["frequency"] == "weekly"
    assert params["data[0]"] == "value"
    assert "EMM_EPMR_PTE_R1Z_DPG" in params["facets[series][]"]
    assert len(params["facets[series][]"]) == 29
    assert params["sort[0][column]"] == "period"
    assert params["api_key"] == "test-only"
    assert api.call_args.kwargs["timeout"]
    assert api.call_args.kwargs["allow_redirects"] is False


@pytest.mark.parametrize("status, message", [(401, "key"), (403, "key"), (429, "limit")])
def test_actionable_http_errors(api, status, message):
    api.return_value.status_code = status
    with pytest.raises(EiaError, match=message):
        fetch_prices("test-only")


@pytest.mark.parametrize("error, message", [
    (requests.Timeout, "too long"), (requests.ConnectionError, "internet"),
    (requests.exceptions.SSLError, "HTTPS"),
    (requests.HTTPError, "couldn't"),
])
def test_errors_cannot_leak_urls(api, error, message):
    api.side_effect = error("url?api_key=test-only")
    with pytest.raises(EiaError, match=message) as info:
        fetch_prices("test-only")
    assert "test-only" not in str(info.value)


@pytest.mark.parametrize("payload", [
    None, {}, {"error": "bad data"}, {"response": {"data": []}},
    {"response": {"data": [1]}}, {"response": {"total": "2", "data": [{}]}},
])
def test_bad_or_empty_responses(payload):
    with pytest.raises(EiaError):
        parse_prices(payload)


@pytest.mark.parametrize("change", [
    {"value": "nan"}, {"value": "-2"}, {"value": "inf"},
    {"units": "$/BBL"}, {"period": "not a date"},
])
def test_invalid_values_cannot_replace_good_records(api, change):
    api.return_value.json.return_value["response"]["data"][0].update(change)
    with pytest.raises(EiaError):
        fetch_prices("test-only")


def test_skip_unrelated_series_and_withheld_prices(api):
    data = api.return_value.json.return_value["response"]["data"]
    data[0]["value"] = None
    data[1]["series"] = "EMD_EPD2D_PTE_R1Z_DPG"
    assert len(fetch_prices("test-only")) == 178


def test_upsert_changes_only_one_area_week(db):
    first = Price("NUS", "2025-01-06", 3.10)
    second = Price("R1Z", "2025-01-06", 3.08)
    save_prices(db, [first, second], 100)
    update = first._replace(price=3.22)
    save_prices(db, [update, update], 200)
    assert saved_prices(db) == [update, second]
    with pytest.raises(sqlite3.IntegrityError):
        save_prices(db, [first, second._replace(price=-1)], 300)
    assert saved_prices(db) == [update, second]


def test_cache_expiry_failure_retry_and_manual_refresh(db, api, monkeypatch):
    now = 1000
    monkeypatch.setattr("prices.time", lambda: now)
    rows, warning = live_prices(db, "test-only")
    assert rows and not warning
    assert live_prices(db, "test-only") == (rows, None)
    api.assert_called_once()
    now += REFRESH_AFTER
    api.side_effect = requests.ConnectionError("secret")
    cached, error = live_prices(db, "test-only")
    assert cached == rows and "internet" in error
    assert live_prices(db, "test-only") == (cached, error)
    assert api.call_count == 2
    now += RETRY_AFTER
    api.side_effect = None
    assert live_prices(db, "test-only") == (rows, None)
    live_prices(db, "test-only", refresh=True)
    assert api.call_count == 4


def test_first_failure_never_fakes_a_live_price(db, api):
    api.return_value.status_code = 403
    prices, warning = live_prices(db, "test-only")
    assert not prices and "key" in warning
