"""Tests for the synthetic settlement-001 farm rollup and contribution emitter."""

import contextlib
import copy
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from floridafarm.cli import main  # noqa: E402
from floridafarm.config import load_scenario  # noqa: E402
from floridafarm.indoor import load_indoor_scenario, simulate_day  # noqa: E402
from floridafarm.indoor_report import (  # noqa: E402
    render_indoor_json,
    render_indoor_markdown,
)
from floridafarm.report import render_report  # noqa: E402
from floridafarm.settlement import (  # noqa: E402
    CANONICAL_RESOURCES,
    CONTRIBUTION_SCHEMA,
    GENERATED_BY_DEFAULT,
    PINNED_EQUIPMENT_MANIFEST_SHA256,
    PINNED_SCENARIO_ID,
    PINNED_SCENARIO_SHA256,
    REPO_NAME,
    REQUIRED_CONTRIBUTION_KEYS,
    ROLLUP_SCHEMA,
    SettlementError,
    ZONE_ID,
    build_settlement_contribution,
    canonical_json_bytes,
    compute_daily_settlement_rollup,
    emit_settlement_contribution,
    load_settlement_scenario,
    sha256_bytes,
    validate_settlement_contribution,
)
from floridafarm.storm_sequence import receipt_bytes, simulate_storm_days  # noqa: E402

SCENARIO_FILE = ROOT / "examples/settlement-001/scenario.json"
CONTRIBUTION_FILE = ROOT / "examples/settlement-001/contribution.json"
CAMPUS_CONFIG = ROOT / "config/scenario.json"
INDOOR_CONFIG = ROOT / "config/florida-elevated-humid-storm.json"
MACHINERY_SCHEDULE = ROOT / "config/machinery-schedule-example.json"
YARD_TASKS = ROOT / "config/yard-schedule-example.json"
FIXTURE_MANIFEST = ROOT / "tests/fixtures/component-manifest.json"
SETTLEMENT_DOC = ROOT / "docs/settlement-001.md"

PINNED_SCENARIO_BYTES = 6432
PINNED_CONTRIBUTION_BYTES = 10908
PINNED_CONTRIBUTION_SHA256 = (
    "d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c"
)

# Existing repository artifact pins that must stay byte-identical.
PINNED_BASELINE_JSON_SHA256 = (
    "82981f9df5227450aa41d4b4620494564cc56c90f05fe6198d4ba0d3ffc78ba5"
)
PINNED_COUPLED_JSON_SHA256 = (
    "8dacc6cab27189ecfac324c34d0cb638706b1752c35ca7e87acae60eff168685"
)
PINNED_BLACKOUT_SHA256 = (
    "3996c10f0ccb3944bee2e6c53bdf84c8cc544d7f3d47d45dda654692e79bf3bf"
)
PINNED_STORM_RECEIPT_SHA256 = (
    "587c9cffaec1baf8a4bdc1f217e93bee49c5c05367055ec1f2c85a83e36bf4e5"
)
PINNED_COINCIDENT_CONFIG_SHA256 = (
    "40db548f113be5fa877a52855e5f4f4ce1cb4fcff30887b3d917f56b93769d7c"
)


