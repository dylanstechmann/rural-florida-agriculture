"""Tests for the synthetic multi-day machinery dispatch over curtailed solar."""

import contextlib
import copy
import hashlib
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from floridafarm.cli import main  # noqa: E402
from floridafarm.indoor import (  # noqa: E402
    IndoorScenarioError,
    load_indoor_scenario,
    simulate_day,
)
from floridafarm.indoor_report import render_indoor_json  # noqa: E402
from floridafarm.machinery import (  # noqa: E402
    MACHINERY_DISPATCH_SCHEMA,
    MACHINERY_SCHEDULE_INPUT_SCHEMA,
    MAX_DISPATCH_DAYS,
    MAX_TASKS_PER_DAY,
    ROLE_CLASSES,
    _load_machinery_tasks,
    load_machinery_schedule,
    machinery_dispatch_bytes,
    simulate_machinery_dispatch,
)
from floridafarm.yard import _load_schedule_tasks  # noqa: E402
from floridafarm.storm_sequence import receipt_bytes, simulate_storm_days  # noqa: E402

FLORIDA_CONFIG = ROOT / "config/florida-elevated-humid-storm.json"
SCHEDULE_EXAMPLE = ROOT / "config/machinery-schedule-example.json"
STORM_SEQUENCE_EXAMPLE = ROOT / "config/storm-sequence-example.json"
FIXTURE_MANIFEST = ROOT / "tests/fixtures/component-manifest.json"

PINNED_FIXTURE_MANIFEST_SHA256 = "e295a1fd6c7e1519a96bbef4bf86736b5f6d16b393f0f9151eaa8df93b44c736"
PINNED_BASELINE_JSON_SHA256 = "82981f9df5227450aa41d4b4620494564cc56c90f05fe6198d4ba0d3ffc78ba5"
PINNED_COUPLED_JSON_SHA256 = "8dacc6cab27189ecfac324c34d0cb638706b1752c35ca7e87acae60eff168685"
PINNED_COUPLED_HANDOFF_SHA256 = "cef23782e8d8de52ccba512461f8f303c11bfe676fe4eb0068c6881a4b26ad32"
PINNED_BLACKOUT_SHA256 = "3996c10f0ccb3944bee2e6c53bdf84c8cc544d7f3d47d45dda654692e79bf3bf"
PINNED_STORM_RECEIPT_SHA256 = "587c9cffaec1baf8a4bdc1f217e93bee49c5c05367055ec1f2c85a83e36bf4e5"
PINNED_COINCIDENT_CONFIG_SHA256 = "40db548f113be5fa877a52855e5f4f4ce1cb4fcff30887b3d917f56b93769d7c"


def _manifest_document(components=None):
    return {
        "schemaVersion": "1.0.0",
        "exportId": "BUNKER-01-COMPONENT-MANIFEST",
        "exportType": "SYNTHETIC_COMPONENT_MANIFEST_EXPORT",
        "projectId": "BUNKER-01",
        "status": "SYNTHETIC_UNREVIEWED",
        "constructionAuthorized": False,
        "habitatDailyOperatingDemandIncluded": False,
        "physicalValidationPerformed": False,
        "components": components if components is not None else [
            {"componentId": "BF-001", "name": "OCE-CTL-01", "kind": "fleet_entry",
             "revision": "r1", "electricEnergy_kWh": 12},
            {"componentId": "BW-009", "kind": "work_package", "revision": "r0",
             "name": "Spoil handling characterization and lawful removal or stockpile",
             "electricEnergy_kWh": 36.0},
        ],
    }


def _write_manifest(directory, document=None):
    manifest = Path(directory) / "component-manifest.json"
    manifest.write_text(json.dumps(document or _manifest_document()), encoding="utf-8")
    return manifest, hashlib.sha256(manifest.read_bytes()).hexdigest()


