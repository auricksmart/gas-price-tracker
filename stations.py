import json
from pathlib import Path

import requests
import zipcodes

from http_client import session_for

OVERPASS = "https://overpass.private.coffee/api/interpreter"


class StationError(Exception):
    pass


def zip_center(code):
    code = code.strip()
    if len(code) != 5 or not code.isascii() or not code.isdigit():
        raise StationError("Enter a five-digit U.S. ZIP code.")
    matches = zipcodes.matching(code)
    if not matches or not matches[0].get("lat") or not matches[0].get("long"):
        raise StationError("No coordinates for that ZIP code. Try a nearby ZIP.")
    place = matches[0]
    return f"{place['city']}, {place['state']}", float(place["lat"]), float(place["long"])


def raleigh_example():
    """Return the saved stations within a mile of the center of ZIP code 27601."""
    data = Path(__file__).resolve().parent / "data" / "raleigh_stations.json"
    _, lat, lon = zip_center("27601")
    return station_rows(json.loads(data.read_text(encoding="utf-8")), lat, lon, 1)


def nearby_stations(lat, lon, miles):
    meters = round(miles * 1609.344)
    query = (
        '[out:json][timeout:15];nwr["amenity"="fuel"]'
        f'(around:{meters},{lat:.5f},{lon:.5f});out center;'
    )
    try:
        with session_for(OVERPASS) as session:
            response = session.post(
                OVERPASS, data={"data": query}, timeout=(4, 22), allow_redirects=False,
                headers={"User-Agent": "GasPriceTracker/1.0 (https://github.com/auricksmart/gas-price-tracker)"},
            )
        if response.status_code in (429, 504):
            raise StationError("The map service is busy. Try a smaller radius or wait a few minutes.")
        response.raise_for_status()
        payload = response.json()
        if payload.get("remark") or not isinstance(payload.get("elements"), list):
            raise StationError("The map service returned incomplete results. Please try again later.")
        return station_rows(payload["elements"], lat, lon, miles)
    except requests.Timeout:
        raise StationError("The station search timed out. Try a smaller radius.") from None
    except requests.RequestException:
        raise StationError("Can't reach the station service. Check your connection and try again.") from None
    except (AttributeError, TypeError, ValueError, KeyError):
        raise StationError("The station service sent unreadable data. Try again later.") from None


def station_rows(elements, lat, lon, miles):
    locations = {}
    for item in elements:
        kind = item["type"]
        if kind not in ("node", "way", "relation"):
            continue
        tags = item.get("tags", {})
        point = item.get("center", item)
        if "lat" not in point or "lon" not in point:
            continue
        y, x = float(point["lat"]), float(point["lon"])
        if not (-90 <= y <= 90 and -180 <= x <= 180):
            continue
        distance = zipcodes.haversine(lon, lat, x, y)
        if distance > miles:
            continue
        link = f"https://www.openstreetmap.org/{kind}/{int(item['id'])}"
        locations[link] = {
            "name": tags.get("name") or tags.get("brand") or "Fuel station",
            "address": f"{tags.get('addr:housenumber', '')} {tags.get('addr:street', '')}".strip(),
            "latitude": y, "longitude": x, "miles": distance, "link": link,
        }
    return sorted(locations.values(), key=lambda station: station["miles"])
