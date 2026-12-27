from streamlit.testing.v1 import AppTest


def run_app():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    return app


def test_no_key_uses_labeled_sample():
    app = run_app()
    assert any("Sample data" in item.value for item in app.info)


def test_dashboard_uses_mock_eia_and_caches(api, monkeypatch):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    app = run_app()
    assert not app.warning
    assert all("Sample data" not in item.value for item in app.info)
    app.run()
    api.assert_called_once()


def test_bad_key_shows_an_action(monkeypatch, api):
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    api.return_value.status_code = 403
    app = run_app()
    assert "API key" in app.warning[0].value
    assert not app.exception