class SettlementPinsAndContractTests(unittest.TestCase):
    """Pin vendored scenario, committed contribution bytes, and schema invariants."""

    def test_vendored_scenario_bytes_and_sha256_pin(self):
        raw = SCENARIO_FILE.read_bytes()
        self.assertEqual(len(raw), PINNED_SCENARIO_BYTES)
        self.assertEqual(sha256_bytes(raw), PINNED_SCENARIO_SHA256)
        scenario, digest = load_settlement_scenario(
            SCENARIO_FILE, expected_sha256=PINNED_SCENARIO_SHA256
        )
        self.assertEqual(digest, PINNED_SCENARIO_SHA256)
        self.assertEqual(scenario["scenario_id"], PINNED_SCENARIO_ID)
        self.assertIs(scenario["synthetic"], True)

    def test_committed_contribution_matches_emitter_bytes_and_sha256_pin(self):
        committed_raw = CONTRIBUTION_FILE.read_bytes()
        self.assertEqual(len(committed_raw), PINNED_CONTRIBUTION_BYTES)
        self.assertEqual(sha256_bytes(committed_raw), PINNED_CONTRIBUTION_SHA256)
        # Canonical UTF-8 LF formatting check.
        self.assertNotIn(b"\r\n", committed_raw)
        self.assertTrue(committed_raw.endswith(b"\n"))

        contribution, _ = build_settlement_contribution(
            scenario_path=SCENARIO_FILE,
            expected_scenario_sha256=PINNED_SCENARIO_SHA256,
        )
        rebuilt_raw = canonical_json_bytes(contribution)
        self.assertEqual(rebuilt_raw, committed_raw)
        self.assertEqual(sha256_bytes(rebuilt_raw), PINNED_CONTRIBUTION_SHA256)

    def test_contribution_schema_resources_services_and_gates_invariants(self):
        scenario, scenario_sha = load_settlement_scenario(SCENARIO_FILE)
        contribution = json.loads(CONTRIBUTION_FILE.read_text(encoding="utf-8"))

        self.assertEqual(
            validate_settlement_contribution(contribution, scenario, scenario_sha), []
        )
        self.assertEqual(set(contribution.keys()), REQUIRED_CONTRIBUTION_KEYS)
        self.assertEqual(contribution["schema"], CONTRIBUTION_SCHEMA)
        self.assertEqual(contribution["scenario_id"], PINNED_SCENARIO_ID)
        self.assertEqual(contribution["scenario_sha256"], PINNED_SCENARIO_SHA256)
        self.assertEqual(contribution["repo"], REPO_NAME)
        self.assertEqual(contribution["zone_id"], ZONE_ID)
        self.assertEqual(contribution["site"], "earth-subsurface")
        self.assertIs(contribution["synthetic"], True)
        self.assertEqual(contribution["generated_by"], GENERATED_BY_DEFAULT)

        resources = contribution["resources"]
        seen_names = [entry["resource"] for entry in resources]
        self.assertEqual(seen_names, list(CANONICAL_RESOURCES))
        seen_pairs = {(entry["resource"], entry["direction"]) for entry in resources}
        self.assertEqual(len(seen_pairs), len(resources))

        by_resource = {entry["resource"]: entry for entry in resources}
        derived = [r for r in resources if r["status"] == "derived"]
        assumed = [r for r in resources if r["status"] == "declared_assumption"]
        not_assessed = [r for r in resources if r["status"] == "not_assessed"]
        self.assertEqual(len(derived), 4)
        self.assertEqual(len(assumed), 0)
        self.assertEqual(len(not_assessed), 5)

        for entry in resources:
            if entry["status"] == "not_assessed":
                self.assertIsNone(entry["value"])
            else:
                self.assertIsNotNone(entry["value"])
                self.assertIsInstance(entry["value"], (int, float))
                self.assertNotIsInstance(entry["value"], bool)
                self.assertGreaterEqual(entry["value"], 0)
            # Every repo-relative source_ref token must exist on disk.
            for ref in (part.strip() for part in entry["source_ref"].split(";")):
                self.assertTrue(
                    (ROOT / ref).is_file(),
                    f"source_ref {ref!r} for {entry['resource']!r} not found",
                )

        self.assertAlmostEqual(by_resource["electricity_kwh_per_day"]["value"], 811.933333)
        self.assertAlmostEqual(by_resource["water_l_per_day"]["value"], 167.85)
        self.assertAlmostEqual(by_resource["floor_area_m2"]["value"], 620.0)
        self.assertAlmostEqual(by_resource["robot_hours_per_day"]["value"], 0.5)
        for unassessed_name in (
            "crew_hours_per_day",
            "drone_flight_minutes_per_day",
            "oxygen_kg_per_day",
            "consumables_kg_per_day",
            "food_kcal_per_day",
        ):
            self.assertEqual(by_resource[unassessed_name]["status"], "not_assessed")
            self.assertIsNone(by_resource[unassessed_name]["value"])

        expected_services = {
            ("food_supply", "provides", "life-support"),
            ("power_and_water_utilities", "needs", "life-support"),
            ("robot_labor", "needs", "robotics-bay"),
            ("aerial_inspection", "needs", "drone-ops"),
            ("excavation_and_earthworks", "needs", "fabrication-yard"),
            ("equipment_maintenance", "needs", "fabrication-yard"),
            ("crop_trait_evidence", "needs", "gene-editing-evidence"),
        }
        actual_services = {
            (svc["service_id"], svc["direction"], svc["counterpart_zone"])
            for svc in contribution["services"]
        }
        self.assertEqual(actual_services, expected_services)
        trait_svc = next(
            svc for svc in contribution["services"] if svc["service_id"] == "crop_trait_evidence"
        )
        self.assertEqual(trait_svc["status"], "evidence_only")

        gates_joined = "\n".join(contribution["gates"])
        self.assertIn("BG-001..015", gates_joined)
        self.assertIn("not_assessed", gates_joined)
        self.assertEqual(len(contribution["gates"]), len(set(contribution["gates"])))

    def test_settlement_doc_records_pinned_digests_and_command(self):
        doc_text = SETTLEMENT_DOC.read_text(encoding="utf-8")
        self.assertIn(PINNED_SCENARIO_SHA256, doc_text)
        self.assertIn(PINNED_CONTRIBUTION_SHA256, doc_text)
        self.assertIn(PINNED_EQUIPMENT_MANIFEST_SHA256, doc_text)
        self.assertIn("BG-001..015", doc_text)
        self.assertIn("not_assessed", doc_text)
        self.assertIn("emit-settlement", doc_text)


