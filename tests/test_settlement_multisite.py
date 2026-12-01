"""Tests for the synthetic settlement-002 7-site farm contribution and caloric sensitivity."""

import contextlib
import copy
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
from floridafarm.settlement import (  # noqa: E402
    CANONICAL_RESOURCES,
    PINNED_EQUIPMENT_MANIFEST_SHA256,
    PINNED_SCENARIO_SHA256 as PINNED_V1_SCENARIO_SHA256,
    REPO_NAME,
    ROLLUP_SCHEMA,
    SettlementError,
    ZONE_ID,
    canonical_json_bytes,
    sha256_bytes,
)
from floridafarm.settlement_multisite import (  # noqa: E402
    CALORIC_SENSITIVITY_SCHEMA,
    CONTRIBUTION_V2_SCHEMA,
    EXPECTED_SITE_IDS,
    GENERATED_BY_V2_DEFAULT,
    PINNED_SCENARIO_V2_BYTES,
    PINNED_SCENARIO_V2_ID,
    PINNED_SCENARIO_V2_SHA256,
    REQUIRED_CONTRIBUTION_V2_KEYS,
    REQUIRED_SITE_PROFILE_KEYS,
    build_settlement_multisite_contribution,
    emit_settlement_multisite_contribution,
    load_settlement_scenario_v2,
    validate_settlement_contribution_v2,
)

SCENARIO_V2_FILE = ROOT / "examples/settlement-002/scenario.json"
CONTRIBUTION_V2_FILE = ROOT / "examples/settlement-002/contribution.json"
CALORIC_FILE = ROOT / "examples/settlement-002/caloric-sensitivity.json"
SETTLEMENT_V2_DOC = ROOT / "docs/settlement-002.md"

SCENARIO_V1_FILE = ROOT / "examples/settlement-001/scenario.json"
CONTRIBUTION_V1_FILE = ROOT / "examples/settlement-001/contribution.json"

CAMPUS_CONFIG = ROOT / "config/scenario.json"
INDOOR_CONFIG = ROOT / "config/florida-elevated-humid-storm.json"
MACHINERY_SCHEDULE = ROOT / "config/machinery-schedule-example.json"
YARD_TASKS = ROOT / "config/yard-schedule-example.json"
FIXTURE_MANIFEST = ROOT / "tests/fixtures/component-manifest.json"

PINNED_CONTRIBUTION_V2_BYTES = 48515
PINNED_CONTRIBUTION_V2_SHA256 = (
    "7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08"
)
PINNED_CALORIC_BYTES = 14944
PINNED_CALORIC_SHA256 = (
    "d9a52673b0e6c414cd12bdbe8ce3c75112e85dd97e62d2587ad752e6bdb56160"
)

PINNED_V1_SCENARIO_BYTES = 6432
PINNED_V1_CONTRIBUTION_BYTES = 10908
PINNED_V1_CONTRIBUTION_SHA256 = (
    "d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c"
)


