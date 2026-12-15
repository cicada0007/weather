"""Batched Open-Meteo forecasts and timezone-aware arrival-time lookup."""
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta, timezone

from django.conf import settings

from .exceptions import UpstreamServiceError
from .services import get_json

MAX_COORDINATES_PER_REQUEST = 50
FORECAST_PARAMETERS = {
    "hourly": "temperature_2m,wind_speed_10m,rain,showers,snowfall",
    "precipitation_unit": "inch",
    "wind_speed_unit": "mph",
    "temperature_unit": "fahrenheit",
    "timezone": "UTC",
    "forecast_days": 16,
}


def weather_at_or_before(hourly, eta):
    """Select the latest hourly observation not later than an aware ETA."""
    try:
        timestamps = [
            datetime_from_iso(value) for value in hourly["time"]
        ]
        index = bisect_right(timestamps, eta) - 1
        if index < 0:
            raise IndexError("ETA precedes forecast")
        if eta >= timestamps[-1] + timedelta(hours=1):
            raise IndexError("ETA follows forecast")
        # Open-Meteo reports snowfall in cm even when rain uses inches.
        snow_cm = float(hourly["snowfall"][index])
        return {
            "wind_mph": float(hourly["wind_speed_10m"][index]),
            "rain_in_hr": float(hourly["rain"][index]) + float(hourly["showers"][index]),
            "snow_in_hr": snow_cm / 2.54,
            "temperature_f": float(hourly["temperature_2m"][index]),
        }
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise UpstreamServiceError("Weather service has no forecast for an arrival time") from exc


def datetime_from_iso(value):
    """Parse Open-Meteo's UTC ISO timestamps as aware datetimes."""
    from datetime import datetime
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


def _weather_chunk(chunk):
    params = dict(FORECAST_PARAMETERS)
    params["latitude"] = ",".join(f"{location[0]:.6f}" for location in chunk)
    params["longitude"] = ",".join(f"{location[1]:.6f}" for location in chunk)
    payload = get_json(settings.OPEN_METEO_URL, params=params, service="Weather service")
    responses = payload if isinstance(payload, list) else [payload]
    if len(responses) != len(chunk):
        raise UpstreamServiceError("Weather service returned an invalid response")
    for response in responses:
        if not isinstance(response, dict) or "hourly" not in response:
            raise UpstreamServiceError("Weather service returned an invalid response")
    return [response["hourly"] for response in responses]


def fetch_hourly_weather(locations):
    """Fetch aligned hourly series, chunking at 50 and parallelizing chunks."""
    if not locations:
        return []
    chunks = [locations[i:i + MAX_COORDINATES_PER_REQUEST] for i in range(0, len(locations), MAX_COORDINATES_PER_REQUEST)]
    if len(chunks) == 1:
        return _weather_chunk(chunks[0])
    with ThreadPoolExecutor(max_workers=min(4, len(chunks))) as executor:
        results = list(executor.map(_weather_chunk, chunks))
    return [series for chunk in results for series in chunk]


def weather_for_arrivals(locations, etas):
    """Batch locations once, then apply each location's individual ETA."""
    if len(locations) != len(etas):
        raise ValueError("locations and etas must have equal lengths")
    return [
        weather_at_or_before(series, eta)
        for series, eta in zip(fetch_hourly_weather(locations), etas)
    ]
