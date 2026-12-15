"""Stateless JSON views for geocoding, route analysis, and corridor heatmaps."""
import json
import logging

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .analysis import analyze_routes, build_heatmap
from .exceptions import APIValidationError, UpstreamServiceError
from .services import geocode_place
from .validation import (
    parse_json_object,
    validate_departure,
    validate_geometry,
    validate_interval,
    validate_load,
    validate_location,
)

logger = logging.getLogger(__name__)


def method_not_allowed():
    return JsonResponse({"error": "Method not allowed"}, status=405)


def request_json(request):
    try:
        return parse_json_object(json.loads(request.body.decode("utf-8")))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise APIValidationError("Request body must be valid JSON") from exc


def guarded(operation):
    """Convert expected failures to safe JSON and hide unexpected internals."""
    try:
        return JsonResponse(operation())
    except APIValidationError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except UpstreamServiceError as exc:
        return JsonResponse({"error": str(exc)}, status=502)
    except Exception:
        logger.exception("Unhandled API error")
        return JsonResponse({"error": "Internal server error"}, status=500)


def health(request):
    if request.method != "GET":
        return method_not_allowed()
    return JsonResponse({"status": "ok"})


def geocode(request):
    if request.method != "GET":
        return method_not_allowed()
    query = request.GET.get("q", "").strip()
    if not query or len(query) > 200:
        return JsonResponse({"error": "q must contain between 1 and 200 characters"}, status=400)
    return guarded(lambda: {"results": geocode_place(query)})


@csrf_exempt
def analyze(request):
    if request.method != "POST":
        return method_not_allowed()

    def operation():
        body = request_json(request)
        return analyze_routes(
            validate_location(body.get("origin"), "origin"),
            validate_location(body.get("destination"), "destination"),
            validate_departure(body.get("departure_time")),
            validate_load(body.get("load_weight")),
            validate_interval(body.get("sample_interval")),
        )

    return guarded(operation)


@csrf_exempt
def heatmap(request):
    if request.method != "POST":
        return method_not_allowed()

    def operation():
        body = request_json(request)
        return build_heatmap(
            validate_geometry(body.get("geometry")),
            validate_departure(body.get("departure_time")),
            validate_load(body.get("load_weight")),
        )

    return guarded(operation)