class SettlementMultisitePinsAndInvariantsTests(unittest.TestCase):
    """Pin settlement-002 artifacts and verify 7-site and caloric invariants."""

    def test_vendored_v2_scenario_bytes_and_sha256_pin(self):
        raw = SCENARIO_V2_FILE.read_bytes()
        self.assertEqual(len(raw), PINNED_SCENARIO_V2_BYTES)
        self.assertEqual(sha256_bytes(raw), PINNED_SCENARIO_V2_SHA256)
        scenario, digest = load_settlement_scenario_v2(
            SCENARIO_V2_FILE, expected_sha256=PINNED_SCENARIO_V2_SHA256
        )
        self.assertEqual(digest, PINNED_SCENARIO_V2_SHA256)
        self.assertEqual(scenario["scenario_id"], PINNED_SCENARIO_V2_ID)
        self.assertIs(scenario["synthetic"], True)
        self.assertEqual(
            sorted(s["site_id"] for s in scenario["sites"]),
            list(EXPECTED_SITE_IDS),
        )

    def test_committed_v2_contribution_and_caloric_match_emitter_and_pins(self):
        contrib_raw = CONTRIBUTION_V2_FILE.read_bytes()
        caloric_raw = CALORIC_FILE.read_bytes()

        self.assertEqual(len(contrib_raw), PINNED_CONTRIBUTION_V2_BYTES)
        self.assertEqual(sha256_bytes(contrib_raw), PINNED_CONTRIBUTION_V2_SHA256)
        self.assertNotIn(b"\r\n", contrib_raw)
        self.assertTrue(contrib_raw.endswith(b"\n"))

        self.assertEqual(len(caloric_raw), PINNED_CALORIC_BYTES)
        self.assertEqual(sha256_bytes(caloric_raw), PINNED_CALORIC_SHA256)
        self.assertNotIn(b"\r\n", caloric_raw)
        self.assertTrue(caloric_raw.endswith(b"\n"))

        contrib, caloric, _ = build_settlement_multisite_contribution(
            scenario_path=SCENARIO_V2_FILE,
            expected_scenario_sha256=PINNED_SCENARIO_V2_SHA256,
        )
        self.assertEqual(canonical_json_bytes(contrib), contrib_raw)
        self.assertEqual(canonical_json_bytes(caloric), caloric_raw)

    def test_seven_site_contract_values_statuses_and_source_refs(self):
        scenario, scenario_sha = load_settlement_scenario_v2(SCENARIO_V2_FILE)
        contribution = json.loads(CONTRIBUTION_V2_FILE.read_text(encoding="utf-8"))
        caloric = json.loads(CALORIC_FILE.read_text(encoding="utf-8"))

        self.assertEqual(
            validate_settlement_contribution_v2(contribution, scenario, scenario_sha),
            [],
        )
        self.assertEqual(set(contribution.keys()), REQUIRED_CONTRIBUTION_V2_KEYS)
        self.assertEqual(contribution["schema"], CONTRIBUTION_V2_SCHEMA)
        self.assertEqual(contribution["scenario_id"], PINNED_SCENARIO_V2_ID)
        self.assertEqual(contribution["scenario_sha256"], PINNED_SCENARIO_V2_SHA256)
        self.assertEqual(contribution["repo"], REPO_NAME)
        self.assertEqual(contribution["zone_id"], ZONE_ID)
        self.assertIs(contribution["synthetic"], True)
        self.assertEqual(contribution["generated_by"], GENERATED_BY_V2_DEFAULT)

        site_profiles = contribution["site_profiles"]
        self.assertEqual(len(site_profiles), 7)
        self.assertEqual(
            [sp["site_id"] for sp in site_profiles],
            list(EXPECTED_SITE_IDS),
        )

        caloric_by_site = {
            row["site_id"]: row for row in caloric["site_sensitivity"]
        }
        expected_table = {
            "earth-subsurface": (
                "applicable",
                "derived",
                811.933333,
                167.85,
                620.0,
                0.5,
                12263.293151,
            ),
            "earth-underwater": (
                "limited_envelope",
                "declared_assumption",
                392.8,
                83.925,
                120.0,
                0.25,
                5708.646575,
            ),
            "mars-subsurface": (
                "applicable",
                "derived",
                785.6,
                167.85,
                320.0,
                0.5,
                11417.293151,
            ),
            "moon-subsurface": (
                "applicable",
                "derived",
                785.6,
                167.85,
                320.0,
                0.5,
                11417.293151,
            ),
            "orbital-station": (
                "limited_envelope",
                "declared_assumption",
                196.4,
                41.9625,
                60.0,
                0.125,
                2854.323288,
            ),
            "satellite-platform": (
                "not_applicable",
                "declared_assumption",
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
            ),
            "sky-island": (
                "limited_envelope",
                "declared_assumption",
                196.4,
                41.9625,
                60.0,
                0.125,
                2854.323288,
            ),
        }

        for sp in site_profiles:
            self.assertEqual(set(sp.keys()), REQUIRED_SITE_PROFILE_KEYS)
            sid = sp["site_id"]
            app, base_status, elec, water, floor, robot, kcal = expected_table[sid]
            self.assertEqual(sp["applicability"], app)
            resources = sp["resources"]
            self.assertEqual(
                [r["resource"] for r in resources],
                list(CANONICAL_RESOURCES),
            )
            by_res = {r["resource"]: r for r in resources}

            for entry in resources:
                if entry["status"] == "not_assessed":
                    self.assertIsNone(entry["value"])
                else:
                    self.assertIsNotNone(entry["value"])
                    self.assertIsInstance(entry["value"], (int, float))
                    self.assertNotIsInstance(entry["value"], bool)
                    self.assertGreaterEqual(entry["value"], 0.0)
                for ref in (part.strip() for part in entry["source_ref"].split(";")):
                    self.assertTrue(
                        (ROOT / ref).is_file(),
                        f"{sid}:{entry['resource']} source_ref {ref!r} not found",
                    )

            self.assertEqual(by_res["electricity_kwh_per_day"]["status"], base_status)
            self.assertAlmostEqual(by_res["electricity_kwh_per_day"]["value"], elec)
            self.assertEqual(by_res["water_l_per_day"]["status"], base_status)
            self.assertAlmostEqual(by_res["water_l_per_day"]["value"], water)
            self.assertEqual(by_res["floor_area_m2"]["status"], base_status)
            self.assertAlmostEqual(by_res["floor_area_m2"]["value"], floor)
            self.assertEqual(by_res["robot_hours_per_day"]["status"], base_status)
            self.assertAlmostEqual(by_res["robot_hours_per_day"]["value"], robot)

            # food_kcal_per_day MUST ALWAYS be declared_assumption, NEVER derived.
            food_entry = by_res["food_kcal_per_day"]
            self.assertEqual(food_entry["direction"], "supply")
            self.assertEqual(food_entry["status"], "declared_assumption")
            self.assertAlmostEqual(food_entry["value"], kcal)
            self.assertAlmostEqual(
                food_entry["value"],
                caloric_by_site[sid]["emitted_contribution_kcal_per_day"],
            )

            # Unmodeled ledgers stay not_assessed (null) across all 7 sites.
            for unmodeled_name in (
                "crew_hours_per_day",
                "drone_flight_minutes_per_day",
                "oxygen_kg_per_day",
                "consumables_kg_per_day",
            ):
                self.assertEqual(by_res[unmodeled_name]["status"], "not_assessed")
                self.assertIsNone(by_res[unmodeled_name]["value"])

        expected_services = {
            ("food_supply", "provides", "life-support", "declared_assumption"),
            ("power_and_water_utilities", "needs", "life-support", "derived"),
            ("robot_labor", "needs", "robotics-bay", "derived"),
            ("aerial_inspection", "needs", "drone-ops", "planned"),
            ("excavation_and_earthworks", "needs", "fabrication-yard", "derived"),
            ("equipment_maintenance", "needs", "fabrication-yard", "planned"),
            ("fabrication_bay_time", "needs", "fabrication-yard", "planned"),
            ("crop_trait_evidence", "needs", "gene-editing-evidence", "evidence_only"),
        }
        actual_services = {
            (svc["service_id"], svc["direction"], svc["counterpart_zone"], svc["status"])
            for svc in contribution["services"]
        }
        self.assertEqual(actual_services, expected_services)

        gates_joined = "\n".join(contribution["gates"])
        self.assertIn("BG-001..015", gates_joined)
        self.assertIn("not_assessed", gates_joined)
        self.assertIn("deep-space-ship", gates_joined)
        self.assertEqual(len(contribution["gates"]), len(set(contribution["gates"])))

    def test_caloric_sensitivity_invariants_and_honesty_flags(self):
        caloric = json.loads(CALORIC_FILE.read_text(encoding="utf-8"))
        self.assertEqual(caloric["schema"], CALORIC_SENSITIVITY_SCHEMA)
        self.assertEqual(caloric["scenario_id"], PINNED_SCENARIO_V2_ID)
        self.assertEqual(caloric["scenario_sha256"], PINNED_SCENARIO_V2_SHA256)
        self.assertEqual(caloric["status"], "declared_assumption")
        self.assertIs(caloric["synthetic"], True)
        self.assertIs(caloric["derived_from_agronomic_measurement"], False)
        self.assertIs(caloric["agronomic_claim_allowed"], False)
        self.assertIs(caloric["food_safety_claim_allowed"], False)
        self.assertEqual(caloric["sustainability"], "not_assessed")

        self.assertEqual(len(caloric["crops"]), 6)
        for crop in caloric["crops"]:
            self.assertEqual(crop["status"], "declared_assumption")
            self.assertGreater(crop["edible_fraction"], 0.0)
            self.assertLessEqual(crop["edible_fraction"], 1.0)
            for key in (
                "kcal_per_kg_edible_band",
                "kcal_per_kg_fresh_as_harvested_band",
                "daily_kcal_band",
            ):
                band = crop[key]
                self.assertLessEqual(band["low"], band["reference"])
                self.assertLessEqual(band["reference"], band["high"])

        full = caloric["aggregates"]["full_campus_6_crops"]
        indoor = caloric["aggregates"]["enclosed_indoor_5_crops"]
        self.assertEqual(full["crop_count"], 6)
        self.assertAlmostEqual(full["annual_fresh_kg"], 19948.0)
        self.assertAlmostEqual(full["daily_fresh_kg"], 54.652055)
        self.assertEqual(indoor["crop_count"], 5)
        self.assertEqual(indoor["excluded_crops"], ["oranges (citrus)"])
        self.assertAlmostEqual(indoor["annual_fresh_kg"], 19048.0)
        self.assertAlmostEqual(indoor["daily_fresh_kg"], 52.186301)

        self.assertEqual(
            [row["site_id"] for row in caloric["site_sensitivity"]],
            list(EXPECTED_SITE_IDS),
        )
        for row in caloric["site_sensitivity"]:
            self.assertEqual(row["emitted_status"], "declared_assumption")
            band = row["daily_kcal_band"]
            self.assertLessEqual(band["low"], band["reference"])
            self.assertLessEqual(band["reference"], band["high"])
            self.assertEqual(row["emitted_contribution_kcal_per_day"], band["reference"])
            if row["site_id"] == "satellite-platform":
                self.assertIsNone(row["fraction_of_site_reference_demand"])
            else:
                self.assertIsNotNone(row["fraction_of_site_reference_demand"])

    def test_settlement_001_artifacts_remain_completely_unchanged(self):
        v1_scen = SCENARIO_V1_FILE.read_bytes()
        v1_contrib = CONTRIBUTION_V1_FILE.read_bytes()
        self.assertEqual(len(v1_scen), PINNED_V1_SCENARIO_BYTES)
        self.assertEqual(sha256_bytes(v1_scen), PINNED_V1_SCENARIO_SHA256)
        self.assertEqual(len(v1_contrib), PINNED_V1_CONTRIBUTION_BYTES)
        self.assertEqual(sha256_bytes(v1_contrib), PINNED_V1_CONTRIBUTION_SHA256)
        v1_obj = json.loads(v1_contrib.decode("utf-8"))
        v1_food = next(
            r for r in v1_obj["resources"] if r["resource"] == "food_kcal_per_day"
        )
        self.assertEqual(v1_food["status"], "not_assessed")
        self.assertIsNone(v1_food["value"])

    def test_settlement_002_doc_records_pinned_digests_and_commands(self):
        doc_text = SETTLEMENT_V2_DOC.read_text(encoding="utf-8")
        self.assertIn(PINNED_SCENARIO_V2_SHA256, doc_text)
        self.assertIn(PINNED_CONTRIBUTION_V2_SHA256, doc_text)
        self.assertIn(PINNED_CALORIC_SHA256, doc_text)
        self.assertIn("BG-001..015", doc_text)
        self.assertIn("not_assessed", doc_text)
        self.assertIn("emit-settlement-002", doc_text)
        self.assertIn("declared_assumption", doc_text)


