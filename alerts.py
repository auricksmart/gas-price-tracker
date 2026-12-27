from email.message import EmailMessage
from math import isfinite
import os
import smtplib
import ssl

from eia_client import AREAS


class MailError(Exception):
    """An alert configuration or delivery problem."""


def save_target(db, area, target):
    if area not in AREAS or not isfinite(target) or target <= 0:
        raise ValueError("Choose a supported area and a positive target price.")
    with db:
        db.execute("""
            INSERT INTO alerts (area, target) VALUES (?, ?)
            ON CONFLICT (area) DO UPDATE SET target = excluded.target
        """, (area, target))


def targets(db):
    return db.execute("SELECT area, target, last_sent FROM alerts ORDER BY area").fetchall()


def remove_target(db, area):
    with db:
        db.execute("DELETE FROM alerts WHERE area = ?", (area,))


def matching_prices(saved, latest):
    matches = []
    for area, target, sent in saved:
        row = latest.get(area)
        if row and row.price <= target and (not sent or row.week > sent):
            matches.append((row, target))
    return matches


def alert_text(matches, sample=False):
    lines = ["Regular gasoline reached your target.", ""]
    for row, target in matches:
        lines.append(
            f"{AREAS[row.area]} | {row.week} | ${row.price:.3f}/gal "
            f"(target ${target:.3f}/gal)"
        )
    source = "Fictional sample prices." if sample else "U.S. EIA weekly area averages."
    lines.extend(["", f"{source} Local pump prices may differ."])
    return "\n".join(lines)


def send_email(matches):
    host = os.getenv("SMTP_HOST", "").strip()
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    recipient = os.getenv("ALERT_TO", "").strip()
    if not all((host, user, password, recipient)) or host == "smtp.example.com":
        raise MailError("Set SMTP_HOST, SMTP_USER, SMTP_PASSWORD and ALERT_TO in .env.")
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise MailError("SMTP_PORT must be a valid port number in .env.") from None

    try:
        message = EmailMessage()
        message["Subject"] = "Gas Price Tracker | Target reached"
        message["From"] = user
        message["To"] = recipient
        message.set_content(alert_text(matches))
        context = ssl.create_default_context()
        if port == 465:
            server = smtplib.SMTP_SSL(host, port, timeout=15, context=context)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
        with server as connection:
            if port != 465:
                connection.starttls(context=context)
            connection.login(user, password)
            connection.send_message(message)
    except smtplib.SMTPAuthenticationError:
        raise MailError("The mail server rejected the login. Check your SMTP settings.") from None
    except (OSError, ValueError):
        raise MailError("Email could not be sent. Check the mail server and TLS settings.") from None
