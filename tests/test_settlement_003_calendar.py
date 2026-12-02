"""Tests for the Phase 4 settlement-003 rural Florida weekly operations calendar."""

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
from floridafarm.farm_operations import (  # noqa: E402
    FLORIDA_SITE_ID,
    PINNED_SCENARIO_V3_BYTES,
    PINNED_SCENARIO_V3_SHA256,
)
from floridafarm.indoor import load_indoor_scenario, simulate_day  # noqa: E402
from floridafarm.operations_calendar import (  # noqa: E402
    ACTIVE_PERFORMER_CLASSES,
    CALENDAR_SCHEMA,
    GENERATED_BY_CALENDAR_DEFAULT,
    OPERATING_DAYS,
    OUTDOOR_TASK_IDS,
    PINNED_FARM_TASKS_BYTES,
    PINNED_FARM_TASKS_SHA256,
    PINNED_HUB_COMMIT,
    PINNED_HUB_COMMIT_FULL,
    PINNED_INDOOR_STORM_BYTES,
    PINNED_INDOOR_STORM_SHA256,
    PINNED_OPERATIONS_CONTRIBUTION_BYTES,
    PINNED_OPERATIONS_CONTRIBUTION_SHA256,
    PINNED_SITE_SUMMARY_BYTES,
    PINNED_SITE_SUMMARY_SHA256,
    PINNED_TASK_ASSIGNMENTS_BYTES,
    PINNED_TASK_ASSIGNMENTS_SHA256,
    PINNED_YARD_SCHEDULE_BYTES,
    PINNED_YARD_SCHEDULE_SHA256,
    SEASON_IDS,
    WET_SEASON_OUTDOOR_CUTOFF_MINUTE,
    build_weekly_operations_calendar,
    emit_operations_calendar,
    validate_weekly_operations_calendar,
)
from floridafarm.settlement import (  # noqa: E402
    DEFAULT_INDOOR_CONFIG_PATH,
    DEFAULT_YARD_TASKS_PATH,
    REPO_ROOT,
)
from floridafarm.settlement_operations import (  # noqa: E402
    OperationsError,
    canonical_json_bytes,
    fmt_decimal,
    sha256_bytes,
)

SCENARIO_V3_FILE = ROOT / "examples/settlement-003/scenario.json"
FARM_TASKS_FILE = ROOT / "examples/settlement-003/farm-operations-tasks.json"
CONTRIBUTION_V3_FILE = ROOT / "examples/settlement-003/operations-contribution.json"
TASK_ASSIGNMENTS_FILE = ROOT / "examples/settlement-003/allocation/task-assignments.csv"
SITE_SUMMARY_FILE = ROOT / "examples/settlement-003/allocation/site-summary.csv"
CALENDAR_FILE = ROOT / "examples/settlement-003/weekly-operations-calendar.json"
CALENDAR_DOC = ROOT / "docs/settlement-003-calendar.md"
SETTLEMENT_V3_DOC = ROOT / "docs/settlement-003.md"

PINNED_CALENDAR_BYTES = 276924
PINNED_CALENDAR_SHA256 = (
    "7e386f9f5b0c5b27afd4e6c11fa18d2fbcb75dbadc5c2591d6164c62da29825e"
)


