from django.test import SimpleTestCase

from routing.risk import assess_risk, rain_risk, snow_risk, wind_risk


class RiskBoundaryTests(SimpleTestCase):
    def test_wind_boundaries(self):
        cases = [
            (0, 0), (24.999, 0), (25, 1), (34.999, 1),
            (35, 2), (44.999, 2), (45, 3), (54.999, 3), (55, 4), (70, 4),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(wind_risk(value)["score"], expected)

    def test_rain_boundaries(self):
        cases = [
            (0, 0), (.0999, 0), (.1, 1), (.2499, 1), (.25, 2),
            (.4999, 2), (.5, 3), (1, 3), (1.0001, 4), (2, 4),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(rain_risk(value)["score"], expected)

    def test_snow_boundaries(self):
        cases = [
            (0, 0), (.4999, 0), (.5, 1), (.9999, 1), (1, 2),
            (1.9999, 2), (2, 3), (3, 3), (3.0001, 4),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(snow_risk(value)["score"], expected)

    def test_overall_uses_worst_condition_and_names_drivers(self):
        risk = assess_risk(20, .6, .1, 10000)
        self.assertEqual(risk, {"level": "Severe", "score": 3, "drivers": ["Rain: 0.6 in/hr (Severe)"]})

    def test_no_travel_wind_applies_to_every_load(self):
        for load in (0, 30000, 80000):
            with self.subTest(load=load):
                self.assertEqual(assess_risk(55, 0, 0, load)["score"], 4)

    def test_heavy_load_escalates_severe_wind_to_no_travel(self):
        self.assertEqual(assess_risk(45, 0, 0, 30000)["score"], 3)
        risk = assess_risk(45, 0, 0, 30000.01)
        self.assertEqual(risk["score"], 4)
        self.assertTrue(any("30,000" in driver for driver in risk["drivers"]))

    def test_very_heavy_load_escalates_high_wind_to_severe(self):
        self.assertEqual(assess_risk(35, 0, 0, 40000)["score"], 2)
        risk = assess_risk(44.999, 0, 0, 40000.01)
        self.assertEqual(risk["score"], 3)
        self.assertTrue(any("40,000" in driver for driver in risk["drivers"]))

    def test_low_conditions_have_no_drivers(self):
        self.assertEqual(assess_risk(0, 0, 0, 80000)["drivers"], [])
