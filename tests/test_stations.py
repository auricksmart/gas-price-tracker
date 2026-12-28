from unittest.mock import Mock

import pytest
import requests
import streamlit as st
from streamlit.testing.v1 import AppTest

from stations import OVERPASS, StationError, nearby_stations, zip_center


@pytest.fixture
def overpass(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {"elements": [
        {"type": "node", "id": 10, "lat": 35.780, "lon": -78.63,
         "tags": {"name": "Station A", "addr:housenumber": "4", "addr:street": "Test St"}},
        {"type": "way", "id": 12, "center": {"lat": 35.7728, "lon": -78.6324},
         "tags": {"brand": "Station B"}},
        {"type": "way", "id": 12, "center": {"lat": 35.7728, "lon": -78.6324},
         "tags": {"brand": "Station B"}},
        {"type": "node", "id": 13, "lat": 32.0, "lon": 100.0},
        {"type": "relation", "id": 14},
    ]}
    post = Mock(return_value=response)
    monkeypatch.setattr(requests.Session, "post", post)
    return post


@pytest.mark.parametrize("code", ["00000", "AB123", "9021", "123456", ""])
def test_zip_validation_is_local(code):
    with pytest.raises(StationError):
        zip_center(code)


def test_search_radius_formats_distance_and_removes_duplicates(overpass):
    city, lat, lon = zip_center("27601")
    assert city == "Raleigh, NC"
    assert zip_center("02108")[0] == "Boston, MA"
    stations = nearby_stations(lat, lon, 2)
    assert overpass.call_args.args[0] == OVERPASS
    query = overpass.call_args.kwargs["data"]["data"]
    assert 'nwr["amenity"="fuel"]' in query and "around:3219," in query
    assert [s["name"] for s in stations] == ["Station B", "Station A"]
    assert stations[1]["address"] == "4 Test St"
    assert 0.4 < stations[1]["miles"] < 0.7
    assert stations[0]["link"] == "https://www.openstreetmap.org/way/12"
    assert not any("price" in station for station in stations)


def test_empty_timeout_and_busy_service(overpass):
    overpass.return_value.json.return_value = {"elements": []}
    assert nearby_stations(35, -78, 1) == []
    overpass.return_value.json.return_value = {"remark": "timed out", "elements": []}
    with pytest.raises(StationError, match="incomplete"):
        nearby_stations(35, -78, 1)
    overpass.return_value.status_code = 429
    with pytest.raises(StationError, match="busy"):
        nearby_stations(35, -78, 1)
    overpass.side_effect = requests.Timeout
    with pytest.raises(StationError, match="timed out"):
        nearby_stations(35, -78, 1)


@pytest.mark.parametrize("key", ["", "test-only"])
def test_station_page_requires_a_click_and_caches_results(api, overpass, monkeypatch, key):
    # Streamlit's AppTest assigns the same test session ID to each instance.
    st.cache_data.clear()
    monkeypatch.setenv("EIA_API_KEY", key)
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.switch_page("pages/map.py").run()
    assert not app.exception and app.info
    overpass.assert_not_called()
    app.text_input[0].set_value("27601")
    app.button[0].click().run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 2
    assert app.get("deck_gl_json_chart")
    app.button[0].click().run()
    overpass.assert_called_once()


def test_demo_map_starts_offline_and_never_substitutes_a_different_zip(overpass):
    st.cache_data.clear()
    app = AppTest.from_file("../streamlit_app.py", default_timeout=30).run()
    app.switch_page("pages/map.py").run()
    assert not app.exception and len(app.dataframe[0].value) == 2
    assert any("Saved example" in c.value for c in app.caption)
    overpass.assert_not_called()
    overpass.return_value.status_code = 429
    app.button[0].click().run()
    assert app.warning and app.dataframe and not app.exception
    assert any("Saved example" in c.value for c in app.caption)
    app.text_input[0].set_value("02108")
    app.button[0].click().run()
    assert app.warning and not app.dataframe and not app.exception
    assert all("Saved example" not in c.value for c in app.caption)
    overpass.return_value.status_code = 200
    app.text_input[0].set_value("27601")
    app.button[0].click().run()
    assert not app.exception and not app.warning
    assert all("Saved example" not in c.value for c in app.caption)
    assert app.dataframe[0].value.iloc[0]["name"] == "Station B"
