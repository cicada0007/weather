from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from routing.exceptions import UpstreamServiceError
from routing.services import decode_polyline, fetch_routes, geocode_place


class UpstreamServiceTests(SimpleTestCase):
    def setUp(self):
        self.session_patch = patch("routing.services.requests.Session")
        session_class = self.session_patch.start()
        self.session = session_class.return_value.__enter__.return_value
        self.response = self.session.get.return_value
        self.addCleanup(self.session_patch.stop)

    def test_nominatim_user_agent_parameters_and_results(self):
        self.response.json.return_value = [{"display_name": "Chicago", "lat": "41.8", "lon": "-87.6"}]
        result = geocode_place("Chicago")
        self.assertEqual(result, [{"label": "Chicago", "lat": 41.8, "lng": -87.6}])
        kwargs = self.session.get.call_args.kwargs
        self.assertEqual(kwargs["params"], {"q": "Chicago", "format": "jsonv2", "limit": 5})
        self.assertIn("WeatherAwareTruckRouting", kwargs["headers"]["User-Agent"])
        self.assertEqual(kwargs["timeout"], (5, 25))

    def test_upstream_does_not_retry_read_timeouts(self):
        self.response.json.return_value = []
        geocode_place("Chicago")
        retry = self.session.mount.call_args.args[1].max_retries
        self.assertEqual(retry.total, 2)
        self.assertEqual(retry.connect, 1)
        self.assertEqual(retry.read, 0)

    def test_osrm_alternatives_and_lat_lng_conversion(self):
        self.response.json.return_value = {
            "code": "Ok",
            "routes": [{
                "distance": 1609.344,
                "duration": 120,
                "geometry": {"coordinates": [[-87.6, 41.8], [-86.0, 40.0]]},
            }],
        }
        routes = fetch_routes({"lat": 41.8, "lng": -87.6}, {"lat": 40, "lng": -86})
        self.assertEqual(routes[0]["distance_miles"], 1)
        self.assertEqual(routes[0]["geometry"], [[41.8, -87.6], [40, -86]])
        self.assertIn("alternatives", self.session.get.call_args.kwargs["params"])

    def test_valhalla_returns_primary_and_two_truck_alternates(self):
        self.response.json.return_value = {
            "trip": {"summary": {"length": 100, "time": 3600}, "legs": [{"shape": "primary"}]},
            "alternates": [
                {"trip": {"summary": {"length": 110, "time": 3700}, "legs": [{"shape": "second"}]}},
                {"trip": {"summary": {"length": 120, "time": 3800}, "legs": [{"shape": "third"}]}},
            ],
        }
        with patch("routing.services.decode_polyline", return_value=[[37, -122], [38, -121]]):
            routes = fetch_routes({"lat": 37, "lng": -122}, {"lat": 38, "lng": -121})
        self.assertEqual(len(routes), 3)
        self.assertEqual([route["distance_miles"] for route in routes], [100, 110, 120])
        request = self.session.get.call_args.kwargs["params"]["json"]
        self.assertIn('"costing":"truck"', request)
        self.assertIn('"alternates":2', request)

    def test_polyline_decoding_uses_lat_lng_order(self):
        points = decode_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@", precision=5)
        self.assertAlmostEqual(points[0][0], 38.5)
        self.assertAlmostEqual(points[0][1], -120.2)
        self.assertAlmostEqual(points[-1][0], 43.252)
        self.assertAlmostEqual(points[-1][1], -126.453)

    def test_upstream_error_is_safe_and_helpful(self):
        self.response.json.return_value = {"code": "NoRoute"}
        with self.assertRaisesMessage(UpstreamServiceError, "could not find a route"):
            fetch_routes({"lat": 1, "lng": 2}, {"lat": 3, "lng": 4})