def _task(task_id="t-1", role_class="tracked-concept", start=600, end=660, power=2.0, **extra):
    task = {
        "task_id": task_id,
        "role_class": role_class,
        "start_minute": start,
        "end_minute": end,
        "power_kw": power,
    }
    task.update(extra)
    return task


def _write_schedule(directory, days, schema=MACHINERY_SCHEDULE_INPUT_SCHEMA, name="schedule.json"):
    path = Path(directory) / name
    path.write_text(json.dumps({"schema": schema, "days": days}), encoding="utf-8")
    return path


class ExistingArtifactPinTests(unittest.TestCase):
    """Re-confirm the pinned producers and configs this increment must not disturb."""

    def test_v1_v2_and_storm_receipt_producers_stay_byte_identical(self):
        v1 = render_indoor_json(simulate_day(
            load_indoor_scenario(ROOT / "config/indoor-simulation.json")
        )).encode("utf-8")
        self.assertEqual(hashlib.sha256(v1).hexdigest(), PINNED_BASELINE_JSON_SHA256)
        v2 = render_indoor_json(simulate_day(
            load_indoor_scenario(ROOT / "config/indoor-power-coupled-recovery.json")
        )).encode("utf-8")
        self.assertEqual(hashlib.sha256(v2).hexdigest(), PINNED_COUPLED_JSON_SHA256)
        receipt = simulate_storm_days(
            FLORIDA_CONFIG, STORM_SEQUENCE_EXAMPLE,
            FIXTURE_MANIFEST, PINNED_FIXTURE_MANIFEST_SHA256,
        )
        self.assertEqual(hashlib.sha256(receipt_bytes(receipt)).hexdigest(),
                         PINNED_STORM_RECEIPT_SHA256)

    def test_v2_handoff_and_manifest_fixture_pins(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            json_out = root / "day.json"
            md_out = root / "day.md"
            handoff_out = root / "handoff.json"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main([
                    "simulate-day",
                    "--config", str(ROOT / "config/indoor-power-coupled-recovery.json"),
                    "--json-out", str(json_out),
                    "--markdown-out", str(md_out),
                    "--water-handoff-out", str(handoff_out),
                ])
            self.assertEqual(rc, 0)
            self.assertEqual(hashlib.sha256(json_out.read_bytes()).hexdigest(),
                             PINNED_COUPLED_JSON_SHA256)
            self.assertEqual(hashlib.sha256(handoff_out.read_bytes()).hexdigest(),
                             PINNED_COUPLED_HANDOFF_SHA256)
        self.assertEqual(
            hashlib.sha256((ROOT / "config/indoor-coincident-recovery-outage.json").read_bytes()).hexdigest(),
            PINNED_COINCIDENT_CONFIG_SHA256,
        )
        self.assertEqual(hashlib.sha256(FIXTURE_MANIFEST.read_bytes()).hexdigest(),
                         PINNED_FIXTURE_MANIFEST_SHA256)

    def test_blackout_regression_pin(self):
        blackout_cfg = copy.deepcopy(load_indoor_scenario(ROOT / "config/indoor-simulation.json"))
        count = blackout_cfg["intervals"]["count"]
        blackout_cfg["grid"]["available_by_interval"] = [False] * count
        blackout_cfg["solar"]["power_kw_by_interval"] = [0.0] * count
        blackout_cfg["battery"]["initial_charge_kwh"] = blackout_cfg["battery"]["minimum_charge_kwh"]
        blackout_bytes = render_indoor_json(simulate_day(blackout_cfg)).encode("utf-8")
        self.assertEqual(hashlib.sha256(blackout_bytes).hexdigest(), PINNED_BLACKOUT_SHA256)


class MachineryDispatchExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = simulate_machinery_dispatch(
            FLORIDA_CONFIG, SCHEDULE_EXAMPLE,
            FIXTURE_MANIFEST, PINNED_FIXTURE_MANIFEST_SHA256,
        )

    def test_receipt_scope_schema_and_pinned_identity(self):
        receipt = self.receipt
        self.assertEqual(receipt["schema"], MACHINERY_DISPATCH_SCHEMA)
        self.assertEqual(receipt["scope"], "simulation_only")
        self.assertIs(receipt["below_grade_rooms"], False)
        self.assertIs(receipt["physical_operation_authorized"], False)
        self.assertIs(receipt["agronomic_claim_allowed"], False)
        self.assertIs(receipt["measured_field_performance"], False)
        self.assertEqual(receipt["role_vocabulary"], list(ROLE_CLASSES))
        self.assertEqual(receipt["component"], {
            "component_manifest_sha256": PINNED_FIXTURE_MANIFEST_SHA256,
            "component_id": "BF-001",
            "name": "OCE-CTL-01",
            "revision": "r0",
        })
        self.assertEqual(
            receipt["schedule"]["input_sha256"],
            hashlib.sha256(SCHEDULE_EXAMPLE.read_bytes()).hexdigest(),
        )
        self.assertEqual(receipt["schedule"]["labels"],
                         ["machinery-day-1", "machinery-day-2", "machinery-day-3"])

    def test_work_package_linkage_and_construction_energy_separation(self):
        receipt = self.receipt
        self.assertEqual(receipt["work_package_linkage"]["declared_ids"],
                         ["BW-004", "BW-005", "BW-008", "BW-009", "BW-016"])
        separation = receipt["energy_separation"]
        self.assertIs(separation["one_time_construction_energy_included"], False)
        self.assertEqual(separation["one_time_construction_energy_added_kwh"], 0.0)
        self.assertEqual(receipt["totals"]["one_time_construction_energy_added_kwh"], 0.0)
        self.assertEqual(separation["recurring_operating_energy_source"],
                         "otherwise-curtailed farm solar only")
        # The manifest's BF-001 one-time construction value (12.0 kWh) must not appear in totals.
        self.assertEqual(receipt["totals"]["machinery_requested_kwh"], 82.0)
        first_task = receipt["days"][0]["machinery_tasks"][0]
        self.assertEqual(first_task["work_package"], {
            "work_package_id": "BW-009",
            "name": "Spoil handling characterization and lawful removal or stockpile",
            "revision": "r0",
        })

    def test_example_multi_day_dispatch_totals_and_grouping(self):
        receipt = self.receipt
        totals = receipt["totals"]
        self.assertEqual(totals["day_count"], 3)
        self.assertAlmostEqual(totals["farm_solar_curtailed_kwh"], 549.2)
        self.assertAlmostEqual(totals["shed_critical_kwh"], 79.5)
        self.assertAlmostEqual(totals["shed_noncritical_kwh"], 191.1)
        self.assertAlmostEqual(totals["machinery_requested_kwh"], 82.0)
        self.assertAlmostEqual(totals["machinery_credited_kwh"], 73.2)
        self.assertAlmostEqual(totals["machinery_unserved_kwh"], 8.8)
        self.assertAlmostEqual(totals["backlog_recredited_kwh"], 8.8)
        self.assertAlmostEqual(totals["newly_deferred_kwh"], 8.8)
        self.assertAlmostEqual(totals["final_backlog_kwh"], 0.0)
        # Every requested kWh is served either in its own window or via the FIFO backlog.
        self.assertAlmostEqual(
            totals["machinery_credited_kwh"] + totals["backlog_recredited_kwh"],
            totals["machinery_requested_kwh"],
        )

        by_role = totals["by_role"]
        self.assertEqual(sorted(by_role), ["human", "humanoid-concept", "tracked-concept", "wheeled-concept"])
        self.assertEqual(by_role["tracked-concept"],
                         {"requested_kwh": 68.0, "served_kwh": 59.2,
                          "deferred_kwh": 8.8, "backlog_recredited_kwh": 8.8})
        self.assertEqual(by_role["wheeled-concept"],
                         {"requested_kwh": 10.0, "served_kwh": 10.0,
                          "deferred_kwh": 0.0, "backlog_recredited_kwh": 0.0})
        self.assertEqual(by_role["human"]["requested_kwh"], 1.0)
        self.assertEqual(by_role["humanoid-concept"]["requested_kwh"], 3.0)

        by_asset = totals["by_asset"]
        self.assertEqual(sorted(by_asset), ["BF-001", "BF-002", "BF-003", "BF-006", "unassigned"])
        self.assertEqual(by_asset["BF-002"],
                         {"requested_kwh": 50.0, "served_kwh": 41.2,
                          "deferred_kwh": 8.8, "backlog_recredited_kwh": 8.8})
        self.assertEqual(by_asset["BF-001"]["requested_kwh"], 18.0)
        self.assertEqual(by_asset["unassigned"],
                         {"requested_kwh": 4.0, "served_kwh": 4.0,
                          "deferred_kwh": 0.0, "backlog_recredited_kwh": 0.0})

    def test_example_day_carry_and_fifo_backlog_arithmetic(self):
        days = self.receipt["days"]
        first, second, third = days
        self.assertEqual(first["state_carry_in"], {"battery_charge_kwh": 80.5, "water_stock_l": 40.0})
        self.assertEqual(first["state_carry_out"], {"battery_charge_kwh": 80.5, "water_stock_l": 30.0})
        self.assertEqual(second["state_carry_in"], {"battery_charge_kwh": 80.5, "water_stock_l": 30.0})
        self.assertAlmostEqual(second["energy_summary"]["solar_curtailed_kwh"], 208.8)
        self.assertEqual(second["energy_summary"]["outage_intervals"], 7)

        excavator = second["machinery_tasks"][0]
        self.assertEqual(excavator["task_id"], "bf002-excavator-bulk-staging")
        self.assertAlmostEqual(excavator["requested_kwh"], 50.0)
        self.assertAlmostEqual(excavator["credited_kwh"], 41.2)
        self.assertAlmostEqual(excavator["unserved_kwh"], 8.8)
        self.assertFalse(excavator["fully_served_by_curtailed_solar"])
        self.assertAlmostEqual(second["backlog"]["newly_deferred_kwh"], 8.8)
        self.assertAlmostEqual(second["backlog"]["closing_kwh"], 8.8)

        self.assertAlmostEqual(third["backlog"]["opening_kwh"], 8.8)
        self.assertAlmostEqual(third["backlog"]["recredited_kwh"], 8.8)
        self.assertAlmostEqual(third["backlog"]["closing_kwh"], 0.0)
        recredit = third["backlog"]["entries"][0]
        self.assertEqual(recredit["task_id"], "bf002-excavator-bulk-staging")
        self.assertEqual(recredit["role_class"], "tracked-concept")
        self.assertEqual(recredit["component_id"], "BF-002")
        self.assertAlmostEqual(recredit["closing_owed_kwh"], 0.0)

    def test_dispatch_is_deterministic(self):
        second = simulate_machinery_dispatch(
            FLORIDA_CONFIG, SCHEDULE_EXAMPLE,
            FIXTURE_MANIFEST, PINNED_FIXTURE_MANIFEST_SHA256,
        )
        self.assertEqual(machinery_dispatch_bytes(second), machinery_dispatch_bytes(self.receipt))


class MachineryDispatchUnitTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.manifest, self.digest = _write_manifest(self.root)

    def test_cli_writes_receipt_bytes_matching_stdout(self):
        json_out = self.root / "dispatch.json"
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            rc = main([
                "machinery-schedule",
                "--config", str(FLORIDA_CONFIG),
                "--schedule", str(SCHEDULE_EXAMPLE),
                "--equipment-manifest", str(FIXTURE_MANIFEST),
                "--expect-equipment-sha256", PINNED_FIXTURE_MANIFEST_SHA256,
                "--json-out", str(json_out),
            ])
        self.assertEqual(rc, 0)
        self.assertEqual(output.getvalue().encode("utf-8"), json_out.read_bytes())
        receipt = json.loads(json_out.read_bytes())
        self.assertEqual(receipt["schema"], MACHINERY_DISPATCH_SCHEMA)
        self.assertAlmostEqual(receipt["totals"]["machinery_requested_kwh"], 82.0)

    def test_empty_task_day_is_a_declared_zero(self):
        schedule = _write_schedule(self.root, [{"label": "quiet-day", "machinery_tasks": []}])
        receipt = simulate_machinery_dispatch(FLORIDA_CONFIG, schedule, self.manifest, self.digest)
        self.assertEqual(receipt["days"][0]["machinery_tasks"], [])
        self.assertEqual(receipt["days"][0]["conflicts"], [])
        self.assertEqual(receipt["totals"]["machinery_requested_kwh"], 0.0)
        self.assertEqual(receipt["totals"]["by_role"], {})
        self.assertEqual(receipt["totals"]["by_asset"], {})
        self.assertEqual(receipt["totals"]["final_backlog_kwh"], 0.0)

    def test_overlapping_tasks_cannot_double_count_curtailed_solar(self):
        # Florida fixture interval 10 (600-660) has exactly 41.2 kWh of curtailed solar.
        schedule = _write_schedule(self.root, [{
            "label": "overlap-day",
            "machinery_tasks": [
                _task("heavy-a", power=40.0),
                _task("heavy-b", power=30.0),
                _task("heavy-c", power=5.0, start=600, end=660),
            ],
        }])
        receipt = simulate_machinery_dispatch(FLORIDA_CONFIG, schedule, self.manifest, self.digest)
        first, second, third = receipt["days"][0]["machinery_tasks"]
        self.assertAlmostEqual(first["credited_kwh"], 40.0)
        self.assertAlmostEqual(first["unserved_kwh"], 0.0)
        self.assertAlmostEqual(second["credited_kwh"], 1.2)
        self.assertAlmostEqual(second["unserved_kwh"], 28.8)
        self.assertAlmostEqual(third["credited_kwh"], 0.0)
        self.assertAlmostEqual(third["unserved_kwh"], 5.0)
        self.assertAlmostEqual(receipt["totals"]["machinery_credited_kwh"], 41.2)
        self.assertAlmostEqual(receipt["totals"]["final_backlog_kwh"], 33.8)

    def test_role_class_vocabulary_is_enforced(self):
        schedule = _write_schedule(self.root, [{
            "label": "bad-role-day",
            "machinery_tasks": [_task("t-1", role_class="biped-concept")],
        }])
        with self.assertRaisesRegex(IndoorScenarioError, "OCE role classes"):
            simulate_machinery_dispatch(FLORIDA_CONFIG, schedule, self.manifest, self.digest)

    def test_work_package_id_is_fail_closed_and_resolved_by_identity(self):
        # Absent package rejects the whole dispatch.
        bad = _write_schedule(self.root, [{
            "label": "bad-package-day",
            "machinery_tasks": [_task("t-1", work_package_id="BW-999")],
        }], name="bad-package.json")
        with self.assertRaisesRegex(IndoorScenarioError, "unverifiable work-package linkage"):
            simulate_machinery_dispatch(FLORIDA_CONFIG, bad, self.manifest, self.digest)
        # Malformed identifier is rejected before any manifest lookup.
        malformed = _write_schedule(self.root, [{
            "label": "malformed-package-day",
            "machinery_tasks": [_task("t-1", work_package_id="BW-12")],
        }], name="malformed-package.json")
        with self.assertRaisesRegex(IndoorScenarioError, "BW-###"):
            simulate_machinery_dispatch(FLORIDA_CONFIG, malformed, self.manifest, self.digest)
        # A declared package present in the manifest resolves to name/revision identity only.
        good = _write_schedule(self.root, [{
            "label": "good-package-day",
            "machinery_tasks": [_task("t-1", work_package_id="BW-009")],
        }], name="good-package.json")
        receipt = simulate_machinery_dispatch(FLORIDA_CONFIG, good, self.manifest, self.digest)
        entry = receipt["days"][0]["machinery_tasks"][0]
        self.assertEqual(entry["work_package"], {
            "work_package_id": "BW-009",
            "name": "Spoil handling characterization and lawful removal or stockpile",
            "revision": "r0",
        })
        self.assertEqual(receipt["work_package_linkage"]["declared_ids"], ["BW-009"])

    def test_manifest_digest_and_unknown_component_id_rejection(self):
        schedule = _write_schedule(self.root, [{
            "label": "asset-day",
            "machinery_tasks": [_task("t-1", component_id="BF-001")],
        }])
        with self.assertRaisesRegex(IndoorScenarioError, "SHA-256"):
            simulate_machinery_dispatch(FLORIDA_CONFIG, schedule, self.manifest, "0" * 64)
        bad_asset = _write_schedule(self.root, [{
            "label": "asset-day",
            "machinery_tasks": [_task("t-1", component_id="BF-999")],
        }], name="bad-asset.json")
        with self.assertRaisesRegex(IndoorScenarioError, "component_id"):
            simulate_machinery_dispatch(FLORIDA_CONFIG, bad_asset, self.manifest, self.digest)

    def test_schedule_validation_errors(self):
        good_task = _task("t-1")
        bad_schedules = [
            ("empty days", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA, "days": []}),
            ("wrong schema", {"schema": "synthetic-farm-yard-tasks/1",
                              "days": [{"label": "d", "machinery_tasks": [good_task]}]}),
            ("missing task list", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA,
                                   "days": [{"label": "d"}]}),
            ("unknown day key", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA,
                                 "days": [{"label": "d", "machinery_tasks": [good_task], "extra": 1}]}),
            ("unknown task key", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA,
                                  "days": [{"label": "d", "machinery_tasks": [dict(good_task, authorize=True)]}]}),
            ("duplicate task across days", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA, "days": [
                {"label": "d1", "machinery_tasks": [good_task]},
                {"label": "d2", "machinery_tasks": [good_task]},
            ]}),
            ("negative power", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA,
                                "days": [{"label": "d", "machinery_tasks": [_task("t-1", power=-2.0)]}]}),
            ("nan power", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA,
                           "days": [{"label": "d", "machinery_tasks": [_task("t-1", power=math.nan)]}]}),
            ("inverted window", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA,
                                 "days": [{"label": "d", "machinery_tasks": [_task("t-1", start=720, end=660)]}]}),
            ("bad makeup outage", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA,
                                   "days": [{"label": "d", "makeup_outage": [900, 900],
                                             "machinery_tasks": [good_task]}]}),
            ("short grid override", {"schema": MACHINERY_SCHEDULE_INPUT_SCHEMA,
                                     "days": [{"label": "d", "grid_available_by_interval": [True],
                                               "machinery_tasks": [good_task]}]}),
        ]
        for label, document in bad_schedules:
            with self.subTest(label=label), self.assertRaises(IndoorScenarioError):
                path = _write_schedule(self.root, document["days"], schema=document["schema"],
                                       name=f"bad-{label.replace(' ', '-')}.json")
                simulate_machinery_dispatch(FLORIDA_CONFIG, path, self.manifest, self.digest)

        too_many_days = [{"label": f"day-{index}", "machinery_tasks": []}
                         for index in range(MAX_DISPATCH_DAYS + 1)]
        path = _write_schedule(self.root, too_many_days, name="too-many-days.json")
        with self.assertRaisesRegex(IndoorScenarioError, "bounded"):
            load_machinery_schedule(path, load_indoor_scenario(FLORIDA_CONFIG))


    def test_per_day_task_cap_rejects_an_over_cap_day(self):
        base_cfg = load_indoor_scenario(FLORIDA_CONFIG)
        bounded_tasks = [
            _task(f"cap-{index}", start=index * 10, end=index * 10 + 10)
            for index in range(MAX_TASKS_PER_DAY)
        ]
        at_cap = _write_schedule(
            self.root, [{"label": "at-cap", "machinery_tasks": bounded_tasks}],
            name="at-cap.json",
        )
        days, _ = load_machinery_schedule(at_cap, base_cfg)
        self.assertEqual(len(days[0]["machinery_tasks"]), MAX_TASKS_PER_DAY)

        over_cap = _write_schedule(
            self.root,
            [{"label": "over-cap", "machinery_tasks": bounded_tasks + [_task("cap-over")]}],
            name="over-cap.json",
        )
        with self.assertRaisesRegex(IndoorScenarioError, "per-day bound"):
            load_machinery_schedule(over_cap, base_cfg)

    def test_cli_reports_schedule_errors_cleanly(self):
        bad = _write_schedule(self.root, [{
            "label": "bad-role-day",
            "machinery_tasks": [_task("t-1", role_class="biped-concept")],
        }], name="bad-role.json")
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
            main([
                "machinery-schedule",
                "--config", str(FLORIDA_CONFIG),
                "--schedule", str(bad),
                "--equipment-manifest", str(self.manifest),
                "--expect-equipment-sha256", self.digest,
                "--json-out", str(self.root / "out.json"),
            ])
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("role_class", stderr.getvalue())

    def test_cli_rejects_shared_output_paths(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
            main([
                "machinery-schedule",
                "--config", str(FLORIDA_CONFIG),
                "--schedule", str(SCHEDULE_EXAMPLE),
                "--equipment-manifest", str(self.manifest),
                "--expect-equipment-sha256", self.digest,
                "--json-out", str(FLORIDA_CONFIG),
            ])
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("distinct paths", stderr.getvalue())


class SharedLoaderConsistencyTests(unittest.TestCase):
    """The machinery loader must derive its task rules from the yard loader."""

    def test_machinery_loader_shares_the_yard_task_rules(self):
        import floridafarm.machinery as machinery_module
        import floridafarm.yard as yard_module

        self.assertIs(machinery_module._normalize_task_entries,
                      yard_module._normalize_task_entries)
        task = _task("t-1", component_id="BF-001", zone="pad-A",
                     charger_id="chg-1", notes="synthetic note")
        yard_tasks, _ = _load_schedule_tasks([task])
        machinery_tasks = _load_machinery_tasks([task], "tasks", set())
        self.assertEqual(
            {key: value for key, value in machinery_tasks[0].items()
             if key != "work_package_id"},
            yard_tasks[0],
        )
        self.assertIsNone(machinery_tasks[0]["work_package_id"])

    def test_both_loaders_reject_the_same_malformed_task_shapes(self):
        base = _task("t-1")
        malformed = [
            ("missing required key", {key: value for key, value in base.items()
                                      if key != "power_kw"}),
            ("unknown key", dict(base, authorize=True)),
            ("zero-width window", dict(base, start=660, end=660)),
            ("inverted window", dict(base, start=720, end=660)),
            ("end past the day", dict(base, start=600, end=1441)),
            ("negative power", dict(base, power=-1.0)),
            ("nan power", dict(base, power=math.nan)),
            ("inf power", dict(base, power=math.inf)),
            ("blank task id", dict(base, task_id="   ")),
        ]
        for label, entry in malformed:
            with self.subTest(label=label):
                with self.assertRaises(IndoorScenarioError):
                    _load_schedule_tasks([entry])
                with self.assertRaises(IndoorScenarioError):
                    _load_machinery_tasks([entry], "tasks", set())


if __name__ == "__main__":
    unittest.main()
