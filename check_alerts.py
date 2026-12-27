import argparse
from contextlib import closing
from datetime import date
import sqlite3
from time import time

from alerts import MailError, alert_text, matching_prices, send_email, targets
from analysis import is_stale
from database import connect, save_prices
from eia_client import EiaError, fetch_prices
from prices import sample_prices
from settings import api_key, db_path, public_demo


def check(db, key, dry_run=False):
    if not targets(db):
        return "No targets saved. Add one on the Price alerts page."

    sample = dry_run and not key
    rows = sample_prices() if sample else fetch_prices(key)
    week = max(row.week for row in rows)
    if not sample and is_stale(date.fromisoformat(week)):
        raise EiaError("The newest EIA report is out of date. No email sent.")
    latest = {row.area: row for row in rows if row.week == week}
    if not sample and not dry_run:
        save_prices(db, rows, time())

    with db:
        # Serialize scheduled checks so overlapping runs cannot both claim the same week.
        if not dry_run:
            db.execute("BEGIN IMMEDIATE")
        saved = targets(db)
        matches = matching_prices(saved, latest)
        missing = sum(area not in latest for area, _, _ in saved)
        summary = f"{week} | {len(matches)} new matches | {missing} missing area reports"
        if dry_run:
            source = "Sample data" if sample else "EIA"
            preview = alert_text(matches, sample) if matches else "No matching targets."
            return f"Dry run ({source}) | {summary}\n{preview}\nNo email sent."
        if matches:
            send_email(matches)
            db.executemany("UPDATE alerts SET last_sent=? WHERE area=?",
                           [(row.week, row.area) for row, _ in matches])
            return summary + " | One email sent."
    return summary + " | No email needed."


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check saved area prices against your targets.")
    parser.add_argument("--dry-run", action="store_true", help="Preview matches without sending email.")
    args = parser.parse_args(argv)
    if public_demo():
        print("Scheduled alerts are disabled in public demo mode. Use a local database.")
        return 2
    try:
        with closing(connect(db_path())) as db:
            print(check(db, api_key(), args.dry_run))
    except (EiaError, MailError) as exc:
        print(exc)
        return 1
    except sqlite3.Error:
        print("Could not update the local database. Check that it is writable and try again.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
