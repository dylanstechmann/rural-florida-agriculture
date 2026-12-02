"""Tests for settlement-004 Phase 4 Florida Field vs Terrestrial CEA vs Deep-Space Comparison."""

import contextlib
import copy
import csv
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
from floridafarm.deep_space_cea_comparison import (  # noqa: E402
    AGRICULTURAL_REGIME_IDS,
    CEA_COMPARISON_SCHEMA,
    COUNTERFACTUAL_SCENARIO_ORDER,
    DEEP_SPACE_SITE_ID,
    DEFAULT_CEA_COMPARISON_OUT_PATH,
    DEFAULT_COUNTERFACTUAL_V4_PATH,
    DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
    DEFAULT_SITE_SUMMARY_V4_PATH,
    DEFAULT_TASK_ASSIGNMENTS_V4_PATH,
    ENCLOSED_CEA_SITES,
    FLORIDA_SITE_ID,
    GENERATED_BY_CEA_COMPARISON_DEFAULT,
    PINNED_COUNTERFACTUAL_V4_BYTES,
    PINNED_COUNTERFACTUAL_V4_SHA256,
    PINNED_HUB_COMMIT_V4,
    PINNED_HUB_COMMIT_V4_FULL,
    PINNED_OPERATIONS_V4_BYTES,
    PINNED_OPERATIONS_V4_SHA256,
    PINNED_SETTLEMENT_V2_CONTRIBUTION_BYTES,
    PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256,
    PINNED_SITE_SUMMARY_V4_BYTES,
    PINNED_SITE_SUMMARY_V4_SHA256,
    PINNED_SOLAR_COUPLING_V4_BYTES,
    PINNED_SOLAR_COUPLING_V4_SHA256,
    PINNED_TASK_ASSIGNMENTS_V4_BYTES,
    PINNED_TASK_ASSIGNMENTS_V4_SHA256,
    REGIME_DEEP_SPACE_CAPILLARY,
    REGIME_ENCLOSED_CEA,
    REGIME_FLORIDA_FIELD,
    UNCREWED_SITE_ID,
    build_deep_space_cea_comparison,
    emit_deep_space_cea_comparison,
    validate_deep_space_cea_comparison,
)
from floridafarm.farm_operations import (  # noqa: E402
    DEFAULT_FARM_TASKS_PATH,
    OPERATIONS_MODULE_PATH,
    PINNED_OPERATIONS_MODULE_BYTES,
    PINNED_OPERATIONS_MODULE_SHA256,
    PINNED_SCENARIO_V3_SHA256,
)
from floridafarm.operations_calendar import (  # noqa: E402
    PINNED_FARM_TASKS_BYTES,
    PINNED_FARM_TASKS_SHA256,
    PINNED_OPERATIONS_CONTRIBUTION_SHA256,
)
from floridafarm.settlement import (  # noqa: E402
    PINNED_SCENARIO_SHA256 as PINNED_V1_SCENARIO_SHA256,
    REPO_NAME,
    ZONE_ID,
)
from floridafarm.settlement_004 import (  # noqa: E402
    DEFAULT_CONTRACT_V4_PATH,
    DEFAULT_OPERATIONS_V4_OUT_PATH,
    DEFAULT_SCENARIO_V4_PATH,
    DEFAULT_SOLAR_COUPLING_OUT_PATH,
    PINNED_CALENDAR_V3_BYTES,
    PINNED_CALENDAR_V3_SHA256,
    PINNED_CONTRACT_V4_BYTES,
    PINNED_CONTRACT_V4_SHA256,
    PINNED_SCENARIO_V4_BYTES,
    PINNED_SCENARIO_V4_ID,
    PINNED_SCENARIO_V4_SHA256,
)
from floridafarm.settlement_004_contract import (  # noqa: E402
    OperationsError,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    sha256_bytes,
)
from floridafarm.settlement_multisite import (  # noqa: E402
    PINNED_SCENARIO_V2_SHA256,
)

CEA_COMPARISON_FILE = DEFAULT_CEA_COMPARISON_OUT_PATH
CEA_COMPARISON_DOC = ROOT / "docs/settlement-004-cea-comparison.md"
SETTLEMENT_V4_DOC = ROOT / "docs/settlement-004.md"
README_FILE = ROOT / "README.md"

