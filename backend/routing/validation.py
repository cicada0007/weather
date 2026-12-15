"""Validation helpers shared by JSON endpoints."""
import math
from datetime import datetime, timedelta

from django.utils import timezone

from .exceptions import APIValidationError


def parse_json_object(body):
    if not isinstance(body, dict):
        raise APIValidationError("JSON body must be an object")
    return body


def validate_location(value, field="location"):
    if not isinstance(value, dict):
        raise APIValidationError(f"{field} must be an object")
    try:
        lat = float(value["lat"])
        lng = float(value["lng"])
    except (KeyError, TypeError, ValueError) as exc:
        raise APIValidationError(f"{field} requires numeric lat and lng") from exc
    if isinstance(value["lat"], bool) or isinstance(value["lng"], bool) or not all(map(math.isfinite, (lat, lng))):
        raise APIValidationError(f"{field} requires finite numeric lat and lng")
    if not -90 <= lat <= 90 or not -180 <= lng <= 180:
        raise APIValidationError(f"{field} coordinates are out of range")
    return {"label": str(value.get("label", "")), "lat": lat, "lng": lng}


def validate_load(value):
    if isinstance(value, bool):
        raise APIValidationError("load_weight must be a number from 0 to 80000")
    try:
        load = float(value)
    except (TypeError, ValueError) as exc:
        raise APIValidationError("load_weight must be a number from 0 to 80000") from exc
    if not math.isfinite(load) or not 0 <= load <= 80000:
        raise APIValidationError("load_weight must be a number from 0 to 80000")
    return load


def validate_departure(value):
    if not isinstance(value, str):
        raise APIValidationError("departure_time must be an ISO-8601 string with timezone")
    try:
        departure = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise APIValidationError("departure_time must be a valid ISO-8601 string") from exc
    if departure.tzinfo is None or departure.utcoffset() is None:
        raise APIValidationError("departure_time must include a timezone")
    now = timezone.now()
    if departure < now - timedelta(minutes=5) or departure > now + timedelta(days=15, hours=1):
        raise APIValidationError("departure_time must be between now and 15 days ahead")
    return departure


def validate_interval(value):
    if isinstance(value, bool) or value not in (10, 25, 50):
        raise APIValidationError("sample_interval must be one of 10, 25, or 50")
    return int(value)


def validate_geometry(value):
    if not isinstance(value, list) or len(value) < 2:
        raise APIValidationError("geometry must contain at least two [lat, lng] points")
    points = []
    for value_point in value:
        if not isinstance(value_point, (list, tuple)) or len(value_point) != 2:
            raise APIValidationError("geometry points must be [lat, lng] pairs")
        location = validate_location({"lat": value_point[0], "lng": value_point[1]}, "geometry point")
        points.append([location["lat"], location["lng"]])
    return points