class DailySettlementRollupUnitTests(unittest.TestCase):
    """Verify the farm-side daily rollup computes dynamically from simulations."""

    def test_default_rollup_structure_and_non_double_counting(self):
        rollup = compute_daily_settlement_rollup()
        self.assertEqual(rollup["schema"], ROLLUP_SCHEMA)
        self.assertEqual(rollup["scope"], "simulation_only")
        self.assertIs(rollup["synthetic"], True)
        self.assertEqual(rollup["sustainability"], "not_assessed")
        self.assertIs(rollup["below_grade_rooms"], False)
        self.assertIs(rollup["physical_operation_authorized"], False)
        self.assertIs(rollup["agronomic_claim_allowed"], False)
        self.assertIs(rollup["measured_field_performance"], False)

        self.assertEqual(rollup["dispatch_day_count"], 3)
        self.assertAlmostEqual(rollup["electricity"]["indoor_requested_kwh_per_day"], 784.6)
        self.assertAlmostEqual(rollup["electricity"]["machinery_requested_kwh_total"], 82.0)
        self.assertAlmostEqual(
            rollup["electricity"]["machinery_requested_kwh_per_day"], 27.333333
        )
        self.assertAlmostEqual(
            rollup["electricity"]["total_gross_demand_kwh_per_day"], 811.933333
        )
        self.assertEqual(rollup["electricity"]["one_time_construction_energy_added_kwh"], 0.0)
        self.assertIs(
            rollup["electricity"]["above_ground_solar_credited_to_subsurface_supply"], False
        )

        self.assertAlmostEqual(rollup["water"]["indoor_withdrawal_l_per_day"], 576.0)
        self.assertAlmostEqual(rollup["water"]["indoor_coupled_recovery_l_per_day"], 408.15)
        self.assertAlmostEqual(rollup["water"]["net_external_demand_l_per_day"], 167.85)
        self.assertAlmostEqual(rollup["water"]["scheduled_makeup_l_per_day"], 150.0)
        self.assertIs(
            rollup["water"]["above_ground_rainwater_credited_to_subsurface_supply"], False
        )

        self.assertAlmostEqual(rollup["area"]["indoor_zone_footprint_m2"], 240.0)
        self.assertAlmostEqual(rollup["area"]["packhouse_area_m2"], 80.0)
        self.assertAlmostEqual(rollup["area"]["screenhouse_area_m2"], 300.0)
        self.assertAlmostEqual(rollup["area"]["total_floor_area_m2"], 620.0)
        self.assertAlmostEqual(rollup["area"]["campus_canopy_area_m2"], 960.0)
        self.assertAlmostEqual(rollup["area"]["indoor_fixture_lit_area_m2"], 180.0)

        self.assertAlmostEqual(rollup["roles"]["robot_hours_per_day"], 0.5)
        self.assertAlmostEqual(
            rollup["roles"]["attended_tooling_human_hours_per_day"], 0.333333
        )
        self.assertIs(rollup["roles"]["crew_labor_schedule_modeled"], False)
        self.assertIsNone(rollup["roles"]["crew_hours_per_day"])

        # Yard rehearsal stays a cross-check only and is not added to machinery totals.
        self.assertAlmostEqual(rollup["yard_rehearsal_reference"]["tasks_requested_kwh"], 19.0)
        self.assertAlmostEqual(
            rollup["yard_rehearsal_reference"]["hours_by_role"]["humanoid-concept"], 1.5
        )
        self.assertEqual(rollup["crops"]["crop_count"], 6)
        self.assertAlmostEqual(rollup["crops"]["annual_fresh_yield_kg"], 19948.0)
        self.assertIsNone(rollup["crops"]["food_kcal_per_day"])
        self.assertIsNone(rollup["chemical_inventory"]["consumables_kg_per_day"])
        self.assertIsNone(rollup["gas_exchange"]["oxygen_kg_per_day"])
        self.assertIsNone(rollup["aerial_ops"]["drone_flight_minutes_per_day"])

    def test_rollup_and_contribution_respond_dynamically_to_fixture_perturbations(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)

            # 1. Perturb campus screenhouse area (+150 m2) and crop yield (stays not_assessed kcal).
            campus = json.loads(CAMPUS_CONFIG.read_text(encoding="utf-8"))
            campus["campus"]["screenhouse_area_m2"] += 150
            campus_path = root / "campus.json"
            campus_path.write_text(json.dumps(campus), encoding="utf-8")

            # 2. Perturb indoor withdrawal (+1.0 L/h => +24.0 L/day net external demand).
            indoor = json.loads(INDOOR_CONFIG.read_text(encoding="utf-8"))
            indoor["water"]["withdrawal_l_per_hour"] += 1.0
            indoor_path = root / "indoor.json"
            indoor_path.write_text(json.dumps(indoor), encoding="utf-8")

            # 3. Add a 60-min humanoid task at 3.0 kW on day 1 of 3 (+1.0 kWh/day, +0.333333 robot h/day).
            machinery = json.loads(MACHINERY_SCHEDULE.read_text(encoding="utf-8"))
            machinery["days"][0]["machinery_tasks"].append(
                {
                    "task_id": "humanoid-extra-handoff",
                    "role_class": "humanoid-concept",
                    "zone": "dry-yard-zone-D",
                    "charger_id": "yard-charger-9",
                    "start_minute": 780,
                    "end_minute": 840,
                    "power_kw": 3.0,
                    "notes": "Synthetic perturbation test task",
                }
            )
            machinery_path = root / "machinery.json"
            machinery_path.write_text(json.dumps(machinery), encoding="utf-8")

            # 4. Perturb single-day yard rehearsal separately to confirm zero double-counting.
            yard = json.loads(YARD_TASKS.read_text(encoding="utf-8"))
            yard["tasks"].append(
                {
                    "task_id": "extra-yard-only-check",
                    "role_class": "humanoid-concept",
                    "zone": "dry-yard-zone-Z",
                    "charger_id": "yard-charger-8",
                    "start_minute": 780,
                    "end_minute": 840,
                    "power_kw": 5.0,
                }
            )
            yard_path = root / "yard.json"
            yard_path.write_text(json.dumps(yard), encoding="utf-8")

            contribution, rollup = build_settlement_contribution(
                scenario_path=SCENARIO_FILE,
                campus_config_path=campus_path,
                indoor_config_path=indoor_path,
                machinery_schedule_path=machinery_path,
                yard_tasks_path=yard_path,
                equipment_manifest_path=FIXTURE_MANIFEST,
                expected_equipment_sha256=PINNED_EQUIPMENT_MANIFEST_SHA256,
            )

            by_res = {r["resource"]: r for r in contribution["resources"]}
            # 784.6 + (82.0 + 3.0) / 3 = 812.933333 (yard-only +5 kWh must NOT be added!)
            self.assertAlmostEqual(by_res["electricity_kwh_per_day"]["value"], 812.933333)
            # 600.0 - 408.15 = 191.85
            self.assertAlmostEqual(by_res["water_l_per_day"]["value"], 191.85)
            # 240 + 80 + 450 = 770.0
            self.assertAlmostEqual(by_res["floor_area_m2"]["value"], 770.0)
            # (90 + 60) min / 60 / 3 days = 0.833333 h/day (yard-only +1h must NOT be added!)
            self.assertAlmostEqual(by_res["robot_hours_per_day"]["value"], 0.833333)
            # Yard reference reflects its own perturbation cleanly.
            self.assertAlmostEqual(
                rollup["yard_rehearsal_reference"]["tasks_requested_kwh"], 24.0
            )
            # Unassessed resources remain null.
            self.assertIsNone(by_res["food_kcal_per_day"]["value"])
            self.assertIsNone(by_res["crew_hours_per_day"]["value"])


