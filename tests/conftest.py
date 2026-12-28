from contextlib import closing
from datetime import date, timedelta
import smtplib
from unittest.mock import Mock

import pytest
import requests

from database import connect
from eia_client import SERIES


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    def unexpected_request(*args, **kwargs):
        pytest.fail("A test attempted a network request. Mock it first.")

    monkeypatch.setattr(requests.Session, "request", unexpected_request)
    monkeypatch.setattr(smtplib, "SMTP", unexpected_request)
    monkeypatch.setattr(smtplib, "SMTP_SSL", unexpected_request)
    monkeypatch.setenv("GAS_TRACKER_DB", str(tmp_path / "test.db"))
    # Isolate page-only test runs even if a developer has a real .env.
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("SMTP_PORT", "587")
    for name in ("EIA_API_KEY", "PUBLIC_DEMO", "SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "ALERT_TO"):
        monkeypatch.setenv(name, "")


@pytest.fixture
def db(tmp_path):
    with closing(connect(tmp_path / "test.db")) as connection:
        yield connection


@pytest.fixture
def api(monkeypatch):
    """Fake three EIA series ending on the most recent Monday."""
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    rows = [
        {
            "period": (monday - timedelta(weeks=offset)).isoformat(),
            "duoarea": area, "series": SERIES[area], "units": "$/GAL",
            "value": f"{price - offset * 0.005:.3f}",
        }
        for offset in range(60)
        for area, price in [("NUS", 3.30), ("R1Z", 3.05), ("R30", 2.95)]
    ]
    reply = Mock(status_code=200)
    reply.json.return_value = {
        "response": {"frequency": "weekly", "total": str(len(rows)), "data": rows}
    }
    get = Mock(return_value=reply)
    monkeypatch.setattr(requests.Session, "get", get)
    return get
