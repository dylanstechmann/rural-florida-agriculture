"""Multi-day machinery dispatch over otherwise-curtailed farm solar with a FIFO backlog.

This module is NON-OPERATIONAL simulation bookkeeping. It repeats the bounded
`simulate_day` interval simulation over a sequence of synthetic farm days,
carrying battery charge and water stock forward, and dispatches synthetic
machinery tasks against each day's otherwise-curtailed solar with the
yard-schedule interval math. Unserved task energy rolls into a FIFO backlog
re-attempted on later days, and kWh totals are grouped by OCE role class and
by asset (manifest component identity). Role classes follow the OCE vocabulary
(`human`, `wheeled-concept`, `tracked-concept`, `humanoid-concept`) and an
optional `workPackageId` cross-references the BUNKER-01 manifest's
work-package rows as a fail-closed identity link. Only curtailed solar is
credited: manifest `electricEnergy_kWh` values are one-time construction
allowances (null means unknown) and are never added to this recurring
operating ledger. There is no actuator, hardware, network or clock interface.
"""

import copy
import hashlib
import json
import math
import re
from pathlib import Path

from .indoor import MINUTES_PER_DAY, IndoorScenarioError, load_indoor_scenario, simulate_day
from .indoor_report import render_indoor_json
from .storm_sequence import (
    _allocate_intervals,
    _day_label,
    _document,
    _grid_override,
    _makeup_outage,
    _solar_override,
)
from .yard import (
    _clean_float,
    _detect_conflicts,
    _load_verified_manifest,
    _normalize_task_entries,
)

MACHINERY_SCHEDULE_INPUT_SCHEMA = "synthetic-farm-machinery-schedule-input/1"
MACHINERY_DISPATCH_SCHEMA = "synthetic-farm-machinery-dispatch/1"
MAX_DISPATCH_DAYS = 14
MAX_TASKS_PER_DAY = 100
ROLE_CLASSES = ("human", "wheeled-concept", "tracked-concept", "humanoid-concept")
UNASSIGNED_ASSET = "unassigned"
_WORK_PACKAGE_ID_RE = re.compile(r"BW-\d{3}\Z")
_TASK_EXTRA_ALLOWED_KEYS = {"work_package_id"}

_SCHEDULE_DOC_KEYS = {"schema", "description", "notes", "days"}
_SCHEDULE_DOC_REQUIRED = {"schema", "days"}
_DAY_KEYS = {
    "label",
    "makeup_outage",
    "grid_available_by_interval",
    "solar_power_kw_by_interval",
    "machinery_tasks",
}
_DAY_REQUIRED = {"label", "machinery_tasks"}


def _validate_work_package_id(entry, path):
    """Validate an optional BW-### work-package identity declared by a task."""
    value = entry.get("work_package_id")
    if value is None:
        return None
    if not isinstance(value, str) or not _WORK_PACKAGE_ID_RE.fullmatch(value):
        raise IndoorScenarioError(
            f"{path}.work_package_id must be a BW-### work-package identifier "
            "from the BUNKER-01 manifest work-package rows"
        )
    return value


def _load_machinery_tasks(raw_tasks, path, seen_task_ids):
    """Strictly normalize machinery tasks on top of the shared yard task rules.

    The per-entry shape rules (key sets, minute bounds, finite positive
    power, optional strings) come from `yard._normalize_task_entries`, so a
    rule change there reaches this loader too. This wrapper only adds the
    machinery-specific OCE role vocabulary, the optional BW-### work-package
    identifier, the schedule-wide duplicate-id scope, and the per-day task
    bound that keeps the pairwise conflict scan bounded. The declared
    identity is resolved against the equipment manifest later; this loader
    only enforces shape.
    """
    if not isinstance(raw_tasks, list):
        raise IndoorScenarioError(f"{path} must be a list")
    if len(raw_tasks) > MAX_TASKS_PER_DAY:
        raise IndoorScenarioError(
            f"{path} declares {len(raw_tasks)} machinery tasks; the per-day bound is "
            f"{MAX_TASKS_PER_DAY} so conflict detection stays bounded"
        )
    return _normalize_task_entries(
        raw_tasks,
        path,
        role_classes=ROLE_CLASSES,
        extra_allowed_keys=_TASK_EXTRA_ALLOWED_KEYS,
        extra_validators={"work_package_id": _validate_work_package_id},
        seen_ids=seen_task_ids,
        duplicate_message="Duplicate task_id across the machinery schedule: {task_id!r}",
    )


