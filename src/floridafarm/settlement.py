"""Synthetic settlement-001 daily farm resource rollup and contribution emitter.

AI-assisted personal hobby and learning prototype. All numbers are derived
deterministically from this repository's synthetic fixtures (campus concept
model, elevated rural Florida humid/storm indoor interval simulator, single-day
dry-yard rehearsal schedule, and multi-day machinery dispatch) without
imputing unmodeled physical or agronomic quantities.

BG-001..015 remain UNRESOLVED and sustainability remains ``not_assessed``.
No agronomic, food-safety, yield, nutrient-dosing, storm-certification,
site-suitability, physical, construction, or habitation readiness is claimed.
"""

from __future__ import annotations

from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any

from .config import load_scenario
from .indoor import load_indoor_scenario, simulate_day
from .machinery import ROLE_CLASSES, simulate_machinery_dispatch
from .model import (
    canopy_area_m2,
    crop_rows,
    energy_balance,
    water_balance,
    zone_footprint_m2,
)
from .yard import yard_schedule

SCENARIO_SCHEMA = "settlement-scenario/1"
CONTRIBUTION_SCHEMA = "settlement-contribution/1"
ROLLUP_SCHEMA = "synthetic-farm-settlement-rollup/1"

REPO_NAME = "rural-florida-agriculture"
ZONE_ID = "farm"

PINNED_SCENARIO_ID = "settlement-001"
PINNED_SCENARIO_SHA256 = (
    "7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00"
)
PINNED_EQUIPMENT_MANIFEST_SHA256 = (
    "e295a1fd6c7e1519a96bbef4bf86736b5f6d16b393f0f9151eaa8df93b44c736"
)

GENERATED_BY_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-settlement "
    "--out examples/settlement-001/contribution.json"
)

CANONICAL_RESOURCES = (
    "electricity_kwh_per_day",
    "water_l_per_day",
    "floor_area_m2",
    "crew_hours_per_day",
    "robot_hours_per_day",
    "drone_flight_minutes_per_day",
    "oxygen_kg_per_day",
    "consumables_kg_per_day",
    "food_kcal_per_day",
)

VALID_DIRECTIONS = frozenset({"demand", "supply"})
VALID_RESOURCE_STATUSES = frozenset({"derived", "declared_assumption", "not_assessed"})
VALID_SERVICE_DIRECTIONS = frozenset({"provides", "needs"})
VALID_SERVICE_STATUSES = frozenset(
    {"derived", "declared_assumption", "not_assessed", "evidence_only", "planned"}
)

REQUIRED_CONTRIBUTION_KEYS = frozenset(
    {
        "schema",
        "scenario_id",
        "scenario_sha256",
        "repo",
        "zone_id",
        "site",
        "synthetic",
        "resources",
        "services",
        "dependencies",
        "gates",
        "generated_by",
    }
)
REQUIRED_RESOURCE_KEYS = frozenset(
    {"resource", "direction", "value", "status", "basis", "source_ref"}
)
REQUIRED_SERVICE_KEYS = frozenset(
    {"service_id", "direction", "counterpart_zone", "status", "description"}
)
REQUIRED_DEPENDENCY_KEYS = frozenset({"on_repo", "reason"})

