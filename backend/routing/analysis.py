"""Route geometry sampling, weather enrichment, and route comparison."""
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from .risk import assess_risk
from .services import fetch_routes
from .weather import fetch_hourly_weather, weather_at_or_before, weather_for_arrivals

EARTH_RADIUS_MILES = 3958.7613


def haversine_miles(a, b):
    lat1, lng1, lat2, lng2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    dlat, dlng = lat2 - lat1, lng2 - lng1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(min(1.0, math.sqrt(h)))


def cumulative_distances(geometry):
    distances = [0.0]
    for start, end in zip(geometry, geometry[1:]):
        distances.append(distances[-1] + haversine_miles(start, end))
    return distances


def point_at_distance(geometry, cumulative, target):
    """Linearly interpolate a point at a geodesic distance along a polyline."""
    if target <= 0:
        return list(geometry[0])
    if target >= cumulative[-1]:
        return list(geometry[-1])
    for index in range(1, len(cumulative)):
        if cumulative[index] >= target:
            segment = cumulative[index] - cumulative[index - 1]
            fraction = 0 if segment == 0 else (target - cumulative[index - 1]) / segment
            return [
                geometry[index - 1][axis] + fraction * (geometry[index][axis] - geometry[index - 1][axis])
                for axis in (0, 1)
            ]
    return list(geometry[-1])


def checkpoint_distances(total_miles, interval):
    """Include both endpoints and exact intervals without duplicating the end."""
    if total_miles <= 0:
        return [0.0]
    distances = []
    current = 0.0
    while current < total_miles and not math.isclose(current, total_miles, abs_tol=1e-9):
        distances.append(current)
        current += interval
    distances.append(total_miles)
    return distances


def downsample_geometry(geometry, maximum=2000):
    if len(geometry) <= maximum:
        return geometry
    indices = sorted({round(i * (len(geometry) - 1) / (maximum - 1)) for i in range(maximum)})
    return [geometry[index] for index in indices]


def summarize_checkpoints(checkpoints):
    keys = ("low_miles", "moderate_miles", "high_miles", "severe_miles", "no_travel_miles")
    summary = {key: 0.0 for key in keys}
    weighted_score = 0.0
    total = 0.0
    for start, end in zip(checkpoints, checkpoints[1:]):
        miles = max(0.0, end["distance_miles"] - start["distance_miles"])
        score = max(start["risk"]["score"], end["risk"]["score"])
        summary[keys[score]] += miles
        weighted_score += score * miles
        total += miles
    summary["average_risk"] = weighted_score / total if total else float(checkpoints[0]["risk"]["score"])
    return summary


def enrich_route(route, index, departure, load_weight, interval):
    route_id = f"route-{index}"
    total_miles = route["distance_miles"]
    geometry = route["geometry"]
    cumulative = cumulative_distances(geometry)
    checkpoints = []
    for checkpoint_index, miles in enumerate(checkpoint_distances(total_miles, interval), start=1):
        fraction = miles / total_miles if total_miles else 0.0
        target = cumulative[-1] * fraction
        eta = departure + timedelta(seconds=route["duration_seconds"] * fraction)
        checkpoints.append({
            "id": f"{route_id}-checkpoint-{checkpoint_index}",
            "distance_miles": miles,
            "location": point_at_distance(geometry, cumulative, target),
            "eta": eta.isoformat(),
        })
    forecasts = weather_for_arrivals(
        [checkpoint["location"] for checkpoint in checkpoints],
        [departure + timedelta(seconds=route["duration_seconds"] * (checkpoint["distance_miles"] / total_miles if total_miles else 0)) for checkpoint in checkpoints],
    )
    for checkpoint, weather in zip(checkpoints, forecasts):
        checkpoint["weather"] = weather
        checkpoint["risk"] = assess_risk(
            weather["wind_mph"], weather["rain_in_hr"], weather["snow_in_hr"], load_weight
        )
    return {
        "id": route_id,
        "name": f"Route {index}",
        "distance_miles": total_miles,
        "duration_seconds": route["duration_seconds"],
        "geometry": downsample_geometry(geometry),
        "checkpoints": checkpoints,
        "summary": summarize_checkpoints(checkpoints),
        "recommended": False,
    }


def recommendation_key(route):
    summary = route["summary"]
    return (
        summary["no_travel_miles"],
        summary["severe_miles"],
        summary["high_miles"],
        summary["average_risk"],
        route["duration_seconds"],
        route["id"],
    )


def analyze_routes(origin, destination, departure, load_weight, interval):
    routes = fetch_routes(origin, destination)
    with ThreadPoolExecutor(max_workers=min(3, len(routes))) as executor:
        enriched = list(executor.map(
            lambda args: enrich_route(*args),
            [(route, index, departure, load_weight, interval) for index, route in enumerate(routes, start=1)],
        ))
    winner = min(enriched, key=recommendation_key)
    winner["recommended"] = True
    return {"recommended_route_id": winner["id"], "routes": enriched}


def sample_corridor(geometry, maximum=30):
    cumulative = cumulative_distances(geometry)
    total = cumulative[-1]
    count = 2 if total == 0 else maximum
    targets = [total * index / (count - 1) for index in range(count)]
    return [
        {"lat": point[0], "lng": point[1], "distance_miles": distance}
        for point, distance in zip((point_at_distance(geometry, cumulative, target) for target in targets), targets)
    ]


def build_heatmap(geometry, departure, load_weight):
    points = sample_corridor(geometry)
    locations = [[point["lat"], point["lng"]] for point in points]
    forecasts = fetch_hourly_weather(locations)
    frames = []
    for offset in range(49):
        eta = departure + timedelta(hours=offset)
        risks = []
        for series in forecasts:
            weather = weather_at_or_before(series, eta)
            risk = assess_risk(weather["wind_mph"], weather["rain_in_hr"], weather["snow_in_hr"], load_weight)
            risks.append({
                "level": risk["level"],
                "score": risk["score"],
                "wind_mph": weather["wind_mph"],
                "rain_in_hr": weather["rain_in_hr"],
                "snow_in_hr": weather["snow_in_hr"],
            })
        frames.append({"offset_hours": offset, "risks": risks})
    return {"points": points, "frames": frames}
