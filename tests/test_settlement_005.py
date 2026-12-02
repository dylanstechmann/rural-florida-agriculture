"""Tests for settlement-005 compound microgrid stress analysis and operations contribution."""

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
    PINNED_INDOOR_STORM_BYTES,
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
from floridafarm.settlement_005 import (  # noqa: E402
    COMPOUND_STRESS_SCHEMA,
    DEEP_SPACE_SITE_ID,
    DEFAULT_COMPOUND_STRESS_OUT_PATH,
    DEFAULT_CONTRACT_V5_PATH,
    DEFAULT_OPERATIONS_V5_OUT_PATH,
    DEFAULT_SCENARIO_V5_PATH,
    DEFAULT_SOLAR_COUPLING_V4_PATH,
    GENERATED_BY_COMPOUND_STRESS_DEFAULT,
    GENERATED_BY_V5_DEFAULT,
    PINNED_CALENDAR_V3_BYTES,
    PINNED_CALENDAR_V3_SHA256,
    PINNED_CONTRACT_V5_BYTES,
    PINNED_CONTRACT_V5_SHA256,
    PINNED_SCENARIO_V5_BYTES,
    PINNED_SCENARIO_V5_ID,
    PINNED_SCENARIO_V5_SHA256,
    PINNED_SOLAR_COUPLING_V4_BYTES,
    PINNED_SOLAR_COUPLING_V4_SHA256,
    SCENARIO_CASE_IDS,
    build_compound_microgrid_stress,
    build_settlement_005_contribution,
    emit_compound_microgrid_stress,
    emit_settlement_005,
    validate_compound_microgrid_stress,
)
from floridafarm.settlement_005_contract import (  # noqa: E402
    BIO_LAB_REPOS,
    CONTRIBUTION_SCHEMA,
    ContractError,
    RETIRED_REPOS,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    sha256_bytes,
    validate_contribution,
)
from floridafarm.settlement_multisite import (  # noqa: E402
    PINNED_SCENARIO_V2_SHA256,
)

SCENARIO_V5_FILE = DEFAULT_SCENARIO_V5_PATH
CONTRACT_V5_FILE = DEFAULT_CONTRACT_V5_PATH
STRESS_V5_FILE = DEFAULT_COMPOUND_STRESS_OUT_PATH
CONTRIBUTION_V5_FILE = DEFAULT_OPERATIONS_V5_OUT_PATH
CONTRIBUTION_V4_FILE = ROOT / "examples/settlement-004/operations-contribution.json"
SCENARIO_V4_FILE = ROOT / "examples/settlement-004/scenario.json"
FARM_TASKS_V3_FILE = ROOT / "examples/settlement-003/farm-operations-tasks.json"
CONTRIBUTION_V3_FILE = ROOT / "examples/settlement-003/operations-contribution.json"
CALENDAR_V3_FILE = ROOT / "examples/settlement-003/weekly-operations-calendar.json"
SETTLEMENT_V5_DOC = ROOT / "docs/settlement-005.md"

PINNED_COMPOUND_STRESS_BYTES = 149502
PINNED_COMPOUND_STRESS_SHA256 = (
    "d69176e38d130ba19ab471aab9ef6f7d63071cc8c20578ebcc9793aca774a20e"
)
PINNED_CONTRIBUTION_V5_BYTES = 16976
PINNED_CONTRIBUTION_V5_SHA256 = (
    "032c50116d76e069f15b0a974bb35e1a61264dfd68e00207175c9df17e409e35"
)

