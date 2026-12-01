"""Tests for the synthetic settlement-003 farm task catalog and operations contribution."""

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
    DRY_SEASON_MONTHS,
    FARM_TASKS_SCHEMA,
    FLORIDA_SITE_ID,
    GENERATED_BY_V3_DEFAULT,
    OPERATIONS_MODULE_PATH,
    PINNED_OPERATIONS_MODULE_BYTES,
    PINNED_OPERATIONS_MODULE_SHA256,
    PINNED_SCENARIO_V3_BYTES,
    PINNED_SCENARIO_V3_ID,
    PINNED_SCENARIO_V3_SHA256,
    WET_SEASON_MONTHS,
    build_settlement_003_artifacts,
    emit_settlement_003,
    validate_farm_operations_tasks,
)
from floridafarm.settlement import (  # noqa: E402
    PINNED_SCENARIO_SHA256 as PINNED_V1_SCENARIO_SHA256,
    REPO_NAME,
    REPO_ROOT,
    ZONE_ID,
)
from floridafarm.settlement_multisite import (  # noqa: E402
    PINNED_SCENARIO_V2_SHA256,
)
from floridafarm.settlement_operations import (  # noqa: E402
    CONTRIBUTION_SCHEMA,
    OperationsError,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    sha256_bytes,
    validate_contribution,
)

SCENARIO_V3_FILE = ROOT / "examples/settlement-003/scenario.json"
FARM_TASKS_FILE = ROOT / "examples/settlement-003/farm-operations-tasks.json"
CONTRIBUTION_V3_FILE = ROOT / "examples/settlement-003/operations-contribution.json"
SETTLEMENT_V3_DOC = ROOT / "docs/settlement-003.md"

PINNED_FARM_TASKS_BYTES = 16226
PINNED_FARM_TASKS_SHA256 = (
    "3d9b6ab6e8be44a99de552fd6c87ce22aa9fc5c05b51da4e26e9010bb0c0075e"
)
PINNED_CONTRIBUTION_V3_BYTES = 12580
PINNED_CONTRIBUTION_V3_SHA256 = (
    "060cced164d3326b0cce23c1f724e732efbc2a6c3afd5b0e9a3483e629b92ff2"
)

PINNED_V1_CONTRIBUTION_SHA256 = (
    "d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c"
)
PINNED_V2_CONTRIBUTION_SHA256 = (
    "7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08"
)
PINNED_V2_CALORIC_SHA256 = (
    "d9a52673b0e6c414cd12bdbe8ce3c75112e85dd97e62d2587ad752e6bdb56160"
)


