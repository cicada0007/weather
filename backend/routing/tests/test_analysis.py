from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from django.test import SimpleTestCase

from routing.analysis import (
    analyze_routes,
    build_heatmap,
    checkpoint_distances,
    downsample_geometry,
    enrich_route,
    recommendation_key,
    sample_corridor,
    summarize_checkpoints,
)


def checkpoint(miles, score):
    levels = ("Low", "Moderate", "High", "Severe", "No Travel")
    return {"distance_miles": miles, "risk": {"score": score, "level": levels[score]}}


def route(no_travel=0, severe=0, high=0, average=0, duration=100, route_id="route-1"):
    return {
        "id": route_id,
        "duration_seconds": duration,
        "summary": {
            "no_travel_miles": no_travel,
            "severe_miles": severe,
            "high_miles": high,
            "average_risk": average,
        },
    }


class RouteAnalysisTests(SimpleTestCase):
    def setUp(self):
        self.departure = datetime(2026, 1, 1, 12, 15, tzinfo=timezone.utc)

    def test_checkpoint_spacing_includes_exact_final_only_once(self):
        self.assertEqual(checkpoint_distances(100, 25), [0, 25, 50, 75, 100])
        self.assertEqual(checkpoint_distances(110, 25), [0, 25, 50, 75, 100, 110])
        self.assertEqual(checkpoint_distances(5, 10), [0, 5])

    def test_segment_miles_use_conservative_max_endpoint_risk(self):
        summary = summarize_checkpoints([
            checkpoint(0, 0), checkpoint(10, 2), checkpoint(30, 1), checkpoint(35, 4),
        ])
        self.assertEqual(summary["high_miles"], 30)
        self.assertEqual(summary["moderate_miles"], 0)
        self.assertEqual(summary["no_travel_miles"], 5)
        self.assertAlmostEqual(summary["average_risk"], (20 + 40 + 20) / 35)

    def test_recommendation_tie_order(self):
        cases = [
            ([route(no_travel=2, route_id="route-1"), route(no_travel=1, severe=99, route_id="route-2")], "route-2"),
            ([route(severe=2, route_id="route-1"), route(severe=1, high=99, route_id="route-2")], "route-2"),
            ([route(high=2, route_id="route-1"), route(high=1, average=4, route_id="route-2")], "route-2"),
            ([route(average=2, route_id="route-1"), route(average=1, duration=999, route_id="route-2")], "route-2"),
            ([route(duration=200, route_id="route-1"), route(duration=100, route_id="route-2")], "route-2"),
            ([route(route_id="route-2"), route(route_id="route-1")], "route-1"),
        ]
        for routes, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(min(routes, key=recommendation_key)["id"], expected)

    @patch("routing.analysis.weather_for_arrivals")
    def test_enriched_route_eta_weather_and_geometry_contract(self, weather):
        weather.return_value = [
            {"wind_mph": 0, "rain_in_hr": 0, "snow_in_hr": 0, "temperature_f": 50}
            for _ in range(5)
        ]
        result = enrich_route({
            "distance_miles": 100,
            "duration_seconds": 1000,
            "geometry": [[40, -80], [41, -81]],
        }, 1, self.departure, 10000, 25)
        self.assertEqual([item["distance_miles"] for item in result["checkpoints"]], [0, 25, 50, 75, 100])
        self.assertEqual(result["checkpoints"][0]["location"], [40, -80])
        self.assertEqual(result["checkpoints"][-1]["location"], [41, -81])
        self.assertEqual(result["checkpoints"][-1]["eta"], (self.departure + timedelta(seconds=1000)).isoformat())
        self.assertEqual(weather.call_args.args[1][-1], self.departure + timedelta(seconds=1000))

    @patch("routing.analysis.weather_for_arrivals")
    @patch("routing.analysis.fetch_routes")
    def test_all_osrm_routes_returned_and_one_recommended(self, fetch, weather):
        fetch.return_value = [
            {"distance_miles": 10, "duration_seconds": duration, "geometry": [[40, -80], [41, -81]]}
            for duration in (300, 100, 200)
        ]
        weather.side_effect = lambda locations, etas: [
            {"wind_mph": 0, "rain_in_hr": 0, "snow_in_hr": 0, "temperature_f": 50}
            for _ in locations
        ]
        result = analyze_routes({}, {}, self.departure, 1000, 10)
        self.assertEqual(len(result["routes"]), 3)
        self.assertEqual(result["recommended_route_id"], "route-2")
        self.assertEqual(sum(item["recommended"] for item in result["routes"]), 1)

    def test_geometry_downsampling_preserves_endpoints(self):
        geometry = [[float(i), float(i)] for i in range(2500)]
        sampled = downsample_geometry(geometry)
        self.assertEqual(len(sampled), 2000)
        self.assertEqual(sampled[0], geometry[0])
        self.assertEqual(sampled[-1], geometry[-1])

    def test_heatmap_has_30_points_and_49_departure_relative_frames(self):
        start = self.departure.replace(minute=0)
        hourly = {
            "time": [(start + timedelta(hours=hour)).isoformat() for hour in range(50)],
            "wind_speed_10m": [20] * 50,
            "rain": [0] * 50,
            "showers": [0] * 50,
            "snowfall": [0] * 50,
            "temperature_2m": [50] * 50,
        }
        with patch("routing.analysis.fetch_hourly_weather", return_value=[hourly] * 30) as fetch:
            result = build_heatmap([[40, -80], [41, -81]], self.departure, 1000)
        fetch.assert_called_once()
        self.assertEqual(len(result["points"]), 30)
        self.assertEqual([frame["offset_hours"] for frame in result["frames"]], list(range(49)))
        self.assertTrue(all(len(frame["risks"]) == 30 for frame in result["frames"]))
        self.assertEqual(result["points"][0]["distance_miles"], 0)
        self.assertGreater(result["points"][-1]["distance_miles"], 0)

    def test_corridor_sampling_preserves_endpoints(self):
        points = sample_corridor([[40, -80], [41, -81]])
        self.assertEqual([points[0]["lat"], points[0]["lng"]], [40, -80])
        self.assertEqual([points[-1]["lat"], points[-1]["lng"]], [41, -81])
