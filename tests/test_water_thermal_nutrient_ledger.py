"""Offline tests for settlement-005 Phase 4.3 water, thermal & nutrient ledger."""

import contextlib
import copy
import csv
from decimal import Decimal
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from floridafarm.cli import main  # noqa: E402
from floridafarm.farm_operations import (  # noqa: E402
    DEFAULT_FARM_TASKS_PATH,
    FLORIDA_SITE_ID,
)
from floridafarm.operations_calendar import (  # noqa: E402
    PINNED_FARM_TASKS_SHA256,
    PINNED_INDOOR_STORM_BYTES,
    PINNED_INDOOR_STORM_SHA256,
)
from floridafarm.settlement import (  # noqa: E402
    DEFAULT_INDOOR_CONFIG_PATH,
    REPO_NAME,
    ZONE_ID,
)
from floridafarm.settlement_005 import (  # noqa: E402
    DEEP_SPACE_SITE_ID,
    DEFAULT_COMPOUND_STRESS_OUT_PATH,
    DEFAULT_CONTRACT_V5_PATH,
    DEFAULT_OPERATIONS_V5_OUT_PATH,
    DEFAULT_SCENARIO_V5_PATH,
    PINNED_CONTRACT_V5_BYTES,
    PINNED_CONTRACT_V5_SHA256,
    PINNED_SCENARIO_V5_BYTES,
    PINNED_SCENARIO_V5_ID,
    PINNED_SCENARIO_V5_SHA256,
)
from floridafarm.settlement_005_contract import (  # noqa: E402
    ContractError,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    sha256_bytes,
)
from floridafarm.water_thermal_nutrient_ledger import (  # noqa: E402
    CANONICAL_DEEP_SPACE_LEDGER_INDEX,
    COUNTERFACTUAL_SCENARIO_ORDER,
    DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH,
    DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH,
    DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
    DEFAULT_WATER_THERMAL_NUTRIENT_OUT_PATH,
    ENCLOSED_CEA_SITES,
    GENERATED_BY_WATER_THERMAL_LEDGER_DEFAULT,
    PINNED_COMPOUND_STRESS_V5_BYTES,
    PINNED_COMPOUND_STRESS_V5_SHA256,
    PINNED_COUNTERFACTUAL_TASKS_V5_BYTES,
    PINNED_COUNTERFACTUAL_TASKS_V5_SHA256,
    PINNED_DEEP_SPACE_LEDGERS_V2_BYTES,
    PINNED_DEEP_SPACE_LEDGERS_V2_SHA256,
    PINNED_ENERGY_THERMAL_OVERLAY_V5_BYTES,
    PINNED_ENERGY_THERMAL_OVERLAY_V5_SHA256,
    PINNED_HUB_ALLOCATION_V5_BYTES,
    PINNED_HUB_ALLOCATION_V5_SHA256,
    PINNED_HUB_COMMIT_V5,
    PINNED_HUB_COMMIT_V5_FULL,
    PINNED_OPERATIONS_V5_BYTES,
    PINNED_OPERATIONS_V5_SHA256,
    PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256,
    REGIME_DEEP_SPACE_CAPILLARY,
    REGIME_ENCLOSED_CEA,
    REGIME_FLORIDA_OPEN_AIR,
    UNCREWED_SITE_ID,
    WATER_THERMAL_NUTRIENT_SCHEMA,
    build_water_thermal_nutrient_ledger,
    emit_water_thermal_nutrient_ledger,
    validate_water_thermal_nutrient_ledger,
)

LEDGER_FILE = DEFAULT_WATER_THERMAL_NUTRIENT_OUT_PATH
LEDGER_DOC = ROOT / "docs/settlement-005-water-thermal-nutrient-ledger.md"
SETTLEMENT_V5_DOC = ROOT / "docs/settlement-005.md"

PINNED_LEDGER_BYTES = 164093
PINNED_LEDGER_SHA256 = (
    "3d9439b9505ee0639a8452c335d511c34f583f31bd91e302613d02fb2db7b8b9"
)

# Frozen guardrailed settlement-004 code/artifact pins.
PINNED_V4_SCENARIO_SHA256 = (
    "a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b"
)
PINNED_V4_CONTRIBUTION_SHA256 = (
    "09a2f2b879e87cedd5280d57451bf8c410a89475a9ce99368a342aec5843b872"
)
PINNED_V4_CEA_COMP_SHA256 = (
    "711eaa7d8f9ab4cd053a33ceb04ec93176102f8d0a70a29ac608cbdd2ef28ccb"
)
PINNED_V4_MODULE_SHA256 = (
    "5eefb845151ea635038cdd190bc0ab18e043d0c7b9d1397aad1021c399b0ce8d"
)
PINNED_V4_CONTRACT_SHA256 = (
    "79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47"
)
PINNED_V4_CEA_MOD_SHA256 = (
    "2dbe197b618cfeca3cb80b7a4d19c4fff8bfdb29c1e123eaba2bfdfb9a5a117e"
)


