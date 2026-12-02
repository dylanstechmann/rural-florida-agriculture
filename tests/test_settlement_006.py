"""Tests for settlement-006 Florida storm resilience sizing, nutrient logistics,
CTL-01 energy reconciliation, and operations-contribution/4."""

import copy
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from floridafarm.indoor import load_indoor_scenario, simulate_day  # noqa: E402
from floridafarm.operations_calendar import (  # noqa: E402
    PINNED_INDOOR_STORM_BYTES,
    PINNED_INDOOR_STORM_SHA256,
)
from floridafarm.settlement import DEFAULT_INDOOR_CONFIG_PATH, REPO_ROOT  # noqa: E402
from floridafarm.settlement_006 import (  # noqa: E402
    ACTIVE_DEPENDENCY_REPOS,
    DEFAULT_CONTRACT_V6_PATH,
    DEFAULT_OPERATIONS_V6_OUT_PATH,
    DEFAULT_SCENARIO_V6_PATH,
    DEFAULT_STORM_RESILIENCE_OUT_PATH,
    GENERATED_BY_V6_DEFAULT,
    PINNED_CONTRACT_V6_BYTES,
    PINNED_CONTRACT_V6_SHA256,
    PINNED_SCENARIO_V6_BYTES,
    PINNED_SCENARIO_V6_SHA256,
    build_settlement_006_contribution,
    emit_settlement_006,
)
from floridafarm.settlement_006_contract import (  # noqa: E402
    CONTRIBUTION_SCHEMA,
    PRIMARY_TIE_BREAK_MODE,
    RETIRED_REPOS,
    SCENARIO_ID,
    SCENARIO_SCHEMA,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    sha256_bytes,
    validate_contribution,
)
from floridafarm.storm_resilience_and_nutrients import (  # noqa: E402
    BIO_MODES,
    GENERATED_BY_STORM_RESILIENCE_DEFAULT,
    SEASON_MODES,
    STORM_RESILIENCE_SCHEMA,
    build_storm_resilience_and_nutrients,
    emit_storm_resilience_and_nutrients,
    validate_storm_resilience_and_nutrients,
)

STORM_FILE = DEFAULT_STORM_RESILIENCE_OUT_PATH
CONTRIB_FILE = DEFAULT_OPERATIONS_V6_OUT_PATH
DOC_FILE = ROOT / "docs" / "settlement-006.md"
WATER_LEDGER_MOD = ROOT / "src" / "floridafarm" / "water_thermal_nutrient_ledger.py"

PINNED_STORM_BYTES = 154771
PINNED_STORM_SHA256 = (
    "ccd5c0f823c5f7aa4cd5e6ec56723562001b13350b93c6d0163d78866dfef65b"
)
PINNED_CONTRIB_V6_BYTES = 18262
PINNED_CONTRIB_V6_SHA256 = (
    "d4862138c874b2d8feb63f9837c34d39b45a3d527d0b376838bfb87b84629f1c"
)
PINNED_WATER_LEDGER_MOD_SHA256 = (
    "aacb84e1922b775f5e8fdff73cb036179d85234129c5a42164e28a84bef597eb"
)
PINNED_S5_CONTRIB_SHA256 = (
    "032c50116d76e069f15b0a974bb35e1a61264dfd68e00207175c9df17e409e35"
)


