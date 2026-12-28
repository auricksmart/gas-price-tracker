import pytest
import requests
from streamlit.testing.v1 import AppTest

PAGES = {
    "dashboard": "Gas Price Tracker",
    "compare": "Compare areas",
    "fillups": "Fill-up log",
    "trip": "Trip cost",
    "targets": "Price alerts",
    "map": "Nearby stations",
}


@pytest.mark.parametrize("mode", ["sample", "api", "offline", "cached"])
def test_all_pages_load_and_share_a_single_refresh(mode, api, monkeypatch):
    if mode != "sample":
        monkeypatch.setenv("EIA_API_KEY", "test-only")
    if mode == "offline":
        api.side_effect = requests.ConnectionError("Do not display this URL.")

    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    if mode == "cached":
        api.side_effect = requests.Timeout()
        app.button[0].click().run()
        assert not app.exception and "saved EIA" in app.warning[0].value
        assert app.metric[0].value == "$3.050"

    for path, title in PAGES.items():
        app.switch_page(f"pages/{path}.py").run()
        assert not app.exception, path
        assert app.title[0].value == title
        if path not in {"fillups", "map"}:
            assert any("Sample data" in c.value for c in app.caption) == (mode in {"sample", "offline"})
            assert bool(app.warning) == (mode in {"offline", "cached"})
            assert all("URL" not in w.value for w in app.warning)

    assert api.call_count == {"sample": 0, "api": 1, "offline": 1, "cached": 2}[mode]
