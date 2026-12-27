import sqlite3

from eia_client import Price


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS prices (
            area TEXT NOT NULL,
            week TEXT NOT NULL,
            price REAL NOT NULL CHECK (price > 0),
            PRIMARY KEY (area, week)
        );

        CREATE TABLE IF NOT EXISTS fillups (
            id INTEGER PRIMARY KEY,
            day TEXT NOT NULL,
            gallons REAL NOT NULL CHECK (gallons > 0),
            price REAL NOT NULL CHECK (price > 0),
            odometer INTEGER NOT NULL UNIQUE CHECK (odometer >= 0),
            full INTEGER NOT NULL CHECK (full IN (0, 1))
        );

        CREATE TABLE IF NOT EXISTS alerts (
            area TEXT PRIMARY KEY,
            target REAL NOT NULL CHECK (target > 0),
            last_sent TEXT
        );

        CREATE TABLE IF NOT EXISTS refresh (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            checked_at REAL NOT NULL,
            error TEXT
        );
    """)
    return db


def save_prices(db, prices, checked_at):
    with db:
        db.executemany("""
            INSERT INTO prices (area, week, price) VALUES (?, ?, ?)
            ON CONFLICT (area, week) DO UPDATE SET price = excluded.price
        """, prices)
        db.execute("INSERT OR REPLACE INTO refresh VALUES (1, ?, NULL)", (checked_at,))


def saved_prices(db):
    rows = db.execute("SELECT area, week, price FROM prices ORDER BY week, area")
    return [Price(*row) for row in rows]
