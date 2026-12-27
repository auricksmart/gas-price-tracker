"""Regenerate the fictional offline history with python -m tools.make_sample."""

import csv
from datetime import date, timedelta
from math import sin
from random import Random

from eia_client import AREAS
from settings import ROOT

# Invented differences from a common seasonal pattern, in dollars per gallon.
PREMIUM = {
    "NUS": 0, "R10": -0.04, "R1X": 0.08, "R1Y": 0.12, "R1Z": -0.19,
    "R20": -0.11, "R30": -0.34, "R40": -0.06, "R50": 0.81, "R5XCA": 0.52,
    "SCA": 1.15, "SCO": -0.04, "SFL": -0.07, "SMA": 0.05, "SMN": -0.12,
    "SNY": 0.17, "SOH": -0.18, "STX": -0.35, "SWA": 0.73,
}


def main():
    random = Random(842)
    last = date(2026, 12, 21)
    local = {code: random.uniform(-0.1, 0.5) for code in AREAS}
    drift = 0
    with (ROOT / "sample_data.csv").open("w", newline="", encoding="utf-8") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(["area", "week", "price"])
        for i in range(156):
            week = last - timedelta(weeks=155 - i)
            drift = 0.88 * drift + random.uniform(-0.075, 0.075)
            base = 3.36 + 0.26 * sin((i - 11) / 8.28) + drift
            for code in AREAS:
                local[code] = 0.8 * local[code] + random.uniform(-0.04, 0.04)
                price = base + PREMIUM.get(code, 0.25) + local[code]
                out.writerow([code, week.isoformat(), f"{price:.3f}"])


if __name__ == "__main__":
    main()
