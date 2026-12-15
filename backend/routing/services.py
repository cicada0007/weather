"""Small, bounded HTTP clients for geocoding and truck routing."""
import json
import logging

import requests
from django.conf import settings
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .exceptions import UpstreamServiceError

logger = logging.getLogger(__name__)


def get_json(url, *, params=None, headers=None, service="upstream service"):
    """Perform one GET with explicit timeouts and bounded safe retries."""
    retry = Retry(
        total=2,
        connect=1,
        read=0,
        status=2,
        backoff_factor=0.2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(("GET",)),
        raise_on_status=False,
    )
    logger.info("%s request started", service)
    try:
        with requests.Session() as session:
            session.mount("https://", HTTPAdapter(max_retries=retry))
            response = session.get(
                url,
                params=params,
                headers=headers,
                timeout=(settings.UPSTREAM_CONNECT_TIMEOUT, settings.UPSTREAM_READ_TIMEOUT),
            )
            response.raise_for_status()
            return response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning("%s request failed: %s", service, exc.__class__.__name__)
        raise UpstreamServiceError(f"{service} is temporarily unavailable") from exc


def geocode_place(query):
    payload = get_json(
        settings.NOMINATIM_URL,
        params={"q": query, "format": "jsonv2", "limit": 5},
        headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
        service="Geocoding service",
    )
    if not isinstance(payload, list):
        raise UpstreamServiceError("Geocoding service returned an invalid response")
    results = []
    try:
        for place in payload:
            results.append({
                "label": place["display_name"],
                "lat": float(place["lat"]),
                "lng": float(place["lon"]),
            })
    except (KeyError, TypeError, ValueError) as exc:
        raise UpstreamServiceError("Geocoding service returned an invalid response") from exc
    return results


def decode_polyline(encoded, precision=6):
    """Decode Valhalla's encoded geometry into Leaflet [lat, lng] points."""
    coordinates = []
    index = latitude = longitude = 0
    factor = 10 ** precision
    try:
        while index < len(encoded):
            values = []
            for _ in range(2):
                result = shift = 0
                while True:
                    byte = ord(encoded[index]) - 63
                    index += 1
                    result |= (byte & 0x1F) << shift
                    shift += 5
                    if byte < 0x20:
                        break
                values.append(~(result >> 1) if result & 1 else result >> 1)
            latitude += values[0]
            longitude += values[1]
            coordinates.append([latitude / factor, longitude / factor])
    except (IndexError, TypeError) as exc:
        raise UpstreamServiceError("Routing service returned invalid geometry") from exc
    if len(coordinates) < 2:
        raise UpstreamServiceError("Routing service returned invalid geometry")
    return coordinates


def _valhalla_trip(trip):
    geometry = []
    for leg in trip["legs"]:
        points = decode_polyline(leg["shape"])
        geometry.extend(points if not geometry else points[1:])
    return {
        "distance_miles": float(trip["summary"]["length"]),
        "duration_seconds": float(trip["summary"]["time"]),
        "geometry": geometry,
    }


def fetch_valhalla_routes(origin, destination):
    """Request a primary truck route and up to two genuine alternates."""
    request = {
        "locations": [
            {"lat": origin["lat"], "lon": origin["lng"]},
            {"lat": destination["lat"], "lon": destination["lng"]},
        ],
        "costing": "truck",
        "alternates": 2,
        "units": "miles",
    }
    payload = get_json(
        settings.VALHALLA_URL,
        params={"json": json.dumps(request, separators=(",", ":"))},
        service="Routing service",
    )
    try:
        trips = [payload["trip"]]
        trips.extend(alternate["trip"] for alternate in payload.get("alternates", []))
        return [_valhalla_trip(trip) for trip in trips[:3]]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise UpstreamServiceError("Routing service returned an invalid response") from exc


def fetch_osrm_routes(origin, destination):
    """Fallback to OSRM, converting GeoJSON to Leaflet coordinate order."""
    coordinates = (
        f"{origin['lng']},{origin['lat']};"
        f"{destination['lng']},{destination['lat']}"
    )
    payload = get_json(
        f"{settings.OSRM_URL}/{coordinates}",
        params={"alternatives": 3, "overview": "full", "geometries": "geojson", "steps": "false"},
        service="Routing service",
    )
    if not isinstance(payload, dict) or payload.get("code") != "Ok" or not payload.get("routes"):
        raise UpstreamServiceError("Routing service could not find a route")
    routes = []
    try:
        for route in payload["routes"]:
            geometry = [[point[1], point[0]] for point in route["geometry"]["coordinates"]]
            if len(geometry) < 2:
                raise ValueError("route geometry has fewer than two points")
            routes.append({
                "distance_miles": float(route["distance"]) / 1609.344,
                "duration_seconds": float(route["duration"]),
                "geometry": geometry,
            })
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise UpstreamServiceError("Routing service returned an invalid response") from exc
    return routes


def fetch_routes(origin, destination):
    """Use truck-specific Valhalla routes, with OSRM as an availability fallback."""
    try:
        return fetch_valhalla_routes(origin, destination)
    except UpstreamServiceError:
        logger.warning("Primary truck router failed; trying OSRM fallback")
        return fetch_osrm_routes(origin, destination)