class SettlementMultisitePerturbationTests(unittest.TestCase):
    """Verify multi-site values recompute dynamically from fixtures with zero hardcoding."""

    def test_dynamic_perturbation_and_site_isolation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)

            # 1. Perturb pea shoots area (+100 m2 => +3200 kg/yr => +8.767123 kg/day fresh
            #    => * 0.90 edible * 270 kcal/kg = +2130.410959 kcal/day reference on full/indoor).
            campus = json.loads(CAMPUS_CONFIG.read_text(encoding="utf-8"))
            campus["crops"][0]["area_m2"] += 100
            campus_path = root / "campus.json"
            campus_path.write_text(json.dumps(campus), encoding="utf-8")

            # 2. Perturb indoor withdrawal (+1.0 L/h => +24.0 L/day net external demand).
            indoor = json.loads(INDOOR_CONFIG.read_text(encoding="utf-8"))
            indoor["water"]["withdrawal_l_per_hour"] += 1.0
            indoor_path = root / "indoor.json"
            indoor_path.write_text(json.dumps(indoor), encoding="utf-8")

            # 3. Add BOTH an indoor humanoid task (+60 min @ 3 kW on day 1/3 => +1 kWh/d, +0.333333 robot h/d)
            #    AND an outdoor tracked task (+60 min @ 6 kW on day 1/3 => +2 kWh/d Earth-only).
            machinery = json.loads(MACHINERY_SCHEDULE.read_text(encoding="utf-8"))
            machinery["days"][0]["machinery_tasks"].extend(
                [
                    {
                        "task_id": "humanoid-extra-indoor",
                        "role_class": "humanoid-concept",
                        "zone": "dry-yard-zone-D",
                        "charger_id": "yard-charger-9",
                        "start_minute": 780,
                        "end_minute": 840,
                        "power_kw": 3.0,
                        "notes": "Synthetic humanoid perturbation test task",
                    },
                    {
                        "task_id": "tracked-extra-outdoor",
                        "role_class": "tracked-concept",
                        "component_id": "BF-001",
                        "work_package_id": "BW-009",
                        "zone": "dry-yard-pad-Z",
                        "charger_id": "yard-charger-10",
                        "start_minute": 780,
                        "end_minute": 840,
                        "power_kw": 6.0,
                        "notes": "Synthetic outdoor tracked perturbation test task",
                    },
                ]
            )
            machinery_path = root / "machinery.json"
            machinery_path.write_text(json.dumps(machinery), encoding="utf-8")

            # 4. Perturb yard-only rehearsal to confirm zero double-counting.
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

            contribution, caloric, _ = build_settlement_multisite_contribution(
                scenario_path=SCENARIO_V2_FILE,
                campus_config_path=campus_path,
                indoor_config_path=indoor_path,
                machinery_schedule_path=machinery_path,
                yard_tasks_path=yard_path,
                equipment_manifest_path=FIXTURE_MANIFEST,
                expected_equipment_sha256=PINNED_EQUIPMENT_MANIFEST_SHA256,
            )

            by_site = {
                sp["site_id"]: {r["resource"]: r for r in sp["resources"]}
                for sp in contribution["site_profiles"]
            }

            # Earth sees BOTH humanoid (+1) and outdoor tracked (+2) = +3 kWh/d -> 814.933333.
            self.assertAlmostEqual(
                by_site["earth-subsurface"]["electricity_kwh_per_day"]["value"],
                814.933333,
            )
            # Moon & Mars see ONLY humanoid (+1 kWh/d), NOT outdoor tracked -> 786.6.
            for sub in ("moon-subsurface", "mars-subsurface"):
                self.assertAlmostEqual(
                    by_site[sub]["electricity_kwh_per_day"]["value"], 786.6
                )
                self.assertAlmostEqual(
                    by_site[sub]["water_l_per_day"]["value"], 191.85
                )
                self.assertAlmostEqual(
                    by_site[sub]["robot_hours_per_day"]["value"], 0.833333
                )
                # +2130.410959 kcal/day added to 11417.293151 -> 13547.70411
                self.assertAlmostEqual(
                    by_site[sub]["food_kcal_per_day"]["value"], 13547.70411
                )

            # Earth-underwater scales by 0.5x of indoor+humanoid -> 393.3, 95.925, 0.416667, 6773.852055
            uw = by_site["earth-underwater"]
            self.assertAlmostEqual(uw["electricity_kwh_per_day"]["value"], 393.3)
            self.assertAlmostEqual(uw["water_l_per_day"]["value"], 95.925)
            self.assertAlmostEqual(uw["robot_hours_per_day"]["value"], 0.416667)
            self.assertAlmostEqual(uw["food_kcal_per_day"]["value"], 6773.852055)

            # Orbital & sky-island scale by 0.25x -> 196.65, 47.9625, 0.208333, 3386.926027
            for compact in ("orbital-station", "sky-island"):
                cp = by_site[compact]
                self.assertAlmostEqual(cp["electricity_kwh_per_day"]["value"], 196.65)
                self.assertAlmostEqual(cp["water_l_per_day"]["value"], 47.9625)
                self.assertAlmostEqual(cp["robot_hours_per_day"]["value"], 0.208333)
                self.assertAlmostEqual(cp["food_kcal_per_day"]["value"], 3386.926027)

            # Satellite remains 0.0 across all 5 active resources.
            sat = by_site["satellite-platform"]
            for name in (
                "electricity_kwh_per_day",
                "water_l_per_day",
                "floor_area_m2",
                "robot_hours_per_day",
                "food_kcal_per_day",
            ):
                self.assertEqual(sat[name]["value"], 0.0)

            self.assertAlmostEqual(
                caloric["aggregates"]["full_campus_6_crops"]["annual_fresh_kg"],
                23148.0,
            )

    def test_unknown_crop_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            campus = json.loads(CAMPUS_CONFIG.read_text(encoding="utf-8"))
            campus["crops"].append(
                {
                    "name": "unmapped space kelp",
                    "system": "NFT multi-tier",
                    "area_m2": 10,
                    "cycles_per_year": 4,
                    "kg_per_m2_per_cycle": 1.0,
                }
            )
            campus_path = Path(td) / "campus.json"
            campus_path.write_text(json.dumps(campus), encoding="utf-8")
            with self.assertRaisesRegex(SettlementError, "caloric-band reference"):
                build_settlement_multisite_contribution(
                    scenario_path=SCENARIO_V2_FILE,
                    campus_config_path=campus_path,
                )


