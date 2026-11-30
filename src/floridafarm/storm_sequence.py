"""Consecutive-storm day sequences with carried farm state and deferred yard backlog.

This module is NON-OPERATIONAL simulation bookkeeping. It wraps the bounded
`simulate_day` interval simulation over a sequence of synthetic storm days,
carrying battery and water state forward by deep-copying the base scenario
per day, and it keeps a descriptive ledger of yard tasks deferred from storm
days into later-day backlog. It has no actuator, hardware, network or clock
interface and never authorizes physical work or agronomic decisions.
"""

import copy
import hashlib
import json
import math
from pathlib import Path

from .indoor import (
    MINUTES_PER_DAY,
    IndoorScenarioError,
    load_indoor_scenario,
    simulate_day,
)
from .indoor_report import render_indoor_json
from .yard import (
    _clean_float,
    _detect_conflicts,
    _load_schedule_tasks,
    _load_verified_manifest,
)

STORM_SEQUENCE_INPUT_SCHEMA = "synthetic-farm-storm-sequence-input/1"
STORM_SEQUENCE_SCHEMA = "synthetic-farm-storm-sequence/1"
MAX_SEQUENCE_DAYS = 14
_SEQUENCE_DOC_KEYS = {"schema", "description", "notes", "days"}
_SEQUENCE_DOC_REQUIRED = {"schema", "days"}
_DAY_KEYS = {"label", "makeup_outage", "grid_available_by_interval", "solar_power_kw_by_interval", "yard_tasks"}
_DAY_REQUIRED = {"label"}


def _document(section, allowed, required, path):
    if not isinstance(section, dict):
        raise IndoorScenarioError(f"{path} must be an object")
    missing = sorted(required - set(section))
    unknown = sorted(set(section) - allowed)
    if missing:
        raise IndoorScenarioError(f"{path} missing key(s): {', '.join(missing)}")
    if unknown:
        raise IndoorScenarioError(f"{path} unknown key(s): {', '.join(unknown)}")
    return section


def _day_label(value, path):
    if not isinstance(value, str) or not value.strip():
        raise IndoorScenarioError(f"{path} must be a non-empty string")
    return value


def _makeup_outage(value, path):
    if (not isinstance(value, list) or len(value) != 2
            or any(type(bound) is not int for bound in value)
            or not 0 <= value[0] < value[1] <= MINUTES_PER_DAY):
        raise IndoorScenarioError(
            f"{path} must be [start_minute, end_minute] with integers "
            f"0 <= start < end <= {MINUTES_PER_DAY}"
        )
    return [value[0], value[1]]


def _grid_override(value, count, path):
    if not isinstance(value, list) or len(value) != count:
        raise IndoorScenarioError(f"{path} must contain exactly {count} booleans")
    if any(type(item) is not bool for item in value):
        raise IndoorScenarioError(f"{path} entries must be true or false")
    return list(value)


def _solar_override(value, count, path):
    if not isinstance(value, list) or len(value) != count:
        raise IndoorScenarioError(f"{path} must contain exactly {count} numbers")
    output = []
    for index, item in enumerate(value):
        if (isinstance(item, bool) or not isinstance(item, (int, float))
                or not math.isfinite(item) or item < 0):
            raise IndoorScenarioError(f"{path}[{index}] must be a finite non-negative number")
        output.append(float(item))
    return output


