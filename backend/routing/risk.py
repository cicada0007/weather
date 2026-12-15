"""Truck weather-risk rules, including load-based wind escalations."""

LEVELS = ("Low", "Moderate", "High", "Severe", "No Travel")


def _risk(score):
    return {"level": LEVELS[score], "score": score}


def wind_risk(wind_mph):
    if wind_mph >= 55:
        return _risk(4)
    if wind_mph >= 45:
        return _risk(3)
    if wind_mph >= 35:
        return _risk(2)
    if wind_mph >= 25:
        return _risk(1)
    return _risk(0)


def rain_risk(rain_in_hr):
    if rain_in_hr > 1.0:
        return _risk(4)
    if rain_in_hr >= 0.5:
        return _risk(3)
    if rain_in_hr >= 0.25:
        return _risk(2)
    if rain_in_hr >= 0.10:
        return _risk(1)
    return _risk(0)


def snow_risk(snow_in_hr):
    if snow_in_hr > 3.0:
        return _risk(4)
    if snow_in_hr >= 2.0:
        return _risk(3)
    if snow_in_hr >= 1.0:
        return _risk(2)
    if snow_in_hr >= 0.5:
        return _risk(1)
    return _risk(0)


def assess_risk(wind_mph, rain_in_hr, snow_in_hr, load_weight):
    """Return the maximum condition risk and concise human-readable drivers."""
    conditions = [
        ("Wind", wind_mph, wind_risk(wind_mph), "mph"),
        ("Rain", rain_in_hr, rain_risk(rain_in_hr), "in/hr"),
        ("Snow", snow_in_hr, snow_risk(snow_in_hr), "in/hr"),
    ]
    escalations = []

    # Heavy trucks are prohibited in high wind even if their base wind risk
    # would otherwise be Severe. Lighter loads retain the Severe base rating.
    if 45 <= wind_mph < 55 and load_weight > 30000:
        conditions[0] = ("Wind", wind_mph, _risk(4), "mph")
        escalations.append("Load over 30,000 lb escalates 45-54 mph wind to No Travel")
    elif 35 <= wind_mph < 45 and load_weight > 40000:
        conditions[0] = ("Wind", wind_mph, _risk(3), "mph")
        escalations.append("Load over 40,000 lb escalates 35-44 mph wind to Severe")

    overall = max(item[2]["score"] for item in conditions)
    drivers = [
        f"{name}: {value:g} {unit} ({risk['level']})"
        for name, value, risk, unit in conditions
        if risk["score"] == overall and overall > 0
    ]
    drivers.extend(escalations)
    return {"level": LEVELS[overall], "score": overall, "drivers": drivers}
