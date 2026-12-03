"""Tests for settlement-007 3-day consecutive storm sequence, 30-day closed-loop
nutrient salt inventory simulation, dynamic prose interpolation, and
operations-contribution/5."""

import copy
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from floridafarm.indoor import load_indoor_scenario, simulate_day  # noqa: E402
from floridafarm.multiday_storm_and_inventory import (  # noqa: E402
    DEFAULT_CONTRACT_V7_PATH,
    DEFAULT_MULTIDAY_LEDGER_OUT_PATH,
    DEFAULT_SCENARIO_V7_PATH,
    DEFAULT_STORM_SEQUENCE_PATH,
    GENERATED_BY_MULTIDAY_DEFAULT,
    INVENTORY_SIM_DAYS,
    MULTIDAY_LEDGER_SCHEMA,
    PINNED_CONTRACT_V7_BYTES,
    PINNED_CONTRACT_V7_SHA256,
    PINNED_SCENARIO_V7_BYTES,
    PINNED_SCENARIO_V7_SHA256,
    PINNED_STORM_SEQUENCE_BYTES,
    PINNED_STORM_SEQUENCE_SHA256,
    build_multiday_storm_and_inventory,
    emit_multiday_storm_and_inventory,
    validate_multiday_storm_and_inventory,
)
from floridafarm.operations_calendar import (  # noqa: E402
    PINNED_INDOOR_STORM_BYTES,
    PINNED_INDOOR_STORM_SHA256,
)
from floridafarm.settlement import DEFAULT_INDOOR_CONFIG_PATH, REPO_ROOT  # noqa: E402
from floridafarm.settlement_007 import (  # noqa: E402
    ACTIVE_DEPENDENCY_REPOS,
    DEFAULT_OPERATIONS_V7_OUT_PATH,
    GENERATED_BY_V7_DEFAULT,
    PINNED_STORM_RESILIENCE_MOD_BYTES,
    PINNED_STORM_RESILIENCE_MOD_SHA256,
    PINNED_WATER_LEDGER_MOD_BYTES,
    PINNED_WATER_LEDGER_MOD_SHA256,
    STORM_RESILIENCE_MOD_PATH,
    WATER_LEDGER_MOD_PATH,
    build_settlement_007_contribution,
    emit_settlement_007,
)
from floridafarm.settlement_007_contract import (  # noqa: E402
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
from floridafarm.storm_resilience_and_nutrients import BIO_MODES, SEASON_MODES  # noqa: E402

MULTIDAY_FILE = DEFAULT_MULTIDAY_LEDGER_OUT_PATH
CONTRIB_FILE = DEFAULT_OPERATIONS_V7_OUT_PATH
DOC_FILE = ROOT / "docs" / "settlement-007.md"

PINNED_MULTIDAY_BYTES = 590764
PINNED_MULTIDAY_SHA256 = (
    "7737a5e8375b43939674bb1bbd2f7ff201127776f8f9480cd4e088f82d4517cd"
)
PINNED_CONTRIB_V7_BYTES = 18451
PINNED_CONTRIB_V7_SHA256 = (
    "36d5625edec88f1c9ab55967dca3f103c5b0ac2180e8ef336ceab0050b69803b"
)
PINNED_S6_CONTRIB_SHA256 = (
    "d4862138c874b2d8feb63f9837c34d39b45a3d527d0b376838bfb87b84629f1c"
)

_PROSE_KEYS = frozenset(
    {
        "disclaimer",
        "gates",
        "rationale",
        "summary",
        "tradeoff_summary",
        "narrative",
        "label",
        "season_label",
        "bio_mode_label",
        "policy",
        "rop_formula",
        "order_up_to_formula",
        "provenance",
        "source_label",
        "generated_by",
    }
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
        timeout=60,
        check=False,
    )


def _collect_structured_numeric_tokens(obj, out=None):
    if out is None:
        out = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in _PROSE_KEYS and isinstance(v, (str, list)):
                continue
            _collect_structured_numeric_tokens(v, out)
    elif isinstance(obj, list):
        for item in obj:
            _collect_structured_numeric_tokens(item, out)
    elif isinstance(obj, bool):
        pass
    elif isinstance(obj, (int, float)):
        out.add(str(obj))
        out.add(str(abs(obj)))
    elif isinstance(obj, str):
        if re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", obj):
            out.add(obj)
            out.add(obj.lstrip("-"))
    return out


def _extract_prose_decimal_numbers(text: str) -> list[str]:
    cleaned = re.sub(
        r"\b(?:settlement-\d+|BG-\d+(?:\.\.\d+)?|CTL-\d+|BF-\d+(?:\.\.\d+)?|R\d+|FL-INV-[AB]-\d+|\d{2}:\d{2})\b",
        " ",
        text,
    )
    return re.findall(r"(?<![A-Za-z0-9_])([0-9]+\.[0-9]+)(?![A-Za-z0-9_])", cleaned)


class Settlement007Tests(unittest.TestCase):
    def test_vendored_contract_scenario_and_protected_baseline_pins(self):
        contract_raw = DEFAULT_CONTRACT_V7_PATH.read_bytes()
        self.assertEqual(len(contract_raw), PINNED_CONTRACT_V7_BYTES)
        self.assertEqual(sha256_bytes(contract_raw), PINNED_CONTRACT_V7_SHA256)

        scen_raw = DEFAULT_SCENARIO_V7_PATH.read_bytes()
        self.assertEqual(len(scen_raw), PINNED_SCENARIO_V7_BYTES)
        self.assertEqual(sha256_bytes(scen_raw), PINNED_SCENARIO_V7_SHA256)

        scenario, digest = load_scenario(DEFAULT_SCENARIO_V7_PATH)
        self.assertEqual(digest, PINNED_SCENARIO_V7_SHA256)
        self.assertEqual(scenario["schema"], SCENARIO_SCHEMA)
        self.assertEqual(scenario["scenario_id"], SCENARIO_ID)
        self.assertEqual(scenario["primary_tie_break_mode"], PRIMARY_TIE_BREAK_MODE)
        self.assertEqual(len(scenario["sites"]), 9)
        self.assertEqual(len(scenario["contributing_repos"]), 14)
        self.assertEqual(len(scenario["retired_repos"]), 6)

        # Protected files must remain byte-untouched.
        self.assertEqual(len(DEFAULT_INDOOR_CONFIG_PATH.read_bytes()), PINNED_INDOOR_STORM_BYTES)
        self.assertEqual(
            sha256_bytes(DEFAULT_INDOOR_CONFIG_PATH.read_bytes()),
            PINNED_INDOOR_STORM_SHA256,
        )
        self.assertEqual(
            len(DEFAULT_STORM_SEQUENCE_PATH.read_bytes()),
            PINNED_STORM_SEQUENCE_BYTES,
        )
        self.assertEqual(
            sha256_bytes(DEFAULT_STORM_SEQUENCE_PATH.read_bytes()),
            PINNED_STORM_SEQUENCE_SHA256,
        )
        self.assertEqual(len(WATER_LEDGER_MOD_PATH.read_bytes()), PINNED_WATER_LEDGER_MOD_BYTES)
        self.assertEqual(
            sha256_bytes(WATER_LEDGER_MOD_PATH.read_bytes()),
            PINNED_WATER_LEDGER_MOD_SHA256,
        )
        self.assertEqual(
            len(STORM_RESILIENCE_MOD_PATH.read_bytes()),
            PINNED_STORM_RESILIENCE_MOD_BYTES,
        )
        self.assertEqual(
            sha256_bytes(STORM_RESILIENCE_MOD_PATH.read_bytes()),
            PINNED_STORM_RESILIENCE_MOD_SHA256,
        )
        self.assertEqual(
            sha256_bytes(
                (ROOT / "examples/settlement-006/operations-contribution.json").read_bytes()
            ),
            PINNED_S6_CONTRIB_SHA256,
        )

    def test_reemit_byte_equality_and_sha256_pins(self):
        multiday_raw = MULTIDAY_FILE.read_bytes()
        contrib_raw = CONTRIB_FILE.read_bytes()

        self.assertEqual(len(multiday_raw), PINNED_MULTIDAY_BYTES)
        self.assertEqual(sha256_bytes(multiday_raw), PINNED_MULTIDAY_SHA256)
        self.assertNotIn(b"\r\n", multiday_raw)
        self.assertTrue(multiday_raw.endswith(b"\n"))

        self.assertEqual(len(contrib_raw), PINNED_CONTRIB_V7_BYTES)
        self.assertEqual(sha256_bytes(contrib_raw), PINNED_CONTRIB_V7_SHA256)
        self.assertNotIn(b"\r\n", contrib_raw)
        self.assertTrue(contrib_raw.endswith(b"\n"))

        rebuilt_multiday = build_multiday_storm_and_inventory()
        self.assertEqual(canonical_json_bytes(rebuilt_multiday), multiday_raw)

        rebuilt_contrib = build_settlement_007_contribution(multiday_doc=rebuilt_multiday)
        self.assertEqual(canonical_json_bytes(rebuilt_contrib), contrib_raw)

    def test_multiday_storm_sequence_day2_c_min_and_135_vs_140_survival(self):
        scenario, scenario_sha = load_scenario(DEFAULT_SCENARIO_V7_PATH)
        doc = json.loads(MULTIDAY_FILE.read_text(encoding="utf-8"))
        self.assertEqual(
            validate_multiday_storm_and_inventory(doc, scenario, scenario_sha), []
        )
        self.assertEqual(doc["schema"], MULTIDAY_LEDGER_SCHEMA)
        self.assertEqual(doc["generated_by"], GENERATED_BY_MULTIDAY_DEFAULT)
        self.assertIs(doc["inventory_logistics_only"], True)
        self.assertIs(doc["agronomic_ready"], False)
        self.assertIs(doc["nutrient_dosing_recommendation_allowed"], False)
        self.assertIs(doc["physical_operation_authorized"], False)
        self.assertIs(doc["physical_flight_ready"], False)
        self.assertIs(doc["habitability_assessed"], False)
        self.assertEqual(doc["sustainability"], "not_assessed")

        ms = doc["multiday_storm_sequence_analysis"]
        self.assertEqual(len(ms["sequence_days"]), 3)
        self.assertEqual(ms["sequence_days"][0]["makeup_outage_minutes"], [1140, 1320])
        self.assertEqual(ms["sequence_days"][1]["outage_intervals"], [12, 13, 14, 15, 16, 17, 18])

        gov = ms["governing_day2_c_min_summary"]
        self.assertEqual(gov["lowest_day2_c_min_kwh"], "112.333333")
        self.assertEqual(gov["governing_case_id"], "wet__augmented_bio")
        self.assertEqual(gov["governing_day2_c_min_kwh"], "135.421655")
        self.assertEqual(gov["minimal_integer_pack_surviving_day2_7h_kwh"], "136")
        self.assertIs(gov["pack_135kwh_survives_all_6_cases_day2_7h"], False)
        self.assertIs(gov["pack_140kwh_survives_all_6_cases_day2_7h"], True)
        self.assertEqual(
            gov["all_six_day2_c_min_kwh"],
            {
                "dry__baseline_bio": "112.333333",
                "dry__augmented_bio": "113.20399",
                "shoulder__baseline_bio": "119.444444",
                "shoulder__augmented_bio": "120.315101",
                "wet__baseline_bio": "134.333333",
                "wet__augmented_bio": "135.421655",
            },
        )

        r135 = ms["pack_tier_rollups"]["135_kwh"]
        r136 = ms["pack_tier_rollups"]["136_kwh"]
        r140 = ms["pack_tier_rollups"]["140_kwh"]
        self.assertEqual(r135["cases_surviving_day2_7h_outage"], 5)
        self.assertEqual(r135["max_day2_shed_critical_kwh"], "0.379489")
        self.assertEqual(r136["cases_zero_critical_shed_all_3_days"], 6)
        self.assertEqual(r140["cases_zero_critical_shed_all_3_days"], 6)
        self.assertEqual(r140["max_3day_total_shed_critical_kwh"], "0")
        self.assertEqual(r140["max_3day_water_shortfall_at_baseline_40l_l"], "14")
        self.assertEqual(r140["max_3day_water_below_reserve_intervals_at_baseline_40l"], 57)

        # Direct independent indoor.simulate_day cross-check on Day 1 -> Day 2 -> Day 3 water carry.
        base_cfg = load_indoor_scenario(DEFAULT_INDOOR_CONFIG_PATH)
        seq_raw = json.loads(DEFAULT_STORM_SEQUENCE_PATH.read_text(encoding="utf-8"))
        cfg1 = copy.deepcopy(base_cfg)
        cfg1["battery"]["capacity_kwh"] = 140.0
        cfg1["water"]["initial_stock_l"] = 94.0
        sim1 = simulate_day(cfg1, makeup_outage=seq_raw["days"][0]["makeup_outage"])
        cfg2 = copy.deepcopy(cfg1)
        cfg2["battery"]["initial_charge_kwh"] = sim1["energy_summary"]["battery_final_charge_kwh"]
        cfg2["water"]["initial_stock_l"] = sim1["water_summary"]["final_stock_l"]
        cfg2["grid"]["available_by_interval"] = seq_raw["days"][1]["grid_available_by_interval"]
        sim2 = simulate_day(cfg2)
        cfg3 = copy.deepcopy(cfg1)
        cfg3["battery"]["initial_charge_kwh"] = sim2["energy_summary"]["battery_final_charge_kwh"]
        cfg3["water"]["initial_stock_l"] = sim2["water_summary"]["final_stock_l"]
        sim3 = simulate_day(cfg3)
        self.assertEqual(sim1["water_summary"]["shortfall_l"], 0.0)
        self.assertEqual(sim2["water_summary"]["shortfall_l"], 0.0)
        self.assertEqual(sim3["water_summary"]["shortfall_l"], 0.0)
        self.assertEqual(
            sim1["water_summary"]["below_reserve_intervals"]
            + sim2["water_summary"]["below_reserve_intervals"]
            + sim3["water_summary"]["below_reserve_intervals"],
            0,
        )

    def test_variants_hybrid_generator_water_prefill_and_30d_inventory_sim(self):
        doc = json.loads(MULTIDAY_FILE.read_text(encoding="utf-8"))

        # 1. Operational variants (+1 Pocket Pal & CTL-01 midday vs overnight split).
        variants = doc["multiday_operational_variants"]
        p1_runs = {
            r["setpoint_id"]: r
            for r in variants["wet_plus1_pocket_pal_3day_carry"]["runs"]
        }
        self.assertEqual(
            p1_runs["default_80_5kwh_10kw"]["results_by_pack_and_bio_mode"]["140_kwh"][
                "baseline_bio"
            ]["three_day_totals"]["total_shed_critical_kwh"],
            "19.351147",
        )
        self.assertEqual(
            p1_runs["practical_92kwh_12kw"]["results_by_pack_and_bio_mode"]["140_kwh"][
                "augmented_bio"
            ]["three_day_totals"]["total_shed_critical_kwh"],
            "0",
        )
        self.assertEqual(
            p1_runs["practical_92kwh_12kw"]["results_by_pack_and_bio_mode"]["135_kwh"][
                "augmented_bio"
            ]["three_day_totals"]["day2_shed_critical_kwh"],
            "0.379489",
        )

        ctl_cases = {
            c["case_id"]: c["results_by_pack"]
            for c in variants["ctl01_midday_vs_overnight_split_3day_carry"]["cases"]
        }
        self.assertEqual(len(ctl_cases), len(SEASON_MODES) * len(BIO_MODES))
        self.assertEqual(
            ctl_cases["wet__baseline_bio"]["140_kwh"]["full_midday_35_083333_kwh"][
                "total_shed_critical_kwh"
            ],
            "38.303647",
        )
        self.assertEqual(
            ctl_cases["wet__augmented_bio"]["140_kwh"][
                "overnight_split_12kwh_solar_plus_23_083333kwh_grid"
            ]["total_shed_critical_kwh"],
            "0",
        )

        # 2. Hybrid 135/140 kWh + 25 kW generator & water pre-fill.
        hyb = doc["hybrid_generator_and_water_prefill_comparison"]
        self.assertEqual(hyb["generator_rating_kw"], "25")
        self.assertEqual(
            hyb["nominal_3day_sequence"]["max_hybrid_3day_fuel_135kwh_l"], "0.113847"
        )
        self.assertEqual(
            hyb["nominal_3day_sequence"]["max_hybrid_3day_fuel_140kwh_l"], "0"
        )
        self.assertEqual(
            hyb["hurricane_squall_day2_sensitivity"]["max_standalone_3day_shed_140kwh_kwh"],
            "52.386762",
        )
        self.assertEqual(
            hyb["hurricane_squall_day2_sensitivity"]["max_hybrid_3day_fuel_140kwh_l"],
            "15.716029",
        )
        wp = hyb["water_prefill_3day_governing_targets"]
        self.assertEqual(wp["zero_shed_140kwh_or_hybrid_zero_shortfall_l"], "54")
        self.assertEqual(wp["zero_shed_140kwh_or_hybrid_reserve_protected_l"], "94")
        self.assertEqual(wp["standalone_135kwh_zero_shortfall_l"], "54.294484")
        self.assertEqual(wp["standalone_135kwh_reserve_protected_l"], "94.294484")
        self.assertEqual(wp["standalone_90kwh_zero_shortfall_l"], "141.932131")
        self.assertEqual(wp["standalone_90kwh_reserve_protected_l"], "181.932131")

        # 3. 30-day closed-loop nutrient salt inventory simulation.
        inv = doc["nutrient_30d_closed_loop_inventory_sim"]
        self.assertIs(inv["inventory_logistics_only"], True)
        self.assertIs(inv["nutrient_dosing_recommendation_allowed"], False)
        self.assertIs(inv["agronomic_ready"], False)
        self.assertEqual(inv["horizon_days"], INVENTORY_SIM_DAYS)
        self.assertEqual(inv["hurricane_delivery_delay_perturbations_days"], [-2, 0, 2])
        self.assertEqual(inv["summary"]["total_trajectories_simulated"], 54)
        self.assertEqual(inv["summary"]["salt_a_stockout_trajectories"], 0)
        self.assertEqual(inv["summary"]["salt_b_stockout_trajectories"], 3)
        self.assertEqual(
            inv["summary"]["salt_b_d1_l14_stockout_days_by_delay"],
            {"-2d": 3, "0d": 5, "+2d": 7},
        )
        self.assertEqual(inv["summary"]["salt_b_d1_l7_plus2d_min_closing_stock_kg"], "0")
        self.assertEqual(inv["summary"]["salt_b_d1_l7_plus2d_below_reserve_days"], 11)
        self.assertEqual(inv["summary"]["salt_a_d1_l14_plus2d_min_closing_stock_kg"], "10")

        for item_key in ("nutrient_salt_a", "nutrient_salt_b"):
            item = inv["items"][item_key]
            init_s = Decimal(item["initial_stock_kg"])
            self.assertEqual(len(item["trajectories"]), 27)
            for tr in item["trajectories"]:
                self.assertTrue(tr["mass_balance_verified"])
                self.assertEqual(len(tr["daily_series"]["closing_stock_kg"]), 30)
                self.assertEqual(
                    fmt_decimal(
                        init_s
                        + Decimal(tr["total_received_30d_kg"])
                        - Decimal(tr["total_consumed_30d_kg"])
                    ),
                    tr["closing_stock_day30_kg"],
                )
                self.assertEqual(
                    fmt_decimal(
                        Decimal(tr["total_consumed_30d_kg"])
                        + Decimal(tr["total_unmet_demand_30d_kg"])
                    ),
                    tr["total_demand_30d_kg"],
                )

    def test_dynamic_prose_interpolation_matches_json_fields_verbatim(self):
        """Every decimal number appearing in narrative/summary strings MUST match JSON fields verbatim."""
        doc = json.loads(MULTIDAY_FILE.read_text(encoding="utf-8"))
        structured_nums = _collect_structured_numeric_tokens(doc)

        prose_entries = [
            ("disclaimer", doc["disclaimer"]),
            *[(f"gates[{i}]", g) for i, g in enumerate(doc["gates"])],
            (
                "multiday.rationale",
                doc["multiday_storm_sequence_analysis"]["governing_day2_c_min_summary"][
                    "rationale"
                ],
            ),
            (
                "plus1.summary",
                doc["multiday_operational_variants"]["wet_plus1_pocket_pal_3day_carry"][
                    "summary"
                ],
            ),
            (
                "ctl01.summary",
                doc["multiday_operational_variants"][
                    "ctl01_midday_vs_overnight_split_3day_carry"
                ]["summary"],
            ),
            (
                "hybrid.tradeoff_summary",
                doc["hybrid_generator_and_water_prefill_comparison"]["tradeoff_summary"],
            ),
            (
                "inventory.narrative",
                doc["nutrient_30d_closed_loop_inventory_sim"]["summary"]["narrative"],
            ),
        ]
        total_checked = 0
        for label, text in prose_entries:
            nums = _extract_prose_decimal_numbers(text)
            total_checked += len(nums)
            missing = [n for n in nums if n not in structured_nums]
            self.assertEqual(
                missing,
                [],
                f"{label} contains decimal numbers not matching structured JSON fields: {missing}",
            )
        self.assertGreaterEqual(total_checked, 40)

        # Also verify key interpolated metrics in operations-contribution.json match multiday JSON verbatim.
        contrib = json.loads(CONTRIB_FILE.read_text(encoding="utf-8"))
        storm_gate = contrib["gates"][5]
        gov = doc["multiday_storm_sequence_analysis"]["governing_day2_c_min_summary"]
        r135 = doc["multiday_storm_sequence_analysis"]["pack_tier_rollups"]["135_kwh"]
        hyb = doc["hybrid_generator_and_water_prefill_comparison"]
        for expected_val in (
            gov["lowest_day2_c_min_kwh"],
            gov["governing_day2_c_min_kwh"],
            r135["max_day2_shed_critical_kwh"],
            hyb["nominal_3day_sequence"]["max_hybrid_3day_fuel_135kwh_l"],
            hyb["hurricane_squall_day2_sensitivity"]["max_hybrid_3day_fuel_140kwh_l"],
            hyb["water_prefill_3day_governing_targets"][
                "zero_shed_140kwh_or_hybrid_zero_shortfall_l"
            ],
            hyb["water_prefill_3day_governing_targets"][
                "zero_shed_140kwh_or_hybrid_reserve_protected_l"
            ],
        ):
            self.assertIn(expected_val, storm_gate)

    def test_contribution_v5_contract_validation_and_mutation_rejection(self):
        scenario, scenario_sha = load_scenario(DEFAULT_SCENARIO_V7_PATH)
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
        self.assertEqual(contrib["scenario_sha256"], PINNED_SCENARIO_V7_SHA256)
        self.assertEqual(contrib["generated_by"], GENERATED_BY_V7_DEFAULT)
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
        bad_ref["tasks"][0]["source_ref"] = "examples/settlement-007/does-not-exist.json"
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
        chk_multi = _run_mod("floridafarm.multiday_storm_and_inventory", "check")
        self.assertEqual(chk_multi.returncode, 0, chk_multi.stderr + chk_multi.stdout)
        self.assertIn("OK:", chk_multi.stdout)

        chk_s7 = _run_mod("floridafarm.settlement_007", "check")
        self.assertEqual(chk_s7.returncode, 0, chk_s7.stderr + chk_s7.stdout)
        self.assertIn("OK:", chk_s7.stdout)

        with tempfile.TemporaryDirectory() as td:
            tmp_multi = Path(td) / "multiday.json"
            tmp_contrib = Path(td) / "contrib.json"
            p1, _ = emit_multiday_storm_and_inventory(tmp_multi)
            self.assertEqual(p1, MULTIDAY_FILE.read_bytes())
            p2, p3, _, _ = emit_settlement_007(
                tmp_contrib, multiday_out_path=tmp_multi
            )
            self.assertEqual(p2, CONTRIB_FILE.read_bytes())
            self.assertEqual(p3, MULTIDAY_FILE.read_bytes())

        # Zero /workspace/ host paths in emitted JSON and docs.
        ws_needle = "/" + "workspace/"
        for path in (
            MULTIDAY_FILE,
            CONTRIB_FILE,
            DOC_FILE,
            DEFAULT_SCENARIO_V7_PATH,
        ):
            self.assertTrue(path.is_file(), str(path))
            self.assertNotIn(ws_needle, path.read_text(encoding="utf-8"), str(path))


if __name__ == "__main__":
    unittest.main()