class SettlementMultisiteValidationAndCliTests(unittest.TestCase):
    """Test fail-closed v2 validation, CLI invocation, and safety guards."""

    def test_v2_validator_rejects_broken_invariants(self):
        scenario, scenario_sha = load_settlement_scenario_v2(SCENARIO_V2_FILE)
        base = json.loads(CONTRIBUTION_V2_FILE.read_text(encoding="utf-8"))

        # Missing one site profile.
        missing_site = copy.deepcopy(base)
        missing_site["site_profiles"] = missing_site["site_profiles"][:-1]
        self.assertTrue(
            validate_settlement_contribution_v2(missing_site, scenario, scenario_sha)
        )

        # Duplicate site_id.
        dup_site = copy.deepcopy(base)
        dup_site["site_profiles"].append(copy.deepcopy(dup_site["site_profiles"][0]))
        self.assertTrue(
            validate_settlement_contribution_v2(dup_site, scenario, scenario_sha)
        )

        # Invalid applicability enum.
        bad_app = copy.deepcopy(base)
        bad_app["site_profiles"][0]["applicability"] = "maybe"
        self.assertTrue(
            validate_settlement_contribution_v2(bad_app, scenario, scenario_sha)
        )

        # Imputed value on not_assessed resource.
        imputed = copy.deepcopy(base)
        for item in imputed["site_profiles"][0]["resources"]:
            if item["resource"] == "oxygen_kg_per_day":
                item["value"] = 12.0
        self.assertTrue(
            validate_settlement_contribution_v2(imputed, scenario, scenario_sha)
        )

        # Null value on declared_assumption resource.
        null_assumed = copy.deepcopy(base)
        for item in null_assumed["site_profiles"][0]["resources"]:
            if item["resource"] == "food_kcal_per_day":
                item["value"] = None
        self.assertTrue(
            validate_settlement_contribution_v2(null_assumed, scenario, scenario_sha)
        )

        # Bad scenario SHA-256.
        bad_sha = copy.deepcopy(base)
        bad_sha["scenario_sha256"] = "0" * 64
        self.assertTrue(
            validate_settlement_contribution_v2(bad_sha, scenario, scenario_sha)
        )

        # Duplicate gate.
        dup_gate = copy.deepcopy(base)
        dup_gate["gates"].append(dup_gate["gates"][0])
        self.assertTrue(
            validate_settlement_contribution_v2(dup_gate, scenario, scenario_sha)
        )

    def test_cli_emit_settlement_002_writes_exact_bytes_and_safety_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_path = root / "contribution.json"
            caloric_path = root / "caloric-sensitivity.json"
            rollup_path = root / "rollup.json"

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = main(
                    [
                        "emit-settlement-002",
                        "--expect-scenario-sha256",
                        PINNED_SCENARIO_V2_SHA256,
                        "--out",
                        str(out_path),
                        "--caloric-out",
                        str(caloric_path),
                        "--rollup-out",
                        str(rollup_path),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertEqual(out_path.read_bytes(), CONTRIBUTION_V2_FILE.read_bytes())
            self.assertEqual(caloric_path.read_bytes(), CALORIC_FILE.read_bytes())
            self.assertIn(PINNED_CONTRIBUTION_V2_SHA256, stdout.getvalue())
            self.assertIn(PINNED_CALORIC_SHA256, stdout.getvalue())
            rollup = json.loads(rollup_path.read_text(encoding="utf-8"))
            self.assertEqual(rollup["schema"], ROLLUP_SCHEMA)

            # Bad scenario SHA-256 fails closed.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
                main(
                    [
                        "emit-settlement-002",
                        "--expect-scenario-sha256",
                        "0" * 64,
                        "--out",
                        str(root / "bad.json"),
                    ]
                )
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("SHA-256", stderr.getvalue())

            # Output colliding with input fails closed.
            with self.assertRaisesRegex(SettlementError, "distinct"):
                emit_settlement_multisite_contribution(SCENARIO_V2_FILE)

            # Colliding --out and --caloric-out fails closed.
            same_out = root / "same.json"
            with self.assertRaisesRegex(SettlementError, "distinct"):
                emit_settlement_multisite_contribution(
                    same_out, caloric_out_path=same_out
                )

            # Symlink output path fails closed.
            real_target = root / "real.json"
            link_target = root / "link.json"
            os.symlink(real_target, link_target)
            with self.assertRaisesRegex(SettlementError, "symlink"):
                emit_settlement_multisite_contribution(link_target)


if __name__ == "__main__":
    unittest.main()