PINNED_CEA_COMPARISON_BYTES = 115086
PINNED_CEA_COMPARISON_SHA256 = (
    "711eaa7d8f9ab4cd053a33ceb04ec93176102f8d0a70a29ac608cbdd2ef28ccb"
)
PINNED_V1_CONTRIBUTION_SHA256 = (
    "d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c"
)


class Settlement004CeaComparisonTests(unittest.TestCase):
    """Pin vendored Phase 3 CSVs, Phase 4 output, 9-site farm reconciliation, and non-regression."""

    def test_vendored_phase3_csv_sha256_pins(self):
        ta_raw = DEFAULT_TASK_ASSIGNMENTS_V4_PATH.read_bytes()
        ss_raw = DEFAULT_SITE_SUMMARY_V4_PATH.read_bytes()
        cf_raw = DEFAULT_COUNTERFACTUAL_V4_PATH.read_bytes()

        self.assertEqual(len(ta_raw), PINNED_TASK_ASSIGNMENTS_V4_BYTES)
        self.assertEqual(sha256_bytes(ta_raw), PINNED_TASK_ASSIGNMENTS_V4_SHA256)

        self.assertEqual(len(ss_raw), PINNED_SITE_SUMMARY_V4_BYTES)
        self.assertEqual(sha256_bytes(ss_raw), PINNED_SITE_SUMMARY_V4_SHA256)

        self.assertEqual(len(cf_raw), PINNED_COUNTERFACTUAL_V4_BYTES)
        self.assertEqual(sha256_bytes(cf_raw), PINNED_COUNTERFACTUAL_V4_SHA256)

    def test_reemit_byte_equality_and_sha256_pin(self):
        raw = CEA_COMPARISON_FILE.read_bytes()
        self.assertEqual(len(raw), PINNED_CEA_COMPARISON_BYTES)
        self.assertEqual(sha256_bytes(raw), PINNED_CEA_COMPARISON_SHA256)
        self.assertNotIn(b"\r\n", raw)
        self.assertTrue(raw.endswith(b"\n"))

        rebuilt = build_deep_space_cea_comparison(
            scenario_path=DEFAULT_SCENARIO_V4_PATH,
            expected_scenario_sha256=PINNED_SCENARIO_V4_SHA256,
            task_assignments_path=DEFAULT_TASK_ASSIGNMENTS_V4_PATH,
            expected_task_assignments_sha256=PINNED_TASK_ASSIGNMENTS_V4_SHA256,
            site_summary_path=DEFAULT_SITE_SUMMARY_V4_PATH,
            expected_site_summary_sha256=PINNED_SITE_SUMMARY_V4_SHA256,
            counterfactual_path=DEFAULT_COUNTERFACTUAL_V4_PATH,
            expected_counterfactual_sha256=PINNED_COUNTERFACTUAL_V4_SHA256,
            solar_coupling_path=DEFAULT_SOLAR_COUPLING_OUT_PATH,
            expected_solar_coupling_sha256=PINNED_SOLAR_COUPLING_V4_SHA256,
            operations_contribution_path=DEFAULT_OPERATIONS_V4_OUT_PATH,
            expected_operations_contribution_sha256=PINNED_OPERATIONS_V4_SHA256,
            farm_tasks_path=DEFAULT_FARM_TASKS_PATH,
            expected_farm_tasks_sha256=PINNED_FARM_TASKS_SHA256,
            settlement_v2_contribution_path=DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
            expected_settlement_v2_contribution_sha256=PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256,
        )
        self.assertEqual(canonical_json_bytes(rebuilt), raw)

    def test_exact_farm_hour_sums_across_all_9_sites_match_task_assignments_csv(self):
        scenario, scenario_sha = load_scenario(DEFAULT_SCENARIO_V4_PATH)
        doc = json.loads(CEA_COMPARISON_FILE.read_text(encoding="utf-8"))
        self.assertEqual(validate_deep_space_cea_comparison(doc, scenario, scenario_sha), [])

        # Independently sum zone_id == "farm" rows directly from vendored task-assignments.csv.
        with DEFAULT_TASK_ASSIGNMENTS_V4_PATH.open("r", encoding="utf-8", newline="") as fh:
            ta_rows = list(csv.DictReader(fh))
        with DEFAULT_SITE_SUMMARY_V4_PATH.open("r", encoding="utf-8", newline="") as fh:
            ss_by_site = {r["site_id"]: r for r in csv.DictReader(fh)}

        farm_csv_rows = [r for r in ta_rows if r["zone_id"] == ZONE_ID]
        self.assertEqual(len(farm_csv_rows), 23)
        self.assertEqual(len(doc["farm_task_rows"]), 23)

        expected_farm_hours = {
            "earth-subsurface": (2, Decimal("18"), Decimal("0"), Decimal("18")),
            "moon-subsurface": (2, Decimal("18"), Decimal("0"), Decimal("18")),
            "mars-subsurface": (2, Decimal("18"), Decimal("0"), Decimal("18")),
            "earth-underwater": (2, Decimal("9"), Decimal("0"), Decimal("9")),
            "orbital-station": (2, Decimal("4.5"), Decimal("0"), Decimal("4.5")),
            "satellite-platform": (0, Decimal("0"), Decimal("0"), Decimal("0")),
            "sky-island": (2, Decimal("4.5"), Decimal("0"), Decimal("4.5")),
            "earth-surface-rural-florida": (9, Decimal("39"), Decimal("25"), Decimal("14")),
            "deep-space-ship": (2, Decimal("5"), Decimal("0"), Decimal("5")),
        }

        matrix_by_site = {e["site_id"]: e for e in doc["site_farm_matrix"]}
        self.assertEqual(set(matrix_by_site.keys()), set(expected_farm_hours.keys()))

        total_dem = Decimal("0")
        total_auto = Decimal("0")
        total_crew = Decimal("0")
        for sid, (exp_cnt, exp_dem, exp_auto, exp_crew) in expected_farm_hours.items():
            csv_site_farm = [r for r in farm_csv_rows if r["site_id"] == sid]
            csv_dem = sum((Decimal(r["demand_hours"]) for r in csv_site_farm), Decimal("0"))
            csv_auto = sum((Decimal(r["automated_hours"]) for r in csv_site_farm), Decimal("0"))
            csv_crew = sum((Decimal(r["crew_hours"]) for r in csv_site_farm), Decimal("0"))
            self.assertEqual((len(csv_site_farm), csv_dem, csv_auto, csv_crew), (exp_cnt, exp_dem, exp_auto, exp_crew))

            entry = matrix_by_site[sid]
            self.assertEqual(entry["farm_task_count"], exp_cnt)
            self.assertEqual(entry["farm_demand_hours"], fmt_decimal(exp_dem))
            self.assertEqual(entry["farm_automated_hours"], fmt_decimal(exp_auto))
            self.assertEqual(entry["farm_crew_hours"], fmt_decimal(exp_crew))
            self.assertEqual(entry["farm_unallocated_hours"], "0")
            self.assertEqual(entry["site_total_demand_hours"], ss_by_site[sid]["total_demand_hours"])
            self.assertEqual(entry["site_crew_hours"], ss_by_site[sid]["crew_hours"])

            total_dem += exp_dem
            total_auto += exp_auto
            total_crew += exp_crew

        summary = doc["portfolio_farm_summary"]
        self.assertEqual(total_dem, Decimal("116"))
        self.assertEqual(total_auto, Decimal("25"))
        self.assertEqual(total_crew, Decimal("91"))
        self.assertEqual(summary["farm_demand_hours_per_week"], "116")
        self.assertEqual(summary["farm_automated_hours_per_week"], "25")
        self.assertEqual(summary["farm_crew_hours_per_week"], "91")
        self.assertEqual(summary["farm_unallocated_hours_per_week"], "0")
        self.assertEqual(summary["farm_automation_pct"], "21.5517")
        self.assertEqual(summary["farm_hours_by_performer_class"]["construction_equipment"], "23")
        self.assertEqual(summary["farm_hours_by_performer_class"]["drone"], "2")
        self.assertEqual(summary["farm_hours_by_performer_class"]["crew"], "91")
        self.assertEqual(summary["farm_hours_by_safety_class"]["S3_crew_judgement_only"]["demand_hours"], "0")

    def test_three_regimes_and_counterfactual_cap_inc_lift_and_caveats(self):
        doc = json.loads(CEA_COMPARISON_FILE.read_text(encoding="utf-8"))

        # Top-level schema and non-readiness boundary flags.
        self.assertEqual(doc["schema"], CEA_COMPARISON_SCHEMA)
        self.assertEqual(doc["scenario_id"], PINNED_SCENARIO_V4_ID)
        self.assertEqual(doc["scenario_sha256"], PINNED_SCENARIO_V4_SHA256)
        self.assertEqual(doc["repo"], REPO_NAME)
        self.assertEqual(doc["zone_id"], ZONE_ID)
        self.assertEqual(doc["generated_by"], GENERATED_BY_CEA_COMPARISON_DEFAULT)
        self.assertIs(doc["synthetic"], True)
        self.assertEqual(doc["sustainability"], "not_assessed")
        self.assertIs(doc["physical_flight_ready"], False)
        self.assertIs(doc["habitability_assessed"], False)
        self.assertIs(doc["physical_operation_authorized"], False)
        self.assertIs(doc["sterile_fluid_path"], False)
        self.assertEqual(doc["readiness"], "R0")
        self.assertEqual(doc["gates_status"], "BG-001..015 UNRESOLVED")
        self.assertEqual(doc["provenance"]["hub_commit"], PINNED_HUB_COMMIT_V4)
        self.assertEqual(doc["provenance"]["hub_commit_full"], PINNED_HUB_COMMIT_V4_FULL)

        regimes = doc["regime_comparison"]
        for rid in AGRICULTURAL_REGIME_IDS:
            self.assertIn(rid, regimes)

        # Regime 1: Florida open-air subtropical parcel.
        fl = regimes[REGIME_FLORIDA_FIELD]
        self.assertEqual(fl["workload"]["site_ids"], [FLORIDA_SITE_ID])
        self.assertEqual(fl["workload"]["farm_task_unit_count"], 9)
        self.assertEqual(fl["workload"]["farm_demand_hours_per_week"], "39")
        self.assertEqual(fl["workload"]["farm_automated_hours_per_week"], "25")
        self.assertEqual(fl["workload"]["farm_crew_hours_per_week"], "14")
        self.assertEqual(fl["workload"]["farm_automation_pct"], "64.1026")
        self.assertEqual(fl["seasonal_parcel_hours"]["baseline_hours_per_week"], "39")
        self.assertEqual(fl["seasonal_parcel_hours"]["wet_season_hours_per_week"], "35")
        self.assertEqual(fl["seasonal_parcel_hours"]["dry_season_hours_per_week"], "41")
        self.assertEqual(fl["solar_microgrid_charging"]["weekly_charging_kwh"], "78")
        self.assertEqual(fl["solar_microgrid_charging"]["ctl01_weekly_kwh"], "72")
        self.assertEqual(fl["solar_microgrid_charging"]["drone_weekly_kwh"], "6")
        self.assertEqual(fl["solar_microgrid_charging"]["baseline_charging_share_of_curtailed_solar_pct"], "7.6381")
        self.assertEqual(fl["solar_microgrid_charging"]["charging_induced_soc_delta_kwh"], "0")
        self.assertTrue(
            fl["counterfactual_cap_inc_summary"]["post_cap_inc_same_fleet"][
                "all_regime_farm_crew_guaranteed_absorbed"
            ]
        )

        # Regime 2: Terrestrial & planetary enclosed CEA across 6 sites.
        cea = regimes[REGIME_ENCLOSED_CEA]
        self.assertEqual(cea["workload"]["site_ids"], list(ENCLOSED_CEA_SITES))
        self.assertEqual(cea["workload"]["farm_task_unit_count"], 12)
        self.assertEqual(cea["workload"]["farm_demand_hours_per_week"], "72")
        self.assertEqual(cea["workload"]["farm_automated_hours_per_week"], "0")
        self.assertEqual(cea["workload"]["farm_crew_hours_per_week"], "72")
        self.assertEqual(cea["workload"]["farm_automation_pct"], "0")
        self.assertEqual(
            cea["counterfactual_cap_inc_summary"]["post_cap_inc_same_fleet"]["saturated_site_count"],
            6,
        )
        self.assertEqual(
            cea["counterfactual_cap_inc_summary"]["post_cap_inc_with_fleet_relief"]["saturated_site_ids"],
            ["orbital-station"],
        )
        self.assertEqual(
            cea["counterfactual_cap_inc_summary"]["post_cap_inc_with_fleet_relief"][
                "farm_crew_freed_guaranteed_min_hours"
            ],
            "67.5",
        )

        # Regime 3: deep-space-ship capillary microgravity hydroponics.
        ds = regimes[REGIME_DEEP_SPACE_CAPILLARY]
        self.assertEqual(ds["workload"]["site_ids"], [DEEP_SPACE_SITE_ID])
        self.assertEqual(ds["workload"]["farm_task_unit_count"], 2)
        self.assertEqual(ds["workload"]["farm_demand_hours_per_week"], "5")
        self.assertEqual(ds["workload"]["farm_automated_hours_per_week"], "0")
        self.assertEqual(ds["workload"]["farm_crew_hours_per_week"], "5")
        self.assertEqual(ds["workload"]["farm_hours_by_safety_class"]["S1_supervised_low_risk"]["crew_hours"], "3")
        self.assertEqual(ds["workload"]["farm_hours_by_safety_class"]["S2_human_in_loop"]["crew_hours"], "2")
        l24 = ds["ledger_2_and_4_coupling"]
        self.assertEqual(l24["ledger_2_id"], "zero_local_isru_collection")
        self.assertEqual(l24["ledger_4_id"], "microgravity_fluid_and_ventilation_separation")
        self.assertEqual(
            doc["provenance"]["deep_space_ledger_2_and_4_reference"]["ledger_2_id"],
            "zero_local_isru_collection",
        )
        self.assertEqual(l24["net_crop_water_makeup_l_per_day"], "41.9625")
        self.assertEqual(l24["hydroponic_delivery_power_kw"], "0.12111")
        self.assertEqual(l24["hydroponic_delivery_power_kw_display"], "0.121110 kW")
        self.assertIs(l24["zero_local_isru"], True)
        self.assertEqual(l24["local_water_l_per_hour"], "0")
        self.assertEqual(l24["local_o2_kg_per_hour"], "0")
        self.assertEqual(l24["local_regolith_kg_per_hour"], "0")
        self.assertTrue(
            ds["counterfactual_cap_inc_summary"]["post_cap_inc_same_fleet"][
                "all_regime_farm_crew_guaranteed_absorbed"
            ]
        )

        # Verify deep-space irrigation task requires BOTH CAP-INC-02 and CAP-INC-05.
        ds_rows = {r["task_id"]: r for r in doc["farm_task_rows"] if r["site_id"] == DEEP_SPACE_SITE_ID}
        self.assertEqual(
            ds_rows[f"{REPO_NAME}:deep-space-capillary-hydroponics-planting-harvesting"][
                "cap_inc_unlock_requirements"
            ],
            ["CAP-INC-03"],
        )
        self.assertEqual(
            ds_rows[f"{REPO_NAME}:deep-space-capillary-hydroponics-irrigation-maintenance"][
                "cap_inc_unlock_requirements"
            ],
            ["CAP-INC-02", "CAP-INC-05"],
        )

        # Uncrewed satellite-platform explicitly tracked with 0 farm tasks.
        uncrewed = regimes["uncrewed_reference_site"]
        self.assertEqual(uncrewed["site_id"], UNCREWED_SITE_ID)
        self.assertEqual(uncrewed["farm_task_count"], 0)
        self.assertEqual(uncrewed["farm_demand_hours_per_week"], "0")

        # Counterfactual CAP-INC portfolio scenarios match counterfactual-cap-inc.csv PORTFOLIO_TOTAL.
        with DEFAULT_COUNTERFACTUAL_V4_PATH.open("r", encoding="utf-8", newline="") as fh:
            cf_totals = {
                r["scenario_name"]: r
                for r in csv.DictReader(fh)
                if r["site_id"] == "PORTFOLIO_TOTAL"
            }
        cf_lift = doc["counterfactual_cap_inc_farm_lift"]
        self.assertEqual(cf_lift["theoretical_farm_unlock_ceilings"]["cap_inc_03_plus_05_only_unlockable_hours"], "89")
        self.assertEqual(cf_lift["theoretical_farm_unlock_ceilings"]["cap_inc_03_plus_05_plus_02_unlockable_hours"], "91")
        for sc_name in COUNTERFACTUAL_SCENARIO_ORDER:
            sc_out = cf_lift["portfolio_scenarios"][sc_name]
            sc_csv = cf_totals[sc_name]
            self.assertEqual(sc_out["total_demand_hours"], sc_csv["total_demand_hours"])
            self.assertEqual(sc_out["automated_hours"], sc_csv["automated_hours"])
            self.assertEqual(sc_out["crew_hours"], sc_csv["crew_hours"])
            self.assertEqual(sc_out["crew_hours_freed_vs_baseline"], sc_csv["crew_hours_freed_vs_baseline"])
        self.assertEqual(
            cf_lift["portfolio_scenarios"]["post_cap_inc_same_fleet"]["farm_crew_freed_guaranteed_min_hours"],
            "19.575003",
        )
        self.assertEqual(
            cf_lift["portfolio_scenarios"]["post_cap_inc_with_fleet_relief"]["farm_crew_freed_guaranteed_min_hours"],
            "86.5",
        )

    def test_frozen_phase2_and_prior_settlement_artifacts_remain_untouched(self):
        # Frozen settlement-004 Phase 2 artifacts and vendored contract.
        scen_raw = DEFAULT_SCENARIO_V4_PATH.read_bytes()
        self.assertEqual(len(scen_raw), PINNED_SCENARIO_V4_BYTES)
        self.assertEqual(sha256_bytes(scen_raw), PINNED_SCENARIO_V4_SHA256)

        coup_raw = DEFAULT_SOLAR_COUPLING_OUT_PATH.read_bytes()
        self.assertEqual(len(coup_raw), PINNED_SOLAR_COUPLING_V4_BYTES)
        self.assertEqual(sha256_bytes(coup_raw), PINNED_SOLAR_COUPLING_V4_SHA256)

        ops4_raw = DEFAULT_OPERATIONS_V4_OUT_PATH.read_bytes()
        self.assertEqual(len(ops4_raw), PINNED_OPERATIONS_V4_BYTES)
        self.assertEqual(sha256_bytes(ops4_raw), PINNED_OPERATIONS_V4_SHA256)

        contract4_raw = DEFAULT_CONTRACT_V4_PATH.read_bytes()
        self.assertEqual(len(contract4_raw), PINNED_CONTRACT_V4_BYTES)
        self.assertEqual(sha256_bytes(contract4_raw), PINNED_CONTRACT_V4_SHA256)

        # Frozen settlement-001/002/003 artifacts and settlement_operations.py.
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
        s2_raw = DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH.read_bytes()
        self.assertEqual(len(s2_raw), PINNED_SETTLEMENT_V2_CONTRIBUTION_BYTES)
        self.assertEqual(sha256_bytes(s2_raw), PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256)

        self.assertEqual(
            sha256_bytes((ROOT / "examples/settlement-003/scenario.json").read_bytes()),
            PINNED_SCENARIO_V3_SHA256,
        )
        ft_raw = DEFAULT_FARM_TASKS_PATH.read_bytes()
        self.assertEqual(len(ft_raw), PINNED_FARM_TASKS_BYTES)
        self.assertEqual(sha256_bytes(ft_raw), PINNED_FARM_TASKS_SHA256)
        self.assertEqual(
            sha256_bytes((ROOT / "examples/settlement-003/operations-contribution.json").read_bytes()),
            PINNED_OPERATIONS_CONTRIBUTION_SHA256,
        )
        cal_raw = (ROOT / "examples/settlement-003/weekly-operations-calendar.json").read_bytes()
        self.assertEqual(len(cal_raw), PINNED_CALENDAR_V3_BYTES)
        self.assertEqual(sha256_bytes(cal_raw), PINNED_CALENDAR_V3_SHA256)

        ops_mod_raw = OPERATIONS_MODULE_PATH.read_bytes()
        self.assertEqual(len(ops_mod_raw), PINNED_OPERATIONS_MODULE_BYTES)
        self.assertEqual(sha256_bytes(ops_mod_raw), PINNED_OPERATIONS_MODULE_SHA256)

    def test_docs_and_readme_record_pinned_digests_and_cli(self):
        cea_doc = CEA_COMPARISON_DOC.read_text(encoding="utf-8")
        v4_doc = SETTLEMENT_V4_DOC.read_text(encoding="utf-8")
        readme = README_FILE.read_text(encoding="utf-8")

        for digest in (
            PINNED_TASK_ASSIGNMENTS_V4_SHA256,
            PINNED_SITE_SUMMARY_V4_SHA256,
            PINNED_COUNTERFACTUAL_V4_SHA256,
            PINNED_CEA_COMPARISON_SHA256,
        ):
            self.assertIn(digest, cea_doc)
            self.assertIn(digest, v4_doc)

        for token in (
            "emit-deep-space-cea-comparison",
            "41.9625 L/day",
            "0.121110 kW",
            "CAP-INC-03",
            "CAP-INC-05",
            "not_assessed",
            "BG-001..015",
        ):
            self.assertIn(token, cea_doc)

        self.assertIn("docs/settlement-004-cea-comparison.md", v4_doc)
        self.assertIn("emit-deep-space-cea-comparison", readme)
        self.assertIn("deep-space-cea-comparison.json", readme)
        self.assertIn("settlement-004-cea-comparison.md", readme)