class WaterThermalNutrientLedgerTests(unittest.TestCase):
    """Pin vendored Phase 3 CSVs, emitted ledger JSON, 3 regimes, and exact CSV farm absorption."""

    def test_vendored_phase3_csv_bytes_and_sha256_pins(self):
        cf_raw = DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH.read_bytes()
        ov_raw = DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH.read_bytes()

        self.assertEqual(len(cf_raw), PINNED_COUNTERFACTUAL_TASKS_V5_BYTES)
        self.assertEqual(sha256_bytes(cf_raw), PINNED_COUNTERFACTUAL_TASKS_V5_SHA256)

        self.assertEqual(len(ov_raw), PINNED_ENERGY_THERMAL_OVERLAY_V5_BYTES)
        self.assertEqual(sha256_bytes(ov_raw), PINNED_ENERGY_THERMAL_OVERLAY_V5_SHA256)

    def test_reemit_byte_equality_and_sha256_pin_offline(self):
        raw = LEDGER_FILE.read_bytes()
        self.assertEqual(len(raw), PINNED_LEDGER_BYTES)
        self.assertEqual(sha256_bytes(raw), PINNED_LEDGER_SHA256)
        self.assertNotIn(b"\r\n", raw)
        self.assertTrue(raw.endswith(b"\n"))

        rebuilt = build_water_thermal_nutrient_ledger(
            scenario_path=DEFAULT_SCENARIO_V5_PATH,
            expected_scenario_sha256=PINNED_SCENARIO_V5_SHA256,
            counterfactual_tasks_path=DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH,
            expected_counterfactual_tasks_sha256=PINNED_COUNTERFACTUAL_TASKS_V5_SHA256,
            energy_thermal_overlay_path=DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH,
            expected_energy_thermal_overlay_sha256=PINNED_ENERGY_THERMAL_OVERLAY_V5_SHA256,
            compound_stress_path=DEFAULT_COMPOUND_STRESS_OUT_PATH,
            expected_compound_stress_sha256=PINNED_COMPOUND_STRESS_V5_SHA256,
            operations_contribution_path=DEFAULT_OPERATIONS_V5_OUT_PATH,
            expected_operations_contribution_sha256=PINNED_OPERATIONS_V5_SHA256,
            indoor_config_path=DEFAULT_INDOOR_CONFIG_PATH,
            expected_indoor_config_sha256=PINNED_INDOOR_STORM_SHA256,
            farm_tasks_path=DEFAULT_FARM_TASKS_PATH,
            expected_farm_tasks_sha256=PINNED_FARM_TASKS_SHA256,
            settlement_v2_contribution_path=DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
            expected_settlement_v2_contribution_sha256=PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256,
        )
        self.assertEqual(canonical_json_bytes(rebuilt), raw)

    def test_regime_1_florida_water_microgrid_and_nutrient_deficit_alert(self):
        scenario, scenario_sha = load_scenario(DEFAULT_SCENARIO_V5_PATH)
        doc = json.loads(LEDGER_FILE.read_text(encoding="utf-8"))
        self.assertEqual(validate_water_thermal_nutrient_ledger(doc, scenario, scenario_sha), [])

        # Top-level non-readiness boundary flags.
        self.assertEqual(doc["schema"], WATER_THERMAL_NUTRIENT_SCHEMA)
        self.assertEqual(doc["scenario_id"], PINNED_SCENARIO_V5_ID)
        self.assertEqual(doc["scenario_sha256"], PINNED_SCENARIO_V5_SHA256)
        self.assertEqual(doc["generated_by"], GENERATED_BY_WATER_THERMAL_LEDGER_DEFAULT)
        self.assertIs(doc["synthetic"], True)
        self.assertIs(doc["simulation_only"], True)
        self.assertEqual(doc["readiness"], "R0")
        self.assertIs(doc["agronomic_ready"], False)
        self.assertIs(doc["physical_flight_ready"], False)
        self.assertIs(doc["habitability_assessed"], False)
        self.assertIs(doc["physical_operation_authorized"], False)
        self.assertIs(doc["sterile_fluid_path"], False)
        self.assertIs(doc["nutrient_dosing_recommendation_allowed"], False)
        self.assertEqual(doc["sustainability"], "not_assessed")
        self.assertEqual(doc["gates_status"], "BG-001..015 UNRESOLVED")
        self.assertEqual(doc["provenance"]["hub_commit"], PINNED_HUB_COMMIT_V5)
        self.assertEqual(doc["provenance"]["hub_commit_full"], PINNED_HUB_COMMIT_V5_FULL)
        self.assertIs(doc["provenance"]["offline_vendored_inputs_only"], True)

        # Regime 1: Florida water model + storm shortfalls.
        fl = doc["regimes"][REGIME_FLORIDA_OPEN_AIR]
        self.assertEqual(fl["site_ids"], [FLORIDA_SITE_ID])
        wm = fl["water_model"]
        self.assertEqual(wm["tank_capacity_l"], "1200")
        self.assertEqual(wm["reserve_l"], "40")
        self.assertEqual(wm["withdrawal_l_per_hour"], "24")
        self.assertEqual(wm["pump_skid_recovery_l_per_hour"], "18")
        self.assertEqual(wm["nominal_makeup_l_per_hour"], "6")

        profs = wm["seasonal_and_outage_water_profiles"]
        self.assertEqual(profs["baseline"]["power_coupled_water_shortfall_l"], "7.85")
        self.assertEqual(profs["wet_season"]["power_coupled_water_shortfall_l"], "14.756522")
        self.assertEqual(profs["dry_4h_storm_1500_1900"]["power_coupled_water_shortfall_l"], "3.556757")
        self.assertEqual(profs["dry_season_nominal"]["power_coupled_water_shortfall_l"], "0")
        self.assertEqual(profs["dry_2h_contingency_1500_1700"]["power_coupled_water_shortfall_l"], "0")

        storm_cmp = wm["compound_microgrid_storm_water_comparison"]
        self.assertEqual(storm_cmp["baseline_4h_storm"]["bio_continuous_24h_shortfall_l"], "8.317049")
        self.assertEqual(storm_cmp["baseline_4h_storm"]["bio_continuous_24h_incremental_shortfall_l"], "0.467049")
        self.assertEqual(storm_cmp["wet_season_4h_storm"]["bio_continuous_24h_shortfall_l"], "15.104838")
        self.assertEqual(storm_cmp["wet_season_4h_storm"]["bio_continuous_24h_incremental_shortfall_l"], "0.348316")
        self.assertEqual(storm_cmp["dry_4h_storm_1500_1900"]["bio_continuous_24h_shortfall_l"], "4.106263")
        self.assertEqual(storm_cmp["dry_4h_storm_1500_1900"]["bio_continuous_24h_incremental_shortfall_l"], "0.549507")
        self.assertEqual(storm_cmp["wet_season_4h_storm"]["midday_deferrable_incremental_shortfall_l"], "0")

        # Regime 1: Nutrient salt A OK, Nutrient salt B BELOW_RESERVE DEFICIT ALERT.
        nut = fl["nutrient_inventory_audit"]
        self.assertIs(nut["metadata_only_no_dosing_recipe"], True)
        self.assertEqual(nut["item_count"], 2)
        self.assertEqual(nut["deficit_alert_count"], 1)
        self.assertIs(nut["deficit_alert_active"], True)
        by_name = {i["name"]: i for i in nut["items"]}
        salt_a = by_name["Nutrient salt A (synthetic inventory label)"]
        salt_b = by_name["Nutrient salt B (synthetic inventory label)"]
        self.assertEqual(salt_a["stock_amount"], "30")
        self.assertEqual(salt_a["reserve_amount"], "12")
        self.assertEqual(salt_a["stock_minus_reserve"], "18")
        self.assertEqual(salt_a["reserve_status"], "AT_OR_ABOVE_RESERVE")
        self.assertIs(salt_a["deficit_alert"], False)
        self.assertEqual(salt_b["stock_amount"], "9")
        self.assertEqual(salt_b["reserve_amount"], "12")
        self.assertEqual(salt_b["stock_minus_reserve"], "-3")
        self.assertEqual(salt_b["deficit_to_reserve"], "3")
        self.assertEqual(salt_b["reserve_status"], "BELOW_RESERVE")
        self.assertIs(salt_b["deficit_alert"], True)

        # Regime 1: Microgrid coupling pinned to compound-microgrid-stress.json.
        tm = fl["thermal_and_microgrid_coupling"]
        self.assertEqual(tm["compound_microgrid_stress_sha256"], PINNED_COMPOUND_STRESS_V5_SHA256)
        self.assertEqual(tm["compound_midday_base_kwh_per_day"], "31.351548")
        self.assertEqual(tm["compound_midday_plus1_pocket_pal_kwh_per_day"], "43.351548")
        self.assertEqual(tm["pocket_pal_charging"]["targeted_vs_full_capacity_savings_kwh_per_week"], "84")
        self.assertEqual(tm["pocket_pal_charging"]["targeted_vs_full_allocated_savings_kwh_per_week"], "34.5")

    def test_regime_2_six_enclosed_cea_habitats_coupled_to_overlay_csv(self):
        doc = json.loads(LEDGER_FILE.read_text(encoding="utf-8"))
        cea = doc["regimes"][REGIME_ENCLOSED_CEA]
        self.assertEqual(cea["site_ids"], list(ENCLOSED_CEA_SITES))
        self.assertEqual(cea["site_count"], 6)

        rng = cea["range_summary"]
        self.assertEqual(rng["water_makeup_min_l_per_day"], "41.9625")
        self.assertEqual(rng["water_makeup_max_l_per_day"], "167.85")
        self.assertEqual(rng["farm_led_electricity_min_kwh_per_day"], "196.4")
        self.assertEqual(rng["farm_led_electricity_max_kwh_per_day"], "811.933333")
        self.assertEqual(rng["reference_food_min_kcal_per_day"], "2854.323288")
        self.assertEqual(rng["reference_food_max_kcal_per_day"], "12263.293151")

        # Independently verify against vendored energy-thermal-overlay.csv.
        with DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH.open("r", encoding="utf-8", newline="") as fh:
            ov_by_site = {r["site_id"]: r for r in csv.DictReader(fh)}

        for site in cea["sites"]:
            sid = site["site_id"]
            ov_csv = ov_by_site[sid]
            ov_doc = site["energy_thermal_overlay"]
            self.assertEqual(
                ov_doc["adjusted_14_repo_elec_demand_kwh_per_day"],
                ov_csv["adjusted_14_repo_elec_demand_kwh_d"],
            )
            self.assertEqual(
                ov_doc["adjusted_14_repo_elec_net_kwh_per_day"],
                ov_csv["adjusted_14_repo_elec_net_kwh_d"],
            )
            self.assertEqual(
                ov_doc["pruned_retired_elec_demand_kwh_per_day"],
                ov_csv["pruned_retired_elec_demand_kwh_d"],
            )

    def test_regime_3_deep_space_ledgers_1_2_4_numbering_and_14_repo_physics(self):
        doc = json.loads(LEDGER_FILE.read_text(encoding="utf-8"))
        ds = doc["regimes"][REGIME_DEEP_SPACE_CAPILLARY]
        self.assertEqual(ds["site_ids"], [DEEP_SPACE_SITE_ID])
        self.assertEqual(ds["tier"], "comparative_transit_ledger")
        self.assertIs(ds["physical_flight_ready"], False)
        self.assertIs(ds["habitability_assessed"], False)

        # CRITICAL LEDGER NUMBERING VERIFICATION (1..5 verbatim, never confuse Ledger 2 and Ledger 5).
        idx = ds["frozen_ledgers_source"]["canonical_ledger_index"]
        self.assertEqual(idx, CANONICAL_DEEP_SPACE_LEDGER_INDEX)
        self.assertEqual(idx["ledger_1"], "deep_space_radiator_sink")
        self.assertEqual(idx["ledger_2"], "zero_local_isru_collection")
        self.assertEqual(idx["ledger_3"], "tanked_propellant_and_consumable_resupply_mass")
        self.assertEqual(idx["ledger_4"], "microgravity_fluid_and_ventilation_separation")
        self.assertEqual(idx["ledger_5"], "radiation_shielding_and_dose_budget")

        l1 = ds["ledger_1_deep_space_radiator_sink"]
        l2 = ds["ledger_2_zero_local_isru_collection"]
        l4 = ds["ledger_4_microgravity_fluid_and_ventilation_separation"]

        self.assertEqual(l1["ledger_number"], 1)
        self.assertEqual(l1["ledger_id"], "deep_space_radiator_sink")
        self.assertEqual(l2["ledger_number"], 2)
        self.assertEqual(l2["ledger_id"], "zero_local_isru_collection")
        self.assertEqual(l4["ledger_number"], 4)
        self.assertEqual(l4["ledger_id"], "microgravity_fluid_and_ventilation_separation")

        # Ledger 4 exact 14-repo vs 20-repo values.
        cap = l4["capillary_hydroponics"]
        self.assertEqual(cap["net_crop_water_makeup_l_per_day"], "41.9625")
        self.assertEqual(cap["recirculation_flow_l_per_day"], "839.25")
        self.assertEqual(cap["hydroponic_delivery_power_kw"], "0.12111")
        self.assertEqual(cap["hydroponic_delivery_power_kw_display"], "0.121110 kW")

        sep = l4["rotary_two_phase_separator"]
        self.assertEqual(sep["active_14_repo_throughput_l_per_day"], "185.9625")
        self.assertEqual(sep["frozen_v2_20_repo_throughput_l_per_day"], "186.4817")
        self.assertEqual(sep["active_14_repo_energy_kwh_per_day"], "28.3155")
        self.assertEqual(sep["active_14_repo_power_kw"], "1.179812")
        self.assertEqual(sep["frozen_v2_20_repo_energy_kwh_per_day"], "28.377804")
        self.assertEqual(sep["frozen_v2_20_repo_power_kw"], "1.182408")

        comb = l4["combined_ledger_4_overhead"]
        self.assertEqual(comb["active_14_repo_kw"], "3.006903")
        self.assertEqual(comb["active_14_repo_kwh_per_day"], "72.165663")
        self.assertEqual(comb["frozen_v2_20_repo_kw"], "3.009499")
        self.assertEqual(comb["frozen_v2_20_repo_kwh_per_day"], "72.227967")
        self.assertEqual(comb["delta_14_vs_20_repo_kw"], "-0.002596")

        # Ledger 2 exact water share & 75% H2O vs 50% O2 reserve endurance.
        wt = l2["water_throughput_l_per_day"]
        self.assertIs(l2["zero_local_isru"], True)
        self.assertEqual(l2["local_water_l_per_hour"], "0")
        self.assertEqual(l2["local_o2_kg_per_hour"], "0")
        self.assertEqual(l2["local_regolith_kg_per_hour"], "0")
        self.assertEqual(wt["active_14_repo_total"], "185.9625")
        self.assertEqual(wt["frozen_v2_20_repo_total"], "186.4817")
        self.assertEqual(wt["crop_share_14_repo_pct_4dp_display"], "22.5650%")
        self.assertEqual(wt["crop_share_20_repo_pct_4dp_display"], "22.5022%")

        nom = l2["nominal_partial_closure_summary"]
        self.assertEqual(nom["water_reserve_days_14_repo"], "258.116556")
        self.assertEqual(nom["water_reserve_days_20_repo"], "257.397911")
        self.assertEqual(nom["o2_reserve_days"], "238.095238")
        self.assertEqual(nom["limiting_consumable"], "oxygen")
        self.assertEqual(nom["transit_endurance_bound_days"], "238.095238")

        # Ledger 1 exact Stefan-Boltzmann radiator numbers & margins vs energy-thermal-overlay.csv.
        self.assertEqual(l1["nominal_radiator_area_m2"], "50")
        self.assertEqual(l1["heat_loads_kw"]["primary_without_l4_active_14_repo"], "15.360326")
        self.assertEqual(l1["heat_loads_kw"]["augmented_with_l4_active_14_repo"], "18.367228")
        sinks = {r["sink_temperature_k"]: r for r in l1["sink_temperature_sensitivity"]}
        self.assertEqual(sinks["50"]["augmented_with_l4_overhead"]["active_14_repo_required_area_m2"], "53.926833")
        self.assertEqual(sinks["50"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"], "-1.337461")
        self.assertEqual(sinks["200"]["augmented_with_l4_overhead"]["active_14_repo_required_area_m2"], "69.630994")
        self.assertEqual(sinks["200"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"], "-5.178254")
        self.assertEqual(sinks["240"]["augmented_with_l4_overhead"]["active_14_repo_required_area_m2"], "101.483921")
        self.assertEqual(sinks["240"]["augmented_with_l4_overhead"]["active_14_repo_nominal_margin_kw"], "-9.317899")

        # Negative check: zero_local_isru_collection must NEVER be called Ledger 5 anywhere.
        bad_pattern = re.compile(r"ledger[\s_-]*5[^.\n]{0,80}zero_local_isru|zero_local_isru[^.\n]{0,80}ledger[\s_-]*5", re.I)
        for p in (
            LEDGER_FILE,
            LEDGER_DOC,
            ROOT / "src/floridafarm/water_thermal_nutrient_ledger.py",
        ):
            self.assertIsNone(
                bad_pattern.search(p.read_text(encoding="utf-8")),
                f"Ledger 2/5 confusion detected in {p.name}",
            )

    def test_exact_per_task_farm_automation_absorption_matches_csv_independently(self):
        doc = json.loads(LEDGER_FILE.read_text(encoding="utf-8"))
        fa = doc["farm_automation_absorption"]

        # Independently parse vendored counterfactual-task-assignments.csv.
        with DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH.open("r", encoding="utf-8", newline="") as fh:
            all_rows = list(csv.DictReader(fh))

        self.assertEqual(len(all_rows), 1080)
        self.assertEqual(fa["total_csv_rows_parsed"], 1080)
        self.assertEqual(fa["scenario_row_count_per_scenario"], 270)
        self.assertEqual(fa["farm_task_unit_count_per_scenario"], 23)
        self.assertEqual(fa["farm_csv_rows_extracted_total"], 92)

        for sc in COUNTERFACTUAL_SCENARIO_ORDER:
            sc_farm = [
                r for r in all_rows
                if r["scenario_name"] == sc and r["repo"] == REPO_NAME
            ]
            self.assertEqual(len(sc_farm), 23)
            dem = sum((Decimal(r["demand_hours"]) for r in sc_farm), Decimal("0"))
            auto = sum((Decimal(r["automated_hours"]) for r in sc_farm), Decimal("0"))
            crew = sum((Decimal(r["crew_hours"]) for r in sc_farm), Decimal("0"))
            unalloc = sum((Decimal(r["unallocated_hours"]) for r in sc_farm), Decimal("0"))
            self.assertEqual(dem, Decimal("116"))
            self.assertEqual(unalloc, Decimal("0"))

            p_sc = fa["portfolio_scenarios"][sc]
            self.assertEqual(p_sc["farm_demand_hours_per_week"], fmt_decimal(dem))
            self.assertEqual(p_sc["farm_automated_hours_per_week"], fmt_decimal(auto))
            self.assertEqual(p_sc["farm_crew_hours_per_week"], fmt_decimal(crew))
            self.assertEqual(p_sc["farm_unallocated_hours_per_week"], "0")

        # Exact verified scenario numbers:
        ps = fa["portfolio_scenarios"]
        self.assertEqual(ps["baseline_r0"]["farm_automated_hours_per_week"], "25")
        self.assertEqual(ps["baseline_r0"]["farm_crew_hours_per_week"], "91")
        self.assertEqual(ps["post_cap_inc_same_fleet"]["farm_automated_hours_per_week"], "104.680007")
        self.assertEqual(ps["post_cap_inc_same_fleet"]["farm_crew_hours_per_week"], "11.319993")
        self.assertEqual(ps["post_cap_inc_same_fleet"]["farm_crew_hours_freed_vs_baseline"], "79.680007")

        # Exact same_fleet farm overflow = moon 5.794997 + mars 2.524996 + orbital 3 = 11.319993.
        ov = fa["same_fleet_exact_farm_overflow"]
        self.assertEqual(ov["total_overflow_hours_per_week"], "11.319993")
        self.assertEqual(ov["overflow_site_count"], 3)
        self.assertEqual(ov["overflow_task_count"], 3)
        self.assertEqual(
            ov["overflow_by_site"],
            {
                "moon-subsurface": "5.794997",
                "mars-subsurface": "2.524996",
                "orbital-station": "3",
            },
        )
        self.assertIs(ov["all_irrigation_tasks_absorbed_in_same_fleet"], True)

        # BOTH targeted_fleet_relief and full_fleet_relief achieve exact 100% (91/91) farm crew absorption!
        for relief_sc in ("post_cap_inc_targeted_fleet_relief", "post_cap_inc_full_fleet_relief"):
            self.assertEqual(ps[relief_sc]["farm_automated_hours_per_week"], "116")
            self.assertEqual(ps[relief_sc]["farm_crew_hours_per_week"], "0")
            self.assertEqual(ps[relief_sc]["farm_crew_hours_freed_vs_baseline"], "91")
            self.assertEqual(ps[relief_sc]["farm_crew_absorption_pct"], "100")

        proof = fa["targeted_vs_full_fleet_relief_farm_proof"]
        self.assertIs(proof["both_achieve_100_pct_farm_absorption"], True)
        self.assertEqual(proof["additional_farm_crew_freed_by_full_vs_targeted_hours"], "0")
        self.assertEqual(proof["portfolio_pocket_pal_capacity_savings_kwh_per_week"], "378")
        self.assertEqual(proof["portfolio_pocket_pal_allocated_savings_kwh_per_week"], "96")

        # Uncrewed satellite-platform explicitly tracked with 0 farm tasks.
        self.assertEqual(doc["regimes"]["uncrewed_reference_site"]["site_id"], UNCREWED_SITE_ID)
        self.assertEqual(doc["regimes"]["uncrewed_reference_site"]["farm_task_unit_count"], 0)

    def test_frozen_guardrailed_files_untouched_and_zero_host_paths(self):
        # Verify every guardrailed file remains byte-exact untouched.
        for path, expected_sha in (
            (DEFAULT_SCENARIO_V5_PATH, PINNED_SCENARIO_V5_SHA256),
            (DEFAULT_CONTRACT_V5_PATH, PINNED_CONTRACT_V5_SHA256),
            (DEFAULT_OPERATIONS_V5_OUT_PATH, PINNED_OPERATIONS_V5_SHA256),
            (DEFAULT_COMPOUND_STRESS_OUT_PATH, PINNED_COMPOUND_STRESS_V5_SHA256),
            (DEFAULT_INDOOR_CONFIG_PATH, PINNED_INDOOR_STORM_SHA256),
            (ROOT / "examples/settlement-004/scenario.json", PINNED_V4_SCENARIO_SHA256),
            (ROOT / "examples/settlement-004/operations-contribution.json", PINNED_V4_CONTRIBUTION_SHA256),
            (ROOT / "examples/settlement-004/deep-space-cea-comparison.json", PINNED_V4_CEA_COMP_SHA256),
            (ROOT / "src/floridafarm/settlement_004.py", PINNED_V4_MODULE_SHA256),
            (ROOT / "src/floridafarm/settlement_004_contract.py", PINNED_V4_CONTRACT_SHA256),
            (ROOT / "src/floridafarm/deep_space_cea_comparison.py", PINNED_V4_CEA_MOD_SHA256),
        ):
            self.assertEqual(sha256_bytes(path.read_bytes()), expected_sha, f"drift in {path}")

        self.assertEqual(len(DEFAULT_SCENARIO_V5_PATH.read_bytes()), PINNED_SCENARIO_V5_BYTES)
        self.assertEqual(len(DEFAULT_CONTRACT_V5_PATH.read_bytes()), PINNED_CONTRACT_V5_BYTES)
        self.assertEqual(len(DEFAULT_OPERATIONS_V5_OUT_PATH.read_bytes()), PINNED_OPERATIONS_V5_BYTES)
        self.assertEqual(len(DEFAULT_COMPOUND_STRESS_OUT_PATH.read_bytes()), PINNED_COMPOUND_STRESS_V5_BYTES)
        self.assertEqual(len(DEFAULT_INDOOR_CONFIG_PATH.read_bytes()), PINNED_INDOOR_STORM_BYTES)

        # Zero host workspace paths across all Phase 4.3 committed files.
        forbidden = "/" + "workspace" + "/"
        for fpath in (
            ROOT / "src/floridafarm/water_thermal_nutrient_ledger.py",
            LEDGER_FILE,
            LEDGER_DOC,
            SETTLEMENT_V5_DOC,
            DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH,
            DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH,
            ROOT / "tests/test_water_thermal_nutrient_ledger.py",
        ):
            self.assertNotIn(forbidden, fpath.read_text(encoding="utf-8"), f"host path leaked in {fpath.name}")

        # Documentation records all pinned SHA-256 digests and key numbers.
        doc_text = LEDGER_DOC.read_text(encoding="utf-8")
        for digest in (
            PINNED_COUNTERFACTUAL_TASKS_V5_SHA256,
            PINNED_ENERGY_THERMAL_OVERLAY_V5_SHA256,
            PINNED_LEDGER_SHA256,
            PINNED_COMPOUND_STRESS_V5_SHA256,
            PINNED_OPERATIONS_V5_SHA256,
            PINNED_DEEP_SPACE_LEDGERS_V2_SHA256,
            PINNED_HUB_ALLOCATION_V5_SHA256,
        ):
            self.assertIn(digest, doc_text)
        for token in (
            "emit-water-thermal-nutrient-ledger",
            "Nutrient salt B",
            "DEFICIT ALERT",
            "7.85",
            "14.756522",
            "3.556757",
            "deep_space_radiator_sink",
            "zero_local_isru_collection",
            "microgravity_fluid_and_ventilation_separation",
            "radiation_shielding_and_dose_budget",
            "3.006903",
            "53.926833",
            "69.630994",
            "258.116556",
            "238.095238",
            "11.319993",
            "5.794997",
            "2.524996",
            "post_cap_inc_targeted_fleet_relief",
            "post_cap_inc_full_fleet_relief",
            "agronomic_ready",
            "BG-001..015",
            "not_assessed",
        ):
            self.assertIn(token, doc_text)
        self.assertIn(PINNED_LEDGER_SHA256, SETTLEMENT_V5_DOC.read_text(encoding="utf-8"))


class WaterThermalNutrientLedgerCliAndFailClosedTests(unittest.TestCase):
    """Verify CLI subcommand, fail-closed SHA-256 and path guards, and tamper rejection."""

    def test_cli_emit_writes_exact_bytes_and_enforces_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_path = root / "water-thermal-nutrient-ledger.json"

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = main(
                    [
                        "emit-water-thermal-nutrient-ledger",
                        "--expect-scenario-sha256",
                        PINNED_SCENARIO_V5_SHA256,
                        "--expect-counterfactual-tasks-sha256",
                        PINNED_COUNTERFACTUAL_TASKS_V5_SHA256,
                        "--expect-energy-thermal-overlay-sha256",
                        PINNED_ENERGY_THERMAL_OVERLAY_V5_SHA256,
                        "--expect-compound-stress-sha256",
                        PINNED_COMPOUND_STRESS_V5_SHA256,
                        "--expect-operations-contribution-sha256",
                        PINNED_OPERATIONS_V5_SHA256,
                        "--expect-indoor-config-sha256",
                        PINNED_INDOOR_STORM_SHA256,
                        "--expect-farm-tasks-sha256",
                        PINNED_FARM_TASKS_SHA256,
                        "--expect-settlement-v2-contribution-sha256",
                        PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256,
                        "--out",
                        str(out_path),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertEqual(out_path.read_bytes(), LEDGER_FILE.read_bytes())
            self.assertIn(PINNED_LEDGER_SHA256, stdout.getvalue())

            # Bad SHA-256 fails closed.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
                main(
                    [
                        "emit-water-thermal-nutrient-ledger",
                        "--expect-energy-thermal-overlay-sha256",
                        "0" * 64,
                        "--out",
                        str(root / "bad.json"),
                    ]
                )
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("SHA-256", stderr.getvalue())

            # Output colliding with input fails closed.
            with self.assertRaisesRegex(ContractError, "distinct"):
                emit_water_thermal_nutrient_ledger(DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH)

            # Symlink output path fails closed.
            link_target = root / "link.json"
            os.symlink(root / "real.json", link_target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                emit_water_thermal_nutrient_ledger(link_target)

    def test_validator_rejects_tampered_ledgers_and_boundary_flags(self):
        scenario, scenario_sha = load_scenario(DEFAULT_SCENARIO_V5_PATH)
        base = json.loads(LEDGER_FILE.read_text(encoding="utf-8"))

        bad_agro = copy.deepcopy(base)
        bad_agro["agronomic_ready"] = True
        self.assertTrue(validate_water_thermal_nutrient_ledger(bad_agro, scenario, scenario_sha))

        bad_flight = copy.deepcopy(base)
        bad_flight["physical_flight_ready"] = True
        self.assertTrue(validate_water_thermal_nutrient_ledger(bad_flight, scenario, scenario_sha))

        bad_hab = copy.deepcopy(base)
        bad_hab["habitability_assessed"] = True
        self.assertTrue(validate_water_thermal_nutrient_ledger(bad_hab, scenario, scenario_sha))

        # Swapping Ledger 2 and Ledger 5 must fail validation immediately.
        bad_l25 = copy.deepcopy(base)
        bad_l25["regimes"][REGIME_DEEP_SPACE_CAPILLARY]["ledger_2_zero_local_isru_collection"][
            "ledger_number"
        ] = 5
        self.assertTrue(validate_water_thermal_nutrient_ledger(bad_l25, scenario, scenario_sha))

        # Clearing Florida Nutrient salt B deficit alert must fail validation.
        bad_nut = copy.deepcopy(base)
        bad_nut["regimes"][REGIME_FLORIDA_OPEN_AIR]["nutrient_inventory_audit"][
            "deficit_alert_active"
        ] = False
        self.assertTrue(validate_water_thermal_nutrient_ledger(bad_nut, scenario, scenario_sha))

        # Breaking farm conservation must fail validation.
        bad_farm = copy.deepcopy(base)
        bad_farm["farm_automation_absorption"]["portfolio_scenarios"]["post_cap_inc_same_fleet"][
            "farm_crew_hours_per_week"
        ] = "0"
        self.assertTrue(validate_water_thermal_nutrient_ledger(bad_farm, scenario, scenario_sha))


if __name__ == "__main__":
    unittest.main()
