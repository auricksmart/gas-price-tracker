from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite

import pandas as pd


def save_fill(db, day, gallons, price, odometer, full=True, fill_id=None):
    if day is None or day > date.today():
        raise ValueError("Choose a fill-up date on or before today.")
    if any(n is None or not isfinite(n) or n <= 0 for n in (gallons, price)):
        raise ValueError("Enter a positive number of gallons and price per gallon.")
    if not isinstance(odometer, int) or odometer < 0:
        raise ValueError("Enter the odometer reading in whole miles.")

    values = day.isoformat(), gallons, price, odometer, int(full)
    with db:
        # Check both neighbors even when entering an older receipt.
        db.execute("BEGIN IMMEDIATE")
        conflict = db.execute("""
            SELECT 1 FROM fillups WHERE id != ? AND (
                odometer = ? OR (day < ? AND odometer > ?) OR (day > ? AND odometer < ?)
            )
        """, (fill_id or 0, odometer, day.isoformat(), odometer, day.isoformat(), odometer)).fetchone()
        if conflict:
            raise ValueError("Odometer readings must be unique and increase with the date.")
        if fill_id is None:
            db.execute("""
                INSERT INTO fillups (day, gallons, price, odometer, full) VALUES (?, ?, ?, ?, ?)
            """, values)
        else:
            changed = db.execute("""
                UPDATE fillups SET day=?, gallons=?, price=?, odometer=?, full=? WHERE id=?
            """, (*values, fill_id))
            if not changed.rowcount:
                raise ValueError("This entry was removed. Reload the log to see the latest entries.")


def remove_fill(db, fill_id):
    with db:
        db.execute("DELETE FROM fillups WHERE id=?", (fill_id,))


def fill_cost(gallons, price):
    amount = Decimal(str(gallons)) * Decimal(str(price))
    return float(amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def fill_history(db):
    rows = db.execute("SELECT id, day, gallons, price, odometer, full FROM fillups ORDER BY odometer")
    entries = []
    last_full = None
    fuel = spent = 0
    for fill_id, day, gallons, price, odo, full in rows:
        cost = fill_cost(gallons, price)
        fuel += gallons
        spent += cost
        miles = mpg = per_mile = None
        # Partial stops count toward the next full-to-full interval.
        if full:
            if last_full is not None:
                miles = odo - last_full
                mpg = miles / fuel
                per_mile = spent / miles
            last_full = odo
            fuel = spent = 0
        entries.append({
            "id": fill_id, "day": date.fromisoformat(day), "gallons": gallons,
            "price": price, "odometer": odo, "full": bool(full), "cost": cost,
            "miles": miles, "mpg": mpg, "per_mile": per_mile,
        })
    return pd.DataFrame(entries)


def overall_efficiency(log):
    if log.empty:
        return None, None
    full = log.loc[log.full, "odometer"]
    if len(full) < 2:
        return None, None
    first, last = full.iloc[0], full.iloc[-1]
    complete = log[(log.odometer > first) & (log.odometer <= last)]
    miles = last - first
    return miles / complete.gallons.sum(), complete.cost.sum() / miles
