import json
from datetime import timedelta
from unittest.mock import patch

from django.test import SimpleTestCase
from django.utils import timezone

from routing.exceptions import UpstreamServiceError


class APITests(SimpleTestCase):
    def setUp(self):
        self.departure = (timezone.now() + timedelta(hours=1)).isoformat()
        self.analyze_body = {
            "origin": {"label": "A", "lat": 40, "lng": -80},
            "destination": {"label": "B", "lat": 41, "lng": -81},
            "departure_time": self.departure,
            "load_weight": 20000,
            "sample_interval": 25,
        }

    def post(self, path, body):
        return self.client.post(path, data=json.dumps(body), content_type="application/json")

    def test_health(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    @patch("routing.views.geocode_place", return_value=[{"label": "A", "lat": 1, "lng": 2}])
    def test_geocode(self, geocode):
        response = self.client.get("/api/geocode/", {"q": " somewhere "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["label"], "A")
        geocode.assert_called_once_with("somewhere")

    def test_geocode_validation_and_safe_upstream_error(self):
        self.assertEqual(self.client.get("/api/geocode/").status_code, 400)
        with patch("routing.views.geocode_place", side_effect=UpstreamServiceError("Geocoding service is temporarily unavailable")):
            response = self.client.get("/api/geocode/", {"q": "x"})
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("Traceback", response.content.decode())

    @patch("routing.views.analyze_routes", return_value={"recommended_route_id": "route-1", "routes": []})
    def test_analyze_valid_request(self, analyze):
        response = self.post("/api/analyze/", self.analyze_body)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["recommended_route_id"], "route-1")
        self.assertEqual(analyze.call_args.args[3], 20000)
        self.assertEqual(analyze.call_args.args[4], 25)

    def test_analyze_validation(self):
        invalid_bodies = []
        for field, value in [
            ("origin", {"lat": 91, "lng": 0}),
            ("origin", {"lat": True, "lng": 0}),
            ("destination", {"lat": 0, "lng": -181}),
            ("departure_time", "2026-01-01T12:00:00"),
            ("departure_time", "not-a-date"),
            ("departure_time", (timezone.now() - timedelta(hours=1)).isoformat()),
            ("departure_time", (timezone.now() + timedelta(days=16)).isoformat()),
            ("load_weight", -1), ("load_weight", 80001), ("load_weight", True),
            ("sample_interval", 15), ("sample_interval", True), ("sample_interval", None),
        ]:
            body = dict(self.analyze_body)
            body[field] = value
            invalid_bodies.append(body)
        invalid_bodies.extend([[], {"origin": self.analyze_body["origin"]}])
        for body in invalid_bodies:
            with self.subTest(body=body):
                response = self.post("/api/analyze/", body)
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.json())
        response = self.client.post("/api/analyze/", data="{bad", content_type="application/json")
        self.assertEqual(response.status_code, 400)

    @patch("routing.views.build_heatmap", return_value={"points": [], "frames": []})
    def test_heatmap_valid_request_uses_departure(self, build):
        body = {
            "geometry": [[40, -80], [41, -81]],
            "departure_time": self.departure,
            "load_weight": 0,
        }
        response = self.post("/api/heatmap/", body)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(build.call_args.args[1].isoformat(), self.departure)

    def test_heatmap_validation(self):
        body = {"geometry": [[40, -80]], "departure_time": self.departure, "load_weight": 100}
        self.assertEqual(self.post("/api/heatmap/", body).status_code, 400)
        body["geometry"] = [[40, -80], [95, -81]]
        self.assertEqual(self.post("/api/heatmap/", body).status_code, 400)
        body["geometry"] = [[40, -80], [41, -81]]
        body["load_weight"] = 80001
        self.assertEqual(self.post("/api/heatmap/", body).status_code, 400)

    def test_method_not_allowed(self):
        self.assertEqual(self.client.post("/api/health/").status_code, 405)
        self.assertEqual(self.client.get("/api/analyze/").status_code, 405)
        self.assertEqual(self.client.get("/api/heatmap/").status_code, 405)
