from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from django.test import SimpleTestCase

from routing.exceptions import UpstreamServiceError
from routing.weather import fetch_hourly_weather, weather_at_or_before, weather_for_arrivals


class WeatherTests(SimpleTestCase):
    def setUp(self):
        self.start = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
        self.hourly = {
            "time": ["2026-01-01T12:00", "2026-01-01T13:00"],
            "wind_speed_10m": [20, 30],
            "rain": [.05, .1],
            "showers": [.02, .15],
            "snowfall": [2.54, 5.08],
            "temperature_2m": [32, 30],
        }

    def test_arrival_uses_latest_hour_at_or_before_eta(self):
        weather = weather_at_or_before(self.hourly, self.start + timedelta(minutes=59))
        self.assertEqual(weather["wind_mph"], 20)
        self.assertAlmostEqual(weather["rain_in_hr"], .07)
        self.assertAlmostEqual(weather["snow_in_hr"], 1)
        self.assertEqual(weather["temperature_f"], 32)
        self.assertEqual(weather_at_or_before(self.hourly, self.start + timedelta(hours=1))["wind_mph"], 30)

    def test_arrival_before_forecast_is_a_safe_upstream_error(self):
        with self.assertRaises(UpstreamServiceError):
            weather_at_or_before(self.hourly, self.start - timedelta(minutes=1))

    def test_arrival_after_forecast_is_a_safe_upstream_error(self):
        with self.assertRaises(UpstreamServiceError):
            weather_at_or_before(self.hourly, self.start + timedelta(hours=2))

    @patch("routing.weather._weather_chunk")
    def test_batches_no_more_than_fifty_coordinates(self, weather_chunk):
        weather_chunk.side_effect = lambda chunk: [{"chunk": len(chunk)} for _ in chunk]
        result = fetch_hourly_weather([[0, i] for i in range(120)])
        self.assertEqual(len(result), 120)
        self.assertEqual([len(call.args[0]) for call in weather_chunk.call_args_list], [50, 50, 20])

    @patch("routing.weather.fetch_hourly_weather")
    def test_batch_is_reused_for_individual_arrival_times(self, fetch):
        fetch.return_value = [self.hourly, self.hourly]
        result = weather_for_arrivals([[1, 2], [3, 4]], [self.start, self.start + timedelta(hours=1)])
        fetch.assert_called_once()
        self.assertEqual([item["wind_mph"] for item in result], [20, 30])
