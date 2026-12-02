"""Tests for settlement-004 solar-microgrid coupling and operations contribution."""

import contextlib
import copy
from decimal import Decimal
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
from floridafarm.farm_operations import (  # noqa: E402
    CREWED_HABITAT_SITES,
    FLORIDA_SITE_ID,
    OPERATIONS_MODULE_PATH,
    PINNED_OPERATIONS_MODULE_BYTES,
    PINNED_OPERATIONS_MODULE_SHA256,
    PINNED_SCENARIO_V3_SHA256,
)
from floridafarm.indoor import load_indoor_scenario, simulate_day  # noqa: E402
from floridafarm.operations_calendar import (  # noqa: E402
    PINNED_FARM_TASKS_SHA256,
    PINNED_INDOOR_STORM_SHA256,
    PINNED_OPERATIONS_CONTRIBUTION_SHA256,
    SEASON_IDS,
)
from floridafarm.settlement import (  # noqa: E402
    DEFAULT_INDOOR_CONFIG_PATH,
    PINNED_SCENARIO_SHA256 as PINNED_V1_SCENARIO_SHA256,
    REPO_NAME,
    REPO_ROOT,
    ZONE_ID,
)
from floridafarm.settlement_004 import (  # noqa: E402
    DEEP_SPACE_SITE_ID,
    DEFAULT_CONTRACT_V4_PATH,
    DEFAULT_OPERATIONS_V4_OUT_PATH,
    DEFAULT_SCENARIO_V4_PATH,
    DEFAULT_SOLAR_COUPLING_OUT_PATH,
    GENERATED_BY_COUPLING_DEFAULT,
    GENERATED_BY_V4_DEFAULT,
    PINNED_CALENDAR_V3_BYTES,
    PINNED_CALENDAR_V3_SHA256,
    PINNED_CONTRACT_V4_BYTES,
    PINNED_CONTRACT_V4_SHA256,
    PINNED_SCENARIO_V4_BYTES,
    PINNED_SCENARIO_V4_ID,
    PINNED_SCENARIO_V4_SHA256,
    SOLAR_COUPLING_SCHEMA,
    build_settlement_004_contribution,
    build_solar_microgrid_coupling,
    emit_settlement_004,
    emit_solar_microgrid_coupling,
    validate_solar_microgrid_coupling,
)
from floridafarm.settlement_004_contract import (  # noqa: E402
    CONTRIBUTION_SCHEMA,
    OperationsError,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    sha256_bytes,
    validate_contribution,
)
from floridafarm.settlement_multisite import (  # noqa: E402
    PINNED_SCENARIO_V2_SHA256,
)

SCENARIO_V4_FILE = DEFAULT_SCENARIO_V4_PATH
CONTRACT_V4_FILE = DEFAULT_CONTRACT_V4_PATH
COUPLING_V4_FILE = DEFAULT_SOLAR_COUPLING_OUT_PATH
CONTRIBUTION_V4_FILE = DEFAULT_OPERATIONS_V4_OUT_PATH
CONTRIBUTION_V3_FILE = ROOT / "examples/settlement-003/operations-contribution.json"
FARM_TASKS_V3_FILE = ROOT / "examples/settlement-003/farm-operations-tasks.json"
CALENDAR_V3_FILE = ROOT / "examples/settlement-003/weekly-operations-calendar.json"
SETTLEMENT_V4_DOC = ROOT / "docs/settlement-004.md"

PINNED_SOLAR_COUPLING_BYTES = 35886
PINNED_SOLAR_COUPLING_SHA256 = (
    "f787a6227b1c9f4cd49d62c3a7e3e7530e243e961572f957b82acb2d4d50b4bf"
)
PINNED_CONTRIBUTION_V4_BYTES = 15594
PINNED_CONTRIBUTION_V4_SHA256 = (
    "09a2f2b879e87cedd5280d57451bf8c410a89475a9ce99368a342aec5843b872"
)