class Settlement003CalendarTests(unittest.TestCase):
    """Pin vendored Phase 3 CSVs, Phase 4 calendar output, conservation, and charging alignment."""

    def test_vendored_phase3_csv_and_frozen_phase2_sha256_pins(self):
        ta_raw = TASK_ASSIGNMENTS_FILE.read_bytes()
        ss_raw = SITE_SUMMARY_FILE.read_bytes()
        self.assertEqual(len(ta_raw), PINNED_TASK_ASSIGNMENTS_BYTES)
        self.assertEqual(sha256_bytes(ta_raw), PINNED_TASK_ASSIGNMENTS_SHA256)
        self.assertEqual(len(ss_raw), PINNED_SITE_SUMMARY_BYTES)
        self.assertEqual(sha256_bytes(ss_raw), PINNED_SITE_SUMMARY_SHA256)

        # Non-regression of frozen Phase 2 files.
        scen_raw = SCENARIO_V3_FILE.read_bytes()
        ft_raw = FARM_TASKS_FILE.read_bytes()
        oc_raw = CONTRIBUTION_V3_FILE.read_bytes()
        self.assertEqual(len(scen_raw), PINNED_SCENARIO_V3_BYTES)
        self.assertEqual(sha256_bytes(scen_raw), PINNED_SCENARIO_V3_SHA256)
        self.assertEqual(len(ft_raw), PINNED_FARM_TASKS_BYTES)
        self.assertEqual(sha256_bytes(ft_raw), PINNED_FARM_TASKS_SHA256)
        self.assertEqual(len(oc_raw), PINNED_OPERATIONS_CONTRIBUTION_BYTES)
        self.assertEqual(sha256_bytes(oc_raw), PINNED_OPERATIONS_CONTRIBUTION_SHA256)

        # Repo solar-surplus fixtures unchanged.
        yard_raw = DEFAULT_YARD_TASKS_PATH.read_bytes()
        indoor_raw = DEFAULT_INDOOR_CONFIG_PATH.read_bytes()
        self.assertEqual(len(yard_raw), PINNED_YARD_SCHEDULE_BYTES)
        self.assertEqual(sha256_bytes(yard_raw), PINNED_YARD_SCHEDULE_SHA256)
        self.assertEqual(len(indoor_raw), PINNED_INDOOR_STORM_BYTES)
        self.assertEqual(sha256_bytes(indoor_raw), PINNED_INDOOR_STORM_SHA256)

    def test_reemit_calendar_byte_equality_and_sha256_pin(self):
        cal_raw = CALENDAR_FILE.read_bytes()
        self.assertEqual(len(cal_raw), PINNED_CALENDAR_BYTES)
        self.assertEqual(sha256_bytes(cal_raw), PINNED_CALENDAR_SHA256)
        self.assertNotIn(b"\r\n", cal_raw)
        self.assertTrue(cal_raw.endswith(b"\n"))

        rebuilt = build_weekly_operations_calendar(
            scenario_path=SCENARIO_V3_FILE,
            expected_scenario_sha256=PINNED_SCENARIO_V3_SHA256,
            farm_tasks_path=FARM_TASKS_FILE,
            expected_farm_tasks_sha256=PINNED_FARM_TASKS_SHA256,
            task_assignments_path=TASK_ASSIGNMENTS_FILE,
            expected_task_assignments_sha256=PINNED_TASK_ASSIGNMENTS_SHA256,
            site_summary_path=SITE_SUMMARY_FILE,
            expected_site_summary_sha256=PINNED_SITE_SUMMARY_SHA256,
            yard_tasks_path=DEFAULT_YARD_TASKS_PATH,
            expected_yard_tasks_sha256=PINNED_YARD_SCHEDULE_SHA256,
            indoor_config_path=DEFAULT_INDOOR_CONFIG_PATH,
            expected_indoor_config_sha256=PINNED_INDOOR_STORM_SHA256,
            repo_root=REPO_ROOT,
        )
        self.assertEqual(validate_weekly_operations_calendar(rebuilt), [])
        self.assertEqual(canonical_json_bytes(rebuilt), cal_raw)

    def test_provenance_pins_and_framing_disclaimers(self):
        cal = json.loads(CALENDAR_FILE.read_text(encoding="utf-8"))
        self.assertEqual(cal["schema"], CALENDAR_SCHEMA)
        self.assertEqual(cal["scenario_id"], "settlement-003")
        self.assertEqual(cal["site_id"], FLORIDA_SITE_ID)
        self.assertEqual(cal["operating_days"], list(OPERATING_DAYS))
        self.assertEqual(cal["generated_by"], GENERATED_BY_CALENDAR_DEFAULT)
        self.assertIs(cal["synthetic"], True)
        self.assertIs(cal["agronomic_claim_allowed"], False)
        self.assertIs(cal["electrical_design_claim_allowed"], False)
        self.assertIs(cal["autonomous_field_equipment_readiness_claimed"], False)
        self.assertIs(cal["physical_operation_authorized"], False)
        self.assertEqual(cal["sustainability"], "not_assessed")

        prov = cal["provenance"]
        self.assertEqual(prov["hub_commit"], PINNED_HUB_COMMIT)
        self.assertEqual(prov["hub_commit_full"], PINNED_HUB_COMMIT_FULL)
        self.assertEqual(
            prov["inputs"]["task_assignments_csv"]["sha256"],
            PINNED_TASK_ASSIGNMENTS_SHA256,
        )
        self.assertEqual(
            prov["inputs"]["site_summary_csv"]["sha256"],
            PINNED_SITE_SUMMARY_SHA256,
        )
        self.assertEqual(
            prov["inputs"]["farm_operations_tasks"]["sha256"],
            PINNED_FARM_TASKS_SHA256,
        )
        self.assertEqual(
            prov["inputs"]["yard_schedule_fixture"]["sha256"],
            PINNED_YARD_SCHEDULE_SHA256,
        )
        self.assertEqual(
            prov["inputs"]["indoor_storm_fixture"]["sha256"],
            PINNED_INDOOR_STORM_SHA256,
        )
        self.assertEqual(
            prov["inputs"]["scenario"]["sha256"],
            PINNED_SCENARIO_V3_SHA256,
        )

    def test_exact_per_task_per_performer_and_annual_weighted_conservation(self):
        cal = json.loads(CALENDAR_FILE.read_text(encoding="utf-8"))
        with TASK_ASSIGNMENTS_FILE.open(encoding="utf-8", newline="") as fh:
            fl_rows = [
                r
                for r in csv.DictReader(fh)
                if r["site_id"] == FLORIDA_SITE_ID
            ]
        self.assertEqual(len(fl_rows), 26)
        csv_demand_by_task = {r["task_id"]: Decimal(r["demand_hours"]) for r in fl_rows}
        csv_class_by_task = {
            r["task_id"]: r["assigned_performer_classes"] for r in fl_rows
        }

        farm_catalog = json.loads(FARM_TASKS_FILE.read_text(encoding="utf-8"))
        parcel_by_id = {t["task_id"]: t for t in farm_catalog["tasks"]}
        self.assertEqual(len(parcel_by_id), 9)

        expected_season_totals = {
            "baseline": {
                "total": Decimal("84.75"),
                "parcel": Decimal("39"),
                "cross_repo": Decimal("45.75"),
                "automated": Decimal("56.75"),
                "crew": Decimal("28"),
                "by_class": {
                    "construction_equipment": Decimal("23"),
                    "crew": Decimal("28"),
                    "drone": Decimal("5"),
                    "fabrication_bay": Decimal("11.25"),
                    "humanoid": Decimal("6"),
                    "software_agent": Decimal("11.5"),
                },
            },
            "wet_season": {
                "total": Decimal("80.75"),
                "parcel": Decimal("35"),
                "cross_repo": Decimal("45.75"),
                "automated": Decimal("55.75"),
                "crew": Decimal("25"),
                "by_class": {
                    "construction_equipment": Decimal("21.5"),
                    "crew": Decimal("25"),
                    "drone": Decimal("5.5"),
                    "fabrication_bay": Decimal("11.25"),
                    "humanoid": Decimal("6"),
                    "software_agent": Decimal("11.5"),
                },
            },
            "dry_season": {
                "total": Decimal("86.75"),
                "parcel": Decimal("41"),
                "cross_repo": Decimal("45.75"),
                "automated": Decimal("57.25"),
                "crew": Decimal("29.5"),
                "by_class": {
                    "construction_equipment": Decimal("23.75"),
                    "crew": Decimal("29.5"),
                    "drone": Decimal("4.75"),
                    "fabrication_bay": Decimal("11.25"),
                    "humanoid": Decimal("6"),
                    "software_agent": Decimal("11.5"),
                },
            },
        }

        per_season_task_hours: dict[str, dict[str, Decimal]] = {}
        for season_id in SEASON_IDS:
            season = cal["seasons"][season_id]
            days = season["days"]
            self.assertEqual([d["day"] for d in days], list(OPERATING_DAYS))

            slot_hours_by_task: dict[str, Decimal] = {}
            slot_hours_by_class: dict[str, Decimal] = {
                p: Decimal("0") for p in ACTIVE_PERFORMER_CLASSES
            }
            for d in days:
                day_sum = Decimal("0")
                for slot in d["slots"]:
                    dur = Decimal(slot["end_minute"] - slot["start_minute"]) / Decimal(60)
                    self.assertEqual(fmt_decimal(dur), slot["hours"])
                    day_sum += dur
                    tid = slot["task_id"]
                    pclass = slot["performer_class"]
                    self.assertEqual(pclass, csv_class_by_task[tid])
                    slot_hours_by_task[tid] = slot_hours_by_task.get(tid, Decimal("0")) + dur
                    slot_hours_by_class[pclass] += dur
                    if season_id == "wet_season" and tid in OUTDOOR_TASK_IDS:
                        self.assertLessEqual(
                            slot["end_minute"], WET_SEASON_OUTDOOR_CUTOFF_MINUTE
                        )
                self.assertEqual(fmt_decimal(day_sum), d["work_hours_total"])

            self.assertEqual(set(slot_hours_by_task.keys()), set(csv_demand_by_task.keys()))
            for tid, base_h in csv_demand_by_task.items():
                if season_id == "baseline" or tid not in parcel_by_id:
                    expected_h = base_h
                elif season_id == "wet_season":
                    expected_h = base_h * Decimal(parcel_by_id[tid]["wet_season_factor"])
                else:
                    expected_h = base_h * Decimal(parcel_by_id[tid]["dry_season_factor"])
                self.assertEqual(slot_hours_by_task[tid], expected_h, f"{season_id} {tid}")

            exp = expected_season_totals[season_id]
            summary = season["summary"]
            self.assertEqual(Decimal(summary["total_work_hours"]), exp["total"])
            self.assertEqual(Decimal(summary["parcel_work_hours"]), exp["parcel"])
            self.assertEqual(Decimal(summary["cross_repo_work_hours"]), exp["cross_repo"])
            self.assertEqual(Decimal(summary["automated_hours"]), exp["automated"])
            self.assertEqual(Decimal(summary["crew_hours"]), exp["crew"])
            self.assertEqual(Decimal(summary["unallocated_hours"]), Decimal("0"))
            self.assertEqual(summary["performer_slot_overlaps"], 0)
            for pclass, exp_h in exp["by_class"].items():
                self.assertEqual(slot_hours_by_class[pclass], exp_h)
                self.assertEqual(
                    Decimal(summary["hours_by_performer_class"][pclass]), exp_h
                )
            per_season_task_hours[season_id] = slot_hours_by_task

        # Verify weighted annual conservation (4 * wet + 8 * dry) / 12 == baseline
        # across totals, every performer class, and every single one of the 26 tasks.
        for tid in csv_demand_by_task:
            weighted = (
                Decimal(4) * per_season_task_hours["wet_season"][tid]
                + Decimal(8) * per_season_task_hours["dry_season"][tid]
            ) / Decimal(12)
            self.assertEqual(weighted, per_season_task_hours["baseline"][tid], tid)

        # Verify wet-season shifts and dry-season expansion explicitly.
        self.assertGreater(
            per_season_task_hours["wet_season"][
                "rural-florida-agriculture:parcel-hurricane-prep-debris-clearance"
            ],
            per_season_task_hours["baseline"][
                "rural-florida-agriculture:parcel-hurricane-prep-debris-clearance"
            ],
        )
        self.assertGreater(
            per_season_task_hours["wet_season"][
                "rural-florida-agriculture:parcel-retention-pond-ditch-maintenance"
            ],
            per_season_task_hours["baseline"][
                "rural-florida-agriculture:parcel-retention-pond-ditch-maintenance"
            ],
        )
        for dry_expanded_tid in (
            "rural-florida-agriculture:parcel-palmetto-scrub-clearing",
            "rural-florida-agriculture:parcel-fencing-post-holes",
            "rural-florida-agriculture:parcel-irrigation-trenching",
            "rural-florida-agriculture:parcel-raised-bed-shaping",
        ):
            self.assertLess(
                per_season_task_hours["wet_season"][dry_expanded_tid],
                per_season_task_hours["baseline"][dry_expanded_tid],
            )
            self.assertGreater(
                per_season_task_hours["dry_season"][dry_expanded_tid],
                per_season_task_hours["baseline"][dry_expanded_tid],
            )

        # Wet-season outdoor work finishes strictly by 10:00 (600 min) ahead of afternoon storms.
        self.assertEqual(
            cal["seasons"]["wet_season"]["summary"]["latest_outdoor_end_minute"], 600
        )
        self.assertEqual(
            cal["seasons"]["wet_season"]["summary"]["latest_outdoor_end_hhmm"], "10:00"
        )
        self.assertTrue(cal["annual_weighted_check"]["all_tasks_conserved"])
        self.assertTrue(cal["annual_weighted_check"]["total_hours"]["matches_baseline"])

    def test_solar_surplus_charging_blocks_strictly_inside_yard_and_sim_windows(self):
        cal = json.loads(CALENDAR_FILE.read_text(encoding="utf-8"))
        yard_doc = json.loads(DEFAULT_YARD_TASKS_PATH.read_text(encoding="utf-8"))
        sim = simulate_day(load_indoor_scenario(DEFAULT_INDOOR_CONFIG_PATH))

        curtailed_intervals = [
            iv for iv in sim["intervals"] if iv["solar_curtailed_kwh"] > 0
        ]
        sim_start = min(iv["start_minute"] for iv in curtailed_intervals)
        sim_end = max(iv["end_minute"] for iv in curtailed_intervals)
        self.assertEqual((sim_start, sim_end), (540, 840))

        # Active yard-schedule tasks served by midday curtailed solar.
        served_yard = [
            t
            for t in yard_doc["tasks"]
            if t["start_minute"] >= sim_start and t["end_minute"] <= sim_end
        ]
        yard_start = min(t["start_minute"] for t in served_yard)
        yard_end = max(t["end_minute"] for t in served_yard)
        self.assertEqual((yard_start, yard_end), (600, 750))

        # Check every charging block across all 3 seasons and all 6 operating days.
        for season_id in SEASON_IDS:
            for day_obj in cal["seasons"][season_id]["days"]:
                blocks = day_obj["charging_blocks"]
                self.assertEqual(len(blocks), 2)
                performers = {b["performer_class"] for b in blocks}
                self.assertEqual(performers, {"construction_equipment", "drone"})
                for block in blocks:
                    bs = block["start_minute"]
                    be = block["end_minute"]
                    self.assertGreaterEqual(bs, yard_start)
                    self.assertLessEqual(be, yard_end)
                    self.assertGreaterEqual(bs, sim_start)
                    self.assertLessEqual(be, sim_end)
                    self.assertTrue(block["within_yard_schedule_window"])
                    self.assertTrue(block["within_curtailed_solar_window"])

                    # Verify no work slot for the same performer overlaps charging.
                    for slot in day_obj["slots"]:
                        if slot["performer_class"] == block["performer_class"]:
                            self.assertTrue(
                                slot["end_minute"] <= bs or slot["start_minute"] >= be,
                                f"{season_id} {day_obj['day']} overlap {slot['slot_id']} vs {block['block_id']}",
                            )

    def test_cli_emit_operations_calendar_and_fail_closed_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_path = root / "weekly-operations-calendar.json"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = main(
                    [
                        "emit-operations-calendar",
                        "--expect-task-assignments-sha256",
                        PINNED_TASK_ASSIGNMENTS_SHA256,
                        "--expect-site-summary-sha256",
                        PINNED_SITE_SUMMARY_SHA256,
                        "--expect-farm-tasks-sha256",
                        PINNED_FARM_TASKS_SHA256,
                        "--expect-yard-tasks-sha256",
                        PINNED_YARD_SCHEDULE_SHA256,
                        "--out",
                        str(out_path),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertEqual(out_path.read_bytes(), CALENDAR_FILE.read_bytes())
            self.assertIn(PINNED_CALENDAR_SHA256, stdout.getvalue())

            # Bad CSV SHA-256 fails closed.
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
                main(
                    [
                        "emit-operations-calendar",
                        "--expect-task-assignments-sha256",
                        "0" * 64,
                        "--out",
                        str(root / "bad.json"),
                    ]
                )
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("SHA-256", stderr.getvalue())

            # Output path colliding with an input file fails closed.
            with self.assertRaisesRegex(OperationsError, "distinct"):
                emit_operations_calendar(FARM_TASKS_FILE)

            # Symlink output path fails closed.
            link_target = root / "link.json"
            os.symlink(root / "real.json", link_target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                emit_operations_calendar(link_target)

    def test_validator_rejects_tampered_calendar(self):
        base = json.loads(CALENDAR_FILE.read_text(encoding="utf-8"))

        # Charging block pushed outside yard-schedule active window [600, 750].
        bad_charge = copy.deepcopy(base)
        bad_charge["seasons"]["baseline"]["days"][0]["charging_blocks"][1]["end_minute"] = 810
        self.assertTrue(validate_weekly_operations_calendar(bad_charge))

        # Wet-season outdoor slot moved past pre-storm cutoff (600).
        bad_wet = copy.deepcopy(base)
        for slot in bad_wet["seasons"]["wet_season"]["days"][0]["slots"]:
            if slot["location_class"] == "outdoor":
                slot["start_minute"] = 600
                slot["end_minute"] = 720
                break
        self.assertTrue(validate_weekly_operations_calendar(bad_wet))

        # Conservation tamper on a single task slot.
        bad_hours = copy.deepcopy(base)
        bad_hours["seasons"]["dry_season"]["days"][0]["slots"][0]["hours"] = "99"
        self.assertTrue(validate_weekly_operations_calendar(bad_hours))

    def test_docs_record_pinned_digests_and_commands(self):
        cal_doc = CALENDAR_DOC.read_text(encoding="utf-8")
        s3_doc = SETTLEMENT_V3_DOC.read_text(encoding="utf-8")
        for digest in (
            PINNED_TASK_ASSIGNMENTS_SHA256,
            PINNED_SITE_SUMMARY_SHA256,
            PINNED_CALENDAR_SHA256,
        ):
            self.assertIn(digest, cal_doc)
            self.assertIn(digest, s3_doc)
        self.assertIn("emit-operations-calendar", cal_doc)
        self.assertIn("config/yard-schedule-example.json", cal_doc)
        self.assertIn("not_assessed", cal_doc)
        self.assertIn(PINNED_HUB_COMMIT, cal_doc)


if __name__ == "__main__":
    unittest.main()
