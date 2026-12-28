from pathlib import Path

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


def test_public_entry_point_ignores_credentials_and_separates_visitors(api, monkeypatch, tmp_path):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    monkeypatch.setenv("PUBLIC_DEMO", "false")
    demo = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")
    visitor = AppTest.from_file(demo, default_timeout=30).run()
    assert not visitor.exception
    assert any("Sample data" in c.value for c in visitor.caption)
    assert not any("EIA_API_KEY" in c.value for c in visitor.caption)
    visitor.switch_page("pages/fillups.py").run()
    next(b for b in visitor.button if b.label == "Try example receipts").click().run()
    assert not visitor.exception
    assert [m.value for m in visitor.metric] == ["$65.00", "30.0", "$0.110"]
    assert len(visitor.dataframe[0].value) == 3
    assert all(b.label != "Try example receipts" for b in visitor.button)
    visitor.switch_page("pages/trip.py").run()
    visitor.toggle[1].set_value(True).run()
    assert visitor.metric[1].value == "4.00"
    visitor.switch_page("pages/targets.py").run()
    assert any("Email is disabled" in i.value for i in visitor.info)
    visitor.button[0].click().run()
    assert len(visitor.dataframe[0].value) == 1

    other = AppTest.from_file(demo, default_timeout=30).run()
    for page in PAGES:
        other.switch_page(f"pages/{page}.py").run()
        assert not other.exception
        if page in {"targets", "fillups"}:
            assert not other.dataframe
    assert visitor.session_state.private_dir.name != other.session_state.private_dir.name
    assert not (tmp_path / "test.db").exists()
    api.assert_not_called()