def load_storm_sequence(sequence_path, base_cfg):
    """Strictly load a synthetic per-day storm sequence against a validated base scenario.

    Returns (normalized_days, sha256_hex_of_document_bytes). Every day object
    may override the base grid availability and solar series (full-length
    replacements) and may schedule an optional makeup-water outage window plus
    a list of synthetic yard tasks in the yard-schedule task shape. Task IDs
    must be unique across the whole sequence so the deferral ledger stays
    unambiguous.
    """
    raw = Path(sequence_path).read_bytes()
    sequence_sha256 = hashlib.sha256(raw).hexdigest()
    loaded = json.loads(raw)
    document = _document(loaded, _SEQUENCE_DOC_KEYS, _SEQUENCE_DOC_REQUIRED, "storm sequence")
    if document["schema"] != STORM_SEQUENCE_INPUT_SCHEMA:
        raise IndoorScenarioError(
            f"storm sequence.schema must be {STORM_SEQUENCE_INPUT_SCHEMA!r}"
        )
    for key in ("description", "notes"):
        if key in document and (not isinstance(document[key], str) or not document[key].strip()):
            raise IndoorScenarioError(f"storm sequence.{key} must be a non-empty string")
    raw_days = document["days"]
    if not isinstance(raw_days, list) or not raw_days:
        raise IndoorScenarioError("storm sequence.days must be a non-empty list")
    if len(raw_days) > MAX_SEQUENCE_DAYS:
        raise IndoorScenarioError(
            f"storm sequence.days is bounded to {MAX_SEQUENCE_DAYS} consecutive days"
        )

    count = base_cfg["intervals"]["count"]
    days = []
    seen_task_ids = set()
    for day_index, raw_day in enumerate(raw_days, 1):
        path = f"storm sequence.days[{day_index - 1}]"
        day = _document(raw_day, _DAY_KEYS, _DAY_REQUIRED, path)
        normalized = {
            "label": _day_label(day["label"], f"{path}.label"),
            "makeup_outage": None,
            "grid_available_by_interval": None,
            "solar_power_kw_by_interval": None,
            "yard_tasks": [],
        }
        if "makeup_outage" in day and day["makeup_outage"] is not None:
            normalized["makeup_outage"] = _makeup_outage(day["makeup_outage"], f"{path}.makeup_outage")
        if "grid_available_by_interval" in day and day["grid_available_by_interval"] is not None:
            normalized["grid_available_by_interval"] = _grid_override(
                day["grid_available_by_interval"], count, f"{path}.grid_available_by_interval",
            )
        if "solar_power_kw_by_interval" in day and day["solar_power_kw_by_interval"] is not None:
            normalized["solar_power_kw_by_interval"] = _solar_override(
                day["solar_power_kw_by_interval"], count, f"{path}.solar_power_kw_by_interval",
            )
        raw_tasks = day.get("yard_tasks")
        if raw_tasks is not None:
            if not isinstance(raw_tasks, list):
                raise IndoorScenarioError(f"{path}.yard_tasks must be a list")
            if raw_tasks:
                tasks, _ = _load_schedule_tasks(raw_tasks)
                for task in tasks:
                    if task["task_id"] in seen_task_ids:
                        raise IndoorScenarioError(
                            f"Duplicate task_id across the storm sequence: {task['task_id']!r}"
                        )
                    seen_task_ids.add(task["task_id"])
                normalized["yard_tasks"] = tasks
        days.append(normalized)
    return days, sequence_sha256


def _allocate_intervals(start, end, power_kw, intervals, interval_minutes, remaining, owed_cap=None):
    """Credit one task against prorated per-interval curtailed-solar budgets.

    Mirrors the `yard_schedule` interval math: a task may draw at most the
    uniform prorated share of an interval's initial curtailed solar for its
    overlap minutes, capped further by that interval's remaining unallocated
    budget, and every credited kWh is deducted immediately so overlapping or
    backlog work cannot double-count the same surplus. `owed_cap` limits the
    total requested energy when re-attempting a deferred backlog entry.
    """
    allocations = []
    requested_total = 0.0
    credited_total = 0.0
    owed_remaining = owed_cap
    for index, interval in enumerate(intervals):
        left = max(start, interval["start_minute"])
        right = min(end, interval["end_minute"])
        if left >= right:
            continue
        overlap = right - left
        window_share = float(interval["solar_curtailed_kwh"]) * (overlap / interval_minutes)
        available_before = min(remaining[index], window_share)
        requested = power_kw * (overlap / 60.0)
        if owed_remaining is not None:
            requested = min(requested, owed_remaining)
        credited = min(requested, available_before)
        remaining[index] = max(0.0, remaining[index] - credited)
        if owed_remaining is not None:
            owed_remaining -= credited
        requested_total += requested
        credited_total += credited
        allocations.append({
            "interval_index": index,
            "start_minute": left,
            "end_minute": right,
            "grid_available": interval["grid_available"],
            "available_before_task_kwh": _clean_float(available_before),
            "requested_kwh": _clean_float(requested),
            "credited_kwh": _clean_float(credited),
            "unserved_kwh": _clean_float(requested - credited),
            "interval_remaining_curtailed_after_kwh": _clean_float(remaining[index]),
        })
    return allocations, requested_total, credited_total


