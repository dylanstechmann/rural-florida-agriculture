"""Replay synthetic above-ground yard tasks against otherwise curtailed farm solar."""

import hashlib
import json
import math
from pathlib import Path

from .indoor import IndoorScenarioError, MINUTES_PER_DAY, load_indoor_scenario, simulate_day
from .indoor_report import render_indoor_json

YARD_SCHEDULE_SCHEMA = "synthetic-farm-yard-schedule/1"
_TASK_REQUIRED_KEYS = {"task_id", "role_class", "start_minute", "end_minute", "power_kw"}
_TASK_OPTIONAL_KEYS = {"component_id", "zone", "charger_id", "notes"}
_TASK_ALLOWED_KEYS = _TASK_REQUIRED_KEYS | _TASK_OPTIONAL_KEYS


def _load_verified_manifest(manifest_path, expected_digest):
    raw = Path(manifest_path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected_digest:
        raise IndoorScenarioError("OCE component manifest SHA-256 differs from the supplied digest")
    manifest = json.loads(raw)
    expected_fields = {
        "schemaVersion": "1.0.0",
        "exportId": "BUNKER-01-COMPONENT-MANIFEST",
        "exportType": "SYNTHETIC_COMPONENT_MANIFEST_EXPORT",
        "projectId": "BUNKER-01",
        "status": "SYNTHETIC_UNREVIEWED",
    }
    if not isinstance(manifest, dict) or any(manifest.get(k) != v for k, v in expected_fields.items()):
        raise IndoorScenarioError("Expected a BUNKER-01 synthetic component manifest")
    for field in ("constructionAuthorized", "physicalValidationPerformed", "habitatDailyOperatingDemandIncluded"):
        if manifest.get(field) is not False:
            raise IndoorScenarioError(f"Expected {field} to be false")
    components = manifest.get("components")
    if not isinstance(components, list) or any(not isinstance(row, dict) for row in components):
        raise IndoorScenarioError("Expected OCE component rows")
    selected = [row for row in components if row.get("componentId") == "BF-001"]
    if len(selected) != 1:
        raise IndoorScenarioError("Expected exactly one BF-001 fleet entry")
    row = selected[0]
    if (row.get("kind") != "fleet_entry" or row.get("name") != "OCE-CTL-01"
            or not isinstance(row.get("revision"), str) or not row["revision"].strip()):
        raise IndoorScenarioError("Expected a revisioned BF-001 OCE-CTL-01 fleet entry")
    identity = {"component_manifest_sha256": digest, "component_id": row["componentId"],
                "name": row["name"], "revision": row["revision"]}
    return identity, manifest


def _fleet_identity(manifest_path, expected_digest):
    identity, _ = _load_verified_manifest(manifest_path, expected_digest)
    return identity


def yard_window(config_path, manifest_path, expected_digest, start, end, task_power_kw):
    """Count energy per interval for one constant illustrative task load."""
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= MINUTES_PER_DAY:
        raise IndoorScenarioError("The yard window needs 0 <= start < end <= 1440")
    hours = (end - start) / 60
    if (type(task_power_kw) not in (int, float) or task_power_kw <= 0
            or not math.isfinite(task_power_kw * hours)):
        raise IndoorScenarioError("Task power must be positive and produce finite window energy")
    component = _fleet_identity(manifest_path, expected_digest)
    farm = simulate_day(load_indoor_scenario(config_path))
    rows = []
    for interval in farm["intervals"]:
        left = max(start, interval["start_minute"])
        right = min(end, interval["end_minute"])
        if left >= right:
            continue
        overlap = right - left
        available = interval["solar_curtailed_kwh"] * (overlap / farm["interval_minutes"])
        requested = task_power_kw * (overlap / 60)
        credited = min(requested, available)
        rows.append({"start_minute": left, "end_minute": right,
                     "curtailed_solar_in_window_kwh": available, "task_requested_kwh": requested,
                     "task_credited_kwh": credited, "task_unserved_kwh": requested - credited,
                     "remaining_curtailed_kwh": available - credited})
    totals = {name: math.fsum(row[name] for row in rows) for name in (
        "curtailed_solar_in_window_kwh", "task_requested_kwh", "task_credited_kwh",
        "task_unserved_kwh", "remaining_curtailed_kwh",
    )}
    return {
        "schema": "synthetic-farm-yard-energy/1",
        "task": "above-ground dry-yard tagged tote transfer rehearsal",
        "task_power_kw": task_power_kw, "window_minutes": [start, end],
        "component": component,
        "farm_report_sha256": hashlib.sha256(render_indoor_json(farm).encode("utf-8")).hexdigest(),
        "intervals": rows, "totals": totals,
        "assumptions": [
            "The agent-run rehearsal uses a user-supplied constant load and credits only otherwise curtailed solar.",
            "A partial farm interval uses a uniform share of its curtailed energy. Each interval settles independently.",
            "The manifest supplies equipment identity only. Construction allowances stay in the OCE ledger.",
            "Inert illustrative task. Machine duty, payload, physical capability and site suitability are unassessed.",
        ],
    }


def _clean_float(value):
    rounded = round(float(value), 9)
    return 0.0 if rounded == 0 else rounded


def _validate_nonempty_str(value, path):
    if not isinstance(value, str) or not value.strip():
        raise IndoorScenarioError(f"{path} must be a non-empty string")
    return value


def _validate_optional_str(task, key, path):
    if key not in task or task[key] is None:
        return None
    return _validate_nonempty_str(task[key], f"{path}.{key}")


def _normalize_task_entries(
    raw_tasks,
    path_prefix,
    *,
    role_classes=None,
    extra_allowed_keys=frozenset(),
    extra_validators=None,
    seen_ids=None,
    duplicate_message="Duplicate task_id in yard schedule: {task_id!r}",
):
    """Fail-closed task normalization shared by the yard and machinery loaders.

    This is the single home of the task shape rules (required/optional key
    sets, integer minute bounds, finite positive power, optional string
    fields) so the machinery schedule loader cannot drift from the yard
    loader. Callers may restrict role classes (machinery's OCE vocabulary),
    allow extra keys with a matching per-entry validator (machinery's
    `work_package_id`), and inject a shared `seen_ids` set to widen the
    duplicate-id scope across multiple days.
    """
    if not isinstance(raw_tasks, list):
        raise IndoorScenarioError(f"{path_prefix} must be a list")
    if seen_ids is None:
        seen_ids = set()
    allowed_keys = _TASK_ALLOWED_KEYS | set(extra_allowed_keys)
    normalized = []
    for index, entry in enumerate(raw_tasks):
        path = f"{path_prefix}[{index}]"
        if not isinstance(entry, dict):
            raise IndoorScenarioError(f"{path} must be an object")
        missing = sorted(_TASK_REQUIRED_KEYS - set(entry))
        if missing:
            raise IndoorScenarioError(f"{path} missing key(s): {', '.join(missing)}")
        unknown = sorted(set(entry) - allowed_keys)
        if unknown:
            raise IndoorScenarioError(f"{path} unknown key(s): {', '.join(unknown)}")
        task_id = _validate_nonempty_str(entry["task_id"], f"{path}.task_id")
        if task_id in seen_ids:
            raise IndoorScenarioError(duplicate_message.format(task_id=task_id))
        seen_ids.add(task_id)
        role_class = entry["role_class"]
        if role_classes is None:
            role_class = _validate_nonempty_str(role_class, f"{path}.role_class")
        elif role_class not in role_classes:
            raise IndoorScenarioError(
                f"{path}.role_class must be one of the OCE role classes: "
                f"{', '.join(role_classes)}"
            )
        start = entry["start_minute"]
        end = entry["end_minute"]
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= MINUTES_PER_DAY:
            raise IndoorScenarioError(
                f"{path} needs integer 0 <= start_minute < end_minute <= {MINUTES_PER_DAY}"
            )
        power_kw = entry["power_kw"]
        hours = (end - start) / 60.0
        if (type(power_kw) not in (int, float) or power_kw <= 0
                or not math.isfinite(power_kw) or not math.isfinite(power_kw * hours)):
            raise IndoorScenarioError(f"{path}.power_kw must be a finite positive number")
        task = {
            "task_id": task_id,
            "role_class": role_class,
            "start_minute": start,
            "end_minute": end,
            "power_kw": float(power_kw),
            "component_id": _validate_optional_str(entry, "component_id", path),
            "zone": _validate_optional_str(entry, "zone", path),
            "charger_id": _validate_optional_str(entry, "charger_id", path),
            "notes": _validate_optional_str(entry, "notes", path),
        }
        for key, validator in (extra_validators or {}).items():
            task[key] = validator(entry, path)
        normalized.append(task)
    return normalized


def _load_schedule_tasks(tasks_input):
    """Accept a list of task dicts, a JSON document object with 'tasks', or a path to JSON."""
    if isinstance(tasks_input, (str, Path)):
        raw = Path(tasks_input).read_bytes()
        tasks_sha256 = hashlib.sha256(raw).hexdigest()
        loaded = json.loads(raw)
    else:
        loaded = tasks_input
        tasks_sha256 = None

    if isinstance(loaded, dict):
        if "tasks" not in loaded or not isinstance(loaded["tasks"], list):
            raise IndoorScenarioError("Schedule document must contain a 'tasks' list")
        allowed_doc_keys = {"schema", "description", "notes", "tasks"}
        unknown_doc = sorted(set(loaded) - allowed_doc_keys)
        if unknown_doc:
            raise IndoorScenarioError(f"Schedule document has unknown key(s): {', '.join(unknown_doc)}")
        raw_tasks = loaded["tasks"]
    elif isinstance(loaded, list):
        raw_tasks = loaded
    else:
        raise IndoorScenarioError("Tasks payload must be a JSON list or an object with a 'tasks' list")

    if not raw_tasks:
        raise IndoorScenarioError("Yard schedule requires at least one task")

    return _normalize_task_entries(raw_tasks, "tasks"), tasks_sha256


def _detect_conflicts(tasks):
    """Detect half-open time overlaps on the same zone or same charger_id."""
    conflicts = []
    for i, first in enumerate(tasks):
        for second in tasks[i + 1:]:
            overlap_start = max(first["start_minute"], second["start_minute"])
            overlap_end = min(first["end_minute"], second["end_minute"])
            if overlap_start >= overlap_end:
                continue
            for kind, field in (("same_zone_overlap", "zone"), ("shared_charger_overlap", "charger_id")):
                val_a = first[field]
                val_b = second[field]
                if val_a is not None and val_a == val_b:
                    conflicts.append({
                        "kind": kind,
                        "resource": val_a,
                        "task_ids": [first["task_id"], second["task_id"]],
                        "overlap_minutes": [overlap_start, overlap_end],
                    })
    return conflicts


def yard_schedule(config_path, manifest_path, expected_digest, tasks_input):
    """Evaluate multiple synthetic dry-yard tasks without double-counting curtailed solar.

    Tasks are evaluated sequentially in listed order. For each farm interval, a
    task may draw at most the uniform prorated share of the interval's initial
    curtailed solar corresponding to its overlap minutes, capped further by the
    interval's remaining unallocated curtailed solar budget. Credited kWh is
    deducted immediately from that interval's remaining budget so overlapping
    tasks cannot double-count the same solar surplus.
    """
    component, manifest = _load_verified_manifest(manifest_path, expected_digest)
    manifest_components = {
        row["componentId"]: row
        for row in manifest["components"]
        if isinstance(row.get("componentId"), str)
    }
    tasks, tasks_sha256 = _load_schedule_tasks(tasks_input)

    for task in tasks:
        cid = task["component_id"]
        if cid is not None and cid not in manifest_components:
            raise IndoorScenarioError(
                f"Task {task['task_id']!r} references component_id {cid!r} not present in equipment manifest"
            )

    farm = simulate_day(load_indoor_scenario(config_path))
    interval_minutes = farm["interval_minutes"]
    remaining_by_interval = [float(row["solar_curtailed_kwh"]) for row in farm["intervals"]]
    credited_by_interval = [0.0 for _ in farm["intervals"]]
    requested_by_interval = [0.0 for _ in farm["intervals"]]

    task_reports = []
    for task in tasks:
        start = task["start_minute"]
        end = task["end_minute"]
        power_kw = task["power_kw"]
        allocations = []
        raw_requested = 0.0
        raw_credited = 0.0
        for idx, interval in enumerate(farm["intervals"]):
            left = max(start, interval["start_minute"])
            right = min(end, interval["end_minute"])
            if left >= right:
                continue
            overlap = right - left
            window_share = float(interval["solar_curtailed_kwh"]) * (overlap / interval_minutes)
            available_before = min(remaining_by_interval[idx], window_share)
            requested = power_kw * (overlap / 60.0)
            credited = min(requested, available_before)
            remaining_by_interval[idx] = max(0.0, remaining_by_interval[idx] - credited)
            credited_by_interval[idx] += credited
            requested_by_interval[idx] += requested
            raw_requested += requested
            raw_credited += credited
            allocations.append({
                "interval_index": idx,
                "start_minute": left,
                "end_minute": right,
                "grid_available": interval["grid_available"],
                "available_before_task_kwh": _clean_float(available_before),
                "requested_kwh": _clean_float(requested),
                "credited_kwh": _clean_float(credited),
                "unserved_kwh": _clean_float(requested - credited),
                "interval_remaining_curtailed_after_kwh": _clean_float(remaining_by_interval[idx]),
            })
        task_unserved = raw_requested - raw_credited
        entry = {
            "task_id": task["task_id"],
            "role_class": task["role_class"],
            "component_id": task["component_id"],
            "zone": task["zone"],
            "charger_id": task["charger_id"],
            "window_minutes": [start, end],
            "power_kw": _clean_float(power_kw),
            "requested_kwh": _clean_float(raw_requested),
            "credited_kwh": _clean_float(raw_credited),
            "unserved_kwh": _clean_float(task_unserved),
            "fully_served_by_curtailed_solar": task_unserved <= 1e-9,
            "intervals": allocations,
        }
        if task["notes"] is not None:
            entry["notes"] = task["notes"]
        task_reports.append(entry)

    conflicts = _detect_conflicts(tasks)
    interval_ledger = [
        {
            "interval_index": idx,
            "start_minute": interval["start_minute"],
            "end_minute": interval["end_minute"],
            "grid_available": interval["grid_available"],
            "initial_curtailed_solar_kwh": _clean_float(interval["solar_curtailed_kwh"]),
            "tasks_requested_kwh": _clean_float(requested_by_interval[idx]),
            "tasks_credited_kwh": _clean_float(credited_by_interval[idx]),
            "remaining_curtailed_solar_kwh": _clean_float(remaining_by_interval[idx]),
        }
        for idx, interval in enumerate(farm["intervals"])
        if interval["solar_curtailed_kwh"] > 0 or requested_by_interval[idx] > 0
    ]

    initial_curtailed_total = math.fsum(float(row["solar_curtailed_kwh"]) for row in farm["intervals"])
    total_requested = math.fsum(requested_by_interval)
    total_credited = math.fsum(credited_by_interval)
    total_unserved = total_requested - total_credited
    total_remaining = math.fsum(remaining_by_interval)

    receipt = {
        "schema": YARD_SCHEDULE_SCHEMA,
        "scope": "simulation_only",
        "below_grade_rooms": False,
        "physical_operation_authorized": False,
        "measured_field_performance": False,
        "allocation_policy": (
            "sequential task order; per-interval curtailed solar budget deducted after each task; "
            "each task interval share capped by both prorated interval surplus and remaining interval budget"
        ),
        "component": component,
        "farm_scenario": {
            "name": farm["scenario"]["name"],
            "version": farm["scenario"]["version"],
            "schema_version": farm["schema_version"],
            "farm_report_sha256": hashlib.sha256(render_indoor_json(farm).encode("utf-8")).hexdigest(),
        },
        "task_count": len(task_reports),
        "conflict_count": len(conflicts),
        "conflicts": conflicts,
        "tasks": task_reports,
        "interval_ledger": interval_ledger,
        "totals": {
            "farm_initial_curtailed_solar_kwh": _clean_float(initial_curtailed_total),
            "tasks_requested_kwh": _clean_float(total_requested),
            "tasks_credited_kwh": _clean_float(total_credited),
            "tasks_unserved_kwh": _clean_float(total_unserved),
            "farm_remaining_curtailed_solar_kwh": _clean_float(total_remaining),
        },
        "assumptions": [
            "Synthetic above-ground dry-yard rehearsal only; no below-grade rooms, hardware control, or field authorization.",
            "Curtailed solar is credited strictly within each interval and deducted from the remaining interval budget so overlapping tasks cannot double-count surplus energy.",
            "Unused curtailed solar in one interval cannot carry over to satisfy a later interval shortage or storm outage.",
            "Equipment manifest supplies pinned synthetic identity only; construction energy allowances remain in the OCE ledger.",
            "Zone and charger overlaps are flagged as scheduling conflicts for review; machine duty, human safety, and site suitability remain unassessed.",
        ],
    }
    if tasks_sha256 is not None:
        receipt["tasks_input_sha256"] = tasks_sha256
    return receipt
