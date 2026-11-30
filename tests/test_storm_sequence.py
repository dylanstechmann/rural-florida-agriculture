"""Tests for the consecutive-storm multi-day sequence with carried state and deferred yard backlog."""

import contextlib
import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from floridafarm.cli import main  # noqa: E402
from floridafarm.indoor import (  # noqa: E402
    IndoorScenarioError,
    load_indoor_scenario,
    simulate_day,
)
from floridafarm.storm_sequence import (  # noqa: E402
    MAX_SEQUENCE_DAYS,
    STORM_SEQUENCE_INPUT_SCHEMA,
    STORM_SEQUENCE_SCHEMA,
    load_storm_sequence,
    simulate_storm_days,
)

FLORIDA_CONFIG = ROOT / "config/florida-elevated-humid-storm.json"
SEQUENCE_EXAMPLE = ROOT / "config/storm-sequence-example.json"
PINNED_COINCIDENT_CONFIG = ROOT / "config/indoor-coincident-recovery-outage.json"
PINNED_COINCIDENT_SHA256 = "40db548f113be5fa877a52855e5f4f4ce1cb4fcff30887b3d917f56b93769d7c"
PINNED_BASELINE_JSON_SHA256 = "82981f9df5227450aa41d4b4620494564cc56c90f05fe6198d4ba0d3ffc78ba5"
PINNED_BLACKOUT_SHA256 = "3996c10f0ccb3944bee2e6c53bdf84c8cc544d7f3d47d45dda654692e79bf3bf"


def _write_manifest(directory):
    manifest = Path(directory) / "component-manifest.json"
    document = {
        "schemaVersion": "1.0.0",
        "exportId": "BUNKER-01-COMPONENT-MANIFEST",
        "exportType": "SYNTHETIC_COMPONENT_MANIFEST_EXPORT",
        "projectId": "BUNKER-01",
        "status": "SYNTHETIC_UNREVIEWED",
        "constructionAuthorized": False,
        "habitatDailyOperatingDemandIncluded": False,
        "physicalValidationPerformed": False,
        "components": [{
            "componentId": "BF-001",
            "name": "OCE-CTL-01",
            "kind": "fleet_entry",
            "revision": "r1",
            "electricEnergy_kWh": 12,
        }],
    }
    manifest.write_text(json.dumps(document), encoding="utf-8")
    return manifest, hashlib.sha256(manifest.read_bytes()).hexdigest()