def load_machinery_schedule(schedule_path, base_cfg):
    """Strictly load a synthetic multi-day machinery schedule against a validated base scenario.

    Returns (normalized_days, sha256_hex_of_document_bytes). Each day may
    override the base grid availability and solar series (full-length
    replacements), may declare a makeup-water outage window, and must declare
    a `machinery_tasks` list (an explicit empty list is a declared zero-work
    day). Task IDs must be unique across the whole schedule so the FIFO
    backlog ledger stays unambiguous.
    """
    raw = Path(schedule_path).read_bytes()
    schedule_sha256 = hashlib.sha256(raw).hexdigest()
    loaded = json.loads(raw)
    document = _document(loaded, _SCHEDULE_DOC_KEYS, _SCHEDULE_DOC_REQUIRED, "machinery schedule")
    if document["schema"] != MACHINERY_SCHEDULE_INPUT_SCHEMA:
        raise IndoorScenarioError(
            f"machinery schedule.schema must be {MACHINERY_SCHEDULE_INPUT_SCHEMA!r}"
        )
    for key in ("description", "notes"):
        if key in document and (not isinstance(document[key], str) or not document[key].strip()):
            raise IndoorScenarioError(f"machinery schedule.{key} must be a non-empty string")
    raw_days = document["days"]
    if not isinstance(raw_days, list) or not raw_days:
        raise IndoorScenarioError("machinery schedule.days must be a non-empty list")
    if len(raw_days) > MAX_DISPATCH_DAYS:
        raise IndoorScenarioError(
            f"machinery schedule.days is bounded to {MAX_DISPATCH_DAYS} consecutive days"
        )

    count = base_cfg["intervals"]["count"]
    days = []
    seen_task_ids = set()
    for day_index, raw_day in enumerate(raw_days, 1):
        path = f"machinery schedule.days[{day_index - 1}]"
        day = _document(raw_day, _DAY_KEYS, _DAY_REQUIRED, path)
        normalized = {
            "label": _day_label(day["label"], f"{path}.label"),
            "makeup_outage": None,
            "grid_available_by_interval": None,
            "solar_power_kw_by_interval": None,
            "machinery_tasks": [],
        }
        if "makeup_outage" in day and day["makeup_outage"] is not None:
            normalized["makeup_outage"] = _makeup_outage(
                day["makeup_outage"], f"{path}.makeup_outage",
            )
        if "grid_available_by_interval" in day and day["grid_available_by_interval"] is not None:
            normalized["grid_available_by_interval"] = _grid_override(
                day["grid_available_by_interval"], count, f"{path}.grid_available_by_interval",
            )
        if "solar_power_kw_by_interval" in day and day["solar_power_kw_by_interval"] is not None:
            normalized["solar_power_kw_by_interval"] = _solar_override(
                day["solar_power_kw_by_interval"], count, f"{path}.solar_power_kw_by_interval",
            )
        tasks = _load_machinery_tasks(
            day["machinery_tasks"], f"{path}.machinery_tasks", seen_task_ids,
        )
        normalized["machinery_tasks"] = tasks
        days.append(normalized)
    return days, schedule_sha256


def _empty_bucket():
    return {
        "requested_kwh": 0.0,
        "served_kwh": 0.0,
        "deferred_kwh": 0.0,
        "backlog_recredited_kwh": 0.0,
    }


def _clean_bucket(bucket):
    return {key: _clean_float(value) for key, value in bucket.items()}


