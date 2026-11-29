"""Tests for the synthetic Florida elevated humid/storm fixture and multi-task yard schedule."""

import contextlib
import copy
import hashlib
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from floridafarm.cli import main  # noqa: E402
from floridafarm.indoor import (  # noqa: E402
    RECOVERY_COUPLING_MODEL,
    IndoorScenarioError,
    load_indoor_scenario,
    simulate_day,
)
from floridafarm.indoor_report import render_indoor_json, render_indoor_markdown  # noqa: E402
from floridafarm.yard import YARD_SCHEDULE_SCHEMA, yard_schedule, yard_window  # noqa: E402

FLORIDA_CONFIG = ROOT / "config/florida-elevated-humid-storm.json"
SCHEDULE_EXAMPLE = ROOT / "config/yard-schedule-example.json"
PINNED_COINCIDENT_CONFIG = ROOT / "config/indoor-coincident-recovery-outage.json"
PINNED_COINCIDENT_SHA256 = "40db548f113be5fa877a52855e5f4f4ce1cb4fcff30887b3d917f56b93769d7c"


class FloridaHumidStormFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = load_indoor_scenario(FLORIDA_CONFIG)
        cls.result = simulate_day(cls.cfg)

    def test_pinned_coincident_fixture_sha256_is_untouched(self):
        digest = hashlib.sha256(PINNED_COINCIDENT_CONFIG.read_bytes()).hexdigest()
        self.assertEqual(digest, PINNED_COINCIDENT_SHA256)

    def test_fixture_explicitly_labels_elevated_florida_synthetic_scope(self):
        self.assertEqual(self.cfg["intervals"]["count"], 24)
        self.assertEqual(self.result["schema_version"], 2)
        self.assertIn("no below-grade rooms", self.cfg["scenario"]["location_placeholder"].lower())
        self.assertIn("NON-OPERATIONAL", self.cfg["scenario"]["status"])
        self.assertIn("rainwater", self.cfg["scenario"]["source_label"].lower())
        self.assertIn("condensate", self.cfg["scenario"]["source_label"].lower())
        self.assertEqual(
            self.cfg["water"]["recovery_power_load"],
            "continuous: pump skid (synthetic load)",
        )
        continuous_by_name = {row["name"]: row for row in self.cfg["continuous_loads"]}
        self.assertEqual(continuous_by_name["dehumidification (synthetic load)"]["criticality"], "critical")
        self.assertEqual(continuous_by_name["pump skid (synthetic load)"]["criticality"], "critical")

    def test_midday_curtailed_solar_and_afternoon_storm_recovery_curtailment(self):
        energy = self.result["energy_summary"]
        water = self.result["water_summary"]
        # Real non-zero curtailed solar in late-morning/midday hours (09:00-14:00)
        surplus_indices = [
            row["index"] for row in self.result["intervals"] if row["solar_curtailed_kwh"] > 0
        ]
        self.assertEqual(surplus_indices, [9, 10, 11, 12, 13])
        self.assertAlmostEqual(energy["solar_curtailed_kwh"], 170.2, places=6)
        self.assertLessEqual(energy["energy_balance_max_residual_kwh"], 1e-9)

        # Late-afternoon convective storm outage (15:00-19:00) sheds load and curtails recovery
        outage = [row for row in self.result["intervals"] if not row["grid_available"]]
        self.assertEqual([row["index"] for row in outage], [15, 16, 17, 18])
        self.assertEqual(energy["outage_intervals"], 4)
        self.assertAlmostEqual(energy["shed_critical_kwh"], 26.5, places=6)
        self.assertAlmostEqual(energy["shed_noncritical_kwh"], 48.4, places=6)
        self.assertEqual(
            [round(row["water_recovery_coupling"]["service_fraction"], 6) for row in outage],
            [1.0, 1.0, 0.675, 0.0],
        )
        lost_recovery = sum(
            row["water_recovery_coupling"]["scheduled_recovery_l"] - row["water_recovered_l"]
            for row in outage
        )
        self.assertAlmostEqual(lost_recovery, 23.85, places=6)
        self.assertAlmostEqual(water["shortfall_l"], 7.85, places=6)
        self.assertAlmostEqual(water["recovered_l"], 408.15, places=6)

        # Uncoupled comparison confirms energy dispatch is unchanged and shortfall drops when uncoupled
        uncoupled = copy.deepcopy(self.cfg)
        del uncoupled["water"]["recovery_power_load"]
        ref = simulate_day(uncoupled)
        self.assertEqual(ref["energy_summary"], energy)
        self.assertLess(ref["water_summary"]["shortfall_l"], water["shortfall_l"])

    def test_simulate_day_cli_emits_v2_report_markdown_and_water_handoff(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            json_out = root / "florida-day.json"
            md_out = root / "florida-day.md"
            handoff_out = root / "florida-water-handoff.json"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main([
                    "simulate-day",
                    "--config", str(FLORIDA_CONFIG),
                    "--json-out", str(json_out),
                    "--markdown-out", str(md_out),
                    "--water-handoff-out", str(handoff_out),
                ])
            self.assertEqual(rc, 0)
            report_bytes = json_out.read_bytes()
            report = json.loads(report_bytes)
            handoff = json.loads(handoff_out.read_bytes())
            markdown = md_out.read_text(encoding="utf-8")
            self.assertEqual(report["schema_version"], 2)
            self.assertEqual(handoff, {
                "schema": "synthetic-farm-water-handoff/2",
                "report_sha256": hashlib.sha256(report_bytes).hexdigest(),
                "reservoir_capacity_l": 1200.0,
                "recovery_power_load": "continuous: pump skid (synthetic load)",
                "coupling_model": RECOVERY_COUPLING_MODEL,
            })
            self.assertIn("Power-coupled water stock ledger", markdown)
            self.assertIn("Pump service fraction", markdown)
            self.assertEqual(report_bytes.decode("utf-8"), render_indoor_json(self.result))
            self.assertEqual(markdown, render_indoor_markdown(self.result))


class YardScheduleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.manifest = self.root / "component-manifest.json"
        self.component = {
            "componentId": "BF-001",
            "name": "OCE-CTL-01",
            "kind": "fleet_entry",
            "revision": "r1",
            "electricEnergy_kWh": 12,
        }
        self.document = {
            "schemaVersion": "1.0.0",
            "exportId": "BUNKER-01-COMPONENT-MANIFEST",
            "exportType": "SYNTHETIC_COMPONENT_MANIFEST_EXPORT",
            "projectId": "BUNKER-01",
            "status": "SYNTHETIC_UNREVIEWED",
            "constructionAuthorized": False,
            "habitatDailyOperatingDemandIncluded": False,
            "physicalValidationPerformed": False,
            "components": [self.component],
        }

    def write_manifest(self):
        self.manifest.write_text(json.dumps(self.document), encoding="utf-8")
        return hashlib.sha256(self.manifest.read_bytes()).hexdigest()

    def test_yard_window_on_florida_fixture_shows_midday_credit_vs_storm_shortage(self):
        digest = self.write_manifest()
        midday = yard_window(FLORIDA_CONFIG, self.manifest, digest, 660, 720, 6.0)
        self.assertEqual(midday["schema"], "synthetic-farm-yard-energy/1")
        self.assertAlmostEqual(midday["totals"]["task_credited_kwh"], 6.0)
        self.assertAlmostEqual(midday["totals"]["task_unserved_kwh"], 0.0)
        self.assertAlmostEqual(midday["totals"]["curtailed_solar_in_window_kwh"], 45.2)

        storm = yard_window(FLORIDA_CONFIG, self.manifest, digest, 900, 960, 6.0)
        self.assertAlmostEqual(storm["totals"]["task_credited_kwh"], 0.0)
        self.assertAlmostEqual(storm["totals"]["task_unserved_kwh"], 6.0)
        self.assertAlmostEqual(storm["totals"]["curtailed_solar_in_window_kwh"], 0.0)

    def test_yard_window_existing_config_output_is_preserved_exactly(self):
        digest = self.write_manifest()
        baseline_cfg = ROOT / "config/indoor-simulation.json"
        report = yard_window(baseline_cfg, self.manifest, digest, 690, 780, 2.0)
        self.assertEqual(set(report.keys()), {
            "schema", "task", "task_power_kw", "window_minutes",
            "component", "farm_report_sha256", "intervals", "totals", "assumptions",
        })
        self.assertEqual(report["schema"], "synthetic-farm-yard-energy/1")
        self.assertEqual(report["totals"]["task_requested_kwh"], 3.0)
        self.assertEqual(report["totals"]["task_credited_kwh"], 0.0)
        self.assertEqual(report["totals"]["task_unserved_kwh"], 3.0)

    def test_example_schedule_cli_emits_required_receipt_and_bounds(self):
        digest = self.write_manifest()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            rc = main([
                "yard-schedule",
                "--config", str(FLORIDA_CONFIG),
                "--equipment-manifest", str(self.manifest),
                "--expect-equipment-sha256", digest,
                "--tasks", str(SCHEDULE_EXAMPLE),
            ])
        self.assertEqual(rc, 0)
        receipt = json.loads(output.getvalue())
        self.assertEqual(receipt["schema"], YARD_SCHEDULE_SCHEMA)
        self.assertEqual(receipt["scope"], "simulation_only")
        self.assertIs(receipt["below_grade_rooms"], False)
        self.assertIs(receipt["physical_operation_authorized"], False)
        self.assertIs(receipt["measured_field_performance"], False)
        self.assertEqual(receipt["component"]["component_manifest_sha256"], digest)
        self.assertEqual(
            receipt["tasks_input_sha256"],
            hashlib.sha256(SCHEDULE_EXAMPLE.read_bytes()).hexdigest(),
        )
        self.assertEqual(receipt["task_count"], 3)
        self.assertEqual(receipt["conflict_count"], 0)
        self.assertEqual(receipt["conflicts"], [])

        totals = receipt["totals"]
        self.assertAlmostEqual(totals["farm_initial_curtailed_solar_kwh"], 170.2)
        self.assertAlmostEqual(totals["tasks_requested_kwh"], 19.0)
        self.assertAlmostEqual(totals["tasks_credited_kwh"], 15.0)
        self.assertAlmostEqual(totals["tasks_unserved_kwh"], 4.0)
        self.assertAlmostEqual(totals["farm_remaining_curtailed_solar_kwh"], 155.2)
        self.assertAlmostEqual(
            totals["farm_initial_curtailed_solar_kwh"],
            totals["tasks_credited_kwh"] + totals["farm_remaining_curtailed_solar_kwh"],
        )

        by_id = {task["task_id"]: task for task in receipt["tasks"]}
        self.assertTrue(by_id["bf001-dry-yard-loader-staging"]["fully_served_by_curtailed_solar"])
        self.assertEqual(by_id["bf001-dry-yard-loader-staging"]["credited_kwh"], 12.0)
        self.assertTrue(by_id["pocket-pal-inert-tote-handoff"]["fully_served_by_curtailed_solar"])
        self.assertEqual(by_id["pocket-pal-inert-tote-handoff"]["credited_kwh"], 3.0)
        self.assertFalse(by_id["bf001-storm-standby-contrast"]["fully_served_by_curtailed_solar"])
        self.assertEqual(by_id["bf001-storm-standby-contrast"]["unserved_kwh"], 4.0)

        # Deterministic replay check
        second = io.StringIO()
        with contextlib.redirect_stdout(second):
            main([
                "yard-schedule",
                "--config", str(FLORIDA_CONFIG),
                "--equipment-manifest", str(self.manifest),
                "--expect-equipment-sha256", digest,
                "--tasks", str(SCHEDULE_EXAMPLE),
            ])
        self.assertEqual(second.getvalue(), output.getvalue())

    def test_overlapping_tasks_cannot_double_count_curtailed_solar_budget(self):
        digest = self.write_manifest()
        # Interval 11 (660-720) has exactly 45.2 kWh of curtailed solar in florida-elevated-humid-storm.json.
        # Three tasks request 30 + 25 + 10 = 65 kWh inside interval 11.
        tasks = [
            {
                "task_id": "loader-high-draw",
                "role_class": "tracked-concept",
                "component_id": "BF-001",
                "zone": "zone-A",
                "charger_id": "charger-A",
                "start_minute": 660,
                "end_minute": 720,
                "power_kw": 30.0,
            },
            {
                "task_id": "humanoid-charge-bank",
                "role_class": "humanoid-concept",
                "zone": "zone-B",
                "charger_id": "charger-B",
                "start_minute": 660,
                "end_minute": 720,
                "power_kw": 25.0,
            },
            {
                "task_id": "aux-tote-staging",
                "role_class": "humanoid-concept",
                "zone": "zone-C",
                "charger_id": "charger-C",
                "start_minute": 660,
                "end_minute": 720,
                "power_kw": 10.0,
            },
        ]
        receipt = yard_schedule(FLORIDA_CONFIG, self.manifest, digest, tasks)
        first, second, third = receipt["tasks"]
        self.assertAlmostEqual(first["credited_kwh"], 30.0)
        self.assertAlmostEqual(first["unserved_kwh"], 0.0)
        self.assertAlmostEqual(second["credited_kwh"], 15.2)
        self.assertAlmostEqual(second["unserved_kwh"], 9.8)
        self.assertAlmostEqual(third["credited_kwh"], 0.0)
        self.assertAlmostEqual(third["unserved_kwh"], 10.0)

        ledger_11 = next(row for row in receipt["interval_ledger"] if row["interval_index"] == 11)
        self.assertAlmostEqual(ledger_11["initial_curtailed_solar_kwh"], 45.2)
        self.assertAlmostEqual(ledger_11["tasks_requested_kwh"], 65.0)
        self.assertAlmostEqual(ledger_11["tasks_credited_kwh"], 45.2)
        self.assertAlmostEqual(ledger_11["remaining_curtailed_solar_kwh"], 0.0)
        self.assertAlmostEqual(receipt["totals"]["tasks_credited_kwh"], 45.2)
        self.assertAlmostEqual(receipt["totals"]["tasks_unserved_kwh"], 19.8)

    def test_partial_interval_overlap_respects_both_prorated_share_and_remaining_budget(self):
        digest = self.write_manifest()
        # Interval 9 (540-600) has 28.4 kWh curtailed solar.
        # Task A takes 540-570 (half hour): prorated share is 14.2 kWh; power 40 kW requests 20 kWh -> credits 14.2 kWh, leaves 14.2 kWh.
        # Task B takes 570-600 (half hour): prorated share is 14.2 kWh; remaining is 14.2 kWh -> credits 14.2 kWh, leaves 0.0 kWh.
        # Task C takes 540-600 (full hour): remaining is 0.0 kWh -> credits 0.0 kWh.
        tasks = [
            {"task_id": "t-a", "role_class": "tracked-concept", "start_minute": 540, "end_minute": 570, "power_kw": 40.0},
            {"task_id": "t-b", "role_class": "humanoid-concept", "start_minute": 570, "end_minute": 600, "power_kw": 30.0},
            {"task_id": "t-c", "role_class": "humanoid-concept", "start_minute": 540, "end_minute": 600, "power_kw": 5.0},
        ]
        receipt = yard_schedule(FLORIDA_CONFIG, self.manifest, digest, tasks)
        a, b, c = receipt["tasks"]
        self.assertAlmostEqual(a["credited_kwh"], 14.2)
        self.assertAlmostEqual(a["unserved_kwh"], 5.8)
        self.assertAlmostEqual(b["credited_kwh"], 14.2)
        self.assertAlmostEqual(b["unserved_kwh"], 0.8)
        self.assertAlmostEqual(c["credited_kwh"], 0.0)
        self.assertAlmostEqual(c["unserved_kwh"], 5.0)
        ledger_9 = next(row for row in receipt["interval_ledger"] if row["interval_index"] == 9)
        self.assertAlmostEqual(ledger_9["tasks_credited_kwh"], 28.4)
        self.assertAlmostEqual(ledger_9["remaining_curtailed_solar_kwh"], 0.0)

    def test_zone_and_charger_overlap_conflict_detection(self):
        digest = self.write_manifest()
        tasks = [
            {
                "task_id": "bf001-stage",
                "role_class": "tracked-concept",
                "component_id": "BF-001",
                "zone": "pad-A",
                "charger_id": "chg-1",
                "start_minute": 600,
                "end_minute": 690,
                "power_kw": 5.0,
            },
            {
                "task_id": "pocket-pal-shared",
                "role_class": "humanoid-concept",
                "zone": "pad-A",
                "charger_id": "chg-1",
                "start_minute": 660,
                "end_minute": 720,
                "power_kw": 2.0,
            },
            {
                "task_id": "adjacent-no-overlap",
                "role_class": "humanoid-concept",
                "zone": "pad-A",
                "charger_id": "chg-1",
                "start_minute": 720,
                "end_minute": 780,
                "power_kw": 2.0,
            },
        ]
        receipt = yard_schedule(FLORIDA_CONFIG, self.manifest, digest, tasks)
        self.assertEqual(receipt["conflict_count"], 2)
        self.assertEqual(receipt["conflicts"], [
            {
                "kind": "same_zone_overlap",
                "resource": "pad-A",
                "task_ids": ["bf001-stage", "pocket-pal-shared"],
                "overlap_minutes": [660, 690],
            },
            {
                "kind": "shared_charger_overlap",
                "resource": "chg-1",
                "task_ids": ["bf001-stage", "pocket-pal-shared"],
                "overlap_minutes": [660, 690],
            },
        ])

    def test_manifest_sha256_and_unknown_component_id_rejection(self):
        digest = self.write_manifest()
        valid_task = [{
            "task_id": "t1",
            "role_class": "tracked-concept",
            "component_id": "BF-001",
            "start_minute": 660,
            "end_minute": 720,
            "power_kw": 2.0,
        }]
        # Wrong digest rejected
        with self.assertRaisesRegex(IndoorScenarioError, "SHA-256"):
            yard_schedule(FLORIDA_CONFIG, self.manifest, "0" * 64, valid_task)
        # Unknown component_id rejected
        bad_comp = [dict(valid_task[0], component_id="BF-999")]
        with self.assertRaisesRegex(IndoorScenarioError, "component_id"):
            yard_schedule(FLORIDA_CONFIG, self.manifest, digest, bad_comp)

    def test_malformed_and_negative_task_inputs_rejected(self):
        digest = self.write_manifest()
        bad_payloads = [
            ("empty list", []),
            ("wrong root type", 42),
            ("missing tasks key", {"schema": "x"}),
            ("unknown doc key", {"tasks": [{"task_id": "a", "role_class": "x", "start_minute": 0, "end_minute": 60, "power_kw": 1}], "extra": 1}),
            ("duplicate task_id", [
                {"task_id": "dup", "role_class": "x", "start_minute": 600, "end_minute": 660, "power_kw": 1},
                {"task_id": "dup", "role_class": "y", "start_minute": 660, "end_minute": 720, "power_kw": 1},
            ]),
            ("negative power", [{"task_id": "t", "role_class": "x", "start_minute": 600, "end_minute": 660, "power_kw": -2.0}]),
            ("zero power", [{"task_id": "t", "role_class": "x", "start_minute": 600, "end_minute": 660, "power_kw": 0.0}]),
            ("boolean power", [{"task_id": "t", "role_class": "x", "start_minute": 600, "end_minute": 660, "power_kw": True}]),
            ("nan power", [{"task_id": "t", "role_class": "x", "start_minute": 600, "end_minute": 660, "power_kw": math.nan}]),
            ("inf power", [{"task_id": "t", "role_class": "x", "start_minute": 600, "end_minute": 660, "power_kw": math.inf}]),
            ("negative start", [{"task_id": "t", "role_class": "x", "start_minute": -1, "end_minute": 60, "power_kw": 1.0}]),
            ("end past 1440", [{"task_id": "t", "role_class": "x", "start_minute": 600, "end_minute": 1441, "power_kw": 1.0}]),
            ("inverted window", [{"task_id": "t", "role_class": "x", "start_minute": 720, "end_minute": 660, "power_kw": 1.0}]),
            ("zero-width window", [{"task_id": "t", "role_class": "x", "start_minute": 660, "end_minute": 660, "power_kw": 1.0}]),
            ("float start_minute", [{"task_id": "t", "role_class": "x", "start_minute": 600.5, "end_minute": 660, "power_kw": 1.0}]),
            ("empty role_class", [{"task_id": "t", "role_class": "  ", "start_minute": 600, "end_minute": 660, "power_kw": 1.0}]),
            ("unknown task field", [{"task_id": "t", "role_class": "x", "start_minute": 600, "end_minute": 660, "power_kw": 1.0, "authorize": True}]),
        ]
        for label, payload in bad_payloads:
            with self.subTest(label=label), self.assertRaises(IndoorScenarioError):
                yard_schedule(FLORIDA_CONFIG, self.manifest, digest, payload)

        # CLI reports error cleanly (exit code 2) on malformed task file
        bad_file = self.root / "bad-tasks.json"
        bad_file.write_text(json.dumps([{"task_id": "t", "role_class": "x", "start_minute": 600, "end_minute": 660, "power_kw": -1}]), encoding="utf-8")
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
            main([
                "yard-schedule",
                "--config", str(FLORIDA_CONFIG),
                "--equipment-manifest", str(self.manifest),
                "--expect-equipment-sha256", digest,
                "--tasks", str(bad_file),
            ])
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("power_kw", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
