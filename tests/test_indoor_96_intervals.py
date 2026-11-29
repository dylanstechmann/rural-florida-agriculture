"""Bounded 96-interval fixture and interval-grid validation."""

import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from floridafarm.indoor import (  # noqa: E402
    IndoorScenarioError,
    load_indoor_scenario,
    simulate_day,
    validate_indoor_scenario,
)

BASE_PATH = os.path.join(ROOT, "config", "indoor-simulation.json")
CONFIG_PATH = os.path.join(ROOT, "config", "indoor-96.json")


class Indoor96IntervalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load_indoor_scenario(CONFIG_PATH)
        cls.result = simulate_day(cls.base)

    def config_copy(self):
        return copy.deepcopy(self.base)

    def assert_invalid(self, cfg):
        with self.assertRaises(IndoorScenarioError):
            validate_indoor_scenario(cfg)

    def test_fixture_uses_96_quarter_hour_intervals(self):
        self.assertEqual(self.base["intervals"]["count"], 96)
        self.assertEqual(self.result["interval_count"], 96)
        self.assertEqual(self.result["interval_minutes"], 15)
        self.assertEqual(len(self.result["intervals"]), 96)
        for index, row in enumerate(self.result["intervals"]):
            self.assertEqual(row["index"], index)
            self.assertEqual(row["start_minute"], index * 15)
            self.assertEqual(row["end_minute"], (index + 1) * 15)
            self.assertEqual(row["duration_hours"], 0.25)
        self.assertEqual(self.result["intervals"][-1]["end_minute"], 1440)

    def test_interval_grid_series_cover_all_96_intervals(self):
        for series in (
            self.base["grid"]["available_by_interval"],
            self.base["solar"]["power_kw_by_interval"],
            self.base["water"]["recovery_l_per_hour_by_interval"],
            self.base["water"]["makeup_l_per_hour_by_interval"],
        ):
            self.assertEqual(len(series), 96)
        self.assertEqual(
            [row["grid_available"] for row in self.result["intervals"]],
            [False] * 12 + [True] * 84,
        )
        self.assertEqual(self.result["energy_summary"]["outage_intervals"], 12)
        self.assertEqual(self.result["energy_summary"]["conservation_intervals"], 12)
        for row in self.result["intervals"]:
            self.assertEqual(row["conservation_mode"], not row["grid_available"])

    def test_quarter_hour_water_totals_match_the_hourly_fixture(self):
        base_result = simulate_day(load_indoor_scenario(BASE_PATH))
        self.assertEqual(self.result["water_summary"], base_result["water_summary"])
        self.assertEqual(self.result["water_summary"]["requested_withdrawal_l"], 480.0)
        self.assertEqual(self.result["water_summary"]["recovered_l"], 315.0)
        self.assertEqual(self.result["water_summary"]["makeup_l"], 210.0)

    def test_daily_requested_energy_and_solar_match_the_hourly_fixture(self):
        base_result = simulate_day(load_indoor_scenario(BASE_PATH))
        for key in (
            "requested_critical_kwh",
            "requested_noncritical_kwh",
            "solar_available_kwh",
        ):
            self.assertEqual(self.result["energy_summary"][key], base_result["energy_summary"][key])
        energy = self.result["energy_summary"]
        self.assertEqual(energy["served_critical_kwh"], 342.0)
        self.assertEqual(energy["shed_critical_kwh"], 18.0)
        self.assertEqual(energy["served_noncritical_kwh"], 250.2)
        self.assertEqual(energy["shed_noncritical_kwh"], 33.0)
        self.assertEqual(energy["battery_final_charge_kwh"], 100.0)

    def test_one_interval_boundary_is_accepted(self):
        cfg = self.config_copy()
        cfg["intervals"]["count"] = 1
        cfg["grid"]["available_by_interval"] = [False]
        cfg["solar"]["power_kw_by_interval"] = [0.0]
        cfg["water"]["recovery_l_per_hour_by_interval"] = [0.0]
        cfg["water"]["makeup_l_per_hour_by_interval"] = [0.0]
        result = simulate_day(cfg)
        self.assertEqual(result["interval_count"], 1)
        self.assertEqual(result["interval_minutes"], 1440)
        row = result["intervals"][0]
        self.assertEqual((row["start_minute"], row["end_minute"]), (0, 1440))
        self.assertEqual(row["duration_hours"], 24.0)
        self.assertEqual(result["water_summary"]["requested_withdrawal_l"], 480.0)
        self.assertEqual(result["water_summary"]["served_withdrawal_l"], 300.0)
        self.assertEqual(result["water_summary"]["shortfall_l"], 180.0)

    def test_interval_count_rejects_zero_non_divisor_and_above_96(self):
        for count in (0, 95, 97):
            with self.subTest(count=count):
                cfg = self.config_copy()
                cfg["intervals"]["count"] = count
                self.assert_invalid(cfg)

    def test_interval_grid_series_must_match_96_exactly(self):
        for label, section, key in (
            ("grid", "grid", "available_by_interval"),
            ("solar", "solar", "power_kw_by_interval"),
            ("recovery", "water", "recovery_l_per_hour_by_interval"),
            ("makeup", "water", "makeup_l_per_hour_by_interval"),
        ):
            for adjustment in ("short", "long"):
                with self.subTest(series=label, adjustment=adjustment):
                    cfg = self.config_copy()
                    series = cfg[section][key]
                    if adjustment == "short":
                        series.pop()
                    else:
                        series.append(series[-1])
                    self.assert_invalid(cfg)


if __name__ == "__main__":
    unittest.main()
