import csv
from time import time

from database import save_prices, saved_prices
from eia_client import EiaError, Price, fetch_prices
from settings import ROOT

REFRESH_AFTER = 6 * 60 * 60
RETRY_AFTER = 15 * 60


def sample_prices():
    with (ROOT / "sample_data.csv").open(encoding="utf-8", newline="") as file:
        return [Price(r["area"], r["week"], float(r["price"])) for r in csv.DictReader(file)]


def live_prices(db, key, *, refresh=False):
    """Return the last usable history and any problem with the latest refresh."""
    now = time()
    last = db.execute("SELECT checked_at, error FROM refresh WHERE id = 1").fetchone()
    if last and not refresh:
        checked_at, error = last
        wait = RETRY_AFTER if error else REFRESH_AFTER
        if 0 <= now - checked_at < wait:
            return saved_prices(db), error
    try:
        prices = fetch_prices(key)
    except EiaError as exc:
        with db:
            db.execute("INSERT OR REPLACE INTO refresh VALUES (1, ?, ?)", (now, str(exc)))
        return saved_prices(db), str(exc)

    save_prices(db, prices, now)
    return saved_prices(db), None