def simulate_storm_days(config_path, sequence_path, manifest_path, expected_digest):
    """Run a bounded consecutive-storm sequence with carried state and backlog.

    Each day deep-copies the base scenario, injects the previous day's final
    battery charge and water stock as that day's initial values (the base
    config bytes and `simulate_day` defaults are never modified), applies the
    day's optional grid/solar overrides and makeup outage, then evaluates the
    day's yard tasks against curtailed solar with the yard-schedule interval
    math. Unserved task kWh rolls into a FIFO backlog that later days
    re-attempt from any remaining interval surplus. All output is descriptive
    bookkeeping: no physical operation is authorized and no agronomic claim
    is made or implied.
    """
    component, manifest = _load_verified_manifest(manifest_path, expected_digest)
    base_cfg = load_indoor_scenario(config_path)
    days, sequence_sha256 = load_storm_sequence(sequence_path, base_cfg)

    manifest_components = {
        row["componentId"]: row
        for row in manifest["components"]
        if isinstance(row.get("componentId"), str)
    }
    for day in days:
        for task in day["yard_tasks"]:
            component_id = task["component_id"]
            if component_id is not None and component_id not in manifest_components:
                raise IndoorScenarioError(
                    f"Task {task['task_id']!r} references component_id {component_id!r} "
                    "not present in equipment manifest"
                )

    carry_charge = float(base_cfg["battery"]["initial_charge_kwh"])
    carry_water = float(base_cfg["water"]["initial_stock_l"])
    backlog = []
    day_reports = []
    total_curtailed = 0.0
    total_shed_critical = 0.0
    total_shed_noncritical = 0.0
    total_yard_requested = 0.0
    total_yard_credited = 0.0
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
        for task in day["yard_tasks"]:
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
            if task["notes"] is not None:
                entry["notes"] = task["notes"]
            task_rows.append(entry)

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
            backlog_rows.append({
                "origin_day_index": entry["origin_day_index"],
                "task_id": entry["task_id"],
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
                    "window_minutes": list(row["window_minutes"]),
                    "power_kw": row["power_kw"],
                    "owed_kwh": row["unserved_kwh"],
                })
        closing_backlog = math.fsum(entry["owed_kwh"] for entry in backlog)

        carry_charge = float(energy["battery_final_charge_kwh"])
        carry_water = float(water["final_stock_l"])
        day_reports.append({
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
            "conflicts": _detect_conflicts(day["yard_tasks"]),
            "yard_tasks": task_rows,
            "backlog": {
                "opening_kwh": _clean_float(opening_backlog),
                "recredited_kwh": _clean_float(recredited_total),
                "newly_deferred_kwh": _clean_float(newly_deferred),
                "closing_kwh": _clean_float(closing_backlog),
                "entries": backlog_rows,
            },
        })
        total_curtailed += energy["solar_curtailed_kwh"]
        total_shed_critical += energy["shed_critical_kwh"]
        total_shed_noncritical += energy["shed_noncritical_kwh"]
        total_yard_requested += math.fsum(row["requested_kwh"] for row in task_rows)
        total_yard_credited += math.fsum(row["credited_kwh"] for row in task_rows)
        total_backlog_recredited += recredited_total
        total_newly_deferred += newly_deferred

    receipt = {
        "schema": STORM_SEQUENCE_SCHEMA,
        "scope": "simulation_only",
        "below_grade_rooms": False,
        "physical_operation_authorized": False,
        "agronomic_claim_allowed": False,
        "measured_field_performance": False,
        "component": component,
        "base_scenario": {
            "name": base_cfg["scenario"]["name"],
            "version": base_cfg["scenario"]["version"],
            "schema_version": 2 if "recovery_power_load" in base_cfg["water"] else 1,
        },
        "sequence": {
            "input_sha256": sequence_sha256,
            "day_count": len(days),
            "labels": [day["label"] for day in days],
        },
        "state_policy": (
            "Each day deep-copies the base scenario and carries the previous day's final "
            "battery charge and water stock into battery.initial_charge_kwh and "
            "water.initial_stock_l; simulate_day defaults and base config bytes are unchanged."
        ),
        "backlog_policy": (
            "Each day's own yard tasks are evaluated first in listed order against that day's "
            "curtailed solar with per-interval budgets deducted after each task; deferred "
            "unserved kWh then rolls into a FIFO backlog re-attempted on later days from any "
            "remaining interval surplus."
        ),
        "days": day_reports,
        "totals": {
            "day_count": len(days),
            "solar_curtailed_kwh": _clean_float(total_curtailed),
            "shed_critical_kwh": _clean_float(total_shed_critical),
            "shed_noncritical_kwh": _clean_float(total_shed_noncritical),
            "yard_requested_kwh": _clean_float(total_yard_requested),
            "yard_credited_kwh": _clean_float(total_yard_credited),
            "yard_unserved_kwh": _clean_float(total_yard_requested - total_yard_credited),
            "backlog_recredited_kwh": _clean_float(total_backlog_recredited),
            "newly_deferred_kwh": _clean_float(total_newly_deferred),
            "final_backlog_kwh": _clean_float(closing_backlog),
            "final_battery_charge_kwh": _clean_float(carry_charge),
            "final_water_stock_l": _clean_float(carry_water),
        },
        "assumptions": [
            "Synthetic multi-day storm-sequence bookkeeping only; no actuator, hardware control, or field authorization.",
            "Battery charge and water stock carry between days; solar, grid outages, task powers and all reserves remain invented software inputs.",
            "Deferred yard energy is descriptive bookkeeping; it reserves no equipment, labor or real energy and cannot double-count curtailed solar.",
            "Equipment manifest supplies pinned synthetic identity only; construction energy allowances remain in the OCE ledger.",
            "No agronomic, food-safety, storm-certification, site-suitability, or performance claim is made or implied.",
        ],
    }
    return receipt