class Settlement004CeaComparisonCliAndFailClosedTests(unittest.TestCase):
    """Verify CLI subcommand, fail-closed SHA-256 and path guards, and tamper rejection."""

    def test_cli_emit_writes_exact_bytes_and_enforces_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_path = root / "deep-space-cea-comparison.json"

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = main(
                    [
                        "emit-deep-space-cea-comparison",
                        "--expect-scenario-sha256",
                        PINNED_SCENARIO_V4_SHA256,
                        "--expect-task-assignments-sha256",
                        PINNED_TASK_ASSIGNMENTS_V4_SHA256,
                        "--expect-site-summary-sha256",
                        PINNED_SITE_SUMMARY_V4_SHA256,
                        "--expect-counterfactual-sha256",
                        PINNED_COUNTERFACTUAL_V4_SHA256,
                        "--expect-solar-coupling-sha256",
                        PINNED_SOLAR_COUPLING_V4_SHA256,
                        "--expect-operations-contribution-sha256",
                        PINNED_OPERATIONS_V4_SHA256,
                        "--expect-farm-tasks-sha256",
                        PINNED_FARM_TASKS_SHA256,
                        "--expect-settlement-v2-contribution-sha256",
                        PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256,
                        "--out",
                        str(out_path),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertEqual(out_path.read_bytes(), CEA_COMPARISON_FILE.read_bytes())
            self.assertIn(PINNED_CEA_COMPARISON_SHA256, stdout.getvalue())

            # Bad SHA-256 fails closed.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
                main(
                    [
                        "emit-deep-space-cea-comparison",
                        "--expect-counterfactual-sha256",
                        "0" * 64,
                        "--out",
                        str(root / "bad.json"),
                    ]
                )
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("SHA-256", stderr.getvalue())

            # Output colliding with input fails closed.
            with self.assertRaisesRegex(OperationsError, "distinct"):
                emit_deep_space_cea_comparison(DEFAULT_TASK_ASSIGNMENTS_V4_PATH)

            # Symlink output path fails closed.
            link_target = root / "link.json"
            os.symlink(root / "real.json", link_target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                emit_deep_space_cea_comparison(link_target)

    def test_validator_rejects_tampered_comparison_documents(self):
        scenario, scenario_sha = load_scenario(DEFAULT_SCENARIO_V4_PATH)
        base = json.loads(CEA_COMPARISON_FILE.read_text(encoding="utf-8"))

        bad_flight = copy.deepcopy(base)
        bad_flight["physical_flight_ready"] = True
        self.assertTrue(validate_deep_space_cea_comparison(bad_flight, scenario, scenario_sha))

        bad_sust = copy.deepcopy(base)
        bad_sust["sustainability"] = "sustainable"
        self.assertTrue(validate_deep_space_cea_comparison(bad_sust, scenario, scenario_sha))

        bad_r0 = copy.deepcopy(base)
        bad_r0["counterfactual_cap_inc_farm_lift"]["boundary_flags"]["readiness"] = "R3"
        self.assertTrue(validate_deep_space_cea_comparison(bad_r0, scenario, scenario_sha))

        bad_isru = copy.deepcopy(base)
        bad_isru["regime_comparison"][REGIME_DEEP_SPACE_CAPILLARY]["ledger_2_and_4_coupling"][
            "local_water_l_per_hour"
        ] = "0.25"
        self.assertTrue(validate_deep_space_cea_comparison(bad_isru, scenario, scenario_sha))

        bad_sum = copy.deepcopy(base)
        bad_sum["portfolio_farm_summary"]["farm_crew_hours_per_week"] = "90"
        self.assertTrue(validate_deep_space_cea_comparison(bad_sum, scenario, scenario_sha))


if __name__ == "__main__":
    unittest.main()