PINNED_V1_CONTRIBUTION_SHA256 = (
    "d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c"
)
PINNED_V2_CONTRIBUTION_SHA256 = (
    "7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08"
)


class Settlement004PinsAndValidationTests(unittest.TestCase):
    """Pin vendored settlement-004 inputs, emitted outputs, coupling math, and contract checks."""

    def test_vendored_scenario_and_contract_sha256_pins(self):
        scen_raw = SCENARIO_V4_FILE.read_bytes()
        self.assertEqual(len(scen_raw), PINNED_SCENARIO_V4_BYTES)
        self.assertEqual(sha256_bytes(scen_raw), PINNED_SCENARIO_V4_SHA256)

        scenario, digest = load_scenario(SCENARIO_V4_FILE)
        self.assertEqual(digest, PINNED_SCENARIO_V4_SHA256)
        self.assertEqual(scenario["scenario_id"], PINNED_SCENARIO_V4_ID)
        site_tiers = {s["site_id"]: s["tier"] for s in scenario["sites"]}
        self.assertEqual(site_tiers[FLORIDA_SITE_ID], "terrestrial_field_site")
        self.assertEqual(site_tiers[DEEP_SPACE_SITE_ID], "comparative_transit_ledger")

        contract_raw = CONTRACT_V4_FILE.read_bytes()
        self.assertEqual(len(contract_raw), PINNED_CONTRACT_V4_BYTES)
        self.assertEqual(sha256_bytes(contract_raw), PINNED_CONTRACT_V4_SHA256)

    def test_reemit_byte_equality_and_sha256_pins_for_both_json_files(self):
        coupling_raw = COUPLING_V4_FILE.read_bytes()
        contrib_raw = CONTRIBUTION_V4_FILE.read_bytes()

        self.assertEqual(len(coupling_raw), PINNED_SOLAR_COUPLING_BYTES)
        self.assertEqual(sha256_bytes(coupling_raw), PINNED_SOLAR_COUPLING_SHA256)
        self.assertNotIn(b"\r\n", coupling_raw)
        self.assertTrue(coupling_raw.endswith(b"\n"))

        self.assertEqual(len(contrib_raw), PINNED_CONTRIBUTION_V4_BYTES)
        self.assertEqual(sha256_bytes(contrib_raw), PINNED_CONTRIBUTION_V4_SHA256)
        self.assertNotIn(b"\r\n", contrib_raw)
        self.assertTrue(contrib_raw.endswith(b"\n"))

        rebuilt_coupling = build_solar_microgrid_coupling(
            scenario_path=SCENARIO_V4_FILE,
            expected_scenario_sha256=PINNED_SCENARIO_V4_SHA256,
            calendar_path=CALENDAR_V3_FILE,
            expected_calendar_sha256=PINNED_CALENDAR_V3_SHA256,
            indoor_config_path=DEFAULT_INDOOR_CONFIG_PATH,
            expected_indoor_config_sha256=PINNED_INDOOR_STORM_SHA256,
        )
        self.assertEqual(canonical_json_bytes(rebuilt_coupling), coupling_raw)

        rebuilt_contrib = build_settlement_004_contribution(
            scenario_path=SCENARIO_V4_FILE,
            expected_scenario_sha256=PINNED_SCENARIO_V4_SHA256,
            farm_tasks_path=FARM_TASKS_V3_FILE,
            expected_farm_tasks_sha256=PINNED_FARM_TASKS_SHA256,
            repo_root=REPO_ROOT,
        )
        self.assertEqual(canonical_json_bytes(rebuilt_contrib), contrib_raw)

    def test_solar_microgrid_coupling_math_and_battery_headroom(self):
        scenario, scenario_sha = load_scenario(SCENARIO_V4_FILE)
        doc = json.loads(COUPLING_V4_FILE.read_text(encoding="utf-8"))

        self.assertEqual(
            validate_solar_microgrid_coupling(doc, scenario, scenario_sha), []
        )
        self.assertEqual(doc["schema"], SOLAR_COUPLING_SCHEMA)
        self.assertEqual(doc["scenario_id"], PINNED_SCENARIO_V4_ID)
        self.assertEqual(doc["scenario_sha256"], PINNED_SCENARIO_V4_SHA256)
        self.assertEqual(doc["generated_by"], GENERATED_BY_COUPLING_DEFAULT)
        self.assertIs(doc["synthetic"], True)
        self.assertIs(doc["agronomic_claim_allowed"], False)
        self.assertIs(doc["electrical_design_claim_allowed"], False)
        self.assertIs(doc["autonomous_field_equipment_readiness_claimed"], False)
        self.assertIs(doc["physical_operation_authorized"], False)
        self.assertEqual(doc["sustainability"], "not_assessed")

        # Charging schedule totals match Mon-Sat CTL-01 (72 kWh/wk) + drone (6 kWh/wk).
        cs = doc["charging_schedule_summary"]
        self.assertEqual((cs["window_start_minute"], cs["window_end_minute"]), (600, 750))
        self.assertEqual(cs["daily_charging_kwh"], "13")
        self.assertEqual(cs["weekly_charging_kwh"], "78")
        by_class = {a["performer_class"]: a for a in cs["assets"]}
        self.assertEqual(by_class["construction_equipment"]["daily_energy_kwh"], "12")
        self.assertEqual(by_class["construction_equipment"]["weekly_energy_kwh"], "72")
        self.assertEqual(by_class["drone"]["daily_energy_kwh"], "1")
        self.assertEqual(by_class["drone"]["weekly_energy_kwh"], "6")

        # Independent replay of baseline fixture config/florida-elevated-humid-storm.json.
        sim_base = simulate_day(load_indoor_scenario(DEFAULT_INDOOR_CONFIG_PATH))
        base_curt = Decimal(str(sim_base["energy_summary"]["solar_curtailed_kwh"]))
        self.assertEqual(base_curt, Decimal("170.2"))

        base_p = doc["profiles"]["baseline"]
        base_dc = base_p["daily_operating_day_coupling"]
        base_bh = base_p["battery_reserve_headroom"]
        self.assertEqual(base_dc["curtailed_solar_before_charging_kwh"], "170.2")
        self.assertEqual(base_dc["charging_credited_from_curtailed_solar_kwh"], "13")
        self.assertEqual(base_dc["curtailed_solar_after_charging_kwh"], "157.2")
        self.assertEqual(base_dc["charging_share_of_curtailed_solar_fraction"], "0.076381")
        self.assertEqual(base_dc["charging_share_of_curtailed_solar_pct"], "7.6381")
        self.assertEqual(base_dc["additional_grid_import_from_charging_kwh"], "0")
        self.assertEqual(base_dc["max_battery_soc_delta_from_charging_kwh"], "0")
        self.assertEqual(base_bh["pre_storm_soc_at_1500_kwh"], "90")
        self.assertEqual(base_bh["pre_storm_headroom_at_1500_kwh"], "55")
        self.assertEqual(base_bh["pre_storm_deliverable_kwh"], "49.5")
        self.assertEqual(base_bh["charging_induced_headroom_delta_kwh"], "0")
        self.assertEqual(base_bh["minimum_daily_soc_kwh"], "35")
        self.assertEqual(base_bh["minimum_daily_headroom_kwh"], "0")
        self.assertTrue(base_bh["reaches_reserve_floor"])
        self.assertEqual(base_bh["outage_critical_shed_kwh"], "26.5")
        self.assertTrue(base_bh["battery_recovery_target_met"])

        # Wet season (Jun-Sep) humid storm stress profile.
        wet_p = doc["profiles"]["wet_season"]
        self.assertEqual(
            wet_p["daily_operating_day_coupling"]["curtailed_solar_before_charging_kwh"],
            "78",
        )
        self.assertEqual(
            wet_p["daily_operating_day_coupling"]["curtailed_solar_after_charging_kwh"],
            "65",
        )
        self.assertEqual(
            wet_p["daily_operating_day_coupling"]["charging_share_of_curtailed_solar_pct"],
            "16.6667",
        )
        self.assertEqual(
            wet_p["battery_reserve_headroom"]["charging_induced_headroom_delta_kwh"],
            "0",
        )
        self.assertEqual(wet_p["battery_reserve_headroom"]["outage_critical_shed_kwh"], "39.3")
        self.assertTrue(wet_p["battery_reserve_headroom"]["reaches_reserve_floor"])

        # Dry season (Oct-May) clear-sky profile + 2h / 4h outage contingencies.
        dry_p = doc["profiles"]["dry_season"]
        self.assertEqual(
            dry_p["daily_operating_day_coupling"]["curtailed_solar_before_charging_kwh"],
            "217.4",
        )
        self.assertEqual(
            dry_p["daily_operating_day_coupling"]["curtailed_solar_after_charging_kwh"],
            "204.4",
        )
        self.assertEqual(
            dry_p["daily_operating_day_coupling"]["charging_share_of_curtailed_solar_pct"],
            "5.9798",
        )
        self.assertEqual(dry_p["battery_reserve_headroom"]["minimum_daily_headroom_kwh"], "45.5")
        self.assertFalse(dry_p["battery_reserve_headroom"]["reaches_reserve_floor"])
        self.assertEqual(dry_p["battery_reserve_headroom"]["outage_critical_shed_kwh"], "0")
        sens = {c["case_id"]: c for c in dry_p["outage_sensitivity"]}
        self.assertEqual(
            sens["dry_2h_contingency_1500_1700"]["minimum_daily_headroom_kwh"], "18.777778"
        )
        self.assertEqual(sens["dry_2h_contingency_1500_1700"]["outage_critical_shed_kwh"], "0")
        self.assertEqual(sens["dry_4h_storm_1500_1900"]["minimum_daily_headroom_kwh"], "0")
        self.assertEqual(sens["dry_4h_storm_1500_1900"]["outage_critical_shed_kwh"], "20.1")

        # Per-interval surplus ledger sums exactly to daily totals for every profile.
        for season_id in SEASON_IDS:
            dc = doc["profiles"][season_id]["daily_operating_day_coupling"]
            ledger = dc["surplus_interval_ledger"]
            sum_before = sum((Decimal(iv["curtailed_before_charging_kwh"]) for iv in ledger), Decimal("0"))
            sum_cred = sum((Decimal(iv["charging_credited_kwh"]) for iv in ledger), Decimal("0"))
            sum_after = sum((Decimal(iv["curtailed_after_charging_kwh"]) for iv in ledger), Decimal("0"))
            self.assertEqual(fmt_decimal(sum_before), dc["curtailed_solar_before_charging_kwh"])
            self.assertEqual(fmt_decimal(sum_cred), dc["charging_credited_from_curtailed_solar_kwh"])
            self.assertEqual(fmt_decimal(sum_after), dc["curtailed_solar_after_charging_kwh"])

        # Storm-window counterfactual confirms 0 kWh curtailed solar during 15:00-19:00.
        cf = doc["storm_window_counterfactual"]
        self.assertEqual((cf["window_start_minute"], cf["window_end_minute"]), (900, 1140))
        self.assertEqual(cf["curtailed_solar_available_in_window_kwh"], "0")
        self.assertEqual(cf["charging_credited_kwh"], "0")
        self.assertEqual(cf["charging_unserved_kwh"], "13")

    def test_validate_contribution_with_repo_root_and_17_task_coverage(self):
        scenario, scenario_sha = load_scenario(SCENARIO_V4_FILE)
        contrib = json.loads(CONTRIBUTION_V4_FILE.read_text(encoding="utf-8"))
        contrib_v3 = json.loads(CONTRIBUTION_V3_FILE.read_text(encoding="utf-8"))

        self.assertEqual(
            validate_contribution(contrib, scenario, scenario_sha, repo_root=REPO_ROOT),
            [],
        )
        self.assertEqual(contrib["schema"], CONTRIBUTION_SCHEMA)
        self.assertEqual(contrib["scenario_id"], PINNED_SCENARIO_V4_ID)
        self.assertEqual(contrib["scenario_sha256"], PINNED_SCENARIO_V4_SHA256)
        self.assertEqual(contrib["repo"], REPO_NAME)
        self.assertEqual(contrib["zone_id"], ZONE_ID)
        self.assertEqual(contrib["generated_by"], GENERATED_BY_V4_DEFAULT)
        self.assertEqual(contrib["capabilities"], [])
        self.assertEqual(contrib["longevity_links"], [])
        self.assertTrue(contrib["longevity_note"].strip())

        tasks = contrib["tasks"]
        self.assertEqual(len(tasks), 17)
        for task in tasks:
            self.assertTrue(task["task_id"].startswith(f"{REPO_NAME}:"))
            self.assertEqual(task["zone_id"], ZONE_ID)
            self.assertEqual(task["longevity_hallmarks"], [])
            self.assertEqual(task["status"], "declared_assumption")
            self.assertTrue((REPO_ROOT / task["source_ref"]).is_file())
            self.assertNotIn("satellite-platform", task["site_ids"])

        # All 15 tasks from settlement-003 are preserved identically.
        v3_by_id = {t["task_id"]: t for t in contrib_v3["tasks"]}
        v4_by_id = {t["task_id"]: t for t in tasks}
        self.assertEqual(len(v3_by_id), 15)
        for tid, t3 in v3_by_id.items():
            self.assertEqual(v4_by_id[tid], t3)

        # Exactly 2 dedicated deep-space-ship microgravity hydroponics tasks added.
        ds_tasks = [t for t in tasks if t["site_ids"] == [DEEP_SPACE_SITE_ID]]
        self.assertEqual(len(ds_tasks), 2)
        ds_by_id = {t["task_id"]: t for t in ds_tasks}
        self.assertEqual(set(ds_by_id.keys()), set(v4_by_id.keys()) - set(v3_by_id.keys()))

        plant_t = ds_by_id[
            f"{REPO_NAME}:deep-space-capillary-hydroponics-planting-harvesting"
        ]
        self.assertEqual(plant_t["required_skills"], ["planting_harvesting"])
        self.assertEqual(plant_t["safety_class"], "S1_supervised_low_risk")
        self.assertEqual(plant_t["hours_per_week"], "3")
        self.assertIn("microgravity_fluid_and_ventilation_separation", plant_t["title"])

        irrig_t = ds_by_id[
            f"{REPO_NAME}:deep-space-capillary-hydroponics-irrigation-maintenance"
        ]
        self.assertEqual(
            irrig_t["required_skills"], ["irrigation_maintenance", "liquid_handling"]
        )
        self.assertEqual(irrig_t["safety_class"], "S2_human_in_loop")
        self.assertEqual(irrig_t["hours_per_week"], "2")
        self.assertIn("microgravity_fluid_and_ventilation_separation", irrig_t["title"])

        # Dependencies explicitly link Ledger 4 and solar-microgrid-coupling.json.
        deps_by_repo = {d["on_repo"]: d["reason"] for d in contrib["dependencies"]}
        self.assertIn(
            "microgravity_fluid_and_ventilation_separation",
            deps_by_repo["habitat-resource-sandbox"],
        )
        self.assertIn(
            "examples/settlement-004/solar-microgrid-coupling.json",
            deps_by_repo["open-construction-equipment"],
        )
        self.assertIn(
            "examples/settlement-004/solar-microgrid-coupling.json",
            deps_by_repo["follow-me-drone-agent"],
        )

        # All 6 crewed habitats still covered.
        covered_crewed = {
            sid
            for t in tasks
            for sid in t["site_ids"]
            if sid in CREWED_HABITAT_SITES
        }
        self.assertEqual(covered_crewed, set(CREWED_HABITAT_SITES))

    def test_prior_settlement_001_002_003_artifacts_remain_untouched(self):
        self.assertEqual(
            sha256_bytes((ROOT / "examples/settlement-001/scenario.json").read_bytes()),
            PINNED_V1_SCENARIO_SHA256,
        )
        self.assertEqual(
            sha256_bytes((ROOT / "examples/settlement-001/contribution.json").read_bytes()),
            PINNED_V1_CONTRIBUTION_SHA256,
        )
        self.assertEqual(
            sha256_bytes((ROOT / "examples/settlement-002/scenario.json").read_bytes()),
            PINNED_SCENARIO_V2_SHA256,
        )
        self.assertEqual(
            sha256_bytes((ROOT / "examples/settlement-002/contribution.json").read_bytes()),
            PINNED_V2_CONTRIBUTION_SHA256,
        )
        self.assertEqual(
            sha256_bytes((ROOT / "examples/settlement-003/scenario.json").read_bytes()),
            PINNED_SCENARIO_V3_SHA256,
        )
        self.assertEqual(
            sha256_bytes(FARM_TASKS_V3_FILE.read_bytes()),
            PINNED_FARM_TASKS_SHA256,
        )
        self.assertEqual(
            sha256_bytes(CONTRIBUTION_V3_FILE.read_bytes()),
            PINNED_OPERATIONS_CONTRIBUTION_SHA256,
        )
        cal_raw = CALENDAR_V3_FILE.read_bytes()
        self.assertEqual(len(cal_raw), PINNED_CALENDAR_V3_BYTES)
        self.assertEqual(sha256_bytes(cal_raw), PINNED_CALENDAR_V3_SHA256)
        ops_mod_raw = OPERATIONS_MODULE_PATH.read_bytes()
        self.assertEqual(len(ops_mod_raw), PINNED_OPERATIONS_MODULE_BYTES)
        self.assertEqual(sha256_bytes(ops_mod_raw), PINNED_OPERATIONS_MODULE_SHA256)

    def test_settlement_004_doc_records_pinned_digests_and_commands(self):
        doc_text = SETTLEMENT_V4_DOC.read_text(encoding="utf-8")
        for digest in (
            PINNED_SCENARIO_V4_SHA256,
            PINNED_CONTRACT_V4_SHA256,
            PINNED_SOLAR_COUPLING_SHA256,
            PINNED_CONTRIBUTION_V4_SHA256,
        ):
            self.assertIn(digest, doc_text)
        self.assertIn("emit-solar-microgrid-coupling", doc_text)
        self.assertIn("emit-settlement-004", doc_text)
        self.assertIn("7.6381%", doc_text)
        self.assertIn("microgravity_fluid_and_ventilation_separation", doc_text)
        self.assertIn("BG-001..015", doc_text)
        self.assertIn("not_assessed", doc_text)


