from datetime import date, timedelta
import smtplib
from unittest.mock import Mock, call

import pytest
import requests

from alerts import MailError, matching_prices, remove_target, save_target, send_email, targets
from check_alerts import check, main
from database import save_prices, saved_prices
from eia_client import EiaError, Price

MATCHES = [(Price("R1Z", "2025-09-01", 3.125), 3.25)]


@pytest.fixture
def mail(monkeypatch):
    for name, value in {
        "SMTP_HOST": "mail.example.test", "SMTP_USER": "user@example.test",
        "SMTP_PASSWORD": "test-only", "ALERT_TO": "recipient@example.test",
    }.items():
        monkeypatch.setenv(name, value)
    server = Mock()
    smtp = Mock()
    smtp.return_value.__enter__ = Mock(return_value=server)
    smtp.return_value.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(smtplib, "SMTP", smtp)
    monkeypatch.setattr(smtplib, "SMTP_SSL", smtp)
    return smtp, server


def test_target_upsert_boundaries_and_removal(db):
    save_target(db, "NUS", 3.001)
    save_target(db, "NUS", 3.0)
    assert targets(db) == [("NUS", 3.0, None)]
    for price in (2.999, 3.0, 3.001):
        current = Price("NUS", "2026-01-12", price)
        result = matching_prices(targets(db), {"NUS": current})
        assert bool(result) == (price <= 3.0)
    remove_target(db, "NUS")
    assert not targets(db)
    for args in [("SNC", 3.0), ("NUS", -1), ("NUS", float("nan"))]:
        with pytest.raises(ValueError):
            save_target(db, *args)


def test_one_message_for_two_matches_and_no_repeat(db, api, mail):
    smtp, server = mail
    save_target(db, "NUS", 3.30)
    save_target(db, "R1Z", 3.25)
    save_target(db, "R30", 2.94)
    assert "2 new matches" in check(db, "test-only")
    assert len(saved_prices(db)) == 180
    message = server.send_message.call_args.args[0]
    assert message["To"] == "recipient@example.test"
    assert "Lower Atlantic" in message.get_content() and "United States" in message.get_content()
    assert "Gulf Coast" not in message.get_content()
    assert "test-only" not in str(message)
    assert server.method_calls[0][0] == "starttls"
    assert server.method_calls[1] == call.login("user@example.test", "test-only")
    save_target(db, "NUS", 4.10)
    assert "0 new matches" in check(db, "test-only")
    assert api.call_count == 2
    smtp.assert_called_once()
    server.send_message.assert_called_once()


def test_next_survey_qualifies_again():
    price, target = MATCHES[0]
    saved = [("R1Z", target, price.week)]
    assert not matching_prices(saved, {"R1Z": price})
    assert matching_prices(saved, {"R1Z": price._replace(week="2025-09-08")})
    assert not matching_prices(saved, {"R1Z": price._replace(week="2025-08-25")})


def test_smtp_ssl_never_uses_plaintext_login(monkeypatch, mail):
    smtp, server = mail
    monkeypatch.setenv("SMTP_PORT", "465")
    monkeypatch.setattr(smtplib, "SMTP", None)
    send_email(MATCHES)
    assert smtp.call_args.args[1] == 465
    assert smtp.call_args.kwargs["context"].check_hostname
    server.starttls.assert_not_called()
    server.send_message.assert_called_once()


def test_mail_failure_is_retryable_and_safe(db, api, mail, monkeypatch, capsys):
    _, server = mail
    monkeypatch.setenv("EIA_API_KEY", "test-only")
    save_target(db, "R1Z", 3.05)
    server.login.side_effect = smtplib.SMTPAuthenticationError(535, b"test-only")
    assert main([]) == 1
    output = capsys.readouterr().out
    assert "rejected" in output and "test-only" not in output
    assert targets(db)[0][-1] is None
    server.login.side_effect = None
    assert main([]) == 0
    assert targets(db)[0][-1] is not None
    server.send_message.assert_called_once()


def test_connection_failure_and_bad_config(mail, monkeypatch):
    smtp, _ = mail
    smtp.side_effect = OSError("test-only")
    with pytest.raises(MailError, match="TLS") as exc:
        send_email(MATCHES)
    assert "test-only" not in str(exc.value)
    monkeypatch.setenv("SMTP_PORT", "not-a-port")
    with pytest.raises(MailError, match="SMTP_PORT"):
        send_email(MATCHES)
    monkeypatch.delenv("SMTP_PASSWORD")
    with pytest.raises(MailError, match="SMTP_PASSWORD"):
        send_email(MATCHES)


def test_no_alerts_no_fetch_and_public_demo_disabled(db, api, monkeypatch):
    assert "No targets" in check(db, "test-only")
    save_target(db, "R1Z", 4)
    monkeypatch.setenv("PUBLIC_DEMO", "true")
    assert main([]) == 2
    api.assert_not_called()


def test_preview_is_read_only_and_never_contacts_smtp(db, api):
    save_target(db, "R1Z", 4)
    assert "Sample data" in check(db, "", dry_run=True)
    api.assert_not_called()
    assert "Lower Atlantic" in check(db, "test-only", dry_run=True)
    assert not saved_prices(db)
    assert targets(db) == [("R1Z", 4, None)]
    with pytest.raises(EiaError, match="EIA_API_KEY"):
        check(db, "")


def test_unavailable_stale_and_partial_reports_cannot_send(db, api):
    save_target(db, "R1Z", 4)
    save_prices(db, [Price("R1Z", date.today().isoformat(), 2.9)], 1)
    api.side_effect = requests.Timeout()
    with pytest.raises(EiaError, match="too long"):
        check(db, "test-only")
    api.side_effect = None
    payload = api.return_value.json.return_value["response"]
    payload["data"][1]["value"] = None
    assert "1 missing" in check(db, "test-only")
    for row in payload["data"]:
        row["period"] = (date.today() - timedelta(weeks=3)).isoformat()
    with pytest.raises(EiaError, match="out of date"):
        check(db, "test-only")
    assert targets(db)[0][-1] is None