def simulate_machinery_dispatch(config_path, schedule_path, manifest_path, expected_digest):
    """Run a bounded multi-day machinery dispatch with carried state and a FIFO backlog.

    Each day deep-copies the base scenario and injects the previous day's final
    battery charge and water stock as that day's initial values (the base
    config bytes and `simulate_day` defaults are never modified), applies the
    day's optional grid/solar overrides and makeup outage, then evaluates the
    day's machinery tasks against otherwise-curtailed solar with the
    yard-schedule interval math. Unserved task kWh rolls into a FIFO backlog
    that later days re-attempt from any remaining interval surplus. Only
    curtailed solar is credited; the manifest's one-time construction energy
    values are never added and stay separate from this recurring operating
    ledger. All output is descriptive bookkeeping: no physical operation is
    authorized and no agronomic claim is made or implied.
    """
    component, manifest = _load_verified_manifest(manifest_path, expected_digest)
    manifest_components = {
        row["componentId"]: row
        for row in manifest["components"]
        if isinstance(row.get("componentId"), str)
    }
    work_packages = {
        row["componentId"]: row
        for row in manifest["components"]
        if isinstance(row.get("componentId"), str) and row.get("kind") == "work_package"
    }
    base_cfg = load_indoor_scenario(config_path)
    days, schedule_sha256 = load_machinery_schedule(schedule_path, base_cfg)

    declared_work_packages = set()
    for day in days:
        for task in day["machinery_tasks"]:
            component_id = task["component_id"]
            if component_id is not None and component_id not in manifest_components:
                raise IndoorScenarioError(
                    f"Task {task['task_id']!r} references component_id {component_id!r} "
                    "not present in equipment manifest"
                )
            work_package_id = task["work_package_id"]
            if work_package_id is not None:
                row = work_packages.get(work_package_id)
                if row is None:
                    raise IndoorScenarioError(
                        f"Task {task['task_id']!r} declares work_package_id {work_package_id!r} "
                        "absent from the BUNKER-01 manifest work-package rows; refusing to emit "
                        "a machinery dispatch with an unverifiable work-package linkage"
                    )
                name = row.get("name")
                revision = row.get("revision")
                if (not isinstance(name, str) or not name.strip()
                        or not isinstance(revision, str) or not revision.strip()):
                    raise IndoorScenarioError(
                        f"Manifest work-package row {work_package_id!r} lacks a name/revision identity"
                    )
                declared_work_packages.add(work_package_id)

    carry_charge = float(base_cfg["battery"]["initial_charge_kwh"])
    carry_water = float(base_cfg["water"]["initial_stock_l"])
    backlog = []
    day_reports = []
    role_totals = {}
    asset_totals = {}
    total_curtailed = 0.0
    total_shed_critical = 0.0
    total_shed_noncritical = 0.0
    total_requested = 0.0
    total_credited = 0.0
    total_backlog_recredited = 0.0
    total_newly_deferred = 0.0

    for day_index, day in enumerate(days, 1):
        carry_in_charge = carry_charge
        carry_in_water = carry_water
        day_cfg = copy.deepcopy(base_cfg)
        if day["grid_available_by_interval"] is not None:
            day_cfg["grid"]["available_by_interval"] = list(day["grid_available_by_interval"])
        if day["solar_power_kw_by_interval"] is not None:
            day_cfg["solar"]["power_kw_by_interval"] = list(day["solar_power_kw_by_interval"])
        day_cfg["battery"]["initial_charge_kwh"] = carry_in_charge
        day_cfg["water"]["initial_stock_l"] = carry_in_water
        result = simulate_day(day_cfg, makeup_outage=day["makeup_outage"])
        energy = result["energy_summary"]
        water = result["water_summary"]
        intervals = result["intervals"]
        interval_minutes = result["interval_minutes"]
        remaining = [float(row["solar_curtailed_kwh"]) for row in intervals]

        task_rows = []
        for task in day["machinery_tasks"]:
            allocations, requested, credited = _allocate_intervals(
                task["start_minute"], task["end_minute"], task["power_kw"],
                intervals, interval_minutes, remaining,
            )
            entry = {
                "task_id": task["task_id"],
                "role_class": task["role_class"],
                "component_id": task["component_id"],
                "zone": task["zone"],
                "charger_id": task["charger_id"],
                "window_minutes": [task["start_minute"], task["end_minute"]],
                "power_kw": _clean_float(task["power_kw"]),
                "requested_kwh": _clean_float(requested),
                "credited_kwh": _clean_float(credited),
                "unserved_kwh": _clean_float(requested - credited),
                "fully_served_by_curtailed_solar": (requested - credited) <= 1e-9,
                "intervals": allocations,
            }
            if task["work_package_id"] is not None:
                row = work_packages[task["work_package_id"]]
                entry["work_package"] = {
                    "work_package_id": task["work_package_id"],
                    "name": row["name"],
                    "revision": row["revision"],
                }
            if task["notes"] is not None:
                entry["notes"] = task["notes"]
            task_rows.append(entry)
            role_bucket = role_totals.setdefault(task["role_class"], _empty_bucket())
            role_bucket["requested_kwh"] += requested
            role_bucket["served_kwh"] += credited
            role_bucket["deferred_kwh"] += requested - credited
            asset = task["component_id"] or UNASSIGNED_ASSET
            asset_bucket = asset_totals.setdefault(asset, _empty_bucket())
            asset_bucket["requested_kwh"] += requested
            asset_bucket["served_kwh"] += credited
            asset_bucket["deferred_kwh"] += requested - credited

        opening_backlog = math.fsum(entry["owed_kwh"] for entry in backlog)
        backlog_rows = []
        recredited_total = 0.0
        for entry in backlog:
            owed_before = entry["owed_kwh"]
            allocations, requested, credited = _allocate_intervals(
                entry["window_minutes"][0], entry["window_minutes"][1], entry["power_kw"],
                intervals, interval_minutes, remaining, owed_cap=owed_before,
            )
            entry["owed_kwh"] = max(0.0, owed_before - credited)
            recredited_total += credited
            role_bucket = role_totals.setdefault(entry["role_class"], _empty_bucket())
            role_bucket["backlog_recredited_kwh"] += credited
            asset = entry["component_id"] or UNASSIGNED_ASSET
            asset_bucket = asset_totals.setdefault(asset, _empty_bucket())
            asset_bucket["backlog_recredited_kwh"] += credited
            backlog_rows.append({
                "origin_day_index": entry["origin_day_index"],
                "task_id": entry["task_id"],
                "role_class": entry["role_class"],
                "component_id": entry["component_id"],
                "opening_owed_kwh": _clean_float(owed_before),
                "recredited_kwh": _clean_float(credited),
                "closing_owed_kwh": _clean_float(entry["owed_kwh"]),
                "intervals": allocations,
            })
        backlog = [entry for entry in backlog if entry["owed_kwh"] > 1e-9]

        newly_deferred = 0.0
        for row in task_rows:
            if row["unserved_kwh"] > 1e-9:
                newly_deferred += row["unserved_kwh"]
                backlog.append({
                    "origin_day_index": day_index,
                    "task_id": row["task_id"],
                    "role_class": row["role_class"],
                    "component_id": row["component_id"],
                    "window_minutes": list(row["window_minutes"]),
                    "power_kw": row["power_kw"],
                    "owed_kwh": row["unserved_kwh"],
                })
        closing_backlog = math.fsum(entry["owed_kwh"] for entry in backlog)

        carry_charge = float(energy["battery_final_charge_kwh"])
        carry_water = float(water["final_stock_l"])
        day_report = {
            "day_index": day_index,
            "label": day["label"],
            "scenario_overrides": {
                "makeup_outage": day["makeup_outage"],
                "grid_available_override": day["grid_available_by_interval"] is not None,
                "solar_override": day["solar_power_kw_by_interval"] is not None,
            },
            "state_carry_in": {
                "battery_charge_kwh": _clean_float(carry_in_charge),
                "water_stock_l": _clean_float(carry_in_water),
            },
            "state_carry_out": {
                "battery_charge_kwh": _clean_float(carry_charge),
                "water_stock_l": _clean_float(carry_water),
            },
            "energy_summary": {
                "solar_curtailed_kwh": _clean_float(energy["solar_curtailed_kwh"]),
                "served_critical_kwh": _clean_float(energy["served_critical_kwh"]),
                "served_noncritical_kwh": _clean_float(energy["served_noncritical_kwh"]),
                "shed_critical_kwh": _clean_float(energy["shed_critical_kwh"]),
                "shed_noncritical_kwh": _clean_float(energy["shed_noncritical_kwh"]),
                "outage_intervals": energy["outage_intervals"],
            },
            "water_summary": {
                "recovered_l": _clean_float(water["recovered_l"]),
                "shortfall_l": _clean_float(water["shortfall_l"]),
                "final_stock_l": _clean_float(water["final_stock_l"]),
                "below_reserve_intervals": water["below_reserve_intervals"],
            },
            "farm_report_sha256": hashlib.sha256(
                render_indoor_json(result).encode("utf-8")
            ).hexdigest(),
            # The pairwise conflict scan is O(tasks^2); MAX_TASKS_PER_DAY keeps
            # it bounded. An interval sweep (sorting by start minute and
            # tracking active zones/chargers) would allow a higher bound if a
            # future schedule needs one.
            "conflicts": _detect_conflicts(day["machinery_tasks"]),
            "machinery_tasks": task_rows,
            "backlog": {
                "opening_kwh": _clean_float(opening_backlog),
                "recredited_kwh": _clean_float(recredited_total),
                "newly_deferred_kwh": _clean_float(newly_deferred),
                "closing_kwh": _clean_float(closing_backlog),
                "entries": backlog_rows,
            },
        }
        day_reports.append(day_report)
        total_curtailed += energy["solar_curtailed_kwh"]
        total_shed_critical += energy["shed_critical_kwh"]
        total_shed_noncritical += energy["shed_noncritical_kwh"]
        total_requested += math.fsum(row["requested_kwh"] for row in task_rows)
        total_credited += math.fsum(row["credited_kwh"] for row in task_rows)
        total_backlog_recredited += recredited_total
        total_newly_deferred += newly_deferred

    totals = {
        "day_count": len(days),
        "farm_solar_curtailed_kwh": _clean_float(total_curtailed),
        "shed_critical_kwh": _clean_float(total_shed_critical),
        "shed_noncritical_kwh": _clean_float(total_shed_noncritical),
        "machinery_requested_kwh": _clean_float(total_requested),
        "machinery_credited_kwh": _clean_float(total_credited),
        "machinery_unserved_kwh": _clean_float(total_requested - total_credited),
        "backlog_recredited_kwh": _clean_float(total_backlog_recredited),
        "newly_deferred_kwh": _clean_float(total_newly_deferred),
        "final_backlog_kwh": _clean_float(closing_backlog),
        "final_battery_charge_kwh": _clean_float(carry_charge),
        "final_water_stock_l": _clean_float(carry_water),
        "one_time_construction_energy_added_kwh": 0.0,
        "by_role": {role: _clean_bucket(bucket) for role, bucket in sorted(role_totals.items())},
        "by_asset": {asset: _clean_bucket(bucket) for asset, bucket in sorted(asset_totals.items())},
    }

    receipt = {
        "schema": MACHINERY_DISPATCH_SCHEMA,
        "scope": "simulation_only",
        "below_grade_rooms": False,
        "physical_operation_authorized": False,
        "agronomic_claim_allowed": False,
        "measured_field_performance": False,
        "role_vocabulary": list(ROLE_CLASSES),
        "component": component,
        "base_scenario": {
            "name": base_cfg["scenario"]["name"],
            "version": base_cfg["scenario"]["version"],
            "schema_version": 2 if "recovery_power_load" in base_cfg["water"] else 1,
        },
        "schedule": {
            "input_sha256": schedule_sha256,
            "day_count": len(days),
            "labels": [day["label"] for day in days],
        },
        "state_policy": (
            "Each day deep-copies the base scenario and carries the previous day's final "
            "battery charge and water stock into battery.initial_charge_kwh and "
            "water.initial_stock_l; simulate_day defaults and base config bytes are unchanged."
        ),
        "backlog_policy": (
            "Each day's own machinery tasks are evaluated first in listed order against that "
            "day's curtailed solar with per-interval budgets deducted after each task; deferred "
            "unserved kWh then rolls into a FIFO backlog re-attempted on later days from any "
            "remaining interval surplus."
        ),
        "work_package_linkage": {
            "source": "BUNKER-01 component manifest work-package rows",
            "declared_ids": sorted(declared_work_packages),
            "policy": (
                "Fail-closed identity cross-reference only: a declared BW-### work package "
                "absent from the manifest rejects the whole dispatch, and the linkage adds no "
                "one-time construction energy to this recurring operating ledger."
            ),
        },
        "energy_separation": {
            "recurring_operating_energy_source": "otherwise-curtailed farm solar only",
            "one_time_construction_energy_included": False,
            "one_time_construction_energy_added_kwh": 0.0,
            "construction_energy_field": "electricEnergy_kWh",
            "note": (
                "Manifest electricEnergy_kWh values are one-time construction allowances "
                "(null means unknown) and are never added to machinery dispatch totals; this "
                "ledger is recurring operating energy only."
            ),
        },
        "days": day_reports,
        "totals": totals,
        "assumptions": [
            "Synthetic multi-day machinery dispatch bookkeeping only; no actuator, hardware control, or field authorization.",
            "Role classes follow the OCE vocabulary (human, wheeled-concept, tracked-concept, humanoid-concept); a 'human' task is a synthetic attended-tooling load placeholder, not labor scheduling or safety review.",
            "Only otherwise-curtailed farm solar is credited, strictly within each interval and deducted from the remaining interval budget so overlapping or backlog work cannot double-count surplus energy.",
            "Unserved machinery energy rolls into a FIFO backlog re-attempted on later days; it reserves no equipment, labor or real energy.",
            "workPackageId is an optional fail-closed identity cross-reference to the BUNKER-01 manifest work-package rows; it adds no one-time construction energy.",
            "Manifest electricEnergy_kWh values are one-time construction allowances (null means unknown) and are never added to this recurring operating ledger.",
            "Battery charge and water stock carry between days; solar, grid outages, task powers and all reserves remain invented software inputs.",
            "No agronomic, food-safety, storm-certification, site-suitability, equipment-capability or performance claim is made or implied.",
        ],
    }
    return receipt


def machinery_dispatch_bytes(receipt):
    """Serialize a machinery dispatch receipt exactly as the CLI writes it."""
    return (json.dumps(receipt, indent=2, allow_nan=False) + "\n").encode("utf-8")