class SettlementOperationsPinsAndValidationTests(unittest.TestCase):
    """Pin vendored settlement-003 inputs, emitted outputs, and contract checks."""

    def test_vendored_scenario_and_operations_module_sha256_pins(self):
        scen_raw = SCENARIO_V3_FILE.read_bytes()
        self.assertEqual(len(scen_raw), PINNED_SCENARIO_V3_BYTES)
        self.assertEqual(sha256_bytes(scen_raw), PINNED_SCENARIO_V3_SHA256)

        scenario, digest = load_scenario(SCENARIO_V3_FILE)
        self.assertEqual(digest, PINNED_SCENARIO_V3_SHA256)
        self.assertEqual(scenario["scenario_id"], PINNED_SCENARIO_V3_ID)
        self.assertIn(FLORIDA_SITE_ID, {s["site_id"] for s in scenario["sites"]})

        mod_raw = OPERATIONS_MODULE_PATH.read_bytes()
        self.assertEqual(len(mod_raw), PINNED_OPERATIONS_MODULE_BYTES)
        self.assertEqual(sha256_bytes(mod_raw), PINNED_OPERATIONS_MODULE_SHA256)

    def test_reemit_byte_equality_and_sha256_pins_for_both_json_files(self):
        tasks_raw = FARM_TASKS_FILE.read_bytes()
        contrib_raw = CONTRIBUTION_V3_FILE.read_bytes()

        self.assertEqual(len(tasks_raw), PINNED_FARM_TASKS_BYTES)
        self.assertEqual(sha256_bytes(tasks_raw), PINNED_FARM_TASKS_SHA256)
        self.assertNotIn(b"\r\n", tasks_raw)
        self.assertTrue(tasks_raw.endswith(b"\n"))

        self.assertEqual(len(contrib_raw), PINNED_CONTRIBUTION_V3_BYTES)
        self.assertEqual(sha256_bytes(contrib_raw), PINNED_CONTRIBUTION_V3_SHA256)
        self.assertNotIn(b"\r\n", contrib_raw)
        self.assertTrue(contrib_raw.endswith(b"\n"))

        contrib, farm_tasks = build_settlement_003_artifacts(
            scenario_path=SCENARIO_V3_FILE,
            expected_scenario_sha256=PINNED_SCENARIO_V3_SHA256,
            repo_root=REPO_ROOT,
            verify_contribution_refs=True,
        )
        self.assertEqual(canonical_json_bytes(farm_tasks), tasks_raw)
        self.assertEqual(canonical_json_bytes(contrib), contrib_raw)

    def test_validate_contribution_with_repo_root_and_task_coverage(self):
        scenario, scenario_sha = load_scenario(SCENARIO_V3_FILE)
        contribution = json.loads(CONTRIBUTION_V3_FILE.read_text(encoding="utf-8"))
        farm_tasks = json.loads(FARM_TASKS_FILE.read_text(encoding="utf-8"))

        self.assertEqual(
            validate_contribution(
                contribution, scenario, scenario_sha, repo_root=REPO_ROOT
            ),
            [],
        )
        self.assertEqual(
            validate_farm_operations_tasks(
                farm_tasks, scenario, scenario_sha, repo_root=REPO_ROOT
            ),
            [],
        )

        self.assertEqual(contribution["schema"], CONTRIBUTION_SCHEMA)
        self.assertEqual(contribution["scenario_id"], PINNED_SCENARIO_V3_ID)
        self.assertEqual(contribution["scenario_sha256"], PINNED_SCENARIO_V3_SHA256)
        self.assertEqual(contribution["repo"], REPO_NAME)
        self.assertEqual(contribution["zone_id"], ZONE_ID)
        self.assertEqual(contribution["generated_by"], GENERATED_BY_V3_DEFAULT)
        self.assertEqual(contribution["capabilities"], [])
        self.assertEqual(contribution["longevity_links"], [])
        self.assertTrue(contribution["longevity_note"].strip())

        tasks = contribution["tasks"]
        self.assertEqual(len(tasks), 15)
        for task in tasks:
            self.assertTrue(task["task_id"].startswith(f"{REPO_NAME}:"))
            self.assertEqual(task["zone_id"], ZONE_ID)
            self.assertEqual(task["longevity_hallmarks"], [])
            self.assertEqual(task["status"], "declared_assumption")
            self.assertTrue((REPO_ROOT / task["source_ref"]).is_file())

        parcel_tasks = [t for t in tasks if t["site_ids"] == [FLORIDA_SITE_ID]]
        self.assertEqual(len(parcel_tasks), 9)
        expected_parcel_skills = {
            f"{REPO_NAME}:parcel-palmetto-scrub-clearing": (
                ["earthmoving_bulk"],
                "S2_human_in_loop",
            ),
            f"{REPO_NAME}:parcel-fencing-post-holes": (
                ["material_transport", "trenching"],
                "S2_human_in_loop",
            ),
            f"{REPO_NAME}:parcel-irrigation-trenching": (
                ["trenching"],
                "S2_human_in_loop",
            ),
            f"{REPO_NAME}:parcel-irrigation-line-maintenance": (
                ["irrigation_maintenance"],
                "S1_supervised_low_risk",
            ),
            f"{REPO_NAME}:parcel-raised-bed-shaping": (
                ["grading"],
                "S1_supervised_low_risk",
            ),
            f"{REPO_NAME}:parcel-planting-harvesting": (
                ["planting_harvesting"],
                "S1_supervised_low_risk",
            ),
            f"{REPO_NAME}:parcel-weekly-crop-scouting": (
                ["crop_scouting"],
                "S1_supervised_low_risk",
            ),
            f"{REPO_NAME}:parcel-retention-pond-ditch-maintenance": (
                ["earthmoving_bulk", "grading"],
                "S2_human_in_loop",
            ),
            f"{REPO_NAME}:parcel-hurricane-prep-debris-clearance": (
                ["lifting_heavy", "material_transport"],
                "S2_human_in_loop",
            ),
        }
        actual_parcel_skills = {
            t["task_id"]: (t["required_skills"], t["safety_class"])
            for t in parcel_tasks
        }
        self.assertEqual(actual_parcel_skills, expected_parcel_skills)

        # Verify CEA coverage across all 6 crewed habitat sites and zero tasks on
        # uncrewed satellite-platform or exploratory_deferred deep-space-ship.
        cea_tasks = [t for t in tasks if FLORIDA_SITE_ID not in t["site_ids"]]
        self.assertEqual(len(cea_tasks), 6)
        site_skill_safety: dict[str, set[tuple[str, str]]] = {
            sid: set() for sid in CREWED_HABITAT_SITES
        }
        for task in cea_tasks:
            self.assertNotIn("satellite-platform", task["site_ids"])
            self.assertNotIn("deep-space-ship", task["site_ids"])
            for sid in task["site_ids"]:
                for skill in task["required_skills"]:
                    site_skill_safety[sid].add((skill, task["safety_class"]))
        for sid in CREWED_HABITAT_SITES:
            self.assertEqual(
                site_skill_safety[sid],
                {
                    ("planting_harvesting", "S1_supervised_low_risk"),
                    ("irrigation_maintenance", "S2_human_in_loop"),
                },
            )

        gates_text = "\n".join(contribution["gates"])
        self.assertIn("BG-001..015", gates_text)
        self.assertIn("not_assessed", gates_text)
        self.assertIn("deep-space-ship", gates_text)

    def test_wet_and_dry_season_factors_and_conservation(self):
        catalog = json.loads(FARM_TASKS_FILE.read_text(encoding="utf-8"))
        self.assertEqual(catalog["schema"], FARM_TASKS_SCHEMA)
        self.assertEqual(catalog["site_id"], FLORIDA_SITE_ID)
        self.assertIs(catalog["synthetic"], True)
        self.assertIs(catalog["agronomic_claim_allowed"], False)
        self.assertIs(catalog["food_security_claim_allowed"], False)
        self.assertIs(catalog["physical_operation_authorized"], False)
        self.assertEqual(catalog["sustainability"], "not_assessed")

        wet_meta = catalog["seasons"]["wet_season"]
        dry_meta = catalog["seasons"]["dry_season"]
        self.assertEqual(wet_meta["months"], list(WET_SEASON_MONTHS))
        self.assertEqual(dry_meta["months"], list(DRY_SEASON_MONTHS))
        self.assertEqual(wet_meta["month_count"], 4)
        self.assertEqual(dry_meta["month_count"], 8)
        self.assertEqual(set(wet_meta["months"]) & set(dry_meta["months"]), set())
        self.assertEqual(len(set(wet_meta["months"]) | set(dry_meta["months"])), 12)

        wet_peaking = {
            f"{REPO_NAME}:parcel-hurricane-prep-debris-clearance",
            f"{REPO_NAME}:parcel-retention-pond-ditch-maintenance",
            f"{REPO_NAME}:parcel-weekly-crop-scouting",
        }
        dry_peaking = {
            f"{REPO_NAME}:parcel-palmetto-scrub-clearing",
            f"{REPO_NAME}:parcel-fencing-post-holes",
            f"{REPO_NAME}:parcel-irrigation-trenching",
            f"{REPO_NAME}:parcel-irrigation-line-maintenance",
            f"{REPO_NAME}:parcel-raised-bed-shaping",
            f"{REPO_NAME}:parcel-planting-harvesting",
        }

        tasks_by_id = {t["task_id"]: t for t in catalog["tasks"]}
        self.assertEqual(set(tasks_by_id.keys()), wet_peaking | dry_peaking)

        total_base = Decimal("0")
        total_wet = Decimal("0")
        total_dry = Decimal("0")
        for tid, task in tasks_by_id.items():
            base = Decimal(task["baseline_hours_per_week"])
            wf = Decimal(task["wet_season_factor"])
            df = Decimal(task["dry_season_factor"])
            wh = Decimal(task["wet_season_hours_per_week"])
            dh = Decimal(task["dry_season_hours_per_week"])
            aw = Decimal(task["annual_weighted_hours_per_week"])

            self.assertGreaterEqual(base, Decimal("1"))
            self.assertLessEqual(base, Decimal("12"))
            self.assertEqual(fmt_decimal(base * wf), fmt_decimal(wh))
            self.assertEqual(fmt_decimal(base * df), fmt_decimal(dh))
            self.assertEqual(
                fmt_decimal((Decimal(4) * wh + Decimal(8) * dh) / Decimal(12)),
                fmt_decimal(aw),
            )
            self.assertEqual(fmt_decimal(aw), fmt_decimal(base))

            if tid in wet_peaking:
                self.assertGreater(wf, Decimal("1"))
                self.assertLess(df, Decimal("1"))
                self.assertGreater(wh, dh)
            else:
                self.assertLess(wf, Decimal("1"))
                self.assertGreater(df, Decimal("1"))
                self.assertGreater(dh, wh)

            total_base += base
            total_wet += wh
            total_dry += dh

        summary = catalog["summary"]
        self.assertEqual(summary["task_count"], 9)
        self.assertEqual(summary["baseline_hours_per_week_total"], fmt_decimal(total_base))
        self.assertEqual(summary["wet_season_hours_per_week_total"], fmt_decimal(total_wet))
        self.assertEqual(summary["dry_season_hours_per_week_total"], fmt_decimal(total_dry))
        self.assertEqual(summary["baseline_hours_per_week_total"], "39")
        self.assertEqual(summary["wet_season_hours_per_week_total"], "35")
        self.assertEqual(summary["dry_season_hours_per_week_total"], "41")
        self.assertEqual(summary["annual_weighted_hours_per_week_total"], "39")

    def test_settlement_001_and_002_artifacts_remain_untouched(self):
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
            sha256_bytes(
                (ROOT / "examples/settlement-002/caloric-sensitivity.json").read_bytes()
            ),
            PINNED_V2_CALORIC_SHA256,
        )

    def test_settlement_003_doc_records_pinned_digests_and_commands(self):
        doc_text = SETTLEMENT_V3_DOC.read_text(encoding="utf-8")
        self.assertIn(PINNED_SCENARIO_V3_SHA256, doc_text)
        self.assertIn(PINNED_OPERATIONS_MODULE_SHA256, doc_text)
        self.assertIn(PINNED_FARM_TASKS_SHA256, doc_text)
        self.assertIn(PINNED_CONTRIBUTION_V3_SHA256, doc_text)
        self.assertIn("emit-settlement-003", doc_text)
        self.assertIn("BG-001..015", doc_text)
        self.assertIn("not_assessed", doc_text)