EXTENSION_SERVICE_RE = re.compile(r"^x_[a-z0-9]+(?:_[a-z0-9]+)*$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-001" / "scenario.json"
DEFAULT_CAMPUS_CONFIG_PATH = REPO_ROOT / "config" / "scenario.json"
DEFAULT_INDOOR_CONFIG_PATH = REPO_ROOT / "config" / "florida-elevated-humid-storm.json"
DEFAULT_MACHINERY_SCHEDULE_PATH = (
    REPO_ROOT / "config" / "machinery-schedule-example.json"
)
DEFAULT_YARD_TASKS_PATH = REPO_ROOT / "config" / "yard-schedule-example.json"
DEFAULT_EQUIPMENT_MANIFEST_PATH = (
    REPO_ROOT / "tests" / "fixtures" / "component-manifest.json"
)


class SettlementError(ValueError):
    """Raised when a settlement input, rollup, or contribution fails strict validation."""


def canonical_json_bytes(obj: Any) -> bytes:
    """Return canonical UTF-8 LF JSON bytes with sorted keys and 2-space indent."""
    text = (
        json.dumps(
            obj,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    )
    return text.encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    """Return lowercase hex SHA-256 digest for raw bytes."""
    return hashlib.sha256(data).hexdigest()


def _to_decimal(value: int | float | str | Decimal) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _round6(value: Decimal) -> float:
    rounded = float(round(value, 6))
    return 0.0 if rounded == 0.0 else rounded


def _fmt(value: Decimal | float | int) -> str:
    d = Decimal(f"{_to_decimal(value):.6f}").normalize()
    if d == Decimal(0):
        return "0"
    return format(d, "f")


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_valid_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise SettlementError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _reject_constant(token: str) -> Any:
    raise SettlementError(f"non-finite JSON constant not allowed: {token}")


def load_strict_json(path: Path | str) -> tuple[Any, bytes]:
    """Read UTF-8 JSON strictly, rejecting duplicate object keys and NaN/Infinity."""
    file_path = Path(path)
    raw = file_path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SettlementError(f"{file_path}: invalid UTF-8: {exc}") from exc
    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as exc:
        raise SettlementError(f"{file_path}: invalid JSON: {exc}") from exc
    return parsed, raw


def check_safe_output_path(path: Path | str) -> None:
    """Refuse writing through a symlink file or symlink ancestor directory."""
    target = Path(path)
    if target.is_symlink():
        raise SettlementError(f"refusing to write through symlink: {target}")
    for parent in target.parents:
        if parent.is_symlink():
            raise SettlementError(f"refusing to write under symlink parent: {parent}")


def _display_ref(path: Path | str, repo_root: Path = REPO_ROOT) -> str:
    resolved = Path(path).resolve()
    root_resolved = Path(repo_root).resolve()
    try:
        return resolved.relative_to(root_resolved).as_posix()
    except ValueError:
        return Path(path).name


def load_settlement_scenario(
    scenario_path: Path | str = DEFAULT_SCENARIO_PATH,
    *,
    expected_sha256: str | None = None,
) -> tuple[dict[str, Any], str]:
    """Load and validate a settlement-scenario/1 file and return (scenario, sha256)."""
    obj, raw = load_strict_json(scenario_path)
    digest = sha256_bytes(raw)
    if expected_sha256 is not None and digest != expected_sha256:
        raise SettlementError(
            f"scenario SHA-256 mismatch: expected {expected_sha256}, got {digest}"
        )
    if not isinstance(obj, dict):
        raise SettlementError("scenario root must be a JSON object")

    required = {
        "schema",
        "scenario_id",
        "synthetic",
        "disclaimer",
        "horizon_days",
        "sites",
        "default_site",
        "population",
        "resources",
        "zones",
        "services",
    }
    missing = sorted(required - set(obj.keys()))
    if missing:
        raise SettlementError(
            f"scenario missing required keys: {', '.join(missing)}"
        )
    if obj.get("schema") != SCENARIO_SCHEMA:
        raise SettlementError(f"scenario.schema must be {SCENARIO_SCHEMA!r}")
    if not _is_non_empty_str(obj.get("scenario_id")):
        raise SettlementError("scenario.scenario_id must be a non-empty string")
    if obj.get("synthetic") is not True:
        raise SettlementError("scenario.synthetic must be true")
    sites = obj.get("sites")
    if (
        not isinstance(sites, list)
        or not sites
        or not all(_is_non_empty_str(s) for s in sites)
        or len(set(sites)) != len(sites)
    ):
        raise SettlementError("scenario.sites must be a non-empty list of unique strings")
    if obj.get("default_site") not in sites:
        raise SettlementError("scenario.default_site must be in scenario.sites")
    resources = obj.get("resources")
    if (
        not isinstance(resources, list)
        or list(resources) != list(CANONICAL_RESOURCES)
    ):
        raise SettlementError(
            "scenario.resources must match the 9 canonical settlement resources"
        )
    zones = obj.get("zones")
    if not isinstance(zones, list) or not zones:
        raise SettlementError("scenario.zones must be a non-empty list")
    farm_zone = next(
        (z for z in zones if isinstance(z, dict) and z.get("zone_id") == ZONE_ID),
        None,
    )
    if farm_zone is None or REPO_NAME not in (farm_zone.get("repos") or []):
        raise SettlementError(
            f"scenario.zones must declare repo {REPO_NAME!r} under zone {ZONE_ID!r}"
        )
    return obj, digest


def compute_daily_settlement_rollup(
    *,
    campus_config_path: Path | str = DEFAULT_CAMPUS_CONFIG_PATH,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    machinery_schedule_path: Path | str = DEFAULT_MACHINERY_SCHEDULE_PATH,
    yard_tasks_path: Path | str = DEFAULT_YARD_TASKS_PATH,
    equipment_manifest_path: Path | str = DEFAULT_EQUIPMENT_MANIFEST_PATH,
    expected_equipment_sha256: str = PINNED_EQUIPMENT_MANIFEST_SHA256,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Compute daily farm resource totals directly from farm simulation modules.

    Combines four existing deterministic farm simulation pipelines without
    hardcoding derived outputs or double-counting overlapping schedules:

    1. Campus sizing model (``config/scenario.json`` via ``floridafarm.model``):
       indoor grow-zone footprint, packhouse area, screenhouse area, stacked
       canopy area, and annual/daily placeholder fresh-mass crop yields.
    2. Bounded indoor interval simulation (``config/florida-elevated-humid-storm.json``
       via ``floridafarm.indoor.simulate_day``): daily indoor withdrawal,
       makeup water, solar availability, lit crop area, and chemical inventory
       metadata.
    3. Multi-day machinery dispatch (``config/machinery-schedule-example.json``
       via ``floridafarm.machinery.simulate_machinery_dispatch``): per-day
       indoor requested electrical loads, power-coupled water recovery,
       recurring machinery kWh demand, and per-role scheduled task hours across
       consecutive days (strictly separating one-time construction energy).
    4. Single-day dry-yard rehearsal (``config/yard-schedule-example.json`` via
       ``floridafarm.yard.yard_schedule``): retained as a single-day peak
       cross-check only and excluded from additive totals so overlapping BF-001
       and humanoid tote-handoff tasks are never double-counted.
    """
    campus_path = Path(campus_config_path)
    indoor_path = Path(indoor_config_path)
    machinery_path = Path(machinery_schedule_path)
    yard_path = Path(yard_tasks_path)
    manifest_path = Path(equipment_manifest_path)

    campus_cfg = load_scenario(str(campus_path))
    campus_water = water_balance(campus_cfg)
    campus_energy = energy_balance(campus_cfg)
    campus_crops = crop_rows(campus_cfg)
    indoor_zone_fp = _to_decimal(zone_footprint_m2(campus_cfg))
    packhouse_area = _to_decimal(campus_cfg["campus"]["packhouse_area_m2"])
    screenhouse_area = _to_decimal(campus_cfg["campus"]["screenhouse_area_m2"])
    total_floor_area = indoor_zone_fp + packhouse_area + screenhouse_area
    campus_canopy = _to_decimal(canopy_area_m2(campus_cfg))

    indoor_cfg = load_indoor_scenario(str(indoor_path))
    base_indoor = simulate_day(indoor_cfg)
    indoor_lit_area = sum(
        (_to_decimal(p["area_m2"]) for p in base_indoor["lighting_profiles"]),
        Decimal(0),
    )

    dispatch = simulate_machinery_dispatch(
        indoor_path,
        machinery_path,
        manifest_path,
        expected_equipment_sha256,
    )
    if dispatch["totals"]["one_time_construction_energy_added_kwh"] != 0.0:
        raise SettlementError(
            "machinery dispatch unexpectedly included one-time construction energy"
        )

    yard_receipt = yard_schedule(
        indoor_path,
        manifest_path,
        expected_equipment_sha256,
        yard_path,
    )

    days = dispatch["days"]
    day_count = len(days)
    if day_count <= 0:
        raise SettlementError("machinery dispatch produced zero days")
    day_count_dec = Decimal(day_count)

    indoor_requested_sum = Decimal(0)
    water_recovered_sum = Decimal(0)
    water_shortfall_sum = Decimal(0)
    role_minutes: dict[str, int] = {role: 0 for role in ROLE_CLASSES}
    role_task_counts: dict[str, int] = {role: 0 for role in ROLE_CLASSES}

    for day in days:
        es = day["energy_summary"]
        day_indoor_requested = (
            _to_decimal(es["served_critical_kwh"])
            + _to_decimal(es["served_noncritical_kwh"])
            + _to_decimal(es["shed_critical_kwh"])
            + _to_decimal(es["shed_noncritical_kwh"])
        )
        indoor_requested_sum += day_indoor_requested
        ws = day["water_summary"]
        water_recovered_sum += _to_decimal(ws["recovered_l"])
        water_shortfall_sum += _to_decimal(ws["shortfall_l"])
        for task in day["machinery_tasks"]:
            start_min, end_min = task["window_minutes"]
            role = task["role_class"]
            role_minutes[role] = role_minutes.get(role, 0) + (end_min - start_min)
            role_task_counts[role] = role_task_counts.get(role, 0) + 1

    indoor_requested_per_day = indoor_requested_sum / day_count_dec
    machinery_requested_total = _to_decimal(dispatch["totals"]["machinery_requested_kwh"])
    machinery_requested_per_day = machinery_requested_total / day_count_dec
    machinery_served_total = _to_decimal(
        dispatch["totals"]["machinery_credited_kwh"]
    ) + _to_decimal(dispatch["totals"]["backlog_recredited_kwh"])
    machinery_served_per_day = machinery_served_total / day_count_dec
    total_electricity_demand = indoor_requested_per_day + machinery_requested_per_day
    base_solar_available = _to_decimal(
        base_indoor["energy_summary"]["solar_available_kwh"]
    )

    water_withdrawal_per_day = _to_decimal(
        base_indoor["water_summary"]["requested_withdrawal_l"]
    )
    water_coupled_recovery_per_day = water_recovered_sum / day_count_dec
    water_net_external_demand = max(
        Decimal(0), water_withdrawal_per_day - water_coupled_recovery_per_day
    )
    water_scheduled_makeup_per_day = _to_decimal(
        base_indoor["water_summary"]["makeup_l"]
    )
    water_mean_shortfall_per_day = water_shortfall_sum / day_count_dec

    role_hours_per_day = {
        role: _round6(Decimal(minutes) / Decimal(60) / day_count_dec)
        for role, minutes in sorted(role_minutes.items())
    }
    humanoid_hours_per_day = Decimal(role_minutes["humanoid-concept"]) / Decimal(60) / day_count_dec
    human_tooling_hours_per_day = Decimal(role_minutes["human"]) / Decimal(60) / day_count_dec

    yard_role_minutes: dict[str, int] = {}
    for task in yard_receipt["tasks"]:
        start_min, end_min = task["window_minutes"]
        role = task["role_class"]
        yard_role_minutes[role] = yard_role_minutes.get(role, 0) + (end_min - start_min)
    yard_role_hours = {
        role: _round6(Decimal(minutes) / Decimal(60))
        for role, minutes in sorted(yard_role_minutes.items())
    }

    annual_fresh_yield_kg = sum(
        (_to_decimal(row["annual_kg"]) for row in campus_crops),
        Decimal(0),
    )
    daily_fresh_yield_kg = annual_fresh_yield_kg / Decimal(365)

    chem_records = base_indoor["chemical_inventory"]
    chem_below_reserve = sum(
        1 for rec in chem_records if rec["reserve_status"] == "BELOW_RESERVE"
    )

    return {
        "schema": ROLLUP_SCHEMA,
        "scope": "simulation_only",
        "synthetic": True,
        "sustainability": "not_assessed",
        "below_grade_rooms": False,
        "physical_operation_authorized": False,
        "agronomic_claim_allowed": False,
        "measured_field_performance": False,
        "sources": {
            "campus_config": _display_ref(campus_path, repo_root),
            "indoor_config": _display_ref(indoor_path, repo_root),
            "machinery_schedule": _display_ref(machinery_path, repo_root),
            "yard_tasks": _display_ref(yard_path, repo_root),
            "equipment_manifest": _display_ref(manifest_path, repo_root),
        },
        "input_digests": {
            "campus_config_sha256": sha256_bytes(campus_path.read_bytes()),
            "indoor_config_sha256": sha256_bytes(indoor_path.read_bytes()),
            "machinery_schedule_sha256": sha256_bytes(machinery_path.read_bytes()),
            "yard_tasks_sha256": sha256_bytes(yard_path.read_bytes()),
            "equipment_manifest_sha256": dispatch["component"][
                "component_manifest_sha256"
            ],
        },
        "dispatch_day_count": day_count,
        "electricity": {
            "indoor_requested_kwh_per_day": _round6(indoor_requested_per_day),
            "machinery_requested_kwh_total": _round6(machinery_requested_total),
            "machinery_requested_kwh_per_day": _round6(machinery_requested_per_day),
            "machinery_curtailed_solar_served_kwh_per_day": _round6(
                machinery_served_per_day
            ),
            "total_gross_demand_kwh_per_day": _round6(total_electricity_demand),
            "above_ground_solar_available_kwh_per_day": _round6(base_solar_available),
            "above_ground_solar_credited_to_subsurface_supply": False,
            "one_time_construction_energy_added_kwh": 0.0,
            "campus_sizing_reference_kwh_per_day": _round6(
                _to_decimal(campus_energy["total_kwh_per_day"])
            ),
        },
        "water": {
            "indoor_withdrawal_l_per_day": _round6(water_withdrawal_per_day),
            "indoor_coupled_recovery_l_per_day": _round6(
                water_coupled_recovery_per_day
            ),
            "net_external_demand_l_per_day": _round6(water_net_external_demand),
            "scheduled_makeup_l_per_day": _round6(water_scheduled_makeup_per_day),
            "mean_shortfall_l_per_day": _round6(water_mean_shortfall_per_day),
            "above_ground_rainwater_credited_to_subsurface_supply": False,
            "campus_sizing_net_makeup_l_per_day": _round6(
                _to_decimal(campus_water["net_makeup_l_per_day"])
            ),
        },
        "area": {
            "indoor_zone_footprint_m2": _round6(indoor_zone_fp),
            "packhouse_area_m2": _round6(packhouse_area),
            "screenhouse_area_m2": _round6(screenhouse_area),
            "total_floor_area_m2": _round6(total_floor_area),
            "campus_canopy_area_m2": _round6(campus_canopy),
            "indoor_fixture_lit_area_m2": _round6(indoor_lit_area),
        },
        "roles": {
            "machinery_dispatch_day_count": day_count,
            "machinery_dispatch_minutes_total_by_role": dict(
                sorted(role_minutes.items())
            ),
            "machinery_dispatch_task_count_by_role": dict(
                sorted(role_task_counts.items())
            ),
            "machinery_dispatch_hours_per_day_by_role": role_hours_per_day,
            "robot_hours_per_day": _round6(humanoid_hours_per_day),
            "attended_tooling_human_hours_per_day": _round6(
                human_tooling_hours_per_day
            ),
            "crew_labor_schedule_modeled": False,
            "crew_hours_per_day": None,
        },
        "yard_rehearsal_reference": {
            "task_count": yard_receipt["task_count"],
            "conflict_count": yard_receipt["conflict_count"],
            "tasks_requested_kwh": _round6(
                _to_decimal(yard_receipt["totals"]["tasks_requested_kwh"])
            ),
            "tasks_credited_kwh": _round6(
                _to_decimal(yard_receipt["totals"]["tasks_credited_kwh"])
            ),
            "tasks_unserved_kwh": _round6(
                _to_decimal(yard_receipt["totals"]["tasks_unserved_kwh"])
            ),
            "hours_by_role": yard_role_hours,
            "excluded_from_additive_totals_reason": (
                "Single-day yard rehearsal overlaps BF-001 and humanoid tote-handoff "
                "activities already represented in the multi-day machinery dispatch; "
                "retained as a cross-check only to prevent double-counting."
            ),
        },
        "crops": {
            "crop_count": len(campus_crops),
            "annual_fresh_yield_kg": _round6(annual_fresh_yield_kg),
            "daily_fresh_yield_kg": _round6(daily_fresh_yield_kg),
            "kcal_conversion_available": False,
            "food_kcal_per_day": None,
        },
        "chemical_inventory": {
            "record_count": len(chem_records),
            "below_reserve_count": chem_below_reserve,
            "records": [
                {
                    "name": rec["name"],
                    "stock_amount": rec["stock_amount"],
                    "reserve_amount": rec["reserve_amount"],
                    "unit": rec["unit"],
                    "reserve_status": rec["reserve_status"],
                }
                for rec in chem_records
            ],
            "daily_consumption_rate_modeled": False,
            "consumables_kg_per_day": None,
        },
        "gas_exchange": {
            "oxygen_model_available": False,
            "oxygen_kg_per_day": None,
        },
        "aerial_ops": {
            "drone_flight_model_available": False,
            "drone_flight_minutes_per_day": None,
        },
        "work_package_ids_referenced": list(
            dispatch["work_package_linkage"]["declared_ids"]
        ),
        "manifest_assets_referenced": sorted(
            asset for asset in dispatch["totals"]["by_asset"] if asset != "unassigned"
        ),
    }


def validate_settlement_contribution(
    obj: Any,
    scenario: dict[str, Any],
    expected_scenario_sha256: str,
) -> list[str]:
    """Validate a settlement-contribution/1 object against a loaded scenario."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["contribution root must be a JSON object"]

    keys = set(obj.keys())
    missing = sorted(REQUIRED_CONTRIBUTION_KEYS - keys)
    extra = sorted(keys - REQUIRED_CONTRIBUTION_KEYS)
    if missing:
        errors.append(f"missing required top-level keys: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected top-level keys: {', '.join(extra)}")

    if obj.get("schema") != CONTRIBUTION_SCHEMA:
        errors.append(
            f"schema must be {CONTRIBUTION_SCHEMA!r}, got {obj.get('schema')!r}"
        )
    if obj.get("scenario_id") != scenario["scenario_id"]:
        errors.append(
            f"scenario_id must be {scenario['scenario_id']!r}, got {obj.get('scenario_id')!r}"
        )

    sha = obj.get("scenario_sha256")
    if not isinstance(sha, str) or not SHA256_RE.match(sha):
        errors.append("scenario_sha256 must be a 64-character lowercase hex string")
    elif sha != expected_scenario_sha256:
        errors.append(
            f"scenario_sha256 mismatch: expected {expected_scenario_sha256}, got {sha}"
        )

    if obj.get("synthetic") is not True:
        errors.append("synthetic must be boolean true")

    zone_map = {z["zone_id"]: set(z["repos"]) for z in scenario["zones"]}
    zone_id = obj.get("zone_id")
    repo = obj.get("repo")
    if not _is_non_empty_str(zone_id) or zone_id not in zone_map:
        errors.append(f"zone_id {zone_id!r} is not declared in scenario.zones")
    if not _is_non_empty_str(repo):
        errors.append("repo must be a non-empty string")
    elif zone_id in zone_map and repo not in zone_map[zone_id]:
        errors.append(f"repo {repo!r} is not listed under zone {zone_id!r}")

    site = obj.get("site")
    if site not in scenario["sites"]:
        errors.append(f"site {site!r} is not in scenario.sites")

    if not _is_non_empty_str(obj.get("generated_by")):
        errors.append("generated_by must be a non-empty string")

    canonical_resources = list(scenario["resources"])
    canonical_resource_set = set(canonical_resources)
    resources = obj.get("resources")
    seen_resources: set[str] = set()
    seen_res_dir: set[tuple[str, str]] = set()
    if not isinstance(resources, list):
        errors.append("resources must be a list")
    else:
        for idx, entry in enumerate(resources):
            prefix = f"resources[{idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{prefix} must be an object")
                continue
            ekeys = set(entry.keys())
            emissing = sorted(REQUIRED_RESOURCE_KEYS - ekeys)
            eextra = sorted(ekeys - REQUIRED_RESOURCE_KEYS)
            if emissing:
                errors.append(f"{prefix} missing keys: {', '.join(emissing)}")
            if eextra:
                errors.append(f"{prefix} unexpected keys: {', '.join(eextra)}")
            res = entry.get("resource")
            if res not in canonical_resource_set:
                errors.append(f"{prefix}.resource {res!r} is not in scenario.resources")
            else:
                seen_resources.add(res)
            direction = entry.get("direction")
            if direction not in VALID_DIRECTIONS:
                errors.append(f"{prefix}.direction must be 'demand' or 'supply'")
            elif res in canonical_resource_set:
                pair = (res, direction)
                if pair in seen_res_dir:
                    errors.append(f"{prefix} duplicates resource+direction {pair}")
                seen_res_dir.add(pair)
            status = entry.get("status")
            value = entry.get("value")
            if status not in VALID_RESOURCE_STATUSES:
                errors.append(f"{prefix}.status invalid: {status!r}")
            elif status == "not_assessed":
                if value is not None:
                    errors.append(
                        f"{prefix}.value must be null when status is 'not_assessed'"
                    )
            else:
                if value is None or not _is_valid_number(value):
                    errors.append(
                        f"{prefix}.value must be a finite non-negative number when status is {status!r}"
                    )
            if not _is_non_empty_str(entry.get("basis")):
                errors.append(f"{prefix}.basis must be a non-empty string")
            if not _is_non_empty_str(entry.get("source_ref")):
                errors.append(f"{prefix}.source_ref must be a non-empty string")

        missing_res = [r for r in canonical_resources if r not in seen_resources]
        if missing_res:
            errors.append(
                f"resources must cover all 9 canonical resources; missing: {', '.join(missing_res)}"
            )

    canonical_service_ids = {s["service_id"] for s in scenario["services"]}
    services = obj.get("services")
    seen_svc: set[tuple[str, str, str | None]] = set()
    if not isinstance(services, list):
        errors.append("services must be a list")
    else:
        for idx, entry in enumerate(services):
            prefix = f"services[{idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{prefix} must be an object")
                continue
            if set(entry.keys()) != REQUIRED_SERVICE_KEYS:
                errors.append(
                    f"{prefix} must have exact keys {sorted(REQUIRED_SERVICE_KEYS)}"
                )
            sid = entry.get("service_id")
            if not isinstance(sid, str) or (
                sid not in canonical_service_ids and not EXTENSION_SERVICE_RE.match(sid)
            ):
                errors.append(f"{prefix}.service_id {sid!r} is not allowed")
            direction = entry.get("direction")
            if direction not in VALID_SERVICE_DIRECTIONS:
                errors.append(f"{prefix}.direction must be 'provides' or 'needs'")
            czone = entry.get("counterpart_zone")
            if czone is not None and czone not in zone_map:
                errors.append(
                    f"{prefix}.counterpart_zone {czone!r} must be null or a declared zone_id"
                )
            status = entry.get("status")
            if status not in VALID_SERVICE_STATUSES:
                errors.append(f"{prefix}.status invalid: {status!r}")
            if not _is_non_empty_str(entry.get("description")):
                errors.append(f"{prefix}.description must be a non-empty string")
            if (
                isinstance(sid, str)
                and isinstance(direction, str)
                and (czone is None or isinstance(czone, str))
            ):
                key = (sid, direction, czone)
                if key in seen_svc:
                    errors.append(f"{prefix} duplicates service entry {key}")
                seen_svc.add(key)

    dependencies = obj.get("dependencies")
    seen_deps: set[tuple[str, str]] = set()
    if not isinstance(dependencies, list):
        errors.append("dependencies must be a list")
    else:
        for idx, entry in enumerate(dependencies):
            prefix = f"dependencies[{idx}]"
            if not isinstance(entry, dict) or set(entry.keys()) != REQUIRED_DEPENDENCY_KEYS:
                errors.append(
                    f"{prefix} must have exact keys {sorted(REQUIRED_DEPENDENCY_KEYS)}"
                )
                continue
            on_repo = entry.get("on_repo")
            reason = entry.get("reason")
            if not _is_non_empty_str(on_repo):
                errors.append(f"{prefix}.on_repo must be a non-empty string")
            if not _is_non_empty_str(reason):
                errors.append(f"{prefix}.reason must be a non-empty string")
            if isinstance(on_repo, str) and isinstance(reason, str):
                pair = (on_repo, reason)
                if pair in seen_deps:
                    errors.append(f"{prefix} duplicates dependency {pair}")
                seen_deps.add(pair)

    gates = obj.get("gates")
    if not isinstance(gates, list) or not all(_is_non_empty_str(g) for g in gates):
        errors.append("gates must be a list of non-empty strings")
    elif len(set(gates)) != len(gates):
        errors.append("gates must not contain duplicates")

    return errors


def build_settlement_contribution(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_PATH,
    expected_scenario_sha256: str | None = None,
    site: str | None = None,
    campus_config_path: Path | str = DEFAULT_CAMPUS_CONFIG_PATH,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    machinery_schedule_path: Path | str = DEFAULT_MACHINERY_SCHEDULE_PATH,
    yard_tasks_path: Path | str = DEFAULT_YARD_TASKS_PATH,
    equipment_manifest_path: Path | str = DEFAULT_EQUIPMENT_MANIFEST_PATH,
    expected_equipment_sha256: str = PINNED_EQUIPMENT_MANIFEST_SHA256,
    repo_root: Path = REPO_ROOT,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build (contribution, rollup) for rural-florida-agriculture under settlement-001."""
    scenario, scenario_sha = load_settlement_scenario(
        scenario_path,
        expected_sha256=expected_scenario_sha256,
    )
    selected_site = scenario["default_site"] if site is None else site
    if selected_site not in scenario["sites"]:
        raise SettlementError(
            f"site {selected_site!r} is not in scenario.sites {scenario['sites']}"
        )

    rollup = compute_daily_settlement_rollup(
        campus_config_path=campus_config_path,
        indoor_config_path=indoor_config_path,
        machinery_schedule_path=machinery_schedule_path,
        yard_tasks_path=yard_tasks_path,
        equipment_manifest_path=equipment_manifest_path,
        expected_equipment_sha256=expected_equipment_sha256,
        repo_root=repo_root,
    )

    src = rollup["sources"]
    elec = rollup["electricity"]
    water = rollup["water"]
    area = rollup["area"]
    roles = rollup["roles"]
    yard_ref = rollup["yard_rehearsal_reference"]
    crops = rollup["crops"]
    chem = rollup["chemical_inventory"]
    day_count = rollup["dispatch_day_count"]

    yard_humanoid_h = yard_ref["hours_by_role"].get("humanoid-concept", 0.0)
    assets_list = ", ".join(rollup["manifest_assets_referenced"]) or "none"
    wp_list = ", ".join(rollup["work_package_ids_referenced"]) or "none"

    chem_desc = "; ".join(
        f"{rec['name']}={_fmt(rec['stock_amount'])} {rec['unit']} "
        f"(reserve {_fmt(rec['reserve_amount'])} {rec['unit']}, {rec['reserve_status']})"
        for rec in chem["records"]
    )

    generated_by = GENERATED_BY_DEFAULT
    if selected_site != scenario["default_site"]:
        generated_by = f"{GENERATED_BY_DEFAULT} --site {selected_site}"

    contribution: dict[str, Any] = {
        "schema": CONTRIBUTION_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "site": selected_site,
        "synthetic": True,
        "resources": [
            {
                "resource": "electricity_kwh_per_day",
                "direction": "demand",
                "value": elec["total_gross_demand_kwh_per_day"],
                "status": "derived",
                "basis": (
                    f"Daily gross farm electrical demand from {src['indoor_config']} and "
                    f"{day_count}-day {src['machinery_schedule']}: "
                    f"{_fmt(elec['indoor_requested_kwh_per_day'])} kWh/day indoor requested loads "
                    f"(critical + noncritical) + {_fmt(elec['machinery_requested_kwh_per_day'])} "
                    f"kWh/day mean recurring machinery dispatch "
                    f"({_fmt(elec['machinery_requested_kwh_total'])} kWh / {day_count} days; "
                    "one-time construction energy added = 0 kWh). Above-ground Florida PV "
                    f"({_fmt(elec['above_ground_solar_available_kwh_per_day'])} kWh/day) is not "
                    f"credited as {selected_site} utility supply, and the overlapping single-day "
                    f"{src['yard_tasks']} rehearsal ({_fmt(yard_ref['tasks_requested_kwh'])} "
                    "kWh/day) is retained as a cross-check only to avoid double-counting."
                ),
                "source_ref": f"{src['indoor_config']}; {src['machinery_schedule']}",
            },
            {
                "resource": "water_l_per_day",
                "direction": "demand",
                "value": water["net_external_demand_l_per_day"],
                "status": "derived",
                "basis": (
                    f"Daily net external water demand from {src['indoor_config']} averaged across "
                    f"{day_count}-day {src['machinery_schedule']}: "
                    f"{_fmt(water['indoor_withdrawal_l_per_day'])} L/day gross withdrawal minus "
                    f"{_fmt(water['indoor_coupled_recovery_l_per_day'])} L/day internal "
                    f"power-coupled recovery = {_fmt(water['net_external_demand_l_per_day'])} "
                    f"L/day ({_fmt(water['scheduled_makeup_l_per_day'])} L/day scheduled makeup, "
                    f"{_fmt(water['mean_shortfall_l_per_day'])} L/day mean storm shortfall). "
                    "Above-ground Florida rainwater harvest is not credited as "
                    f"{selected_site} utility supply."
                ),
                "source_ref": f"{src['indoor_config']}; {src['machinery_schedule']}",
            },
            {
                "resource": "floor_area_m2",
                "direction": "demand",
                "value": area["total_floor_area_m2"],
                "status": "derived",
                "basis": (
                    f"Campus ground floor footprint from {src['campus_config']} via "
                    "floridafarm.model: indoor grow-zone footprint "
                    f"({_fmt(area['indoor_zone_footprint_m2'])} m2) + packhouse "
                    f"({_fmt(area['packhouse_area_m2'])} m2) + citrus screenhouse "
                    f"({_fmt(area['screenhouse_area_m2'])} m2) = "
                    f"{_fmt(area['total_floor_area_m2'])} m2 (supporting "
                    f"{_fmt(area['campus_canopy_area_m2'])} m2 stacked indoor canopy; the "
                    f"separate interval fixture {src['indoor_config']} models "
                    f"{_fmt(area['indoor_fixture_lit_area_m2'])} m2 lit crop area)."
                ),
                "source_ref": src["campus_config"],
            },
            {
                "resource": "crew_hours_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": (
                    f"{src['machinery_schedule']} explicitly notes that no labor schedule or "
                    "safety review is modeled (its single role_class='human' task averages "
                    f"{_fmt(roles['attended_tooling_human_hours_per_day'])} h/day across "
                    f"{day_count} days as an attended-tooling electrical load placeholder only), "
                    f"and {src['campus_config']} / {src['indoor_config']} model no agronomic, "
                    "harvest, or packhouse crew hours; crew_hours_per_day is not imputed."
                ),
                "source_ref": f"{src['machinery_schedule']}; src/floridafarm/machinery.py",
            },
            {
                "resource": "robot_hours_per_day",
                "direction": "demand",
                "value": roles["robot_hours_per_day"],
                "status": "derived",
                "basis": (
                    f"Mean daily role_class='humanoid-concept' scheduled task duration from "
                    f"{day_count}-day {src['machinery_schedule']} "
                    f"({roles['machinery_dispatch_minutes_total_by_role']['humanoid-concept']} "
                    f"min / {day_count} days = {_fmt(roles['robot_hours_per_day'])} h/day; "
                    f"single-day dry-yard rehearsal {src['yard_tasks']} schedules "
                    f"{_fmt(yard_humanoid_h)} h on an active tote-handoff day). "
                    "Tracked/wheeled OCE machinery hours are kept separate."
                ),
                "source_ref": f"{src['machinery_schedule']}; {src['yard_tasks']}",
            },
            {
                "resource": "drone_flight_minutes_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": (
                    "rural-florida-agriculture models indoor, screenhouse, and dry-yard ground "
                    "schedules only and contains no aerial drone flight-minutes fixture; "
                    "aerial inspection is declared as a planned service need from drone-ops "
                    "and is not imputed."
                ),
                "source_ref": "docs/resilience-and-automation.md",
            },
            {
                "resource": "oxygen_kg_per_day",
                "direction": "supply",
                "value": None,
                "status": "not_assessed",
                "basis": (
                    "rural-florida-agriculture does not model crop photosynthetic O2 release "
                    "or canopy CO2/O2 gas exchange; oxygen_kg_per_day is not imputed."
                ),
                "source_ref": "docs/indoor-simulation.md",
            },
            {
                "resource": "consumables_kg_per_day",
                "direction": "demand",
                "value": None,
                "status": "not_assessed",
                "basis": (
                    f"chemical_inventory in {src['indoor_config']} tracks static stock and "
                    f"reserve metadata only ({chem_desc}) and deliberately models no daily "
                    "dosing, mixing, or consumption rate (kg/day); consumables_kg_per_day is "
                    "not imputed."
                ),
                "source_ref": f"{src['indoor_config']}; docs/indoor-simulation.md",
            },
            {
                "resource": "food_kcal_per_day",
                "direction": "supply",
                "value": None,
                "status": "not_assessed",
                "basis": (
                    f"{src['campus_config']} models placeholder fresh-mass yields across "
                    f"{crops['crop_count']} crops totaling {_fmt(crops['annual_fresh_yield_kg'])} "
                    f"kg/yr ({_fmt(crops['daily_fresh_yield_kg'])} kg/day) via "
                    "floridafarm.model.crop_rows without kcal/kg or edible-fraction conversion "
                    "factors; food_kcal_per_day is not imputed."
                ),
                "source_ref": f"{src['campus_config']}; src/floridafarm/model.py",
            },
        ],
        "services": [
            {
                "service_id": "food_supply",
                "direction": "provides",
                "counterpart_zone": "life-support",
                "status": "derived",
                "description": (
                    f"Controlled-environment crop production concept totaling "
                    f"{_fmt(crops['annual_fresh_yield_kg'])} kg/yr "
                    f"({_fmt(crops['daily_fresh_yield_kg'])} kg/day) placeholder fresh mass "
                    f"across {crops['crop_count']} crops in {src['campus_config']}; caloric "
                    "food_kcal_per_day remains not_assessed and no agronomic or food-safety "
                    "claim is made."
                ),
            },
            {
                "service_id": "power_and_water_utilities",
                "direction": "needs",
                "counterpart_zone": "life-support",
                "status": "derived",
                "description": (
                    f"Requires {_fmt(elec['total_gross_demand_kwh_per_day'])} kWh/day gross "
                    f"electrical supply and {_fmt(water['net_external_demand_l_per_day'])} "
                    "L/day net external makeup water (reconcilable via "
                    "synthetic-farm-water-handoff/2) from life-support utilities."
                ),
            },
            {
                "service_id": "robot_labor",
                "direction": "needs",
                "counterpart_zone": "robotics-bay",
                "status": "derived",
                "description": (
                    f"Requires {_fmt(roles['robot_hours_per_day'])} h/day mean supervised "
                    "humanoid-concept robot labor for dry-yard inert tote-handoff tasks "
                    f"({src['machinery_schedule']}; {_fmt(yard_humanoid_h)} h in single-day "
                    f"{src['yard_tasks']})."
                ),
            },
            {
                "service_id": "aerial_inspection",
                "direction": "needs",
                "counterpart_zone": "drone-ops",
                "status": "planned",
                "description": (
                    "Planned autonomous perimeter, roof solar array, and citrus screenhouse "
                    "optical/telemetry inspection support; flight minutes remain not_assessed."
                ),
            },
            {
                "service_id": "excavation_and_earthworks",
                "direction": "needs",
                "counterpart_zone": "fabrication-yard",
                "status": "derived",
                "description": (
                    "Coordinates tracked-concept and wheeled-concept dry-yard staging tasks "
                    f"referencing pinned BUNKER-01 manifest assets ({assets_list}) and "
                    f"work-package identities ({wp_list}); one-time construction energy stays "
                    "separate (0 kWh added) and BG-001..015 remain UNRESOLVED."
                ),
            },
            {
                "service_id": "equipment_maintenance",
                "direction": "needs",
                "counterpart_zone": "fabrication-yard",
                "status": "planned",
                "description": (
                    "Planned mechanical, hydraulic, and electrical maintenance and spares "
                    "support for pump skids, dehumidification, packhouse refrigeration, and "
                    "yard machinery; failure rates and spare masses are not modeled here."
                ),
            },
            {
                "service_id": "crop_trait_evidence",
                "direction": "needs",
                "counterpart_zone": "gene-editing-evidence",
                "status": "evidence_only",
                "description": (
                    "Link-only cross-map (docs/plant-trait-evidence-linkage.md) to sibling "
                    "base-editing-evidence plant-stage records (plant-cbe-2017, "
                    "plant-cbe-offtargets-2019, rice-seedcoat-cbe-2021); evidence only with "
                    "substitutes_for_environmental_control=false and no sequence/guide/dose."
                ),
            },
        ],
        "dependencies": [
            {
                "on_repo": "habitat-resource-sandbox",
                "reason": (
                    "Electrical utility bus, external makeup water supply, and "
                    "synthetic-farm-water-handoff/2 reconciliation with habitat reservoirs."
                ),
            },
            {
                "on_repo": "humanoid-robotics",
                "reason": (
                    "Supervised humanoid robot labor for synthetic dry-yard tote handoff "
                    "(humanoid-concept / pocket-pal) and storm-receipt auditing."
                ),
            },
            {
                "on_repo": "open-construction-equipment",
                "reason": (
                    "Pinned BUNKER-01 component manifest identity (BF-001..008, "
                    "BW-004/005/008/009/016), yard earthworks concepts, and equipment "
                    "maintenance support (one-time construction energy kept separate)."
                ),
            },
            {
                "on_repo": "follow-me-drone-agent",
                "reason": (
                    "Planned autonomous perimeter, roof PV, and screenhouse optical/telemetry "
                    "inspection flights (flight minutes not yet modeled in farm fixtures)."
                ),
            },
            {
                "on_repo": "aerial-workload-study",
                "reason": (
                    "Planned aerial survey workload scheduling and coverage-gap auditing "
                    "for farm campus inspections."
                ),
            },
            {
                "on_repo": "base-editing-evidence",
                "reason": (
                    "Link-only plant-stage trait evidence cross-map "
                    "(docs/plant-trait-evidence-linkage.md; evidence only, "
                    "substitutes_for_environmental_control=false, no agronomic claim)."
                ),
            },
        ],
        "gates": [
            "Owner review and approval of synthetic settlement-001 farm rollup and placeholder fixtures pending.",
            "BG-001..015 remain UNRESOLVED (human authority required; constructionAuthorized=false, physical_operation_authorized=false).",
            "Sustainability remains not_assessed across all farm and settlement fixtures.",
            "No agronomic, food-safety, yield, nutrient-dosing, storm-certification, site-suitability, physical, or habitation readiness claimed; synthetic/illustrative prototype only.",
            (
                "Site framing mismatch explicitly noted: rural-florida-agriculture fixtures "
                "model an elevated above-ground rural Florida campus (1.2 m raised floor, "
                "no below-grade rooms), not an underground vault; above-ground solar PV and "
                f"rainwater harvest are not credited as {selected_site} utility supply."
            ),
            (
                "Five canonical resources (crew_hours_per_day, drone_flight_minutes_per_day, "
                "oxygen_kg_per_day, consumables_kg_per_day, food_kcal_per_day) remain "
                "not_assessed (null) and are never imputed; kcal/kg crop conversions, crew "
                "staffing, canopy gas exchange, and dosing rates require grounded external "
                "models or owner-supplied inputs."
            ),
            (
                "Plant trait evidence linkage (docs/plant-trait-evidence-linkage.md) is "
                "evidence-only with substitutes_for_environmental_control=false."
            ),
        ],
        "generated_by": generated_by,
    }

    errors = validate_settlement_contribution(contribution, scenario, scenario_sha)
    if errors:
        raise SettlementError(
            "built settlement contribution failed validation: " + "; ".join(errors)
        )
    return contribution, rollup


def emit_settlement_contribution(
    out_path: Path | str,
    *,
    rollup_out_path: Path | str | None = None,
    scenario_path: Path | str = DEFAULT_SCENARIO_PATH,
    expected_scenario_sha256: str | None = None,
    site: str | None = None,
    campus_config_path: Path | str = DEFAULT_CAMPUS_CONFIG_PATH,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    machinery_schedule_path: Path | str = DEFAULT_MACHINERY_SCHEDULE_PATH,
    yard_tasks_path: Path | str = DEFAULT_YARD_TASKS_PATH,
    equipment_manifest_path: Path | str = DEFAULT_EQUIPMENT_MANIFEST_PATH,
    expected_equipment_sha256: str = PINNED_EQUIPMENT_MANIFEST_SHA256,
    repo_root: Path = REPO_ROOT,
) -> tuple[bytes, dict[str, Any], dict[str, Any]]:
    """Build, validate, and write canonical settlement-contribution/1 JSON bytes."""
    input_paths = [
        Path(scenario_path),
        Path(campus_config_path),
        Path(indoor_config_path),
        Path(machinery_schedule_path),
        Path(yard_tasks_path),
        Path(equipment_manifest_path),
    ]
    out_target = Path(out_path)
    output_paths = [out_target]
    if rollup_out_path is not None:
        output_paths.append(Path(rollup_out_path))

    for target in output_paths:
        check_safe_output_path(target)

    resolved_inputs = {p.resolve() for p in input_paths}
    resolved_outputs = [p.resolve() for p in output_paths]
    if len(set(resolved_outputs)) != len(resolved_outputs):
        raise SettlementError("output files must have distinct paths")
    for out_resolved in resolved_outputs:
        if out_resolved in resolved_inputs:
            raise SettlementError("output path must be distinct from all input files")

    contribution, rollup = build_settlement_contribution(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        site=site,
        campus_config_path=campus_config_path,
        indoor_config_path=indoor_config_path,
        machinery_schedule_path=machinery_schedule_path,
        yard_tasks_path=yard_tasks_path,
        equipment_manifest_path=equipment_manifest_path,
        expected_equipment_sha256=expected_equipment_sha256,
        repo_root=repo_root,
    )

    payload = canonical_json_bytes(contribution)
    out_target.parent.mkdir(parents=True, exist_ok=True)
    out_target.write_bytes(payload)

    if rollup_out_path is not None:
        rollup_target = Path(rollup_out_path)
        rollup_target.parent.mkdir(parents=True, exist_ok=True)
        rollup_target.write_bytes(canonical_json_bytes(rollup))

    return payload, contribution, rollup
