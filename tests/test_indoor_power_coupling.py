"""Opt-in schema-v2 recovery/load coupling; schema v1 remains independent."""

import copy
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from floridafarm.indoor import (  # noqa: E402
    RECOVERY_COUPLING_MODEL,
    IndoorScenarioError,
    load_indoor_scenario,
    simulate_day,
)

BASE_PATH = os.path.join(ROOT, "config", "indoor-simulation.json")
COUPLED_PATH = os.path.join(ROOT, "config", "indoor-power-coupled-recovery.json")
LOAD = "continuous: pump skid (synthetic load)"


class IndoorPowerCouplingTests(unittest.TestCase):
    def test_coincident_fixture_recovery_loss_reaches_water_shortfall(self):
        from floridafarm.indoor_report import render_indoor_markdown
        config = load_indoor_scenario(os.path.join(ROOT, "config", "indoor-coincident-recovery-outage.json"))
        result = simulate_day(config)
        outage = [row for row in result["intervals"] if not row["grid_available"]]
        self.assertEqual([round(row["water_recovery_coupling"]["service_fraction"], 6)
                          for row in outage], [1, 0.8, 0])
        self.assertAlmostEqual(sum(row["water_recovery_coupling"]["scheduled_recovery_l"]
                                   - row["water_recovered_l"] for row in outage), 18)
        self.assertAlmostEqual(sum(row["water_shortfall_l"] for row in result["intervals"]), 13)
        self.assert_water_conservation(result)
        uncoupled = copy.deepcopy(config)
        del uncoupled["water"]["recovery_power_load"]
        reference = simulate_day(uncoupled)
        self.assertEqual(reference["energy_summary"], result["energy_summary"])
        self.assertEqual(sum(row["water_shortfall_l"] for row in reference["intervals"]), 0)
        text = render_indoor_markdown(result)
        self.assertIn("Power-coupled water stock ledger", text)
        self.assertIn("Pump service fraction", text)
        self.assertIn("| 0.800 | 15.000 | 12.000 | 3.000 |", text)

    @classmethod
    def setUpClass(cls):
        cls.base = load_indoor_scenario(BASE_PATH)
        cls.coupled = load_indoor_scenario(COUPLED_PATH)

    def cfg(self):
        return copy.deepcopy(self.coupled)

    def assert_water_conservation(self, result):
        for row in result["intervals"]:
            self.assertAlmostEqual(
                row["water_requested_withdrawal_l"],
                row["water_served_withdrawal_l"] + row["water_shortfall_l"],
            )
            self.assertAlmostEqual(
                row["water_stock_end_l"],
                row["water_stock_start_l"] + row["water_recovered_l"]
                + row["water_makeup_l"] - row["water_served_withdrawal_l"]
                - row["water_overflow_l"],
            )
            coupling = row["water_recovery_coupling"]
            self.assertEqual(coupling["model"], RECOVERY_COUPLING_MODEL)
            self.assertEqual(coupling["recovery_power_load"], LOAD)
            self.assertAlmostEqual(
                row["water_recovered_l"],
                coupling["scheduled_recovery_l"] * coupling["service_fraction"],
            )

    def test_fixture_is_explicitly_labelled_and_full_service_equals_scheduled(self):
        self.assertNotEqual(self.coupled["scenario"]["version"], self.base["scenario"]["version"])
        self.assertIn("invented modeling assumption", self.coupled["scenario"]["source_label"])
        self.assertEqual(self.coupled["water"]["recovery_power_load"], LOAD)
        result = simulate_day(self.coupled)
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["water_power_coupling"], {
            "model": RECOVERY_COUPLING_MODEL,
            "recovery_power_load": LOAD,
            "energy_accounting": "existing electrical load only; no additional recovery energy",
        })
        for row in result["intervals"]:
            coupling = row["water_recovery_coupling"]
            if coupling["scheduled_recovery_l"] > 0:
                self.assertEqual(coupling["service_fraction"], 1.0)
                self.assertEqual(row["water_recovered_l"], coupling["scheduled_recovery_l"])
        self.assert_water_conservation(result)

    def test_partial_same_interval_service_scales_recovery(self):
        cfg = self.cfg()
        cfg["grid"]["available_by_interval"][3] = False
        cfg["solar"]["power_kw_by_interval"][3] = 11.0
        cfg["battery"]["initial_charge_kwh"] = cfg["battery"]["minimum_charge_kwh"]
        result = simulate_day(cfg)
        row = result["intervals"][3]
        coupling = row["water_recovery_coupling"]
        pump = next(load for load in row["loads"] if load["name"] == LOAD)
        self.assertEqual(pump["requested_kwh"], 4.0)
        self.assertAlmostEqual(pump["served_kwh"], 4.0 * 11.0 / 15.0)
        self.assertAlmostEqual(coupling["service_fraction"], 11.0 / 15.0)
        self.assertAlmostEqual(row["water_recovered_l"], 11.0)
        self.assert_water_conservation(result)

    def test_complete_blackout_recovers_zero_and_conserves_water(self):
        cfg = self.cfg()
        count = cfg["intervals"]["count"]
        cfg["grid"]["available_by_interval"] = [False] * count
        cfg["solar"]["power_kw_by_interval"] = [0.0] * count
        cfg["battery"]["initial_charge_kwh"] = cfg["battery"]["minimum_charge_kwh"]
        result = simulate_day(cfg)
        self.assertEqual(result["water_summary"]["recovered_l"], 0.0)
        self.assertTrue(all(row["water_recovered_l"] == 0 for row in result["intervals"]))
        self.assert_water_conservation(result)

    def test_coupling_reuses_existing_energy_without_changing_dispatch(self):
        uncoupled = copy.deepcopy(self.coupled)
        del uncoupled["water"]["recovery_power_load"]
        first = simulate_day(uncoupled)
        second = simulate_day(self.coupled)
        for key in ("energy_summary", "load_totals", "lighting_profiles", "timer_audits"):
            self.assertEqual(second[key], first[key])
        for coupled_row, plain_row in zip(second["intervals"], first["intervals"]):
            self.assertEqual(coupled_row["loads"], plain_row["loads"])
            for key in (
                "requested_critical_kwh", "requested_noncritical_kwh",
                "served_critical_kwh", "served_noncritical_kwh",
                "solar_to_loads_kwh", "grid_to_loads_kwh", "battery_to_loads_kwh",
                "solar_to_battery_kwh", "grid_to_battery_kwh",
            ):
                self.assertEqual(coupled_row[key], plain_row[key])

    def test_absent_field_preserves_schema_v1_exactly(self):
        cfg = self.cfg()
        del cfg["water"]["recovery_power_load"]
        result = simulate_day(cfg)
        self.assertEqual(result["schema_version"], 1)
        self.assertNotIn("water_power_coupling", result)
        self.assertTrue(all("water_recovery_coupling" not in row for row in result["intervals"]))

    def test_invalid_load_references_are_rejected(self):
        for value in ("missing load", "", "   ", None, 4, True):
            with self.subTest(value=value):
                cfg = self.cfg()
                cfg["water"]["recovery_power_load"] = value
                with self.assertRaises(IndoorScenarioError):
                    simulate_day(cfg)

    def test_positive_recovery_with_zero_requested_energy_is_rejected(self):
        cfg = self.cfg()
        cfg["continuous_loads"][1]["power_kw"] = 0.0
        with self.assertRaisesRegex(IndoorScenarioError, "nonzero.*interval 3"):
            simulate_day(cfg)

    def test_negative_and_nonfinite_scheduled_recovery_remain_rejected(self):
        for value in (-1.0, math.nan, math.inf, -math.inf):
            with self.subTest(value=value):
                cfg = self.cfg()
                cfg["water"]["recovery_l_per_hour_by_interval"][3] = value
                with self.assertRaises(IndoorScenarioError):
                    simulate_day(cfg)


if __name__ == "__main__":
    unittest.main()