def _run_mod(module: str, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-B", "-m", module, *args],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )


class Settlement006Tests(unittest.TestCase):
    def test_vendored_contract_scenario_and_frozen_baseline_pins(self):
        contract_raw = DEFAULT_CONTRACT_V6_PATH.read_bytes()
        self.assertEqual(len(contract_raw), PINNED_CONTRACT_V6_BYTES)
        self.assertEqual(sha256_bytes(contract_raw), PINNED_CONTRACT_V6_SHA256)

        scen_raw = DEFAULT_SCENARIO_V6_PATH.read_bytes()
        self.assertEqual(len(scen_raw), PINNED_SCENARIO_V6_BYTES)
        self.assertEqual(sha256_bytes(scen_raw), PINNED_SCENARIO_V6_SHA256)

        scenario, digest = load_scenario(DEFAULT_SCENARIO_V6_PATH)
        self.assertEqual(digest, PINNED_SCENARIO_V6_SHA256)
        self.assertEqual(scenario["schema"], SCENARIO_SCHEMA)
        self.assertEqual(scenario["scenario_id"], SCENARIO_ID)
        self.assertEqual(scenario["primary_tie_break_mode"], PRIMARY_TIE_BREAK_MODE)
        self.assertEqual(len(scenario["sites"]), 9)
        self.assertEqual(len(scenario["contributing_repos"]), 14)
        self.assertEqual(len(scenario["retired_repos"]), 6)

        # Protected existing files must remain byte-untouched.
        indoor_raw = DEFAULT_INDOOR_CONFIG_PATH.read_bytes()
        self.assertEqual(len(indoor_raw), PINNED_INDOOR_STORM_BYTES)
        self.assertEqual(sha256_bytes(indoor_raw), PINNED_INDOOR_STORM_SHA256)
        self.assertEqual(
            sha256_bytes(WATER_LEDGER_MOD.read_bytes()),
            PINNED_WATER_LEDGER_MOD_SHA256,
        )
        self.assertEqual(
            sha256_bytes((ROOT / "examples/settlement-005/operations-contribution.json").read_bytes()),
            PINNED_S5_CONTRIB_SHA256,
        )

    def test_reemit_byte_equality_and_sha256_pins(self):
        storm_raw = STORM_FILE.read_bytes()
        contrib_raw = CONTRIB_FILE.read_bytes()

        self.assertEqual(len(storm_raw), PINNED_STORM_BYTES)
        self.assertEqual(sha256_bytes(storm_raw), PINNED_STORM_SHA256)
        self.assertNotIn(b"\r\n", storm_raw)
        self.assertTrue(storm_raw.endswith(b"\n"))

        self.assertEqual(len(contrib_raw), PINNED_CONTRIB_V6_BYTES)
        self.assertEqual(sha256_bytes(contrib_raw), PINNED_CONTRIB_V6_SHA256)
        self.assertNotIn(b"\r\n", contrib_raw)
        self.assertTrue(contrib_raw.endswith(b"\n"))

        rebuilt_storm = build_storm_resilience_and_nutrients()
        self.assertEqual(canonical_json_bytes(rebuilt_storm), storm_raw)

        rebuilt_contrib = build_settlement_006_contribution()
        self.assertEqual(canonical_json_bytes(rebuilt_contrib), contrib_raw)

    def test_storm_resilience_battery_sweep_and_exact_c_min_bounds(self):
        scenario, scenario_sha = load_scenario(DEFAULT_SCENARIO_V6_PATH)
        doc = json.loads(STORM_FILE.read_text(encoding="utf-8"))
        self.assertEqual(
            validate_storm_resilience_and_nutrients(doc, scenario, scenario_sha), []
        )
        self.assertEqual(doc["schema"], STORM_RESILIENCE_SCHEMA)
        self.assertEqual(doc["generated_by"], GENERATED_BY_STORM_RESILIENCE_DEFAULT)
        self.assertIs(doc["agronomic_ready"], False)
        self.assertIs(doc["nutrient_dosing_recommendation_allowed"], False)
        self.assertIs(doc["electrical_design_claim_allowed"], False)
        self.assertIs(doc["physical_operation_authorized"], False)
        self.assertIs(doc["physical_flight_ready"], False)
        self.assertIs(doc["habitability_assessed"], False)
        self.assertEqual(doc["sustainability"], "not_assessed")

        bsweep = doc["battery_pack_sizing_sweep"]
        gov = bsweep["governing_c_min_summary"]
        self.assertEqual(gov["lowest_c_min_kwh"], "112.333333")
        self.assertEqual(gov["governing_c_min_kwh"], "134.537324")
        self.assertEqual(
            gov["all_six_c_min_kwh"],
            {
                "dry__baseline_bio": "112.333333",
                "dry__augmented_bio": "113.20399",
                "shoulder__baseline_bio": "119.444444",
                "shoulder__augmented_bio": "120.315101",
                "wet__baseline_bio": "133.666667",
                "wet__augmented_bio": "134.537324",
            },
        )
        self.assertEqual(bsweep["sweep_capacities_kwh"], ["90", "115", "125", "135", "140", "150"])
        self.assertEqual(len(bsweep["cases"]), 6)

        # Verify 135, 140, and 150 kWh packs clear all 6 cases with 0 critical shed,
        # 0 water shortfall, and 0 extra grid-to-battery import vs 90 kWh baseline.
        for tier in ("135_kwh", "140_kwh", "150_kwh"):
            rollup = bsweep["pack_tier_rollups"][tier]
            self.assertEqual(rollup["cases_passing_all_checks"], 6)
            self.assertTrue(rollup["all_6_cases_zero_critical_shed"])
            self.assertTrue(rollup["all_6_cases_zero_water_shortfall"])
            self.assertTrue(rollup["all_6_cases_zero_extra_grid_to_battery_vs_90kwh"])
            self.assertEqual(rollup["max_critical_shed_kwh"], "0")
            self.assertEqual(rollup["max_water_shortfall_l"], "0")

        # Independent direct indoor.simulate_day cross-check on unmodified baseline config at 135 kWh.
        cfg_check = load_indoor_scenario(DEFAULT_INDOOR_CONFIG_PATH)
        cfg_check["battery"]["capacity_kwh"] = 135.0
        sim_check = simulate_day(cfg_check)
        self.assertEqual(sim_check["energy_summary"]["shed_critical_kwh"], 0.0)
        self.assertEqual(sim_check["water_summary"]["shortfall_l"], 0.0)

    def test_wet_plus1_pocket_pal_cyclic_recharge_bounds(self):
        doc = json.loads(STORM_FILE.read_text(encoding="utf-8"))
        cyc = doc["wet_plus1_pocket_pal_cyclic_recharge_stress"]
        self.assertEqual(cyc["compound_load_kwh_per_day"], "43.351548")
        gcb = cyc["governing_cyclic_bounds"]
        self.assertEqual(gcb["governing_bio_mode"], "baseline_bio")
        self.assertEqual(gcb["min_recovery_target_charge_kwh"], "91.250637")
        self.assertEqual(gcb["min_recovery_target_ceil_kwh"], "91.250638")
        self.assertEqual(gcb["min_grid_recovery_power_kw"], "11.842239")
        self.assertEqual(gcb["min_grid_recovery_power_ceil_kw"], "11.84224")

        runs = {r["setpoint_id"]: r for r in cyc["verification_runs"]}
        self.assertEqual(
            runs["default_80_5kwh_10kw_135kwh"]["results_by_bio_mode"]["baseline_bio"]["day1"]["shed_critical_kwh"],
            "9.675574",
        )
        self.assertEqual(
            runs["default_80_5kwh_10kw_135kwh"]["results_by_bio_mode"]["augmented_bio"]["day1"]["shed_critical_kwh"],
            "7.276805",
        )
        for sp_id in ("exact_threshold_135kwh", "exact_threshold_140kwh", "practical_92kwh_12kw_140kwh"):
            for bm in BIO_MODES:
                res = runs[sp_id]["results_by_bio_mode"][bm]
                self.assertEqual(res["day1"]["shed_critical_kwh"], "0")
                self.assertEqual(res["day1"]["water_shortfall_l"], "0")
                self.assertTrue(res["day2_carry"]["two_day_zero_shed_cyclic_closure"])

    def test_generator_water_prefill_nutrients_and_ctl01_reconciliation(self):
        doc = json.loads(STORM_FILE.read_text(encoding="utf-8"))

        # 25 kW generator comparison
        gen = doc["alternative_mitigations_comparison"]["storm_only_generator_25kw"]
        self.assertEqual(gen["generator_rating_kw"], "25")
        self.assertEqual(gen["max_critical_load_across_6_cases_kw"], "23.195898")
        self.assertEqual(gen["min_generator_headroom_kw"], "1.804102")
        self.assertTrue(gen["covers_all_6_cases_within_25kw"])
        self.assertEqual(len(gen["cases"]), 6)

        # Water-tank pre-fill comparison
        wp = doc["alternative_mitigations_comparison"]["water_tank_prefill_comparison"]
        self.assertEqual(wp["governing_case_id"], "wet__augmented_bio")
        self.assertEqual(wp["governing_90kwh_zero_shortfall_prefill_l"], "55.104838")
        self.assertEqual(wp["governing_90kwh_reserve_protected_prefill_l"], "95.104838")
        self.assertEqual(wp["upgraded_135_140kwh_pack_prefill_targets_l"]["zero_shortfall_l"], "40")
        self.assertEqual(wp["upgraded_135_140kwh_pack_prefill_targets_l"]["reserve_protected_l"], "64")

        # Nutrient salt A & B logistics replenishment schedule
        nut = doc["nutrient_salt_logistics_replenishment"]
        self.assertIs(nut["nutrient_dosing_recommendation_allowed"], False)
        self.assertIs(nut["agronomic_ready"], False)
        self.assertIs(nut["inventory_logistics_only"], True)
        self.assertEqual(nut["depletion_rates_kg_per_day"], ["0.25", "0.5", "1"])
        self.assertEqual(nut["lead_times_days"], [3, 7, 14])
        salt_a = nut["items"]["nutrient_salt_a"]
        salt_b = nut["items"]["nutrient_salt_b"]
        self.assertEqual(salt_a["current_stock_kg"], "30")
        self.assertEqual(salt_a["immediate_reorder_cells"], 0)
        self.assertEqual(salt_b["current_stock_kg"], "9")
        self.assertEqual(salt_b["reserve_kg"], "12")
        self.assertEqual(salt_b["stock_minus_reserve_kg"], "-3")
        self.assertEqual(salt_b["immediate_reorder_cells"], 9)
        self.assertEqual(salt_b["stockout_risk_cells_if_ordered_today"], 1)
        for row in salt_b["schedule_matrix"]:
            d = Decimal(row["depletion_rate_kg_per_day"])
            l_d = Decimal(row["lead_time_days"])
            self.assertEqual(row["reorder_point_rop_kg"], fmt_decimal(Decimal("12") + d * l_d))

        # CTL-01 35.083333 vs 12 kWh/op-day reconciliation
        ctl = doc["ctl01_energy_reconciliation"]
        self.assertEqual(ctl["oce_reference"]["machine_level_energy_kwh_per_week"], "189.45")
        self.assertEqual(ctl["oce_reference"]["ac_charger_input_kwh_per_week"], "210.5")
        self.assertEqual(ctl["oce_reference"]["ac_charger_input_kwh_per_op_day"], "35.083333")
        self.assertEqual(ctl["rfa_charging_block"]["ac_charger_input_kwh_per_op_day"], "12")
        self.assertEqual(ctl["reconciliation_gap"]["unmodeled_ac_energy_delta_kwh_per_op_day"], "23.083333")
        self.assertEqual(ctl["reconciliation_gap"]["unmodeled_ac_energy_delta_kwh_per_week"], "138.5")
        self.assertEqual(ctl["reconciliation_gap"]["rfa_block_share_of_full_oce_demand_pct"], "34.2043")
        self.assertTrue(ctl["reconciliation_gap"]["overnight_split_topup_spec"]["within_oce_3_3kw_single_phase_charger"])
        replays = {r["season"]: r["results_by_pack"] for r in ctl["seasonal_simulate_day_replays"]}
        self.assertEqual(set(replays.keys()), set(SEASON_MODES))
        self.assertEqual(replays["dry"]["135_kwh"]["full_midday_35_083333_kwh"]["shed_critical_kwh"], "0")
        self.assertEqual(replays["shoulder"]["135_kwh"]["full_midday_35_083333_kwh"]["shed_critical_kwh"], "0")
        self.assertEqual(replays["wet"]["135_kwh"]["full_midday_35_083333_kwh"]["shed_critical_kwh"], "19.151824")
        self.assertEqual(replays["wet"]["135_kwh"]["split_12kwh_solar_plus_23_083333kwh_overnight_grid"]["shed_critical_kwh"], "0")

    def test_contribution_v4_contract_validation_and_mutation_rejection(self):
        scenario, scenario_sha = load_scenario(DEFAULT_SCENARIO_V6_PATH)
        raw_text = CONTRIB_FILE.read_text(encoding="utf-8")
        contrib = json.loads(raw_text)

        self.assertEqual(
            validate_contribution(
                contrib, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
            ),
            [],
        )
        self.assertEqual(contrib["schema"], CONTRIBUTION_SCHEMA)
        self.assertEqual(contrib["scenario_id"], SCENARIO_ID)
        self.assertEqual(contrib["scenario_sha256"], PINNED_SCENARIO_V6_SHA256)
        self.assertEqual(contrib["generated_by"], GENERATED_BY_V6_DEFAULT)
        self.assertEqual(len(contrib["tasks"]), 17)
        self.assertEqual(contrib["capabilities"], [])
        self.assertEqual(contrib["longevity_links"], [])
        self.assertTrue(contrib["longevity_note"].strip())
        self.assertEqual(
            [d["on_repo"] for d in contrib["dependencies"]],
            list(ACTIVE_DEPENDENCY_REPOS),
        )
        for retired in RETIRED_REPOS:
            self.assertNotIn(retired, raw_text)

        # Retired repo dependency must be rejected.
        bad_dep = copy.deepcopy(contrib)
        bad_dep["dependencies"].append(
            {"on_repo": "open-perfusion-rig", "reason": "retired dependency"}
        )
        errs = validate_contribution(
            bad_dep, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
        )
        self.assertTrue(any("retired" in e for e in errs), errs)

        # Missing source_ref must be rejected when repo_root is provided.
        bad_ref = copy.deepcopy(contrib)
        bad_ref["tasks"][0]["source_ref"] = "examples/settlement-006/does-not-exist.json"
        errs = validate_contribution(
            bad_ref, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
        )
        self.assertTrue(any("does not exist" in e for e in errs), errs)

        # /workspace/ host path must be rejected.
        bad_ws = copy.deepcopy(contrib)
        bad_ws["longevity_note"] = "leaked /" + "workspace/ path"
        errs = validate_contribution(
            bad_ws, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
        )
        self.assertTrue(any("host '/workspace/' path" in e for e in errs), errs)

    def test_cli_emit_check_and_no_workspace_paths(self):
        chk_storm = _run_mod("floridafarm.storm_resilience_and_nutrients", "check")
        self.assertEqual(chk_storm.returncode, 0, chk_storm.stderr + chk_storm.stdout)
        self.assertIn("OK:", chk_storm.stdout)

        chk_s6 = _run_mod("floridafarm.settlement_006", "check")
        self.assertEqual(chk_s6.returncode, 0, chk_s6.stderr + chk_s6.stdout)
        self.assertIn("OK:", chk_s6.stdout)

        with tempfile.TemporaryDirectory() as td:
            tmp_storm = Path(td) / "storm.json"
            tmp_contrib = Path(td) / "contrib.json"
            p1, _ = emit_storm_resilience_and_nutrients(tmp_storm)
            self.assertEqual(p1, STORM_FILE.read_bytes())
            p2, p3, _, _ = emit_settlement_006(tmp_contrib, storm_out_path=tmp_storm)
            self.assertEqual(p2, CONTRIB_FILE.read_bytes())
            self.assertEqual(p3, STORM_FILE.read_bytes())

        # Zero /workspace/ host paths in emitted JSON and docs.
        ws_needle = "/" + "workspace/"
        for path in (
            STORM_FILE,
            CONTRIB_FILE,
            DOC_FILE,
            DEFAULT_SCENARIO_V6_PATH,
        ):
            self.assertTrue(path.is_file(), str(path))
            self.assertNotIn(ws_needle, path.read_text(encoding="utf-8"), str(path))


if __name__ == "__main__":
    unittest.main()