# Frozen prior-wave pins (must remain untouched).
PINNED_V1_CONTRIBUTION_SHA256 = (
    "d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c"
)
PINNED_V2_CONTRIBUTION_SHA256 = (
    "7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08"
)
PINNED_V4_SCENARIO_SHA256 = (
    "a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b"
)
PINNED_V4_CONTRIBUTION_SHA256 = (
    "09a2f2b879e87cedd5280d57451bf8c410a89475a9ce99368a342aec5843b872"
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


class Settlement005PinsAndPhysicsTests(unittest.TestCase):
    """Pin vendored settlement-005 inputs, emitted outputs, compound microgrid physics, and contract checks."""

    def test_vendored_scenario_and_contract_sha256_pins(self):
        scen_raw = SCENARIO_V5_FILE.read_bytes()
        self.assertEqual(len(scen_raw), PINNED_SCENARIO_V5_BYTES)
        self.assertEqual(sha256_bytes(scen_raw), PINNED_SCENARIO_V5_SHA256)

        scenario, digest = load_scenario(SCENARIO_V5_FILE)
        self.assertEqual(digest, PINNED_SCENARIO_V5_SHA256)
        self.assertEqual(scenario["scenario_id"], PINNED_SCENARIO_V5_ID)
        self.assertEqual(scenario["schema"], "settlement-operations-scenario/3")
        self.assertEqual(len(scenario["contributing_repos"]), 14)
        self.assertEqual(len(scenario["retired_repos"]), 6)
        site_tiers = {s["site_id"]: s["tier"] for s in scenario["sites"]}
        self.assertEqual(site_tiers[FLORIDA_SITE_ID], "terrestrial_field_site")
        self.assertEqual(site_tiers[DEEP_SPACE_SITE_ID], "comparative_transit_ledger")

        contract_raw = CONTRACT_V5_FILE.read_bytes()
        self.assertEqual(len(contract_raw), PINNED_CONTRACT_V5_BYTES)
        self.assertEqual(sha256_bytes(contract_raw), PINNED_CONTRACT_V5_SHA256)

    def test_reemit_byte_equality_and_sha256_pins_for_both_json_files(self):
        stress_raw = STRESS_V5_FILE.read_bytes()
        contrib_raw = CONTRIBUTION_V5_FILE.read_bytes()

        self.assertEqual(len(stress_raw), PINNED_COMPOUND_STRESS_BYTES)
        self.assertEqual(sha256_bytes(stress_raw), PINNED_COMPOUND_STRESS_SHA256)
        self.assertNotIn(b"\r\n", stress_raw)
        self.assertTrue(stress_raw.endswith(b"\n"))

        self.assertEqual(len(contrib_raw), PINNED_CONTRIBUTION_V5_BYTES)
        self.assertEqual(sha256_bytes(contrib_raw), PINNED_CONTRIBUTION_V5_SHA256)
        self.assertNotIn(b"\r\n", contrib_raw)
        self.assertTrue(contrib_raw.endswith(b"\n"))

        rebuilt_stress = build_compound_microgrid_stress(
            scenario_path=SCENARIO_V5_FILE,
            expected_scenario_sha256=PINNED_SCENARIO_V5_SHA256,
            calendar_path=CALENDAR_V3_FILE,
            expected_calendar_sha256=PINNED_CALENDAR_V3_SHA256,
            indoor_config_path=DEFAULT_INDOOR_CONFIG_PATH,
            expected_indoor_config_sha256=PINNED_INDOOR_STORM_SHA256,
            solar_coupling_v4_path=DEFAULT_SOLAR_COUPLING_V4_PATH,
            expected_solar_coupling_v4_sha256=PINNED_SOLAR_COUPLING_V4_SHA256,
        )
        self.assertEqual(canonical_json_bytes(rebuilt_stress), stress_raw)

        rebuilt_contrib = build_settlement_005_contribution(
            scenario_path=SCENARIO_V5_FILE,
            expected_scenario_sha256=PINNED_SCENARIO_V5_SHA256,
            farm_tasks_path=FARM_TASKS_V3_FILE,
            expected_farm_tasks_sha256=PINNED_FARM_TASKS_SHA256,
            repo_root=REPO_ROOT,
        )
        self.assertEqual(canonical_json_bytes(rebuilt_contrib), contrib_raw)

    def test_compound_microgrid_stress_math_reconciliation_and_storm_penalty(self):
        scenario, scenario_sha = load_scenario(SCENARIO_V5_FILE)
        doc = json.loads(STRESS_V5_FILE.read_text(encoding="utf-8"))

        self.assertEqual(
            validate_compound_microgrid_stress(doc, scenario, scenario_sha), []
        )
        self.assertEqual(doc["schema"], COMPOUND_STRESS_SCHEMA)
        self.assertEqual(doc["scenario_id"], PINNED_SCENARIO_V5_ID)
        self.assertEqual(doc["scenario_sha256"], PINNED_SCENARIO_V5_SHA256)
        self.assertEqual(doc["generated_by"], GENERATED_BY_COMPOUND_STRESS_DEFAULT)
        self.assertIs(doc["synthetic"], True)
        self.assertIs(doc["simulation_only"], True)
        self.assertEqual(doc["readiness"], "R0")
        self.assertIs(doc["agronomic_ready"], False)
        self.assertIs(doc["agronomic_claim_allowed"], False)
        self.assertIs(doc["electrical_design_claim_allowed"], False)
        self.assertIs(doc["autonomous_field_equipment_readiness_claimed"], False)
        self.assertIs(doc["physical_operation_authorized"], False)
        self.assertIs(doc["physical_flight_ready"], False)
        self.assertIs(doc["habitability_assessed"], False)
        self.assertEqual(doc["sustainability"], "not_assessed")

        # 5 active campus loads and sole active bio-lab repo.
        cat = doc["campus_load_catalog"]
        self.assertEqual(cat["active_bio_lab_repos"], list(BIO_LAB_REPOS))
        self.assertEqual(len(cat["loads"]), 5)
        totals = cat["compound_totals"]
        self.assertEqual(totals["base_midday_reserved_kwh_per_day"], "31.351548")
        self.assertEqual(totals["plus1_midday_reserved_kwh_per_day"], "43.351548")
        self.assertEqual(totals["base_midday_drone_actual_kwh_per_day"], "30.602277")
        self.assertEqual(totals["plus1_midday_drone_actual_kwh_per_day"], "42.602277")
        self.assertEqual(totals["bioprinting_4h_storm_outage_kwh"], "0.783591")

        # Drone dock reconciliation (1.0/6 reserved vs 0.250729/1.504376 modeled actual = 25.0729%).
        dr = doc["drone_dock_reconciliation"]
        self.assertEqual(dr["reserved_dock_kwh_per_op_day"], "1")
        self.assertEqual(dr["reserved_dock_kwh_per_week"], "6")
        self.assertEqual(dr["modeled_actual_kwh_per_op_day"], "0.250729")
        self.assertEqual(dr["modeled_actual_kwh_per_week"], "1.504376")
        self.assertEqual(dr["utilization_pct"], "25.0729")
        self.assertEqual(dr["unused_reserved_headroom_kwh_per_op_day"], "0.749271")
        self.assertEqual(dr["unused_reserved_headroom_kwh_per_week"], "4.495624")
        wcmp = dr["wet_season_midday_comparison"]
        self.assertEqual(wcmp["base_reserved_wet_share_pct"], "40.1943")
        self.assertEqual(wcmp["base_reserved_wet_headroom_kwh"], "46.648452")
        self.assertEqual(wcmp["plus1_reserved_wet_share_pct"], "55.5789")
        self.assertEqual(wcmp["plus1_reserved_wet_headroom_kwh"], "34.648452")
        self.assertEqual(wcmp["base_modeled_actual_wet_share_pct"], "39.2337")
        self.assertEqual(wcmp["plus1_modeled_actual_wet_share_pct"], "54.6183")

        # Independent replay of unmodified baseline fixture.
        sim_base = simulate_day(load_indoor_scenario(DEFAULT_INDOOR_CONFIG_PATH))
        self.assertEqual(
            Decimal(str(sim_base["energy_summary"]["solar_curtailed_kwh"])),
            Decimal("170.2"),
        )
        self.assertEqual(
            Decimal(str(sim_base["energy_summary"]["shed_critical_kwh"])),
            Decimal("26.5"),
        )

        # Midday deferrable cases: 0 grid import, 0 battery SoC delta, 0 incremental critical shed across all 3 seasons.
        scens = doc["scenarios"]
        for case_id, exp_req, exp_wet_pct, exp_wet_head in (
            ("base_midday_deferrable", "31.351548", "40.1943", "46.648452"),
            ("plus1_pocket_pal_midday_deferrable", "43.351548", "55.5789", "34.648452"),
        ):
            for sid in SEASON_IDS:
                prof = scens[case_id]["profiles"][sid]
                dc = prof["daily_coupling"]
                bi = prof["battery_and_outage_impact"]
                self.assertEqual(dc["compound_load_requested_kwh"], exp_req)
                self.assertEqual(dc["curtailed_solar_absorbed_kwh"], exp_req)
                self.assertEqual(dc["additional_grid_import_for_loads_kwh"], "0")
                self.assertEqual(dc["additional_grid_import_for_battery_recovery_kwh"], "0")
                self.assertEqual(dc["max_battery_soc_delta_kwh"], "0")
                self.assertTrue(dc["zero_grid_import_and_zero_soc_degradation"])
                self.assertEqual(bi["incremental_outage_critical_shed_kwh"], "0")
                self.assertEqual(bi["incremental_water_shortfall_l"], "0")
            wet_dc = scens[case_id]["profiles"]["wet_season"]["daily_coupling"]
            self.assertEqual(wet_dc["compound_share_of_curtailed_solar_pct"], exp_wet_pct)
            self.assertEqual(wet_dc["curtailed_solar_headroom_kwh"], exp_wet_head)

        # Continuous 24h bioprinting-workbench cases: +0.783591 kWh critical shed across all 4h storm outages.
        for case_id in ("base_bio_continuous_24h", "plus1_pocket_pal_bio_continuous_24h"):
            b_bi = scens[case_id]["profiles"]["baseline"]["battery_and_outage_impact"]
            w_bi = scens[case_id]["profiles"]["wet_season"]["battery_and_outage_impact"]
            d_sens = {
                c["case_id"]: c
                for c in scens[case_id]["profiles"]["dry_season"]["outage_sensitivity"]
            }
            self.assertEqual(b_bi["uncoupled_outage_critical_shed_kwh"], "26.5")
            self.assertEqual(b_bi["coupled_outage_critical_shed_kwh"], "27.283591")
            self.assertEqual(b_bi["incremental_outage_critical_shed_kwh"], "0.783591")
            self.assertEqual(w_bi["uncoupled_outage_critical_shed_kwh"], "39.3")
            self.assertEqual(w_bi["coupled_outage_critical_shed_kwh"], "40.083591")
            self.assertEqual(w_bi["incremental_outage_critical_shed_kwh"], "0.783591")
            self.assertEqual(
                d_sens["dry_4h_storm_1500_1900"]["uncoupled_outage_critical_shed_kwh"],
                "20.1",
            )
            self.assertEqual(
                d_sens["dry_4h_storm_1500_1900"]["coupled_outage_critical_shed_kwh"],
                "20.883591",
            )
            self.assertEqual(
                d_sens["dry_4h_storm_1500_1900"]["incremental_outage_critical_shed_kwh"],
                "0.783591",
            )
            self.assertEqual(
                d_sens["dry_2h_contingency_1500_1700"]["max_battery_soc_delta_kwh"],
                "0.435329",
            )
            self.assertEqual(
                scens[case_id]["profiles"]["baseline"]["daily_coupling"][
                    "additional_grid_import_for_loads_kwh"
                ],
                "2.74257",
            )
            self.assertEqual(
                scens[case_id]["profiles"]["wet_season"]["daily_coupling"][
                    "additional_grid_import_for_loads_kwh"
                ],
                "2.938468",
            )
            self.assertEqual(
                scens[case_id]["profiles"]["dry_season"]["daily_coupling"][
                    "additional_grid_import_for_loads_kwh"
                ],
                "3.526161",
            )

        # Per-interval surplus ledger sums match daily totals across every case and season.
        # Midday deferrable cases sum with zero rounding residual (exact 1.175387 kW * 4h);
        # continuous 24h cases (4.701548 / 24 repeating decimal) match within <= 2e-6 across 5-6 rounded rows.
        for case_id in SCENARIO_CASE_IDS:
            for sid in SEASON_IDS:
                dc = scens[case_id]["profiles"][sid]["daily_coupling"]
                ledger = dc["midday_surplus_ledger"]
                s_before = sum(
                    (Decimal(iv["curtailed_before_compound_kwh"]) for iv in ledger),
                    Decimal("0"),
                )
                s_abs = sum(
                    (Decimal(iv["curtailed_solar_absorbed_kwh"]) for iv in ledger),
                    Decimal("0"),
                )
                s_after = sum(
                    (Decimal(iv["curtailed_after_compound_kwh"]) for iv in ledger),
                    Decimal("0"),
                )
                self.assertEqual(fmt_decimal(s_before), dc["curtailed_solar_before_compound_kwh"])
                if "midday_deferrable" in case_id:
                    self.assertEqual(fmt_decimal(s_abs), dc["curtailed_solar_absorbed_kwh"])
                    self.assertEqual(fmt_decimal(s_after), dc["curtailed_solar_after_compound_kwh"])
                else:
                    self.assertLessEqual(
                        abs(s_abs - Decimal(dc["curtailed_solar_absorbed_kwh"])),
                        Decimal("0.000002"),
                    )
                    self.assertLessEqual(
                        abs(s_after - Decimal(dc["curtailed_solar_after_compound_kwh"])),
                        Decimal("0.000002"),
                    )

        # Scheduling counterfactuals confirm uniform-dispatch overflow and storm-window zero solar.
        cf = doc["scheduling_sensitivity_counterfactuals"]
        self.assertEqual(
            cf["storm_window_1500_1900_counterfactual"]["curtailed_solar_available_in_window_kwh"],
            "0",
        )
        self.assertEqual(
            cf["wet_season_uniform_midday_5h_overflow"]["base_uniform_5h"][
                "max_battery_soc_delta_kwh"
            ],
            "2.346794",
        )
        self.assertEqual(
            cf["wet_season_uniform_midday_5h_overflow"]["plus1_uniform_5h"][
                "max_battery_soc_delta_kwh"
            ],
            "4.626794",
        )
        self.assertEqual(
            cf["wet_season_uniform_midday_5h_overflow"]["plus1_uniform_5h"][
                "additional_grid_import_kwh"
            ],
            "2.17031",
        )

    def test_validate_contribution_v3_with_zero_retired_deps_and_17_tasks(self):
        scenario, scenario_sha = load_scenario(SCENARIO_V5_FILE)
        contrib = json.loads(CONTRIBUTION_V5_FILE.read_text(encoding="utf-8"))
        contrib_v4 = json.loads(CONTRIBUTION_V4_FILE.read_text(encoding="utf-8"))

        self.assertEqual(
            validate_contribution(
                contrib, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
            ),
            [],
        )
        self.assertEqual(contrib["schema"], CONTRIBUTION_SCHEMA)
        self.assertEqual(contrib["scenario_id"], PINNED_SCENARIO_V5_ID)
        self.assertEqual(contrib["scenario_sha256"], PINNED_SCENARIO_V5_SHA256)
        self.assertEqual(contrib["repo"], REPO_NAME)
        self.assertEqual(contrib["zone_id"], ZONE_ID)
        self.assertEqual(contrib["generated_by"], GENERATED_BY_V5_DEFAULT)
        self.assertEqual(contrib["capabilities"], [])
        self.assertEqual(contrib["longevity_links"], [])
        self.assertTrue(contrib["longevity_note"].strip())

        # All 17 tasks preserved identically from settlement-004.
        self.assertEqual(len(contrib["tasks"]), 17)
        self.assertEqual(contrib["tasks"], contrib_v4["tasks"])
        for task in contrib["tasks"]:
            self.assertTrue((REPO_ROOT / task["source_ref"]).is_file())
            self.assertNotIn("satellite-platform", task["site_ids"])

        covered_crewed = {
            sid
            for t in contrib["tasks"]
            for sid in t["site_ids"]
            if sid in CREWED_HABITAT_SITES
        }
        self.assertEqual(covered_crewed, set(CREWED_HABITAT_SITES))

        # Dependencies: 8 active repos, 0 retired repos, includes bioprinting-workbench.
        dep_repos = {d["on_repo"] for d in contrib["dependencies"]}
        self.assertEqual(len(dep_repos), 8)
        self.assertTrue(dep_repos.issubset(set(scenario["contributing_repos"])))
        self.assertEqual(dep_repos & set(RETIRED_REPOS), set())
        self.assertIn("bioprinting-workbench", dep_repos)

        deps_by_repo = {d["on_repo"]: d["reason"] for d in contrib["dependencies"]}
        for repo_key in (
            "bioprinting-workbench",
            "follow-me-drone-agent",
            "humanoid-robotics",
            "open-construction-equipment",
        ):
            self.assertIn(
                "examples/settlement-005/compound-microgrid-stress.json",
                deps_by_repo[repo_key],
            )

    def test_frozen_prior_waves_and_config_remain_untouched(self):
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

        # Frozen settlement-004 and config files.
        self.assertEqual(sha256_bytes(SCENARIO_V4_FILE.read_bytes()), PINNED_V4_SCENARIO_SHA256)
        self.assertEqual(
            sha256_bytes(CONTRIBUTION_V4_FILE.read_bytes()),
            PINNED_V4_CONTRIBUTION_SHA256,
        )
        self.assertEqual(
            sha256_bytes(DEFAULT_SOLAR_COUPLING_V4_PATH.read_bytes()),
            PINNED_SOLAR_COUPLING_V4_SHA256,
        )
        self.assertEqual(
            sha256_bytes((ROOT / "src/floridafarm/settlement_004.py").read_bytes()),
            PINNED_V4_MODULE_SHA256,
        )
        self.assertEqual(
            sha256_bytes((ROOT / "src/floridafarm/settlement_004_contract.py").read_bytes()),
            PINNED_V4_CONTRACT_SHA256,
        )
        self.assertEqual(
            sha256_bytes((ROOT / "src/floridafarm/deep_space_cea_comparison.py").read_bytes()),
            PINNED_V4_CEA_MOD_SHA256,
        )
        indoor_raw = DEFAULT_INDOOR_CONFIG_PATH.read_bytes()
        self.assertEqual(len(indoor_raw), PINNED_INDOOR_STORM_BYTES)
        self.assertEqual(sha256_bytes(indoor_raw), PINNED_INDOOR_STORM_SHA256)

    def test_zero_host_workspace_paths_and_doc_digests(self):
        forbidden = "/" + "workspace" + "/"
        committed_v5_files = [
            ROOT / "src/floridafarm/settlement_005.py",
            CONTRACT_V5_FILE,
            SCENARIO_V5_FILE,
            STRESS_V5_FILE,
            CONTRIBUTION_V5_FILE,
            SETTLEMENT_V5_DOC,
            ROOT / "tests/test_settlement_005.py",
        ]
        for fpath in committed_v5_files:
            text = fpath.read_text(encoding="utf-8")
            self.assertNotIn(forbidden, text, f"host path leaked in {fpath.name}")

        doc_text = SETTLEMENT_V5_DOC.read_text(encoding="utf-8")
        for digest in (
            PINNED_SCENARIO_V5_SHA256,
            PINNED_CONTRACT_V5_SHA256,
            PINNED_COMPOUND_STRESS_SHA256,
            PINNED_CONTRIBUTION_V5_SHA256,
        ):
            self.assertIn(digest, doc_text)
        for token in (
            "emit-compound-microgrid-stress",
            "emit-settlement-005",
            "31.351548",
            "43.351548",
            "40.1943%",
            "55.5789%",
            "0.783591",
            "0.250729",
            "1.504376",
            "25.0729%",
            "agronomic_ready: false",
            "BG-001..015",
            "not_assessed",
        ):
            self.assertIn(token, doc_text)


class Settlement005CliAndFailClosedTests(unittest.TestCase):
    """Verify CLI subcommands, safety guards, and fail-closed validation behavior."""

    def test_cli_emit_subcommands_write_exact_bytes_and_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            stress_out = root / "compound-microgrid-stress.json"
            contrib_out = root / "operations-contribution.json"
            both_contrib = root / "both-contrib.json"
            both_stress = root / "both-stress.json"

            stdout1 = io.StringIO()
            with contextlib.redirect_stdout(stdout1):
                rc1 = main(
                    [
                        "emit-compound-microgrid-stress",
                        "--expect-scenario-sha256",
                        PINNED_SCENARIO_V5_SHA256,
                        "--expect-calendar-sha256",
                        PINNED_CALENDAR_V3_SHA256,
                        "--expect-indoor-config-sha256",
                        PINNED_INDOOR_STORM_SHA256,
                        "--expect-solar-coupling-v4-sha256",
                        PINNED_SOLAR_COUPLING_V4_SHA256,
                        "--out",
                        str(stress_out),
                    ]
                )
            self.assertEqual(rc1, 0)
            self.assertEqual(stress_out.read_bytes(), STRESS_V5_FILE.read_bytes())
            self.assertIn(PINNED_COMPOUND_STRESS_SHA256, stdout1.getvalue())

            stdout2 = io.StringIO()
            with contextlib.redirect_stdout(stdout2):
                rc2 = main(
                    [
                        "emit-settlement-005",
                        "--expect-scenario-sha256",
                        PINNED_SCENARIO_V5_SHA256,
                        "--expect-farm-tasks-sha256",
                        PINNED_FARM_TASKS_SHA256,
                        "--out",
                        str(contrib_out),
                    ]
                )
            self.assertEqual(rc2, 0)
            self.assertEqual(contrib_out.read_bytes(), CONTRIBUTION_V5_FILE.read_bytes())
            self.assertIn(PINNED_CONTRIBUTION_V5_SHA256, stdout2.getvalue())

            stdout3 = io.StringIO()
            with contextlib.redirect_stdout(stdout3):
                rc3 = main(
                    [
                        "emit-settlement-005",
                        "--out",
                        str(both_contrib),
                        "--stress-out",
                        str(both_stress),
                    ]
                )
            self.assertEqual(rc3, 0)
            self.assertEqual(both_contrib.read_bytes(), CONTRIBUTION_V5_FILE.read_bytes())
            self.assertEqual(both_stress.read_bytes(), STRESS_V5_FILE.read_bytes())

            # Bad SHA-256 fails closed.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
                main(
                    [
                        "emit-compound-microgrid-stress",
                        "--expect-scenario-sha256",
                        "0" * 64,
                        "--out",
                        str(root / "bad-stress.json"),
                    ]
                )
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("SHA-256", stderr.getvalue())

            # Colliding output and input paths fail closed.
            with self.assertRaisesRegex(ContractError, "distinct"):
                emit_compound_microgrid_stress(CALENDAR_V3_FILE)
            with self.assertRaisesRegex(ContractError, "distinct"):
                emit_settlement_005(SCENARIO_V5_FILE)
            same = root / "same.json"
            with self.assertRaisesRegex(ContractError, "distinct"):
                emit_settlement_005(same, stress_out_path=same)

            # Symlink output paths fail closed.
            link_target = root / "link.json"
            os.symlink(root / "real.json", link_target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                emit_compound_microgrid_stress(link_target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                emit_settlement_005(link_target)

    def test_validators_reject_tampered_inputs_and_retired_dependencies(self):
        scenario, scenario_sha = load_scenario(SCENARIO_V5_FILE)
        base_stress = json.loads(STRESS_V5_FILE.read_text(encoding="utf-8"))
        base_contrib = json.loads(CONTRIBUTION_V5_FILE.read_text(encoding="utf-8"))

        bad_agro = copy.deepcopy(base_stress)
        bad_agro["agronomic_ready"] = True
        self.assertTrue(
            validate_compound_microgrid_stress(bad_agro, scenario, scenario_sha)
        )

        bad_share = copy.deepcopy(base_stress)
        bad_share["scenarios"]["base_midday_deferrable"]["profiles"]["wet_season"][
            "daily_coupling"
        ]["compound_share_of_curtailed_solar_pct"] = "99.9999"
        self.assertTrue(
            validate_compound_microgrid_stress(bad_share, scenario, scenario_sha)
        )

        bad_sust = copy.deepcopy(base_stress)
        bad_sust["sustainability"] = "sustainable"
        self.assertTrue(
            validate_compound_microgrid_stress(bad_sust, scenario, scenario_sha)
        )

        bad_retired_dep = copy.deepcopy(base_contrib)
        bad_retired_dep["dependencies"].append(
            {"on_repo": "open-perfusion-rig", "reason": "retired test"}
        )
        errs = validate_contribution(
            bad_retired_dep, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
        )
        self.assertTrue(any("retired" in e for e in errs))

        bad_ref = copy.deepcopy(base_contrib)
        bad_ref["tasks"][0]["source_ref"] = "docs/does-not-exist.md"
        self.assertTrue(
            validate_contribution(
                bad_ref, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
            )
        )


if __name__ == "__main__":
    unittest.main()