class StormSequenceFixtureTests(unittest.TestCase):
    def test_default_single_day_outputs_remain_pinned(self):
        # The base storm day and its committed artifacts must stay byte-identical.
        cfg = load_indoor_scenario(FLORIDA_CONFIG)
        result = simulate_day(cfg)
        energy = result["energy_summary"]
        water = result["water_summary"]
        self.assertAlmostEqual(energy["solar_curtailed_kwh"], 170.2, places=6)
        self.assertAlmostEqual(energy["shed_critical_kwh"], 26.5, places=6)
        self.assertAlmostEqual(energy["shed_noncritical_kwh"], 48.4, places=6)
        self.assertAlmostEqual(water["recovered_l"], 408.15, places=6)
        self.assertAlmostEqual(water["shortfall_l"], 7.85, places=6)
        self.assertEqual(energy["battery_final_charge_kwh"], 80.5)
        self.assertEqual(water["final_stock_l"], 30.0)
        self.assertEqual(
            hashlib.sha256(PINNED_COINCIDENT_CONFIG.read_bytes()).hexdigest(),
            PINNED_COINCIDENT_SHA256,
        )
        baseline = (ROOT / "docs/indoor-simulation.json").read_bytes()
        self.assertEqual(hashlib.sha256(baseline).hexdigest(), PINNED_BASELINE_JSON_SHA256)
        blackout_cfg = copy.deepcopy(load_indoor_scenario(ROOT / "config/indoor-simulation.json"))
        count = blackout_cfg["intervals"]["count"]
        blackout_cfg["grid"]["available_by_interval"] = [False] * count
        blackout_cfg["solar"]["power_kw_by_interval"] = [0.0] * count
        blackout_cfg["battery"]["initial_charge_kwh"] = blackout_cfg["battery"]["minimum_charge_kwh"]
        from floridafarm.indoor_report import render_indoor_json
        blackout_bytes = render_indoor_json(simulate_day(blackout_cfg)).encode("utf-8")
        self.assertEqual(hashlib.sha256(blackout_bytes).hexdigest(), PINNED_BLACKOUT_SHA256)

    def test_example_sequence_multi_day_carry_and_backlog_arithmetic(self):
        with tempfile.TemporaryDirectory() as td:
            manifest, digest = _write_manifest(td)
            receipt = simulate_storm_days(FLORIDA_CONFIG, SEQUENCE_EXAMPLE, manifest, digest)

        self.assertEqual(receipt["schema"], STORM_SEQUENCE_SCHEMA)
        self.assertEqual(receipt["scope"], "simulation_only")
        self.assertIs(receipt["below_grade_rooms"], False)
        self.assertIs(receipt["physical_operation_authorized"], False)
        self.assertIs(receipt["agronomic_claim_allowed"], False)
        self.assertIs(receipt["measured_field_performance"], False)
        self.assertEqual(receipt["component"]["component_manifest_sha256"], digest)
        self.assertEqual(
            receipt["sequence"]["input_sha256"],
            hashlib.sha256(SEQUENCE_EXAMPLE.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            receipt["sequence"]["labels"], ["storm-day-1", "storm-day-2", "storm-day-3"],
        )
        days = receipt["days"]
        self.assertEqual(len(days), 3)

        # Carried battery/water state chains day to day; simulate_day defaults are untouched.
        base_cfg = load_indoor_scenario(FLORIDA_CONFIG)
        self.assertEqual(base_cfg["battery"]["initial_charge_kwh"], 80.5)
        self.assertEqual(base_cfg["water"]["initial_stock_l"], 40.0)
        self.assertEqual(days[0]["state_carry_in"], {"battery_charge_kwh": 80.5, "water_stock_l": 40.0})
        for previous, current in zip(days, days[1:]):
            self.assertEqual(current["state_carry_in"], previous["state_carry_out"])
        self.assertEqual(days[0]["state_carry_out"]["water_stock_l"], 12.0)
        self.assertEqual(days[1]["state_carry_in"]["water_stock_l"], 12.0)
        for day in days:
            self.assertEqual(day["state_carry_out"]["battery_charge_kwh"], 80.5)

        # Day energy and water summaries follow the per-day overrides and carried stock.
        self.assertAlmostEqual(days[0]["energy_summary"]["solar_curtailed_kwh"], 170.2, places=6)
        self.assertAlmostEqual(days[0]["energy_summary"]["shed_critical_kwh"], 26.5, places=6)
        self.assertAlmostEqual(days[0]["energy_summary"]["shed_noncritical_kwh"], 48.4, places=6)
        self.assertEqual(days[0]["energy_summary"]["outage_intervals"], 4)
        self.assertAlmostEqual(days[0]["water_summary"]["shortfall_l"], 25.85, places=6)
        self.assertAlmostEqual(days[0]["water_summary"]["recovered_l"], 408.15, places=6)
        self.assertAlmostEqual(days[1]["energy_summary"]["solar_curtailed_kwh"], 208.8, places=6)
        self.assertAlmostEqual(days[1]["energy_summary"]["shed_noncritical_kwh"], 94.3, places=6)
        self.assertEqual(days[1]["energy_summary"]["outage_intervals"], 7)
        self.assertAlmostEqual(days[1]["water_summary"]["shortfall_l"], 35.85, places=6)
        self.assertAlmostEqual(days[2]["energy_summary"]["solar_curtailed_kwh"], 170.2, places=6)
        self.assertAlmostEqual(days[2]["water_summary"]["shortfall_l"], 17.85, places=6)
        self.assertIs(days[1]["scenario_overrides"]["grid_available_override"], True)
        self.assertEqual(days[1]["scenario_overrides"]["makeup_outage"], None)
        self.assertEqual(days[0]["scenario_overrides"]["makeup_outage"], [1140, 1320])

        # Deferral ledger: day 1 defers 6.0 kWh; day 2 re-credits it from the extended-storm
        # midday surplus at interval 14 (840-900), closing the backlog.
        day1, day2, day3 = days
        self.assertAlmostEqual(day1["yard_tasks"][1]["unserved_kwh"], 6.0, places=6)
        self.assertAlmostEqual(day1["backlog"]["opening_kwh"], 0.0, places=6)
        self.assertAlmostEqual(day1["backlog"]["newly_deferred_kwh"], 6.0, places=6)
        self.assertAlmostEqual(day1["backlog"]["closing_kwh"], 6.0, places=6)
        self.assertAlmostEqual(day2["backlog"]["opening_kwh"], 6.0, places=6)
        self.assertAlmostEqual(day2["backlog"]["recredited_kwh"], 6.0, places=6)
        self.assertAlmostEqual(day2["backlog"]["closing_kwh"], 0.0, places=6)
        entry = day2["backlog"]["entries"][0]
        self.assertEqual(entry["task_id"], "storm-day1-afternoon-contrast")
        self.assertEqual(entry["origin_day_index"], 1)
        self.assertAlmostEqual(entry["opening_owed_kwh"], 6.0, places=6)
        self.assertAlmostEqual(entry["closing_owed_kwh"], 0.0, places=6)
        self.assertEqual(entry["intervals"][0]["interval_index"], 14)
        self.assertAlmostEqual(entry["intervals"][0]["credited_kwh"], 6.0, places=6)
        for day in days:
            backlog = day["backlog"]
            self.assertAlmostEqual(
                backlog["closing_kwh"],
                backlog["opening_kwh"] - backlog["recredited_kwh"] + backlog["newly_deferred_kwh"],
                places=6,
            )
        self.assertAlmostEqual(day3["backlog"]["opening_kwh"], 0.0, places=6)

        totals = receipt["totals"]
        self.assertAlmostEqual(totals["solar_curtailed_kwh"], 549.2, places=6)
        self.assertAlmostEqual(totals["shed_critical_kwh"], 79.5, places=6)
        self.assertAlmostEqual(totals["shed_noncritical_kwh"], 191.1, places=6)
        self.assertAlmostEqual(totals["yard_requested_kwh"], 33.0, places=6)
        self.assertAlmostEqual(totals["yard_credited_kwh"], 27.0, places=6)
        self.assertAlmostEqual(totals["yard_unserved_kwh"], 6.0, places=6)
        self.assertAlmostEqual(totals["backlog_recredited_kwh"], 6.0, places=6)
        self.assertAlmostEqual(totals["final_backlog_kwh"], 0.0, places=6)
        self.assertAlmostEqual(totals["final_battery_charge_kwh"], 80.5, places=6)
        self.assertAlmostEqual(totals["final_water_stock_l"], 30.0, places=6)

    def test_sequence_document_strict_rejection(self):
        base_cfg = load_indoor_scenario(FLORIDA_CONFIG)
        valid = {
            "schema": STORM_SEQUENCE_INPUT_SCHEMA,
            "days": [{"label": "day-1"}],
        }
        bad_documents = [
            ("unknown top key", dict(valid, extra=1)),
            ("wrong schema", dict(valid, schema="synthetic-farm-storm-sequence-input/2")),
            ("missing days", {"schema": STORM_SEQUENCE_INPUT_SCHEMA}),
            ("empty days", dict(valid, days=[])),
            ("non-list days", dict(valid, days={})),
            ("non-object day", dict(valid, days=[42])),
            ("missing label", dict(valid, days=[{}])),
            ("empty label", dict(valid, days=[{"label": "  "}])),
            ("unknown day key", dict(valid, days=[{"label": "d", "authorize": True}])),
            ("bad makeup outage", dict(valid, days=[{"label": "d", "makeup_outage": [600]}])),
            ("inverted makeup outage", dict(valid, days=[{"label": "d", "makeup_outage": [600, 600]}])),
            ("float makeup outage", dict(valid, days=[{"label": "d", "makeup_outage": [600.5, 720]}])),
            ("short grid override", dict(valid, days=[{"label": "d", "grid_available_by_interval": [True]}])),
            ("bad grid entry", dict(valid, days=[{"label": "d", "grid_available_by_interval": [1] * 24}])),
            ("short solar override", dict(valid, days=[{"label": "d", "solar_power_kw_by_interval": [1.0]}])),
            ("negative solar", dict(valid, days=[{"label": "d", "solar_power_kw_by_interval": [-1.0] + [1.0] * 23}])),
            ("non-list yard tasks", dict(valid, days=[{"label": "d", "yard_tasks": {}}])),
            ("unknown task key", dict(valid, days=[{"label": "d", "yard_tasks": [
                {"task_id": "t", "role_class": "x", "start_minute": 600, "end_minute": 660,
                 "power_kw": 1.0, "authorize": True},
            ]}])),
            ("duplicate task across days", dict(valid, days=[
                {"label": "d1", "yard_tasks": [
                    {"task_id": "dup", "role_class": "x", "start_minute": 600, "end_minute": 660, "power_kw": 1.0},
                ]},
                {"label": "d2", "yard_tasks": [
                    {"task_id": "dup", "role_class": "y", "start_minute": 660, "end_minute": 720, "power_kw": 1.0},
                ]},
            ])),
            ("too many days", dict(valid, days=[{"label": f"d-{i}"} for i in range(MAX_SEQUENCE_DAYS + 1)])),
        ]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "sequence.json"
            for label, document in bad_documents:
                with self.subTest(label=label):
                    path.write_text(json.dumps(document), encoding="utf-8")
                    with self.assertRaises(IndoorScenarioError):
                        load_storm_sequence(path, base_cfg)

    def test_manifest_pin_and_component_identity_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            manifest, digest = _write_manifest(td)
            with self.assertRaisesRegex(IndoorScenarioError, "SHA-256"):
                simulate_storm_days(FLORIDA_CONFIG, SEQUENCE_EXAMPLE, manifest, "0" * 64)
            document = json.loads(manifest.read_text(encoding="utf-8"))
            document["constructionAuthorized"] = True
            manifest.write_text(json.dumps(document), encoding="utf-8")
            tampered_digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
            with self.assertRaisesRegex(IndoorScenarioError, "constructionAuthorized"):
                simulate_storm_days(FLORIDA_CONFIG, SEQUENCE_EXAMPLE, manifest, tampered_digest)

            _, digest = _write_manifest(td)
            sequence = json.loads(SEQUENCE_EXAMPLE.read_text(encoding="utf-8"))
            sequence["days"][0]["yard_tasks"][0]["component_id"] = "BF-999"
            bad_sequence = Path(td) / "bad-sequence.json"
            bad_sequence.write_text(json.dumps(sequence), encoding="utf-8")
            with self.assertRaisesRegex(IndoorScenarioError, "component_id"):
                simulate_storm_days(FLORIDA_CONFIG, bad_sequence, manifest, digest)

    def test_cli_deterministic_json_out_and_guards(self):
        with tempfile.TemporaryDirectory() as td:
            manifest, digest = _write_manifest(td)
            out_a = Path(td) / "storm-a.json"
            out_b = Path(td) / "storm-b.json"
            stdout_a = io.StringIO()
            with contextlib.redirect_stdout(stdout_a):
                rc = main([
                    "simulate-storm-days",
                    "--config", str(FLORIDA_CONFIG),
                    "--sequence", str(SEQUENCE_EXAMPLE),
                    "--equipment-manifest", str(manifest),
                    "--expect-equipment-sha256", digest,
                    "--json-out", str(out_a),
                ])
            self.assertEqual(rc, 0)
            stdout_b = io.StringIO()
            with contextlib.redirect_stdout(stdout_b):
                rc = main([
                    "simulate-storm-days",
                    "--config", str(FLORIDA_CONFIG),
                    "--sequence", str(SEQUENCE_EXAMPLE),
                    "--equipment-manifest", str(manifest),
                    "--expect-equipment-sha256", digest,
                    "--json-out", str(out_b),
                ])
            self.assertEqual(rc, 0)
            self.assertEqual(stdout_a.getvalue(), stdout_b.getvalue())
            self.assertEqual(out_a.read_bytes(), out_b.read_bytes())
            self.assertEqual(out_a.read_bytes(), stdout_a.getvalue().encode("utf-8"))
            payload = json.loads(out_a.read_bytes())
            self.assertEqual(payload["schema"], STORM_SEQUENCE_SCHEMA)
            self.assertEqual(payload["sequence"]["day_count"], 3)

            # Fail closed on wrong digest and on colliding output paths.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                main([
                    "simulate-storm-days",
                    "--config", str(FLORIDA_CONFIG),
                    "--sequence", str(SEQUENCE_EXAMPLE),
                    "--equipment-manifest", str(manifest),
                    "--expect-equipment-sha256", "0" * 64,
                    "--json-out", str(Path(td) / "never.json"),
                ])
            self.assertEqual(error.exception.code, 2)
            self.assertIn("SHA-256", stderr.getvalue())
            self.assertFalse((Path(td) / "never.json").exists())

            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                main([
                    "simulate-storm-days",
                    "--config", str(FLORIDA_CONFIG),
                    "--sequence", str(SEQUENCE_EXAMPLE),
                    "--equipment-manifest", str(manifest),
                    "--expect-equipment-sha256", digest,
                    "--json-out", str(FLORIDA_CONFIG),
                ])
            self.assertEqual(error.exception.code, 2)
            self.assertIn("distinct paths", stderr.getvalue())

    def test_sequence_is_deterministic_across_runs(self):
        with tempfile.TemporaryDirectory() as td:
            manifest, digest = _write_manifest(td)
            first = simulate_storm_days(FLORIDA_CONFIG, SEQUENCE_EXAMPLE, manifest, digest)
            second = simulate_storm_days(FLORIDA_CONFIG, SEQUENCE_EXAMPLE, manifest, digest)
            self.assertEqual(
                json.dumps(first, indent=2, allow_nan=False),
                json.dumps(second, indent=2, allow_nan=False),
            )


if __name__ == "__main__":
    unittest.main()