class SettlementOperationsCliAndFailClosedTests(unittest.TestCase):
    """Verify CLI emission, safety guards, and fail-closed validation behavior."""

    def test_cli_emit_settlement_003_writes_exact_bytes_and_safety_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_path = root / "operations-contribution.json"
            tasks_path = root / "farm-operations-tasks.json"

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = main(
                    [
                        "emit-settlement-003",
                        "--expect-scenario-sha256",
                        PINNED_SCENARIO_V3_SHA256,
                        "--out",
                        str(out_path),
                        "--tasks-out",
                        str(tasks_path),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertEqual(out_path.read_bytes(), CONTRIBUTION_V3_FILE.read_bytes())
            self.assertEqual(tasks_path.read_bytes(), FARM_TASKS_FILE.read_bytes())
            self.assertIn(PINNED_CONTRIBUTION_V3_SHA256, stdout.getvalue())
            self.assertIn(PINNED_FARM_TASKS_SHA256, stdout.getvalue())

            # Bad scenario SHA-256 fails closed.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
                main(
                    [
                        "emit-settlement-003",
                        "--expect-scenario-sha256",
                        "0" * 64,
                        "--out",
                        str(root / "bad-contrib.json"),
                        "--tasks-out",
                        str(root / "bad-tasks.json"),
                    ]
                )
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("SHA-256", stderr.getvalue())

            # Colliding --out and --tasks-out fails closed.
            same = root / "same.json"
            with self.assertRaisesRegex(OperationsError, "distinct"):
                emit_settlement_003(same, tasks_out_path=same)

            # Output colliding with input fails closed.
            with self.assertRaisesRegex(OperationsError, "distinct"):
                emit_settlement_003(SCENARIO_V3_FILE, tasks_out_path=tasks_path)

            # Symlink output path fails closed.
            real_target = root / "real.json"
            link_target = root / "link.json"
            os.symlink(real_target, link_target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                emit_settlement_003(link_target, tasks_out_path=tasks_path)

    def test_validators_fail_closed_on_tampered_inputs(self):
        scenario, scenario_sha = load_scenario(SCENARIO_V3_FILE)
        base_contrib = json.loads(CONTRIBUTION_V3_FILE.read_text(encoding="utf-8"))
        base_tasks = json.loads(FARM_TASKS_FILE.read_text(encoding="utf-8"))

        # Nonexistent source_ref rejected when repo_root is provided.
        bad_ref = copy.deepcopy(base_contrib)
        bad_ref["tasks"][0]["source_ref"] = "config/does-not-exist.json"
        self.assertTrue(
            validate_contribution(bad_ref, scenario, scenario_sha, repo_root=REPO_ROOT)
        )

        # Empty longevity_note rejected when longevity_links is empty.
        no_note = copy.deepcopy(base_contrib)
        no_note["longevity_note"] = ""
        self.assertTrue(
            validate_contribution(no_note, scenario, scenario_sha, repo_root=REPO_ROOT)
        )

        # Tampered wet_season_hours_per_week rejected by farm task catalog validator.
        bad_season = copy.deepcopy(base_tasks)
        bad_season["tasks"][0]["wet_season_hours_per_week"] = "99"
        self.assertTrue(
            validate_farm_operations_tasks(
                bad_season, scenario, scenario_sha, repo_root=REPO_ROOT
            )
        )


if __name__ == "__main__":
    unittest.main()