class Settlement004CliAndFailClosedTests(unittest.TestCase):
    """Verify CLI subcommands, safety guards, and fail-closed validation behavior."""

    def test_cli_emit_subcommands_write_exact_bytes_and_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            coup_out = root / "solar-microgrid-coupling.json"
            contrib_out = root / "operations-contribution.json"
            both_contrib_out = root / "both-contrib.json"
            both_coup_out = root / "both-coup.json"

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc1 = main(
                    [
                        "emit-solar-microgrid-coupling",
                        "--expect-scenario-sha256",
                        PINNED_SCENARIO_V4_SHA256,
                        "--expect-calendar-sha256",
                        PINNED_CALENDAR_V3_SHA256,
                        "--expect-indoor-config-sha256",
                        PINNED_INDOOR_STORM_SHA256,
                        "--out",
                        str(coup_out),
                    ]
                )
            self.assertEqual(rc1, 0)
            self.assertEqual(coup_out.read_bytes(), COUPLING_V4_FILE.read_bytes())
            self.assertIn(PINNED_SOLAR_COUPLING_SHA256, stdout.getvalue())

            stdout2 = io.StringIO()
            with contextlib.redirect_stdout(stdout2):
                rc2 = main(
                    [
                        "emit-settlement-004",
                        "--expect-scenario-sha256",
                        PINNED_SCENARIO_V4_SHA256,
                        "--expect-farm-tasks-sha256",
                        PINNED_FARM_TASKS_SHA256,
                        "--out",
                        str(contrib_out),
                    ]
                )
            self.assertEqual(rc2, 0)
            self.assertEqual(contrib_out.read_bytes(), CONTRIBUTION_V4_FILE.read_bytes())
            self.assertIn(PINNED_CONTRIBUTION_V4_SHA256, stdout2.getvalue())

            # Combined --out + --coupling-out writes both identically.
            stdout3 = io.StringIO()
            with contextlib.redirect_stdout(stdout3):
                rc3 = main(
                    [
                        "emit-settlement-004",
                        "--out",
                        str(both_contrib_out),
                        "--coupling-out",
                        str(both_coup_out),
                    ]
                )
            self.assertEqual(rc3, 0)
            self.assertEqual(both_contrib_out.read_bytes(), CONTRIBUTION_V4_FILE.read_bytes())
            self.assertEqual(both_coup_out.read_bytes(), COUPLING_V4_FILE.read_bytes())

            # Bad SHA-256 fails closed.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
                main(
                    [
                        "emit-solar-microgrid-coupling",
                        "--expect-calendar-sha256",
                        "0" * 64,
                        "--out",
                        str(root / "bad-coup.json"),
                    ]
                )
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("SHA-256", stderr.getvalue())

            # Output colliding with input fails closed.
            with self.assertRaisesRegex(OperationsError, "distinct"):
                emit_solar_microgrid_coupling(CALENDAR_V3_FILE)
            with self.assertRaisesRegex(OperationsError, "distinct"):
                emit_settlement_004(SCENARIO_V4_FILE)
            same = root / "same.json"
            with self.assertRaisesRegex(OperationsError, "distinct"):
                emit_settlement_004(same, coupling_out_path=same)

            # Symlink output path fails closed.
            link_target = root / "link.json"
            os.symlink(root / "real.json", link_target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                emit_solar_microgrid_coupling(link_target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                emit_settlement_004(link_target)

    def test_validators_reject_tampered_inputs(self):
        scenario, scenario_sha = load_scenario(SCENARIO_V4_FILE)
        base_coupling = json.loads(COUPLING_V4_FILE.read_text(encoding="utf-8"))
        base_contrib = json.loads(CONTRIBUTION_V4_FILE.read_text(encoding="utf-8"))

        bad_share = copy.deepcopy(base_coupling)
        bad_share["profiles"]["baseline"]["daily_operating_day_coupling"][
            "charging_share_of_curtailed_solar_pct"
        ] = "9.9999"
        self.assertTrue(
            validate_solar_microgrid_coupling(bad_share, scenario, scenario_sha)
        )

        bad_sust = copy.deepcopy(base_coupling)
        bad_sust["sustainability"] = "sustainable"
        self.assertTrue(
            validate_solar_microgrid_coupling(bad_sust, scenario, scenario_sha)
        )

        bad_ref = copy.deepcopy(base_contrib)
        bad_ref["tasks"][0]["source_ref"] = "docs/does-not-exist.md"
        self.assertTrue(
            validate_contribution(bad_ref, scenario, scenario_sha, repo_root=REPO_ROOT)
        )


if __name__ == "__main__":
    unittest.main()