class SettlementValidationAndCliTests(unittest.TestCase):
    """Test fail-closed schema validation, CLI invocation, and safety guards."""

    def test_validator_rejects_broken_invariants(self):
        scenario, scenario_sha = load_settlement_scenario(SCENARIO_FILE)
        base = json.loads(CONTRIBUTION_FILE.read_text(encoding="utf-8"))

        # Missing one canonical resource.
        missing_res = copy.deepcopy(base)
        missing_res["resources"] = missing_res["resources"][:-1]
        self.assertTrue(
            validate_settlement_contribution(missing_res, scenario, scenario_sha)
        )

        # Non-null value for not_assessed.
        imputed = copy.deepcopy(base)
        for item in imputed["resources"]:
            if item["resource"] == "food_kcal_per_day":
                item["value"] = 1000.0
        self.assertTrue(validate_settlement_contribution(imputed, scenario, scenario_sha))

        # Null value for derived.
        null_derived = copy.deepcopy(base)
        null_derived["resources"][0]["value"] = None
        self.assertTrue(
            validate_settlement_contribution(null_derived, scenario, scenario_sha)
        )

        # Duplicate (resource, direction).
        dup_pair = copy.deepcopy(base)
        dup_pair["resources"].append(copy.deepcopy(dup_pair["resources"][0]))
        self.assertTrue(validate_settlement_contribution(dup_pair, scenario, scenario_sha))

        # Mismatched scenario SHA-256.
        bad_sha = copy.deepcopy(base)
        bad_sha["scenario_sha256"] = "0" * 64
        self.assertTrue(validate_settlement_contribution(bad_sha, scenario, scenario_sha))

        # Duplicate gate.
        dup_gate = copy.deepcopy(base)
        dup_gate["gates"].append(dup_gate["gates"][0])
        self.assertTrue(validate_settlement_contribution(dup_gate, scenario, scenario_sha))

    def test_cli_emit_settlement_writes_exact_bytes_and_rollup(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_path = root / "contribution.json"
            rollup_path = root / "rollup.json"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = main(
                    [
                        "emit-settlement",
                        "--out",
                        str(out_path),
                        "--rollup-out",
                        str(rollup_path),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertEqual(out_path.read_bytes(), CONTRIBUTION_FILE.read_bytes())
            self.assertIn(PINNED_CONTRIBUTION_SHA256, stdout.getvalue())
            rollup = json.loads(rollup_path.read_text(encoding="utf-8"))
            self.assertEqual(rollup["schema"], ROLLUP_SCHEMA)
            self.assertAlmostEqual(
                rollup["electricity"]["total_gross_demand_kwh_per_day"], 811.933333
            )

    def test_cli_site_override_and_fail_closed_errors(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mars_out = root / "mars.json"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main(
                    [
                        "emit-settlement",
                        "--site",
                        "mars-subsurface",
                        "--out",
                        str(mars_out),
                    ]
                )
            self.assertEqual(rc, 0)
            mars_obj = json.loads(mars_out.read_text(encoding="utf-8"))
            self.assertEqual(mars_obj["site"], "mars-subsurface")
            self.assertIn("--site mars-subsurface", mars_obj["generated_by"])

            # Invalid site fails closed.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
                main(["emit-settlement", "--site", "venus-cloud", "--out", str(root / "x.json")])
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("site", stderr.getvalue())

            # Bad scenario SHA-256 fails closed.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
                main(
                    [
                        "emit-settlement",
                        "--expect-scenario-sha256",
                        "0" * 64,
                        "--out",
                        str(root / "y.json"),
                    ]
                )
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("SHA-256", stderr.getvalue())

            # Output colliding with input fails closed.
            with self.assertRaisesRegex(SettlementError, "distinct"):
                emit_settlement_contribution(SCENARIO_FILE)

            # Symlink output path fails closed.
            real_target = root / "real.json"
            link_target = root / "link.json"
            os.symlink(real_target, link_target)
            with self.assertRaisesRegex(SettlementError, "symlink"):
                emit_settlement_contribution(link_target)


class ExistingPinnedOutputsRegressionTests(unittest.TestCase):
    """Confirm all pre-existing pinned repository outputs remain byte-identical."""

    def test_existing_reports_and_digests_unchanged(self):
        # 1. Original daily campus report matches docs/scenario-report.md.
        campus_md = render_report(load_scenario(str(CAMPUS_CONFIG)))
        self.assertEqual(
            campus_md,
            (ROOT / "docs/scenario-report.md").read_text(encoding="utf-8"),
        )

        # 2. Default indoor simulation matches docs/indoor-simulation.{json,md} and SHA-256 pin.
        v1_result = simulate_day(load_indoor_scenario(str(ROOT / "config/indoor-simulation.json")))
        v1_json = render_indoor_json(v1_result).encode("utf-8")
        v1_md = render_indoor_markdown(v1_result)
        self.assertEqual(sha256_bytes(v1_json), PINNED_BASELINE_JSON_SHA256)
        self.assertEqual(v1_json, (ROOT / "docs/indoor-simulation.json").read_bytes())
        self.assertEqual(
            v1_md,
            (ROOT / "docs/indoor-simulation-report.md").read_text(encoding="utf-8"),
        )

        # 3. Power-coupled v2, blackout, coincident config, and storm receipt pins.
        v2_json = render_indoor_json(
            simulate_day(
                load_indoor_scenario(str(ROOT / "config/indoor-power-coupled-recovery.json"))
            )
        ).encode("utf-8")
        self.assertEqual(sha256_bytes(v2_json), PINNED_COUPLED_JSON_SHA256)

        blackout_cfg = copy.deepcopy(
            load_indoor_scenario(str(ROOT / "config/indoor-simulation.json"))
        )
        n = blackout_cfg["intervals"]["count"]
        blackout_cfg["grid"]["available_by_interval"] = [False] * n
        blackout_cfg["solar"]["power_kw_by_interval"] = [0.0] * n
        blackout_cfg["battery"]["initial_charge_kwh"] = blackout_cfg["battery"][
            "minimum_charge_kwh"
        ]
        self.assertEqual(
            sha256_bytes(render_indoor_json(simulate_day(blackout_cfg)).encode("utf-8")),
            PINNED_BLACKOUT_SHA256,
        )

        self.assertEqual(
            hashlib.sha256(
                (ROOT / "config/indoor-coincident-recovery-outage.json").read_bytes()
            ).hexdigest(),
            PINNED_COINCIDENT_CONFIG_SHA256,
        )

        storm_receipt = simulate_storm_days(
            INDOOR_CONFIG,
            ROOT / "config/storm-sequence-example.json",
            FIXTURE_MANIFEST,
            PINNED_EQUIPMENT_MANIFEST_SHA256,
        )
        self.assertEqual(
            sha256_bytes(receipt_bytes(storm_receipt)), PINNED_STORM_RECEIPT_SHA256
        )


if __name__ == "__main__":
    unittest.main()
