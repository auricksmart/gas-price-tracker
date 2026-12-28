import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", encoding="utf-8-sig")


def api_key():
    return os.getenv("EIA_API_KEY", "").strip()


def db_path():
    return ROOT / os.getenv("GAS_TRACKER_DB", "gas_tracker.db")


def public_demo():
    return os.getenv("PUBLIC_DEMO", "").strip().lower() in ("true", "1", "yes")
