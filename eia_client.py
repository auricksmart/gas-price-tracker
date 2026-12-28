from datetime import date, timedelta
from math import isfinite
import ssl
import sys
from typing import NamedTuple

import requests

URL = "https://api.eia.gov/v2/petroleum/pri/gnd/data/"

# The codes come from the history links in EIA's regular, all-formulations table.
AREAS = {
    "NUS": "United States",
    "R10": "East Coast",
    "R1X": "New England",
    "R1Y": "Central Atlantic",
    "R1Z": "Lower Atlantic",
    "R20": "Midwest",
    "R30": "Gulf Coast",
    "R40": "Rocky Mountain",
    "R50": "West Coast",
    "R5XCA": "West Coast except California",
    "SCA": "California",
    "SCO": "Colorado",
    "SFL": "Florida",
    "SMA": "Massachusetts",
    "SMN": "Minnesota",
    "SNY": "New York",
    "SOH": "Ohio",
    "STX": "Texas",
    "SWA": "Washington",
    "YBOS": "Boston",
    "YORD": "Chicago",
    "YCLE": "Cleveland",
    "YDEN": "Denver",
    "Y44HO": "Houston",
    "Y05LA": "Los Angeles",
    "YMIA": "Miami",
    "Y35NY": "New York City",
    "Y05SF": "San Francisco",
    "Y48SE": "Seattle",
}
SERIES = {code: f"EMM_EPMR_PTE_{code}_DPG" for code in AREAS}


class Price(NamedTuple):
    area: str
    week: str
    price: float


class EiaError(Exception):
    """A message safe to show without exposing the request URL or API key."""


class _WindowsTrustAdapter(requests.adapters.HTTPAdapter):
    """Include Windows' trusted CAs for EIA while respecting explicit CA bundles."""

    def build_connection_pool_key_attributes(self, request, verify, cert=None):
        host, options = super().build_connection_pool_key_attributes(request, verify, cert)
        if verify is True:
            options["ssl_context"] = ssl.create_default_context()
        return host, options


def parse_prices(payload):
    try:
        response = payload["response"]
        rows = response["data"]
        if response.get("frequency", "weekly") != "weekly" or not isinstance(rows, list):
            raise ValueError
        if int(response.get("total", len(rows))) > len(rows):
            raise EiaError("EIA returned only part of the requested history. Try again later.")
        prices = []
        for row in rows:
            area = row["duoarea"]
            if area not in AREAS or row["series"] != SERIES[area]:
                continue
            if row["value"] in (None, "", "NA", "W"):
                continue
            week = date.fromisoformat(row["period"])
            price = float(row["value"])
            if row["units"] != "$/GAL" or not isfinite(price) or price <= 0:
                raise ValueError
            prices.append(Price(area, week.isoformat(), price))
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        raise EiaError("EIA sent an unexpected price format. Try refreshing later.") from None
    if not prices:
        raise EiaError("EIA returned no usable regular gasoline prices. Try again later.")
    return prices


def fetch_prices(key):
    if not key:
        raise EiaError("Set EIA_API_KEY in .env to fetch live prices.")
    today = date.today()
    # At most 157 weeks x 29 areas fits under EIA's 5,000-row JSON limit.
    params = {
        "api_key": key,
        "frequency": "weekly",
        "data[0]": "value",
        "facets[series][]": list(SERIES.values()),
        "start": (today - timedelta(weeks=156)).isoformat(),
        "end": today.isoformat(),
        "sort[0][column]": "period",
        "sort[0][direction]": "desc",
        "offset": 0,
        "length": 5000,
    }
    try:
        with requests.Session() as session:
            if sys.platform == "win32":
                session.mount(URL, _WindowsTrustAdapter())
            reply = session.get(URL, params=params, timeout=(4, 15), allow_redirects=False)
        if reply.status_code in (401, 403):
            raise EiaError(
                f"EIA rejected the API key (HTTP {reply.status_code}). "
                "Check EIA_API_KEY in .env and restart Streamlit."
            )
        if reply.status_code == 429:
            raise EiaError("EIA's request limit was reached (HTTP 429). Wait a few minutes and retry.")
        reply.raise_for_status()
        return parse_prices(reply.json())
    except requests.Timeout:
        raise EiaError("EIA took too long to respond. Try refreshing in a few minutes.") from None
    except (requests.exceptions.SSLError, ssl.SSLError):
        raise EiaError("Could not verify EIA's HTTPS connection. Check your trusted certificates.") from None
    except requests.ConnectionError:
        raise EiaError("Can't reach EIA. Check your internet connection and try again.") from None
    except (requests.RequestException, ValueError):
        raise EiaError("EIA couldn't provide prices right now. Try refreshing later.") from None
