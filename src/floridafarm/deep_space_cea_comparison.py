"""Synthetic settlement-004 three-regime agricultural comparison emitter.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-004`` Phase 4 ("Florida Field vs Terrestrial CEA
vs Deep-Space Capillary Hydroponics Comparison").

Consumes the frozen Phase 3 hub allocation CSVs vendored byte-exact from
``habitat-resource-sandbox`` (commit ``6bc04917``):

- ``examples/settlement-004/allocation/task-assignments.csv``
- ``examples/settlement-004/allocation/site-summary.csv``
- ``examples/settlement-004/allocation/counterfactual-cap-inc.csv``

together with this repository's frozen Phase 2 ``settlement-004`` artifacts
(``examples/settlement-004/scenario.json``,
``examples/settlement-004/solar-microgrid-coupling.json``,
``examples/settlement-004/operations-contribution.json``), frozen ``settlement-003``
seasonal parcel task catalog (``examples/settlement-003/farm-operations-tasks.json``),
and frozen ``settlement-002`` multi-site CEA profile contribution
(``examples/settlement-002/contribution.json``) to emit the deterministic, canonical
JSON comparison ``examples/settlement-004/deep-space-cea-comparison.json``
(schema ``floridafarm-deep-space-cea-comparison/1``).

Extracts every ``zone_id == "farm"`` task row from ``task-assignments.csv`` across
all 9 sites (23 task units totaling ``116 h/wk``) and compares 3 agricultural
regimes (plus uncrewed ``satellite-platform`` with ``0`` farm tasks):

1. ``florida_open_air_subtropical_field`` (``earth-surface-rural-florida``):
   9 tasks, ``39 h/wk`` baseline (``35`` wet / ``41`` dry), heavy CTL-01
   (``23 h/wk``) + follow-me drone (``2 h/wk``) automation (``64.1026%`` baseline
   automated), coupled to Mon-Sat midday solar-surplus charging (``78 kWh/wk``).
2. ``terrestrial_planetary_enclosed_cea`` (6 crewed enclosed CEA habitats across
   3 scale tiers: ``earth-subsurface``, ``moon-subsurface``, ``mars-subsurface``
   at ``18 h/wk``; ``earth-underwater`` at ``9 h/wk``; ``orbital-station``,
   ``sky-island`` at ``4.5 h/wk`` — ``72 h/wk`` total, 100% crew at baseline R0
   until ``CAP-INC-03`` / ``CAP-INC-05`` and fleet relief).
3. ``deep_space_capillary_microgravity_cea`` (``deep-space-ship``):
   ``5 h/wk`` (``3 h/wk`` ``planting_harvesting`` S1 + ``2 h/wk``
   ``irrigation_maintenance`` / ``liquid_handling`` S2, 100% crew at baseline R0),
   tied to ``habitat-resource-sandbox`` Ledger 4
   (``microgravity_fluid_and_ventilation_separation``: ``41.9625 L/day`` net crop
   makeup, ``839.25 L/day`` recirculation, ``0.121110 kW`` porous-tube capillary
   delivery & degasser overhead) and Ledger 2 (``zero_local_isru_collection``).

All quantities, task hours, seasonal factors, solar-microgrid metrics, Ledgers 2 & 4
references, and counterfactual ``CAP-INC`` sensitivity replays are synthetic and
illustrative (``declared_assumption``). ``BG-001..015`` remain UNRESOLVED,
``sustainability`` remains ``not_assessed``, ``physical_flight_ready`` remains
``false``, ``habitability_assessed`` remains ``false``, ``sterile_fluid_path``
remains ``false``, and hardware remains ``R0`` simulation-only
(``physical_operation_authorized=false``).
"""

from __future__ import annotations

import csv
from decimal import Decimal
import io
from pathlib import Path
from typing import Any

from .farm_operations import (
    DEFAULT_FARM_TASKS_PATH,
    DRY_SEASON_MONTH_COUNT,
    FLORIDA_SITE_ID,
    TOTAL_MONTH_COUNT,
    WET_SEASON_MONTH_COUNT,
)
from .operations_calendar import (
    PINNED_FARM_TASKS_BYTES,
    PINNED_FARM_TASKS_SHA256,
)
from .settlement import (
    REPO_NAME,
    REPO_ROOT,
    ZONE_ID,
    check_safe_output_path,
)
from .settlement_004 import (
    DEEP_SPACE_SITE_ID,
    DEFAULT_OPERATIONS_V4_OUT_PATH,
    DEFAULT_SCENARIO_V4_PATH,
    DEFAULT_SOLAR_COUPLING_OUT_PATH,
    PINNED_SCENARIO_V4_BYTES,
    PINNED_SCENARIO_V4_ID,
    PINNED_SCENARIO_V4_SHA256,
)
from .settlement_004_contract import (
    OperationsError,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    load_strict_json,
    parse_nonneg_decimal_str,
    sha256_bytes,
)

CEA_COMPARISON_SCHEMA = "floridafarm-deep-space-cea-comparison/1"

PINNED_HUB_REPO = "habitat-resource-sandbox"
PINNED_HUB_COMMIT_V4 = "6bc04917"
PINNED_HUB_COMMIT_V4_FULL = "6bc049174d0225c6b8f4c5d6b484337808920c3a"

PINNED_TASK_ASSIGNMENTS_V4_BYTES = 88578
PINNED_TASK_ASSIGNMENTS_V4_SHA256 = (
    "43599731aef179761a8af668b6924bee0e7ea557a8e42153152b929889f9e22e"
)
PINNED_SITE_SUMMARY_V4_BYTES = 1432
PINNED_SITE_SUMMARY_V4_SHA256 = (
    "14bfa63719dc28f845a0505269a60aeffb91675e274f39c168cc789db6f5aac2"
)
PINNED_COUNTERFACTUAL_V4_BYTES = 6279
PINNED_COUNTERFACTUAL_V4_SHA256 = (
    "dda2488f7ee05d3e9878482934e469fc5c8245400f486cda65e166008ebf0776"
)

PINNED_SOLAR_COUPLING_V4_BYTES = 35886
PINNED_SOLAR_COUPLING_V4_SHA256 = (
    "f787a6227b1c9f4cd49d62c3a7e3e7530e243e961572f957b82acb2d4d50b4bf"
)
PINNED_OPERATIONS_V4_BYTES = 15594
PINNED_OPERATIONS_V4_SHA256 = (
    "09a2f2b879e87cedd5280d57451bf8c410a89475a9ce99368a342aec5843b872"
)
PINNED_SETTLEMENT_V2_CONTRIBUTION_BYTES = 48515
PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256 = (
    "7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08"
)

DEFAULT_TASK_ASSIGNMENTS_V4_PATH = (
    REPO_ROOT
    / "examples"
    / "settlement-004"
    / "allocation"
    / "task-assignments.csv"
)
DEFAULT_SITE_SUMMARY_V4_PATH = (
    REPO_ROOT / "examples" / "settlement-004" / "allocation" / "site-summary.csv"
)
DEFAULT_COUNTERFACTUAL_V4_PATH = (
    REPO_ROOT
    / "examples"
    / "settlement-004"
    / "allocation"
    / "counterfactual-cap-inc.csv"
)
DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH = (
    REPO_ROOT / "examples" / "settlement-002" / "contribution.json"
)
DEFAULT_CEA_COMPARISON_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-004" / "deep-space-cea-comparison.json"
)

GENERATED_BY_CEA_COMPARISON_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-deep-space-cea-comparison "
    "--out examples/settlement-004/deep-space-cea-comparison.json"
)

REGIME_FLORIDA_FIELD = "florida_open_air_subtropical_field"
REGIME_ENCLOSED_CEA = "terrestrial_planetary_enclosed_cea"
REGIME_DEEP_SPACE_CAPILLARY = "deep_space_capillary_microgravity_cea"
REGIME_UNCREWED_NONE = "uncrewed_no_farm_module"

AGRICULTURAL_REGIME_IDS: tuple[str, ...] = (
    REGIME_FLORIDA_FIELD,
    REGIME_ENCLOSED_CEA,
    REGIME_DEEP_SPACE_CAPILLARY,
)

ENCLOSED_CEA_SITES: tuple[str, ...] = (
    "earth-subsurface",
    "moon-subsurface",
    "mars-subsurface",
    "earth-underwater",
    "orbital-station",
    "sky-island",
)
UNCREWED_SITE_ID = "satellite-platform"

SITE_TO_REGIME: dict[str, str] = {
    FLORIDA_SITE_ID: REGIME_FLORIDA_FIELD,
    "earth-subsurface": REGIME_ENCLOSED_CEA,
    "moon-subsurface": REGIME_ENCLOSED_CEA,
    "mars-subsurface": REGIME_ENCLOSED_CEA,
    "earth-underwater": REGIME_ENCLOSED_CEA,
    "orbital-station": REGIME_ENCLOSED_CEA,
    "sky-island": REGIME_ENCLOSED_CEA,
    DEEP_SPACE_SITE_ID: REGIME_DEEP_SPACE_CAPILLARY,
    UNCREWED_SITE_ID: REGIME_UNCREWED_NONE,
}

ENCLOSED_CEA_SCALE_TIERS: tuple[dict[str, Any], ...] = (
    {
        "tier_id": "full_4_zones_1.0x",
        "label": "Full 4-zone subsurface enclosed CEA (1.0x scale)",
        "scale_factor": Decimal("1"),
        "site_ids": ("earth-subsurface", "moon-subsurface", "mars-subsurface"),
        "expected_farm_hours_per_week_per_site": Decimal("18"),
        "expected_planting_hours_per_week": Decimal("12"),
        "expected_irrigation_hours_per_week": Decimal("6"),
    },
    {
        "tier_id": "compact_2_zones_0.5x",
        "label": "Compact 2-zone subsea enclosed CEA (0.5x scale)",
        "scale_factor": Decimal("0.5"),
        "site_ids": ("earth-underwater",),
        "expected_farm_hours_per_week_per_site": Decimal("9"),
        "expected_planting_hours_per_week": Decimal("6"),
        "expected_irrigation_hours_per_week": Decimal("3"),
    },
    {
        "tier_id": "compact_1_zone_0.25x",
        "label": "Compact 1-zone envelope-constrained CEA (0.25x scale)",
        "scale_factor": Decimal("0.25"),
        "site_ids": ("orbital-station", "sky-island"),
        "expected_farm_hours_per_week_per_site": Decimal("4.5"),
        "expected_planting_hours_per_week": Decimal("3"),
        "expected_irrigation_hours_per_week": Decimal("1.5"),
    },
)

PERFORMER_CLASSES: tuple[str, ...] = (
    "construction_equipment",
    "crew",
    "drone",
    "fabrication_bay",
    "humanoid",
    "software_agent",
)

SAFETY_CLASSES: tuple[str, ...] = (
    "S0_software_only",
    "S1_supervised_low_risk",
    "S2_human_in_loop",
    "S3_crew_judgement_only",
)

COUNTERFACTUAL_SCENARIO_ORDER: tuple[str, ...] = (
    "baseline_r0",
    "post_cap_inc_same_fleet",
    "post_cap_inc_with_fleet_relief",
)

SKILL_TO_CAP_INC: dict[str, dict[str, str]] = {
    "planting_harvesting": {
        "cap_inc_id": "CAP-INC-03",
        "skill_id": "planting_harvesting",
        "increment_label": (
            "Compliant soft-grip crop harvesting and CEA tray-tending end-effector"
        ),
    },
    "irrigation_maintenance": {
        "cap_inc_id": "CAP-INC-05",
        "skill_id": "irrigation_maintenance",
        "increment_label": (
            "Quick-disconnect emitter, valve, and irrigation-tubing servicing tool head"
        ),
    },
    "liquid_handling": {
        "cap_inc_id": "CAP-INC-02",
        "skill_id": "liquid_handling",
        "increment_label": (
            "Metered liquid-handling and closed-loop degasser/fluid servicing capability "
            "(co-requisite for deep-space-ship microgravity capillary irrigation)"
        ),
    },
}

# Cross-repo reference parameters from habitat-resource-sandbox
# examples/settlement-004/deep-space-ship-ledgers-v2.json (Ledger 2
# zero_local_isru_collection and Ledger 4
# microgravity_fluid_and_ventilation_separation), mirrored with
# rural-florida-agriculture's frozen Phase 2 operations-contribution.json
# Ledger 4 dependency note.
DEEP_SPACE_LEDGER_2_AND_4_REF: dict[str, Any] = {
    "source_repo": PINNED_HUB_REPO,
    "source_file": "examples/settlement-004/deep-space-ship-ledgers-v2.json",
    "ledger_2_id": "zero_local_isru_collection",
    "ledger_4_id": "microgravity_fluid_and_ventilation_separation",
    "delivery_mechanism": "porous_tube_capillary_negative_matric_pressure",
    "natural_convection_buoyancy_g": "0",
    "net_crop_water_makeup_l_per_day": "41.9625",
    "recirculation_multiplier": "20",
    "recirculation_flow_l_per_day": "839.25",
    "recirculation_flow_l_per_hour": "34.96875",
    "matric_suction_min_kpa": "0.5",
    "matric_suction_nominal_kpa": "1.5",
    "matric_suction_max_kpa": "3",
    "porous_tube_bubble_point_kpa": "15",
    "hydraulic_pumping_power_w": "1.110119",
    "control_and_membrane_degasser_power_w": "120",
    "hydroponic_delivery_power_kw": "0.12111",
    "hydroponic_delivery_power_kw_display": "0.121110 kW",
    "hydroponic_delivery_energy_kwh_per_day": "2.906643",
    "rotary_two_phase_separator_power_kw": "1.182408",
    "rotary_two_phase_separator_energy_kwh_per_day": "28.377804",
    "forced_cabin_ventilation_nominal_8_ach_power_kw": "1.70598",
    "combined_ledger_4_electrical_overhead_kw": "3.009499",
    "combined_ledger_4_electrical_overhead_kwh_per_day": "72.227967",
    "zero_local_isru": True,
    "local_water_l_per_hour": "0",
    "local_o2_kg_per_hour": "0",
    "local_regolith_kg_per_hour": "0",
    "declared_tanked_water_reserve_l": "12000",
    "total_24_resident_water_demand_l_per_day": "186.4817",
    "crop_share_of_total_water_demand_fraction": "0.225022",
    "crop_share_of_total_water_demand_pct": "22.5022",
    "planetary_isru_water_reference_l_per_hour": {
        "earth_subsurface": "0.5",
        "mars_subsurface": "0.5",
        "moon_subsurface": "0.25",
        "deep_space_ship": "0",
    },
    "status": "declared_assumption",
    "note": (
        "Synthetic Ledger 4 microgravity porous-tube capillary hydroponics "
        "(41.9625 L/day net crop makeup matching the compact 0.25x 1-zone CEA "
        "scale, 839.25 L/day recirculation, 0.5-3.0 kPa negative matric pressure "
        "below 15.0 kPa bubble point, 0.121110 kW porous-tube delivery and membrane "
        "degasser overhead, paired with 1.182408 kW rotary two-phase transpiration "
        "separation and 1.70598 kW nominal 8 ACH forced ventilation) under Ledger 2 "
        "zero local ISRU (local_water_l_per_hour=0, all makeup drawn from tanked "
        "reserves and discrete docking resupply). physical_flight_ready=false and "
        "habitability_assessed=false."
    ),
}

_REQUIRED_TASK_ASSIGNMENT_COLUMNS: tuple[str, ...] = (
    "site_id",
    "task_id",
    "repo",
    "zone_id",
    "safety_class",
    "required_skills",
    "longevity_hallmarks",
    "demand_hours",
    "automated_hours",
    "crew_hours",
    "unallocated_hours",
    "assigned_capabilities",
    "assigned_performer_classes",
)

_REQUIRED_SITE_SUMMARY_COLUMNS: tuple[str, ...] = (
    "site_id",
    "tier",
    "task_unit_count",
    "total_demand_hours",
    "automated_hours",
    "crew_hours",
    "unallocated_hours",
    "automation_fraction",
    "crew_class_hours",
    "humanoid_hours",
    "drone_hours",
    "construction_equipment_hours",
    "fabrication_bay_hours",
    "software_agent_hours",
    "settlement_002_crosscheck_status",
)

_REQUIRED_COUNTERFACTUAL_COLUMNS: tuple[str, ...] = (
    "scenario_name",
    "site_id",
    "tier",
    "total_demand_hours",
    "automated_hours",
    "crew_hours",
    "unallocated_hours",
    "automation_fraction",
    "humanoid_capacity_hours",
    "humanoid_allocated_hours",
    "humanoid_remaining_hours",
    "humanoid_saturated",
    "crew_hours_freed_vs_baseline",
    "unique_longevity_demand_hours",
    "unique_longevity_automated_hours",
    "unique_longevity_crew_hours",
    "unique_longevity_automation_fraction",
    "counterfactual_simulation_only",
    "readiness",
    "physical_operation_authorized",
    "sterile_fluid_path",
    "gates_status",
)


def _check_expected_sha(actual: str, expected: str | None, label: str) -> None:
    if expected is None:
        return
    if actual != expected.lower():
        raise OperationsError(
            f"{label} SHA-256 mismatch: expected {expected.lower()}, got {actual}"
        )


def _pct_from_fraction(fraction: Decimal) -> str:
    """Format a 6-dp ratio as an exact matching percentage string."""
    return fmt_decimal(Decimal(fmt_decimal(fraction)) * Decimal("100"))


def _ratio_str(numerator: Decimal, denominator: Decimal) -> tuple[str, str]:
    """Return (fraction_str, pct_str) with exact zero handling when denominator == 0."""
    if denominator == Decimal("0"):
        return "0", "0"
    frac = numerator / denominator
    return fmt_decimal(frac), _pct_from_fraction(frac)


def _split_semicolon(raw: str) -> list[str]:
    text = raw.strip()
    if not text:
        return []
    return [part.strip() for part in text.split(";") if part.strip()]


def _parse_bool_str(raw: str, label: str) -> bool:
    text = raw.strip().lower()
    if text == "true":
        return True
    if text == "false":
        return False
    raise OperationsError(f"{label} must be 'true' or 'false', got {raw!r}")


def _parse_dec(raw: Any, label: str) -> Decimal:
    try:
        return parse_nonneg_decimal_str(raw.strip() if isinstance(raw, str) else raw)
    except ValueError as exc:
        raise OperationsError(f"{label}: {exc}") from exc


def _parse_assigned_capabilities(raw: str, row_label: str) -> list[dict[str, str]]:
    """Parse ``cap_id=hours;...`` assignments into deterministic objects."""
    entries: list[dict[str, str]] = []
    for token in _split_semicolon(raw):
        if "=" not in token:
            raise OperationsError(
                f"{row_label}: malformed assigned_capabilities entry {token!r}"
            )
        cap_id, hours_raw = token.split("=", 1)
        hours = _parse_dec(
            hours_raw, f"{row_label}.assigned_capabilities[{cap_id}]"
        )
        entries.append(
            {
                "capability_id": cap_id.strip(),
                "hours_per_week": fmt_decimal(hours),
            }
        )
    return entries


def _load_csv_rows(
    path: Path,
    required_columns: tuple[str, ...],
    label: str,
    expected_sha256: str | None = None,
) -> tuple[list[dict[str, str]], bytes, str]:
    raw = path.read_bytes()
    digest = sha256_bytes(raw)
    _check_expected_sha(digest, expected_sha256, label)
    text = raw.decode("utf-8")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None:
        raise OperationsError(f"{label}: CSV file has no header row")
    missing = [col for col in required_columns if col not in reader.fieldnames]
    if missing:
        raise OperationsError(
            f"{label}: missing required CSV columns: {', '.join(missing)}"
        )
    rows: list[dict[str, str]] = []
    for idx, row in enumerate(reader, start=2):
        if None in row:
            raise OperationsError(f"{label} line {idx}: unexpected extra CSV columns")
        if any(row.get(col) is None for col in required_columns):
            raise OperationsError(f"{label} line {idx}: truncated CSV row")
        rows.append(dict(row))
    if not rows:
        raise OperationsError(f"{label}: CSV file has no data rows")
    return rows, raw, digest


def _load_json_with_pin(
    path: Path, label: str, expected_sha256: str | None = None
) -> tuple[dict[str, Any], bytes, str]:
    doc, raw = load_strict_json(path)
    digest = sha256_bytes(raw)
    _check_expected_sha(digest, expected_sha256, label)
    if not isinstance(doc, dict):
        raise OperationsError(f"{label}: top-level JSON must be an object")
    return doc, raw, digest


def _extract_settlement_002_cea_profiles(
    contrib_v2: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """Extract electricity, makeup water, floor area, and reference kcal per site."""
    if contrib_v2.get("schema") != "settlement-contribution/2":
        raise OperationsError(
            f"settlement-002 contribution schema mismatch: {contrib_v2.get('schema')!r}"
        )
    out: dict[str, dict[str, Any]] = {}
    for sp in contrib_v2.get("site_profiles", []):
        sid = sp["site_id"]
        res_map = {r["resource"]: r for r in sp.get("resources", [])}
        elec = res_map.get("electricity_kwh_per_day", {})
        water = res_map.get("water_l_per_day", {})
        area = res_map.get("floor_area_m2", {})
        food = res_map.get("food_kcal_per_day", {})
        out[sid] = {
            "applicability": sp.get("applicability"),
            "electricity_kwh_per_day": (
                fmt_decimal(Decimal(str(elec["value"])))
                if elec.get("value") is not None
                else None
            ),
            "electricity_status": elec.get("status"),
            "water_makeup_l_per_day": (
                fmt_decimal(Decimal(str(water["value"])))
                if water.get("value") is not None
                else None
            ),
            "water_status": water.get("status"),
            "floor_area_m2": (
                fmt_decimal(Decimal(str(area["value"])))
                if area.get("value") is not None
                else None
            ),
            "reference_food_kcal_per_day": (
                fmt_decimal(Decimal(str(food["value"])))
                if food.get("value") is not None
                else None
            ),
            "food_status": food.get("status"),
            "source_ref": "examples/settlement-002/contribution.json",
        }
    return out


def _cap_inc_requirements_for_task(
    crew_hours: Decimal, safety_class: str, required_skills: list[str]
) -> list[str]:
    if crew_hours == Decimal("0") or safety_class == "S3_crew_judgement_only":
        return []
    reqs = sorted(
        {
            SKILL_TO_CAP_INC[sk]["cap_inc_id"]
            for sk in required_skills
            if sk in SKILL_TO_CAP_INC
        }
    )
    return reqs


def build_deep_space_cea_comparison(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V4_PATH,
    expected_scenario_sha256: str | None = None,
    task_assignments_path: Path | str = DEFAULT_TASK_ASSIGNMENTS_V4_PATH,
    expected_task_assignments_sha256: str | None = None,
    site_summary_path: Path | str = DEFAULT_SITE_SUMMARY_V4_PATH,
    expected_site_summary_sha256: str | None = None,
    counterfactual_path: Path | str = DEFAULT_COUNTERFACTUAL_V4_PATH,
    expected_counterfactual_sha256: str | None = None,
    solar_coupling_path: Path | str = DEFAULT_SOLAR_COUPLING_OUT_PATH,
    expected_solar_coupling_sha256: str | None = None,
    operations_contribution_path: Path | str = DEFAULT_OPERATIONS_V4_OUT_PATH,
    expected_operations_contribution_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    settlement_v2_contribution_path: Path | str = DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
    expected_settlement_v2_contribution_sha256: str | None = None,
    generated_by: str = GENERATED_BY_CEA_COMPARISON_DEFAULT,
) -> dict[str, Any]:
    """Build and self-validate the canonical 3-regime settlement-004 farm comparison."""
    scen_path = Path(scenario_path)
    ta_path = Path(task_assignments_path)
    ss_path = Path(site_summary_path)
    cf_path = Path(counterfactual_path)
    coup_path = Path(solar_coupling_path)
    ops_path = Path(operations_contribution_path)
    ft_path = Path(farm_tasks_path)
    s2_path = Path(settlement_v2_contribution_path)

    scenario, scenario_sha = load_scenario(scen_path)
    scen_raw = scen_path.read_bytes()
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "scenario.json")
    if scenario.get("scenario_id") != PINNED_SCENARIO_V4_ID:
        raise OperationsError(
            f"expected scenario_id {PINNED_SCENARIO_V4_ID!r}, got {scenario.get('scenario_id')!r}"
        )

    scenario_sites: list[dict[str, Any]] = list(scenario["sites"])
    scenario_site_order = [s["site_id"] for s in scenario_sites]
    scenario_site_by_id = {s["site_id"]: s for s in scenario_sites}
    if set(scenario_site_order) != set(SITE_TO_REGIME.keys()):
        raise OperationsError(
            "scenario.json site set does not match expected 9 settlement-004 sites"
        )

    ta_rows, ta_raw, ta_sha = _load_csv_rows(
        ta_path,
        _REQUIRED_TASK_ASSIGNMENT_COLUMNS,
        "task-assignments.csv",
        expected_task_assignments_sha256,
    )
    ss_rows, ss_raw, ss_sha = _load_csv_rows(
        ss_path,
        _REQUIRED_SITE_SUMMARY_COLUMNS,
        "site-summary.csv",
        expected_site_summary_sha256,
    )
    cf_rows, cf_raw, cf_sha = _load_csv_rows(
        cf_path,
        _REQUIRED_COUNTERFACTUAL_COLUMNS,
        "counterfactual-cap-inc.csv",
        expected_counterfactual_sha256,
    )

    coupling_doc, coup_raw, coup_sha = _load_json_with_pin(
        coup_path, "solar-microgrid-coupling.json", expected_solar_coupling_sha256
    )
    ops_doc, ops_raw, ops_sha = _load_json_with_pin(
        ops_path, "operations-contribution.json", expected_operations_contribution_sha256
    )
    farm_tasks_doc, ft_raw, ft_sha = _load_json_with_pin(
        ft_path, "farm-operations-tasks.json", expected_farm_tasks_sha256
    )
    s2_doc, s2_raw, s2_sha = _load_json_with_pin(
        s2_path,
        "settlement-002/contribution.json",
        expected_settlement_v2_contribution_sha256,
    )

    # Validate local JSON contract linkages.
    if coupling_doc.get("schema") != "floridafarm-solar-microgrid-coupling/1":
        raise OperationsError("unexpected solar-microgrid-coupling.json schema")
    if coupling_doc.get("sustainability") != "not_assessed":
        raise OperationsError("solar-microgrid-coupling.json sustainability must be not_assessed")
    if ops_doc.get("schema") != "operations-contribution/2":
        raise OperationsError("unexpected operations-contribution.json schema")
    if ops_doc.get("scenario_sha256") != scenario_sha:
        raise OperationsError("operations-contribution.json scenario_sha256 mismatch")
    if farm_tasks_doc.get("schema") != "synthetic-farm-operations-tasks/1":
        raise OperationsError("unexpected farm-operations-tasks.json schema")

    s2_cea_profiles = _extract_settlement_002_cea_profiles(s2_doc)

    # Parse site-summary.csv keyed by site_id.
    site_summary_by_id: dict[str, dict[str, Any]] = {}
    for row in ss_rows:
        sid = row["site_id"].strip()
        if sid in site_summary_by_id:
            raise OperationsError(f"duplicate site_id in site-summary.csv: {sid!r}")
        if sid not in scenario_site_by_id:
            raise OperationsError(f"unknown site_id in site-summary.csv: {sid!r}")
        dem = _parse_dec(row["total_demand_hours"], f"site-summary[{sid}].total_demand_hours")
        auto = _parse_dec(row["automated_hours"], f"site-summary[{sid}].automated_hours")
        crew = _parse_dec(row["crew_hours"], f"site-summary[{sid}].crew_hours")
        unalloc = _parse_dec(row["unallocated_hours"], f"site-summary[{sid}].unallocated_hours")
        auto_frac = _parse_dec(row["automation_fraction"], f"site-summary[{sid}].automation_fraction")
        if auto + crew + unalloc != dem:
            raise OperationsError(
                f"site-summary[{sid}] hours conservation violated: {auto}+{crew}+{unalloc} != {dem}"
            )
        site_summary_by_id[sid] = {
            "site_id": sid,
            "tier": row["tier"].strip(),
            "task_unit_count": int(row["task_unit_count"]),
            "total_demand_hours": dem,
            "automated_hours": auto,
            "crew_hours": crew,
            "unallocated_hours": unalloc,
            "automation_fraction": auto_frac,
            "performer_hours": {
                "crew": _parse_dec(row["crew_class_hours"], f"site-summary[{sid}].crew_class_hours"),
                "humanoid": _parse_dec(row["humanoid_hours"], f"site-summary[{sid}].humanoid_hours"),
                "drone": _parse_dec(row["drone_hours"], f"site-summary[{sid}].drone_hours"),
                "construction_equipment": _parse_dec(
                    row["construction_equipment_hours"],
                    f"site-summary[{sid}].construction_equipment_hours",
                ),
                "fabrication_bay": _parse_dec(
                    row["fabrication_bay_hours"],
                    f"site-summary[{sid}].fabrication_bay_hours",
                ),
                "software_agent": _parse_dec(
                    row["software_agent_hours"],
                    f"site-summary[{sid}].software_agent_hours",
                ),
            },
            "settlement_002_crosscheck_status": row["settlement_002_crosscheck_status"].strip(),
        }
    if set(site_summary_by_id.keys()) != set(scenario_site_order):
        raise OperationsError("site-summary.csv does not cover all 9 scenario sites")

    # Parse all task-assignments.csv rows to reconcile every site and extract all farm rows.
    site_all_counts: dict[str, int] = {sid: 0 for sid in scenario_site_order}
    site_all_demand: dict[str, Decimal] = {sid: Decimal("0") for sid in scenario_site_order}
    site_all_auto: dict[str, Decimal] = {sid: Decimal("0") for sid in scenario_site_order}
    site_all_crew: dict[str, Decimal] = {sid: Decimal("0") for sid in scenario_site_order}
    site_all_unalloc: dict[str, Decimal] = {sid: Decimal("0") for sid in scenario_site_order}
    site_s3_crew_floor: dict[str, Decimal] = {sid: Decimal("0") for sid in scenario_site_order}
    site_le_s2_crew: dict[str, Decimal] = {sid: Decimal("0") for sid in scenario_site_order}

    farm_rows_raw: list[dict[str, Any]] = []
    seen_task_keys: set[tuple[str, str]] = set()
    for idx, row in enumerate(ta_rows, start=2):
        sid = row["site_id"].strip()
        tid = row["task_id"].strip()
        if sid not in scenario_site_by_id:
            raise OperationsError(f"task-assignments.csv line {idx}: unknown site_id {sid!r}")
        key = (sid, tid)
        if key in seen_task_keys:
            raise OperationsError(f"task-assignments.csv line {idx}: duplicate (site_id, task_id) {key!r}")
        seen_task_keys.add(key)

        label = f"task-assignments[{sid},{tid}]"
        dem = _parse_dec(row["demand_hours"], f"{label}.demand_hours")
        auto = _parse_dec(row["automated_hours"], f"{label}.automated_hours")
        crew = _parse_dec(row["crew_hours"], f"{label}.crew_hours")
        unalloc = _parse_dec(row["unallocated_hours"], f"{label}.unallocated_hours")
        if auto + crew + unalloc != dem:
            raise OperationsError(f"{label}: demand conservation violated")

        safety_class = row["safety_class"].strip()
        if safety_class not in SAFETY_CLASSES:
            raise OperationsError(f"{label}: invalid safety_class {safety_class!r}")

        site_all_counts[sid] += 1
        site_all_demand[sid] += dem
        site_all_auto[sid] += auto
        site_all_crew[sid] += crew
        site_all_unalloc[sid] += unalloc
        if safety_class == "S3_crew_judgement_only":
            site_s3_crew_floor[sid] += crew
        else:
            site_le_s2_crew[sid] += crew

        if row["zone_id"].strip() == ZONE_ID:
            req_skills = _split_semicolon(row["required_skills"])
            perf_classes = _split_semicolon(row["assigned_performer_classes"])
            assigned_caps = _parse_assigned_capabilities(row["assigned_capabilities"], label)
            cap_sum = sum((Decimal(c["hours_per_week"]) for c in assigned_caps), Decimal("0"))
            if cap_sum != dem:
                raise OperationsError(
                    f"{label}: assigned_capabilities hours ({cap_sum}) != demand_hours ({dem})"
                )
            farm_rows_raw.append(
                {
                    "site_id": sid,
                    "regime_id": SITE_TO_REGIME[sid],
                    "task_id": tid,
                    "repo": row["repo"].strip(),
                    "zone_id": ZONE_ID,
                    "safety_class": safety_class,
                    "required_skills": req_skills,
                    "longevity_hallmarks": _split_semicolon(row["longevity_hallmarks"]),
                    "demand_hours": dem,
                    "automated_hours": auto,
                    "crew_hours": crew,
                    "unallocated_hours": unalloc,
                    "assigned_capabilities": assigned_caps,
                    "assigned_performer_classes": perf_classes,
                    "cap_inc_unlock_requirements": _cap_inc_requirements_for_task(
                        crew, safety_class, req_skills
                    ),
                }
            )

    # Reconcile every site's task-assignments sums against site-summary.csv.
    for sid in scenario_site_order:
        ss = site_summary_by_id[sid]
        if site_all_counts[sid] != ss["task_unit_count"]:
            raise OperationsError(
                f"{sid}: task unit count mismatch ({site_all_counts[sid]} vs {ss['task_unit_count']})"
            )
        if site_all_demand[sid] != ss["total_demand_hours"]:
            raise OperationsError(
                f"{sid}: demand mismatch ({site_all_demand[sid]} vs {ss['total_demand_hours']})"
            )
        if site_all_auto[sid] != ss["automated_hours"]:
            raise OperationsError(
                f"{sid}: automated mismatch ({site_all_auto[sid]} vs {ss['automated_hours']})"
            )
        if site_all_crew[sid] != ss["crew_hours"]:
            raise OperationsError(
                f"{sid}: crew mismatch ({site_all_crew[sid]} vs {ss['crew_hours']})"
            )
        if site_all_unalloc[sid] != ss["unallocated_hours"]:
            raise OperationsError(
                f"{sid}: unallocated mismatch ({site_all_unalloc[sid]} vs {ss['unallocated_hours']})"
            )

    # Cross-check extracted farm rows against frozen Phase 2 operations-contribution.json.
    expected_farm_units: dict[tuple[str, str], dict[str, Any]] = {}
    for task_def in ops_doc.get("tasks", []):
        for sid in task_def["site_ids"]:
            expected_farm_units[(sid, task_def["task_id"])] = task_def
    extracted_farm_keys = {(r["site_id"], r["task_id"]) for r in farm_rows_raw}
    if extracted_farm_keys != set(expected_farm_units.keys()):
        raise OperationsError(
            "extracted zone_id=='farm' rows in task-assignments.csv do not match "
            "expanded tasks in operations-contribution.json"
        )
    for r in farm_rows_raw:
        tdef = expected_farm_units[(r["site_id"], r["task_id"])]
        if r["demand_hours"] != _parse_dec(
            tdef["hours_per_week"], f"operations-contribution[{tdef['task_id']}]"
        ):
            raise OperationsError(
                f"farm task hours mismatch between task-assignments.csv and "
                f"operations-contribution.json for {r['site_id']} / {r['task_id']}"
            )
        if r["safety_class"] != tdef["safety_class"]:
            raise OperationsError(
                f"safety_class mismatch for {r['site_id']} / {r['task_id']}"
            )
        if sorted(r["required_skills"]) != sorted(tdef["required_skills"]):
            raise OperationsError(
                f"required_skills mismatch for {r['site_id']} / {r['task_id']}"
            )

    # Parse counterfactual-cap-inc.csv and verify R0 / simulation-only boundary flags.
    cf_by_scenario: dict[str, dict[str, dict[str, Any]]] = {}
    for idx, row in enumerate(cf_rows, start=2):
        sc_name = row["scenario_name"].strip()
        sid = row["site_id"].strip()
        row_label = f"counterfactual-cap-inc.csv[{sc_name},{sid}]"
        if sc_name not in COUNTERFACTUAL_SCENARIO_ORDER:
            raise OperationsError(f"{row_label}: unexpected scenario_name {sc_name!r}")
        if sid != "PORTFOLIO_TOTAL" and sid not in scenario_site_by_id:
            raise OperationsError(f"{row_label}: unknown site_id {sid!r}")

        # Boundary flags must remain strictly R0 / simulation-only / unresolved.
        if not _parse_bool_str(row["counterfactual_simulation_only"], f"{row_label}.counterfactual_simulation_only"):
            raise OperationsError(f"{row_label}: counterfactual_simulation_only must be true")
        if row["readiness"].strip() != "R0":
            raise OperationsError(f"{row_label}: readiness must be R0, got {row['readiness']!r}")
        if _parse_bool_str(row["physical_operation_authorized"], f"{row_label}.physical_operation_authorized"):
            raise OperationsError(f"{row_label}: physical_operation_authorized must be false")
        if _parse_bool_str(row["sterile_fluid_path"], f"{row_label}.sterile_fluid_path"):
            raise OperationsError(f"{row_label}: sterile_fluid_path must be false")
        if row["gates_status"].strip() != "BG-001..015 UNRESOLVED":
            raise OperationsError(f"{row_label}: unexpected gates_status {row['gates_status']!r}")

        dem = _parse_dec(row["total_demand_hours"], f"{row_label}.total_demand_hours")
        auto = _parse_dec(row["automated_hours"], f"{row_label}.automated_hours")
        crew = _parse_dec(row["crew_hours"], f"{row_label}.crew_hours")
        unalloc = _parse_dec(row["unallocated_hours"], f"{row_label}.unallocated_hours")
        if auto + crew + unalloc != dem:
            raise OperationsError(f"{row_label}: hours conservation violated")
        hum_cap = _parse_dec(row["humanoid_capacity_hours"], f"{row_label}.humanoid_capacity_hours")
        hum_alloc = _parse_dec(row["humanoid_allocated_hours"], f"{row_label}.humanoid_allocated_hours")
        hum_rem = _parse_dec(row["humanoid_remaining_hours"], f"{row_label}.humanoid_remaining_hours")
        if hum_alloc + hum_rem != hum_cap:
            raise OperationsError(f"{row_label}: humanoid capacity conservation violated")
        sat_raw = row["humanoid_saturated"].strip().lower()
        if sid == "PORTFOLIO_TOTAL":
            sat_val: bool | None = None
            if sat_raw != "n/a":
                raise OperationsError(f"{row_label}: expected 'n/a' for PORTFOLIO_TOTAL humanoid_saturated")
        else:
            sat_val = _parse_bool_str(sat_raw, f"{row_label}.humanoid_saturated")

        cf_entry = {
            "scenario_name": sc_name,
            "site_id": sid,
            "tier": row["tier"].strip(),
            "total_demand_hours": dem,
            "automated_hours": auto,
            "crew_hours": crew,
            "unallocated_hours": unalloc,
            "automation_fraction": _parse_dec(
                row["automation_fraction"], f"{row_label}.automation_fraction"
            ),
            "humanoid_capacity_hours": hum_cap,
            "humanoid_allocated_hours": hum_alloc,
            "humanoid_remaining_hours": hum_rem,
            "humanoid_saturated": sat_val,
            "crew_hours_freed_vs_baseline": _parse_dec(
                row["crew_hours_freed_vs_baseline"], f"{row_label}.crew_hours_freed_vs_baseline"
            ),
            "unique_longevity_demand_hours": _parse_dec(
                row["unique_longevity_demand_hours"], f"{row_label}.unique_longevity_demand_hours"
            ),
            "unique_longevity_automated_hours": _parse_dec(
                row["unique_longevity_automated_hours"], f"{row_label}.unique_longevity_automated_hours"
            ),
            "unique_longevity_crew_hours": _parse_dec(
                row["unique_longevity_crew_hours"], f"{row_label}.unique_longevity_crew_hours"
            ),
            "unique_longevity_automation_fraction": _parse_dec(
                row["unique_longevity_automation_fraction"],
                f"{row_label}.unique_longevity_automation_fraction",
            ),
        }
        sc_bucket = cf_by_scenario.setdefault(sc_name, {})
        if sid in sc_bucket:
            raise OperationsError(f"duplicate row in counterfactual-cap-inc.csv: {row_label}")
        sc_bucket[sid] = cf_entry

    expected_cf_keys = set(scenario_site_order) | {"PORTFOLIO_TOTAL"}
    for sc_name in COUNTERFACTUAL_SCENARIO_ORDER:
        if sc_name not in cf_by_scenario or set(cf_by_scenario[sc_name].keys()) != expected_cf_keys:
            raise OperationsError(
                f"counterfactual-cap-inc.csv scenario {sc_name!r} missing required sites or PORTFOLIO_TOTAL"
            )

    # Reconcile baseline_r0 in counterfactual-cap-inc.csv against site-summary.csv.
    for sid in scenario_site_order:
        ss = site_summary_by_id[sid]
        b0 = cf_by_scenario["baseline_r0"][sid]
        if (
            b0["total_demand_hours"] != ss["total_demand_hours"]
            or b0["automated_hours"] != ss["automated_hours"]
            or b0["crew_hours"] != ss["crew_hours"]
            or b0["unallocated_hours"] != ss["unallocated_hours"]
            or b0["humanoid_allocated_hours"] != ss["performer_hours"]["humanoid"]
        ):
            raise OperationsError(
                f"baseline_r0 in counterfactual-cap-inc.csv disagrees with site-summary.csv for {sid!r}"
            )

    # Sort farm rows deterministically by (site_id, task_id).
    farm_rows_sorted = sorted(farm_rows_raw, key=lambda r: (r["site_id"], r["task_id"]))
    farm_rows_by_site: dict[str, list[dict[str, Any]]] = {sid: [] for sid in scenario_site_order}
    for r in farm_rows_sorted:
        farm_rows_by_site[r["site_id"]].append(r)

    # Helper to format counterfactual scenario entry for a site with farm lift bounds.
    def _build_site_cf_record(sid: str, farm_crew: Decimal) -> dict[str, Any]:
        s3_floor = site_s3_crew_floor[sid]
        le_s2_base = site_le_s2_crew[sid]
        out_scenarios: dict[str, Any] = {}
        for sc_name in COUNTERFACTUAL_SCENARIO_ORDER:
            row = cf_by_scenario[sc_name][sid]
            residual_le_s2 = row["crew_hours"] - s3_floor
            if residual_le_s2 < Decimal("0"):
                raise OperationsError(
                    f"{sid} {sc_name}: scenario crew_hours ({row['crew_hours']}) < S3 floor ({s3_floor})"
                )
            if sc_name == "baseline_r0":
                min_farm_freed = Decimal("0")
                max_farm_freed = Decimal("0")
                guaranteed_full_farm_absorption = farm_crew == Decimal("0")
            else:
                min_farm_freed = max(Decimal("0"), farm_crew - residual_le_s2)
                max_farm_freed = min(farm_crew, row["crew_hours_freed_vs_baseline"])
                guaranteed_full_farm_absorption = residual_le_s2 == Decimal("0")

            out_scenarios[sc_name] = {
                "total_demand_hours": fmt_decimal(row["total_demand_hours"]),
                "automated_hours": fmt_decimal(row["automated_hours"]),
                "crew_hours": fmt_decimal(row["crew_hours"]),
                "unallocated_hours": fmt_decimal(row["unallocated_hours"]),
                "automation_fraction": fmt_decimal(row["automation_fraction"]),
                "automation_pct": _pct_from_fraction(row["automation_fraction"]),
                "humanoid_capacity_hours": fmt_decimal(row["humanoid_capacity_hours"]),
                "humanoid_allocated_hours": fmt_decimal(row["humanoid_allocated_hours"]),
                "humanoid_remaining_hours": fmt_decimal(row["humanoid_remaining_hours"]),
                "humanoid_saturated": row["humanoid_saturated"],
                "crew_hours_freed_vs_baseline": fmt_decimal(row["crew_hours_freed_vs_baseline"]),
                "residual_le_s2_crew_hours": fmt_decimal(residual_le_s2),
                "reaches_s3_crew_floor": residual_le_s2 == Decimal("0"),
                "farm_crew_freed_guaranteed_min_hours": fmt_decimal(min_farm_freed),
                "farm_crew_freed_possible_max_hours": fmt_decimal(max_farm_freed),
                "guaranteed_full_farm_absorption": guaranteed_full_farm_absorption,
            }
        return {
            "site_s3_crew_floor_hours": fmt_decimal(s3_floor),
            "site_baseline_le_s2_crew_hours": fmt_decimal(le_s2_base),
            "scenarios": out_scenarios,
        }

    # Build per-site matrix across all 9 sites.
    site_farm_matrix: list[dict[str, Any]] = []
    site_farm_by_id: dict[str, dict[str, Any]] = {}
    for s_meta in scenario_sites:
        sid = s_meta["site_id"]
        ss = site_summary_by_id[sid]
        frows = farm_rows_by_site[sid]

        farm_dem = sum((r["demand_hours"] for r in frows), Decimal("0"))
        farm_auto = sum((r["automated_hours"] for r in frows), Decimal("0"))
        farm_crew = sum((r["crew_hours"] for r in frows), Decimal("0"))
        farm_unalloc = sum((r["unallocated_hours"] for r in frows), Decimal("0"))
        farm_auto_frac, farm_auto_pct = _ratio_str(farm_auto, farm_dem)

        perf_hours = {cls: Decimal("0") for cls in PERFORMER_CLASSES}
        for r in frows:
            if len(r["assigned_performer_classes"]) == 1:
                pcls = r["assigned_performer_classes"][0]
                if pcls not in perf_hours:
                    raise OperationsError(f"{sid}/{r['task_id']}: unknown performer class {pcls!r}")
                perf_hours[pcls] += r["demand_hours"]
            else:
                raise OperationsError(
                    f"{sid}/{r['task_id']}: expected single assigned_performer_class on farm row"
                )

        safety_breakdown: dict[str, dict[str, Any]] = {}
        for sc in SAFETY_CLASSES:
            s_rows = [r for r in frows if r["safety_class"] == sc]
            safety_breakdown[sc] = {
                "task_count": len(s_rows),
                "demand_hours": fmt_decimal(sum((r["demand_hours"] for r in s_rows), Decimal("0"))),
                "automated_hours": fmt_decimal(sum((r["automated_hours"] for r in s_rows), Decimal("0"))),
                "crew_hours": fmt_decimal(sum((r["crew_hours"] for r in s_rows), Decimal("0"))),
            }

        plant_crew = sum(
            (r["crew_hours"] for r in frows if "planting_harvesting" in r["required_skills"]),
            Decimal("0"),
        )
        irrig_crew = sum(
            (r["crew_hours"] for r in frows if "irrigation_maintenance" in r["required_skills"]),
            Decimal("0"),
        )
        liq_crew = sum(
            (r["crew_hours"] for r in frows if "liquid_handling" in r["required_skills"]),
            Decimal("0"),
        )
        # Unique unlockable farm crew hours (all farm crew tasks are <= S2).
        unlockable_farm_crew = sum(
            (r["crew_hours"] for r in frows if r["safety_class"] != "S3_crew_judgement_only"),
            Decimal("0"),
        )

        farm_share_dem_frac, farm_share_dem_pct = _ratio_str(farm_dem, ss["total_demand_hours"])
        farm_share_crew_frac, farm_share_crew_pct = _ratio_str(farm_crew, ss["crew_hours"])
        farm_share_le_s2_frac, farm_share_le_s2_pct = _ratio_str(farm_crew, site_le_s2_crew[sid])

        entry = {
            "site_id": sid,
            "title": s_meta["title"],
            "tier": s_meta["tier"],
            "regime_id": SITE_TO_REGIME[sid],
            "gravity_g": fmt_decimal(Decimal(str(s_meta["gravity_g"]))),
            "atmosphere_mode": s_meta["atmosphere_mode"],
            "resupply_mode": s_meta["resupply_mode"],
            "farm_task_count": len(frows),
            "farm_task_ids": [r["task_id"] for r in frows],
            "farm_demand_hours": fmt_decimal(farm_dem),
            "farm_automated_hours": fmt_decimal(farm_auto),
            "farm_crew_hours": fmt_decimal(farm_crew),
            "farm_unallocated_hours": fmt_decimal(farm_unalloc),
            "farm_automation_fraction": farm_auto_frac,
            "farm_automation_pct": farm_auto_pct,
            "farm_hours_by_performer_class": {
                cls: fmt_decimal(perf_hours[cls]) for cls in PERFORMER_CLASSES
            },
            "farm_hours_by_safety_class": safety_breakdown,
            "farm_cap_inc_crew_hours": {
                "cap_inc_03_planting_harvesting_hours": fmt_decimal(plant_crew),
                "cap_inc_05_irrigation_maintenance_hours": fmt_decimal(irrig_crew),
                "cap_inc_02_liquid_handling_coreq_hours": fmt_decimal(liq_crew),
                "unique_unlockable_farm_crew_hours": fmt_decimal(unlockable_farm_crew),
            },
            "site_total_demand_hours": fmt_decimal(ss["total_demand_hours"]),
            "site_automated_hours": fmt_decimal(ss["automated_hours"]),
            "site_crew_hours": fmt_decimal(ss["crew_hours"]),
            "site_unallocated_hours": fmt_decimal(ss["unallocated_hours"]),
            "site_automation_fraction": fmt_decimal(ss["automation_fraction"]),
            "site_automation_pct": _pct_from_fraction(ss["automation_fraction"]),
            "site_s3_crew_hours_floor": fmt_decimal(site_s3_crew_floor[sid]),
            "site_le_s2_crew_hours": fmt_decimal(site_le_s2_crew[sid]),
            "farm_share_of_site_demand_fraction": farm_share_dem_frac,
            "farm_share_of_site_demand_pct": farm_share_dem_pct,
            "farm_share_of_site_crew_fraction": farm_share_crew_frac,
            "farm_share_of_site_crew_pct": farm_share_crew_pct,
            "farm_share_of_site_le_s2_crew_fraction": farm_share_le_s2_frac,
            "farm_share_of_site_le_s2_crew_pct": farm_share_le_s2_pct,
            "settlement_002_crosscheck_status": ss["settlement_002_crosscheck_status"],
            "settlement_002_cea_reference": s2_cea_profiles.get(sid),
            "counterfactual_cap_inc": _build_site_cf_record(sid, farm_crew),
        }
        site_farm_matrix.append(entry)
        site_farm_by_id[sid] = entry

    # Portfolio-wide farm summary.
    port_farm_dem = sum((r["demand_hours"] for r in farm_rows_sorted), Decimal("0"))
    port_farm_auto = sum((r["automated_hours"] for r in farm_rows_sorted), Decimal("0"))
    port_farm_crew = sum((r["crew_hours"] for r in farm_rows_sorted), Decimal("0"))
    port_farm_unalloc = sum((r["unallocated_hours"] for r in farm_rows_sorted), Decimal("0"))
    port_farm_auto_frac, port_farm_auto_pct = _ratio_str(port_farm_auto, port_farm_dem)

    port_cf_base = cf_by_scenario["baseline_r0"]["PORTFOLIO_TOTAL"]
    port_dem = port_cf_base["total_demand_hours"]
    port_auto = port_cf_base["automated_hours"]
    port_crew = port_cf_base["crew_hours"]

    # Double-check PORTFOLIO_TOTAL matches sum of 9 sites in site-summary.csv.
    if sum((site_summary_by_id[s]["total_demand_hours"] for s in scenario_site_order), Decimal("0")) != port_dem:
        raise OperationsError("site-summary.csv demand sum does not match PORTFOLIO_TOTAL")
    if sum((site_summary_by_id[s]["automated_hours"] for s in scenario_site_order), Decimal("0")) != port_auto:
        raise OperationsError("site-summary.csv automated sum does not match PORTFOLIO_TOTAL")
    if sum((site_summary_by_id[s]["crew_hours"] for s in scenario_site_order), Decimal("0")) != port_crew:
        raise OperationsError("site-summary.csv crew sum does not match PORTFOLIO_TOTAL")

    farm_share_port_dem_frac, farm_share_port_dem_pct = _ratio_str(port_farm_dem, port_dem)
    farm_share_port_crew_frac, farm_share_port_crew_pct = _ratio_str(port_farm_crew, port_crew)

    port_farm_perf = {
        cls: sum(
            (Decimal(site_farm_by_id[s]["farm_hours_by_performer_class"][cls]) for s in scenario_site_order),
            Decimal("0"),
        )
        for cls in PERFORMER_CLASSES
    }
    port_farm_safety = {}
    for sc in SAFETY_CLASSES:
        sc_rows = [r for r in farm_rows_sorted if r["safety_class"] == sc]
        port_farm_safety[sc] = {
            "task_unit_count": len(sc_rows),
            "demand_hours": fmt_decimal(sum((r["demand_hours"] for r in sc_rows), Decimal("0"))),
            "automated_hours": fmt_decimal(sum((r["automated_hours"] for r in sc_rows), Decimal("0"))),
            "crew_hours": fmt_decimal(sum((r["crew_hours"] for r in sc_rows), Decimal("0"))),
        }

    # Skill breakdown across baseline farm crew tasks.
    plant_rows = [r for r in farm_rows_sorted if r["crew_hours"] > 0 and "planting_harvesting" in r["required_skills"]]
    irrig_rows = [r for r in farm_rows_sorted if r["crew_hours"] > 0 and "irrigation_maintenance" in r["required_skills"]]
    irrig_only_rows = [r for r in irrig_rows if r["required_skills"] == ["irrigation_maintenance"]]
    irrig_liq_rows = [r for r in irrig_rows if "liquid_handling" in r["required_skills"]]

    plant_crew_total = sum((r["crew_hours"] for r in plant_rows), Decimal("0"))
    irrig_crew_total = sum((r["crew_hours"] for r in irrig_rows), Decimal("0"))
    irrig_only_total = sum((r["crew_hours"] for r in irrig_only_rows), Decimal("0"))
    irrig_liq_total = sum((r["crew_hours"] for r in irrig_liq_rows), Decimal("0"))
    cap03_05_only_unlockable = plant_crew_total + irrig_only_total
    cap03_05_02_unlockable = plant_crew_total + irrig_crew_total
    if cap03_05_02_unlockable != port_farm_crew:
        raise OperationsError(
            f"CAP-INC farm skill ceiling ({cap03_05_02_unlockable}) != portfolio farm crew ({port_farm_crew})"
        )

    portfolio_farm_summary = {
        "site_count": len(scenario_site_order),
        "farm_hosted_site_count": sum(1 for s in scenario_site_order if len(farm_rows_by_site[s]) > 0),
        "uncrewed_non_farm_site_count": sum(1 for s in scenario_site_order if len(farm_rows_by_site[s]) == 0),
        "farm_task_unit_count": len(farm_rows_sorted),
        "farm_unique_task_definition_count": len(ops_doc["tasks"]),
        "farm_demand_hours_per_week": fmt_decimal(port_farm_dem),
        "farm_automated_hours_per_week": fmt_decimal(port_farm_auto),
        "farm_crew_hours_per_week": fmt_decimal(port_farm_crew),
        "farm_unallocated_hours_per_week": fmt_decimal(port_farm_unalloc),
        "farm_automation_fraction": port_farm_auto_frac,
        "farm_automation_pct": port_farm_auto_pct,
        "portfolio_total_demand_hours_per_week": fmt_decimal(port_dem),
        "portfolio_total_automated_hours_per_week": fmt_decimal(port_auto),
        "portfolio_total_crew_hours_per_week": fmt_decimal(port_crew),
        "farm_share_of_portfolio_demand_fraction": farm_share_port_dem_frac,
        "farm_share_of_portfolio_demand_pct": farm_share_port_dem_pct,
        "farm_share_of_portfolio_crew_fraction": farm_share_port_crew_frac,
        "farm_share_of_portfolio_crew_pct": farm_share_port_crew_pct,
        "farm_hours_by_performer_class": {
            cls: fmt_decimal(port_farm_perf[cls]) for cls in PERFORMER_CLASSES
        },
        "farm_hours_by_safety_class": port_farm_safety,
        "farm_crew_hours_by_required_skill": {
            "planting_harvesting": {
                "cap_inc_id": "CAP-INC-03",
                "crew_hours_per_week": fmt_decimal(plant_crew_total),
                "site_count": len({r["site_id"] for r in plant_rows}),
                "task_unit_count": len(plant_rows),
                "unique_task_definition_count": len({r["task_id"] for r in plant_rows}),
                "co_requisite_skills": [],
            },
            "irrigation_maintenance": {
                "cap_inc_id": "CAP-INC-05",
                "crew_hours_per_week": fmt_decimal(irrig_crew_total),
                "single_skill_crew_hours_per_week": fmt_decimal(irrig_only_total),
                "multi_skill_with_liquid_handling_hours_per_week": fmt_decimal(irrig_liq_total),
                "site_count": len({r["site_id"] for r in irrig_rows}),
                "task_unit_count": len(irrig_rows),
                "unique_task_definition_count": len({r["task_id"] for r in irrig_rows}),
                "co_requisite_skills_on_deep_space_ship": ["liquid_handling"],
            },
            "liquid_handling": {
                "cap_inc_id": "CAP-INC-02",
                "crew_hours_per_week": fmt_decimal(irrig_liq_total),
                "site_count": len({r["site_id"] for r in irrig_liq_rows}),
                "task_unit_count": len(irrig_liq_rows),
                "unique_task_definition_count": len({r["task_id"] for r in irrig_liq_rows}),
                "overlap_note": (
                    "Overlaps completely with irrigation_maintenance on "
                    "rural-florida-agriculture:deep-space-capillary-hydroponics-irrigation-maintenance "
                    "(2 h/wk on deep-space-ship); non-disjoint skill sum is 93 h/wk while "
                    "unique baseline farm crew ceiling is 91 h/wk."
                ),
            },
            "non_disjoint_skill_hours_sum": fmt_decimal(plant_crew_total + irrig_crew_total + irrig_liq_total),
            "unique_farm_crew_ceiling_hours": fmt_decimal(port_farm_crew),
        },
    }

    # Extract Florida seasonal envelope from frozen settlement-003 farm-operations-tasks.json.
    ft_summary = farm_tasks_doc["summary"]
    fl_base = _parse_dec(ft_summary["baseline_hours_per_week_total"], "farm-operations-tasks.baseline")
    fl_wet = _parse_dec(ft_summary["wet_season_hours_per_week_total"], "farm-operations-tasks.wet")
    fl_dry = _parse_dec(ft_summary["dry_season_hours_per_week_total"], "farm-operations-tasks.dry")
    fl_weighted = (WET_SEASON_MONTH_COUNT * fl_wet + DRY_SEASON_MONTH_COUNT * fl_dry) / TOTAL_MONTH_COUNT
    if fl_base != Decimal(site_farm_by_id[FLORIDA_SITE_ID]["farm_demand_hours"]):
        raise OperationsError("Florida parcel baseline hours do not match task-assignments.csv")
    if fl_weighted != fl_base:
        raise OperationsError("Florida wet/dry annual weighted hours do not equal baseline")

    # Extract solar-microgrid charging figures directly from frozen Phase 2 coupling artifact.
    cs = coupling_doc["charging_schedule_summary"]
    cs_by_class = {a["performer_class"]: a for a in cs["assets"]}
    coup_base = coupling_doc["profiles"]["baseline"]
    coup_wet = coupling_doc["profiles"]["wet_season"]
    coup_dry = coupling_doc["profiles"]["dry_season"]

    # Helper to aggregate a regime's farm metrics directly from site_farm_by_id.
    def _aggregate_regime_workload(site_ids: tuple[str, ...]) -> dict[str, Any]:
        r_rows = [r for sid in site_ids for r in farm_rows_by_site[sid]]
        dem = sum((r["demand_hours"] for r in r_rows), Decimal("0"))
        auto = sum((r["automated_hours"] for r in r_rows), Decimal("0"))
        crew = sum((r["crew_hours"] for r in r_rows), Decimal("0"))
        unalloc = sum((r["unallocated_hours"] for r in r_rows), Decimal("0"))
        auto_frac, auto_pct = _ratio_str(auto, dem)
        share_dem_frac, share_dem_pct = _ratio_str(dem, port_farm_dem)
        share_crew_frac, share_crew_pct = _ratio_str(crew, port_farm_crew)
        by_perf = {
            cls: fmt_decimal(
                sum((Decimal(site_farm_by_id[sid]["farm_hours_by_performer_class"][cls]) for sid in site_ids), Decimal("0"))
            )
            for cls in PERFORMER_CLASSES
        }
        by_safety = {}
        for sc in SAFETY_CLASSES:
            sc_rows = [r for r in r_rows if r["safety_class"] == sc]
            by_safety[sc] = {
                "task_unit_count": len(sc_rows),
                "demand_hours": fmt_decimal(sum((r["demand_hours"] for r in sc_rows), Decimal("0"))),
                "automated_hours": fmt_decimal(sum((r["automated_hours"] for r in sc_rows), Decimal("0"))),
                "crew_hours": fmt_decimal(sum((r["crew_hours"] for r in sc_rows), Decimal("0"))),
            }
        return {
            "site_count": len(site_ids),
            "site_ids": list(site_ids),
            "farm_task_unit_count": len(r_rows),
            "farm_demand_hours_per_week": fmt_decimal(dem),
            "farm_automated_hours_per_week": fmt_decimal(auto),
            "farm_crew_hours_per_week": fmt_decimal(crew),
            "farm_unallocated_hours_per_week": fmt_decimal(unalloc),
            "farm_automation_fraction": auto_frac,
            "farm_automation_pct": auto_pct,
            "share_of_portfolio_farm_demand_fraction": share_dem_frac,
            "share_of_portfolio_farm_demand_pct": share_dem_pct,
            "share_of_portfolio_farm_crew_fraction": share_crew_frac,
            "share_of_portfolio_farm_crew_pct": share_crew_pct,
            "farm_hours_by_performer_class": by_perf,
            "farm_hours_by_safety_class": by_safety,
        }

    fl_workload = _aggregate_regime_workload((FLORIDA_SITE_ID,))
    cea_workload = _aggregate_regime_workload(ENCLOSED_CEA_SITES)
    ds_workload = _aggregate_regime_workload((DEEP_SPACE_SITE_ID,))

    # Verify enclosed CEA scale tiers match task-assignments.csv exactly.
    cea_scale_tiers_out: list[dict[str, Any]] = []
    for tier in ENCLOSED_CEA_SCALE_TIERS:
        tier_sites = tier["site_ids"]
        tier_dem = Decimal("0")
        tier_plant = Decimal("0")
        tier_irrig = Decimal("0")
        site_refs: list[dict[str, Any]] = []
        for sid in tier_sites:
            sf = site_farm_by_id[sid]
            s_dem = Decimal(sf["farm_demand_hours"])
            s_plant = Decimal(sf["farm_cap_inc_crew_hours"]["cap_inc_03_planting_harvesting_hours"])
            s_irrig = Decimal(sf["farm_cap_inc_crew_hours"]["cap_inc_05_irrigation_maintenance_hours"])
            if s_dem != tier["expected_farm_hours_per_week_per_site"]:
                raise OperationsError(
                    f"enclosed CEA tier {tier['tier_id']} mismatch for {sid}: {s_dem}"
                )
            if s_plant != tier["expected_planting_hours_per_week"] or s_irrig != tier["expected_irrigation_hours_per_week"]:
                raise OperationsError(
                    f"enclosed CEA skill split mismatch for {sid}: plant={s_plant}, irrig={s_irrig}"
                )
            tier_dem += s_dem
            tier_plant += s_plant
            tier_irrig += s_irrig
            s2_ref = s2_cea_profiles[sid]
            site_refs.append(
                {
                    "site_id": sid,
                    "gravity_g": sf["gravity_g"],
                    "atmosphere_mode": sf["atmosphere_mode"],
                    "farm_hours_per_week": sf["farm_demand_hours"],
                    "electricity_kwh_per_day": s2_ref["electricity_kwh_per_day"],
                    "water_makeup_l_per_day": s2_ref["water_makeup_l_per_day"],
                    "floor_area_m2": s2_ref["floor_area_m2"],
                }
            )
        cea_scale_tiers_out.append(
            {
                "tier_id": tier["tier_id"],
                "label": tier["label"],
                "scale_factor": fmt_decimal(tier["scale_factor"]),
                "site_count": len(tier_sites),
                "site_ids": list(tier_sites),
                "farm_hours_per_week_per_site": fmt_decimal(tier["expected_farm_hours_per_week_per_site"]),
                "planting_harvesting_hours_per_week_per_site": fmt_decimal(tier["expected_planting_hours_per_week"]),
                "irrigation_maintenance_hours_per_week_per_site": fmt_decimal(tier["expected_irrigation_hours_per_week"]),
                "tier_subtotal_farm_hours_per_week": fmt_decimal(tier_dem),
                "tier_subtotal_planting_hours_per_week": fmt_decimal(tier_plant),
                "tier_subtotal_irrigation_hours_per_week": fmt_decimal(tier_irrig),
                "sites": site_refs,
            }
        )

    # Counterfactual CAP-INC summary across the 3 scenarios (directly from counterfactual-cap-inc.csv).
    cf_portfolio_scenarios: dict[str, Any] = {}
    for sc_name in COUNTERFACTUAL_SCENARIO_ORDER:
        prow = cf_by_scenario[sc_name]["PORTFOLIO_TOTAL"]
        sat_sites = sorted(
            sid
            for sid in scenario_site_order
            if cf_by_scenario[sc_name][sid]["humanoid_saturated"] is True
        )
        sat_farm_sites = [sid for sid in sat_sites if len(farm_rows_by_site[sid]) > 0]
        full_farm_absorbed_sites = [
            sid
            for sid in scenario_site_order
            if len(farm_rows_by_site[sid]) > 0
            and site_farm_by_id[sid]["counterfactual_cap_inc"]["scenarios"][sc_name][
                "guaranteed_full_farm_absorption"
            ]
        ]
        min_farm_freed_sum = sum(
            (
                Decimal(
                    site_farm_by_id[sid]["counterfactual_cap_inc"]["scenarios"][sc_name][
                        "farm_crew_freed_guaranteed_min_hours"
                    ]
                )
                for sid in scenario_site_order
            ),
            Decimal("0"),
        )
        max_farm_freed_sum = sum(
            (
                Decimal(
                    site_farm_by_id[sid]["counterfactual_cap_inc"]["scenarios"][sc_name][
                        "farm_crew_freed_possible_max_hours"
                    ]
                )
                for sid in scenario_site_order
            ),
            Decimal("0"),
        )
        min_auto_frac, min_auto_pct = _ratio_str(port_farm_auto + min_farm_freed_sum, port_farm_dem)
        max_auto_frac, max_auto_pct = _ratio_str(port_farm_auto + max_farm_freed_sum, port_farm_dem)

        cf_portfolio_scenarios[sc_name] = {
            "total_demand_hours": fmt_decimal(prow["total_demand_hours"]),
            "automated_hours": fmt_decimal(prow["automated_hours"]),
            "crew_hours": fmt_decimal(prow["crew_hours"]),
            "unallocated_hours": fmt_decimal(prow["unallocated_hours"]),
            "automation_fraction": fmt_decimal(prow["automation_fraction"]),
            "automation_pct": _pct_from_fraction(prow["automation_fraction"]),
            "humanoid_capacity_hours": fmt_decimal(prow["humanoid_capacity_hours"]),
            "humanoid_allocated_hours": fmt_decimal(prow["humanoid_allocated_hours"]),
            "humanoid_remaining_hours": fmt_decimal(prow["humanoid_remaining_hours"]),
            "crew_hours_freed_vs_baseline": fmt_decimal(prow["crew_hours_freed_vs_baseline"]),
            "unique_longevity_automation_fraction": fmt_decimal(
                prow["unique_longevity_automation_fraction"]
            ),
            "saturated_site_count": len(sat_sites),
            "saturated_site_ids": sat_sites,
            "saturated_farm_site_count": len(sat_farm_sites),
            "saturated_farm_site_ids": sat_farm_sites,
            "guaranteed_full_farm_absorption_site_count": len(full_farm_absorbed_sites),
            "guaranteed_full_farm_absorption_site_ids": full_farm_absorbed_sites,
            "farm_crew_freed_guaranteed_min_hours": fmt_decimal(min_farm_freed_sum),
            "farm_crew_freed_possible_max_hours": fmt_decimal(max_farm_freed_sum),
            "implied_portfolio_farm_automation_min_fraction": min_auto_frac,
            "implied_portfolio_farm_automation_min_pct": min_auto_pct,
            "implied_portfolio_farm_automation_max_fraction": max_auto_frac,
            "implied_portfolio_farm_automation_max_pct": max_auto_pct,
        }

    # Per-regime counterfactual summary.
    def _regime_cf_summary(site_ids: tuple[str, ...]) -> dict[str, Any]:
        r_farm_dem = sum((Decimal(site_farm_by_id[s]["farm_demand_hours"]) for s in site_ids), Decimal("0"))
        r_farm_auto = sum((Decimal(site_farm_by_id[s]["farm_automated_hours"]) for s in site_ids), Decimal("0"))
        r_farm_crew = sum((Decimal(site_farm_by_id[s]["farm_crew_hours"]) for s in site_ids), Decimal("0"))
        out: dict[str, Any] = {}
        for sc_name in COUNTERFACTUAL_SCENARIO_ORDER:
            min_f = sum(
                (
                    Decimal(
                        site_farm_by_id[s]["counterfactual_cap_inc"]["scenarios"][sc_name][
                            "farm_crew_freed_guaranteed_min_hours"
                        ]
                    )
                    for s in site_ids
                ),
                Decimal("0"),
            )
            max_f = sum(
                (
                    Decimal(
                        site_farm_by_id[s]["counterfactual_cap_inc"]["scenarios"][sc_name][
                            "farm_crew_freed_possible_max_hours"
                        ]
                    )
                    for s in site_ids
                ),
                Decimal("0"),
            )
            sat = [
                s for s in site_ids if cf_by_scenario[sc_name][s]["humanoid_saturated"] is True
            ]
            site_freed = sum(
                (cf_by_scenario[sc_name][s]["crew_hours_freed_vs_baseline"] for s in site_ids),
                Decimal("0"),
            )
            min_frac, min_pct = _ratio_str(r_farm_auto + min_f, r_farm_dem)
            max_frac, max_pct = _ratio_str(r_farm_auto + max_f, r_farm_dem)
            out[sc_name] = {
                "site_crew_hours_freed_vs_baseline": fmt_decimal(site_freed),
                "saturated_site_count": len(sat),
                "saturated_site_ids": sat,
                "farm_crew_freed_guaranteed_min_hours": fmt_decimal(min_f),
                "farm_crew_freed_possible_max_hours": fmt_decimal(max_f),
                "farm_automation_min_fraction": min_frac,
                "farm_automation_min_pct": min_pct,
                "farm_automation_max_fraction": max_frac,
                "farm_automation_max_pct": max_pct,
                "all_regime_farm_crew_guaranteed_absorbed": min_f == r_farm_crew,
            }
        return out

    regime_comparison = {
        REGIME_FLORIDA_FIELD: {
            "regime_id": REGIME_FLORIDA_FIELD,
            "label": "Rural Florida Open-Air Subtropical Parcel & Elevated Campus",
            "environment_summary": {
                "gravity_g": "1",
                "atmosphere_mode": "open_air_humid_subtropical",
                "resupply_mode": "local_road_and_regional_supply",
                "water_source": (
                    "Subtropical rainfall (1300 mm/yr placeholder), rainwater harvest, "
                    "and retention pond drainage; no below-grade bunker (1.2 m raised floor)"
                ),
                "dominant_environmental_stressors": [
                    "Jun-Sep Atlantic hurricane wind/flooding (Cat 3 placeholder) and convective afternoon storms (15:00-19:00 outage)",
                    "High ambient humidity requiring elevated dehumidification (15 kW baseline / 18 kW wet / 13.5 kW dry)",
                    "Saturated-soil rutting/drainage limits during wet season",
                ],
            },
            "workload": fl_workload,
            "seasonal_parcel_hours": {
                "baseline_hours_per_week": fmt_decimal(fl_base),
                "wet_season_hours_per_week": fmt_decimal(fl_wet),
                "dry_season_hours_per_week": fmt_decimal(fl_dry),
                "annual_weighted_hours_per_week": fmt_decimal(fl_weighted),
                "annual_weighted_formula": "(4 * wet_season + 8 * dry_season) / 12",
                "wet_season_months": "Jun-Sep (4 months)",
                "dry_season_months": "Oct-May (8 months)",
                "source_ref": "examples/settlement-003/farm-operations-tasks.json",
            },
            "solar_microgrid_charging": {
                "weekly_charging_kwh": cs["weekly_charging_kwh"],
                "daily_charging_kwh": cs["daily_charging_kwh"],
                "ctl01_weekly_kwh": cs_by_class["construction_equipment"]["weekly_energy_kwh"],
                "drone_weekly_kwh": cs_by_class["drone"]["weekly_energy_kwh"],
                "midday_window_minutes": [cs["window_start_minute"], cs["window_end_minute"]],
                "midday_window_local": f"{cs['window_start_hhmm']}-{cs['window_end_hhmm']}",
                "operating_days_per_week": cs["operating_days_per_week"],
                "rest_day": cs["rest_day"],
                "baseline_curtailed_solar_before_charging_kwh_per_day": coup_base[
                    "daily_operating_day_coupling"
                ]["curtailed_solar_before_charging_kwh"],
                "baseline_charging_share_of_curtailed_solar_pct": coup_base[
                    "daily_operating_day_coupling"
                ]["charging_share_of_curtailed_solar_pct"],
                "wet_season_curtailed_solar_before_charging_kwh_per_day": coup_wet[
                    "daily_operating_day_coupling"
                ]["curtailed_solar_before_charging_kwh"],
                "wet_season_charging_share_of_curtailed_solar_pct": coup_wet[
                    "daily_operating_day_coupling"
                ]["charging_share_of_curtailed_solar_pct"],
                "dry_season_curtailed_solar_before_charging_kwh_per_day": coup_dry[
                    "daily_operating_day_coupling"
                ]["curtailed_solar_before_charging_kwh"],
                "dry_season_charging_share_of_curtailed_solar_pct": coup_dry[
                    "daily_operating_day_coupling"
                ]["charging_share_of_curtailed_solar_pct"],
                "charging_induced_soc_delta_kwh": coup_base["battery_reserve_headroom"][
                    "charging_induced_headroom_delta_kwh"
                ],
                "baseline_4h_storm_critical_shed_kwh": coup_base["battery_reserve_headroom"][
                    "outage_critical_shed_kwh"
                ],
                "wet_season_4h_storm_critical_shed_kwh": coup_wet["battery_reserve_headroom"][
                    "outage_critical_shed_kwh"
                ],
                "dry_season_nominal_critical_shed_kwh": coup_dry["battery_reserve_headroom"][
                    "outage_critical_shed_kwh"
                ],
                "source_ref": "examples/settlement-004/solar-microgrid-coupling.json",
            },
            "automation_posture": (
                "Highest baseline farm automation in the portfolio (25 / 39 h/wk = 64.1026%) "
                "driven by heavy CTL-01 earthworks/drainage/storm-prep (23 h/wk across 6 tasks) "
                "and autonomous follow-me drone crop scouting (2 h/wk), all recharged strictly "
                "from midday curtailed solar surplus (78 kWh/wk = 7.6381% of 170.2 kWh/day "
                "baseline curtailed solar, 0 kWh battery SoC penalty). The remaining 14 h/wk "
                "farm crew workload (10 h/wk planting_harvesting + 4 h/wk irrigation_maintenance) "
                "is 100% S1_supervised_low_risk and is fully absorbed under CAP-INC-03/05 even "
                "without fleet expansion (post_cap_inc_same_fleet humanoid 17.5/28 h/wk, unsaturated)."
            ),
            "counterfactual_cap_inc_summary": _regime_cf_summary((FLORIDA_SITE_ID,)),
        },
        REGIME_ENCLOSED_CEA: {
            "regime_id": REGIME_ENCLOSED_CEA,
            "label": "Terrestrial & Planetary Subsurface / Enclosed Controlled-Environment Agriculture (CEA)",
            "environment_summary": {
                "gravity_range_g": "0 to 1 (0 g orbital-station, 0.165 g moon, 0.38 g mars, 1 g earth-subsurface/underwater/sky-island)",
                "atmosphere_modes": sorted(
                    {scenario_site_by_id[s]["atmosphere_mode"] for s in ENCLOSED_CEA_SITES}
                ),
                "water_and_power_posture": (
                    "100% enclosed artificial LED lighting and recirculating CEA irrigation "
                    "(196.4 to 811.933333 kWh/day gross electricity and 41.9625 to 167.85 L/day "
                    "net makeup water per examples/settlement-002/contribution.json); zero heavy "
                    "outdoor earthworks or aerial crop-scouting tasks."
                ),
                "dominant_environmental_stressors": [
                    "Continuous artificial lighting, thermal rejection, and enclosed HVAC/dehumidification power draw",
                    "Finite habitat volume forcing 0.5x (earth-underwater) and 0.25x (orbital-station, sky-island) compact farm tiers",
                    "Zero baseline farm automation (100% crew labor) and humanoid fleet saturation across all 6 sites under same-fleet CAP-INC unlock",
                ],
            },
            "workload": cea_workload,
            "scale_tiers": cea_scale_tiers_out,
            "automation_posture": (
                "0% automated at baseline R0 (0 / 72 h/wk across 6 sites, 12 task units: "
                "48 h/wk planting_harvesting S1 + 24 h/wk irrigation_maintenance S2) because "
                "enclosed CEA eliminates outdoor CTL-01 and drone scouting tasks and concentrates "
                "all labor into skills unlocked only by CAP-INC-03 and CAP-INC-05. Crucially, "
                "under post_cap_inc_same_fleet, all 6 enclosed CEA sites saturate their baseline "
                "humanoid fleets (humanoid_saturated=true) as farm, life-support, and bio-lab "
                "tasks compete for humanoid hours; post_cap_inc_with_fleet_relief (+42 h/wk on "
                "gravity sites, +21 h/wk on orbital-station) resolves saturation on 5/6 sites "
                "(absorbing 67.5 h/wk farm crew down to their S3 floors), leaving only "
                "orbital-station saturated (42/42 h/wk, 10.3125 h/wk residual <= S2 site crew)."
            ),
            "counterfactual_cap_inc_summary": _regime_cf_summary(ENCLOSED_CEA_SITES),
        },
        REGIME_DEEP_SPACE_CAPILLARY: {
            "regime_id": REGIME_DEEP_SPACE_CAPILLARY,
            "label": "Deep-Space Transit Capillary Microgravity Hydroponics CEA",
            "environment_summary": {
                "gravity_g": "0",
                "atmosphere_mode": "closed_cabin_microgravity",
                "resupply_mode": "tanked_zero_isru_discrete_docking",
                "zero_local_isru": True,
                "water_and_fluid_physics": (
                    "Zero natural convection buoyancy (0 g) and zero local ISRU "
                    "(local_water_l_per_hour=0, local_o2_kg_per_hour=0, local_regolith_kg_per_hour=0). "
                    "Uses porous-tube capillary negative matric pressure (0.5-3.0 kPa, bubble point "
                    "15.0 kPa) with 41.9625 L/day net crop makeup (matching compact 0.25x CEA scale), "
                    "839.25 L/day recirculation, 0.121110 kW hydroponic delivery/degasser overhead, "
                    "and rotary two-phase transpiration separation (1.182408 kW)."
                ),
                "dominant_environmental_stressors": [
                    "Zero gravity preventing gravity-fed root drainage or natural-convection canopy gas exchange",
                    "Strict zero local ISRU: every liter of unrecovered transpiration draws down finite 12000 L tanked water reserves",
                    "Multi-skill S2 irrigation servicing requiring both irrigation_maintenance (CAP-INC-05) and liquid_handling (CAP-INC-02)",
                ],
            },
            "workload": ds_workload,
            "ledger_2_and_4_coupling": dict(DEEP_SPACE_LEDGER_2_AND_4_REF),
            "comparison_vs_compact_025x_cea": {
                "reference_sites": ["orbital-station", "sky-island"],
                "shared_crop_water_makeup_l_per_day": "41.9625",
                "compact_025x_farm_hours_per_week": "4.5",
                "deep_space_ship_farm_hours_per_week": "5",
                "irrigation_maintenance_delta_hours_per_week": "0.5",
                "extra_required_skill_in_microgravity": "liquid_handling",
                "explanation": (
                    "deep-space-ship matches the 0.25x compact CEA crop makeup scale (41.9625 L/day) "
                    "and planting_harvesting demand (3 h/wk S1), but increases irrigation maintenance "
                    "from 1.5 to 2 h/wk (+0.5 h/wk) and adds liquid_handling (CAP-INC-02) to service "
                    "negative matric-pressure porous tubes, recirculation, and membrane degassers in 0 g."
                ),
            },
            "automation_posture": (
                "0% automated at baseline R0 (0 / 5 h/wk: 3 h/wk planting_harvesting S1 + 2 h/wk "
                "irrigation_maintenance;liquid_handling S2). Unlike gravity/enclosed CEA sites where "
                "CAP-INC-03 + CAP-INC-05 unlock 100% of farm tasks, deep-space-ship requires "
                "CAP-INC-03 (3 h/wk) plus BOTH CAP-INC-05 and CAP-INC-02 (2 h/wk). Because "
                "deep-space-ship holds 13.5 h/wk baseline humanoid headroom (7.5/21) against 15 h/wk "
                "total site <= S2 crew demand, post_cap_inc_same_fleet clears all 15 h/wk including "
                "all 5 h/wk of capillary hydroponics (18/21 humanoid, unsaturated, reaching the "
                "16.5 h/wk S3 crew floor) without fleet expansion — subject strictly to R0 "
                "simulation-only caveats (physical_flight_ready=false, sterile_fluid_path=false)."
            ),
            "counterfactual_cap_inc_summary": _regime_cf_summary((DEEP_SPACE_SITE_ID,)),
        },
        "uncrewed_reference_site": {
            "site_id": UNCREWED_SITE_ID,
            "regime_id": REGIME_UNCREWED_NONE,
            "tier": scenario_site_by_id[UNCREWED_SITE_ID]["tier"],
            "farm_task_count": 0,
            "farm_demand_hours_per_week": "0",
            "farm_automated_hours_per_week": "0",
            "farm_crew_hours_per_week": "0",
            "site_total_demand_hours_per_week": site_farm_by_id[UNCREWED_SITE_ID]["site_total_demand_hours"],
            "site_automation_fraction": site_farm_by_id[UNCREWED_SITE_ID]["site_automation_fraction"],
            "note": (
                "Uncrewed satellite-platform hosts no agricultural or CEA module (0 farm tasks, "
                "0 h/wk) and is excluded from CAP-INC humanoid skill upgrades; included here so "
                "all 9 settlement-004 sites reconcile identically with site-summary.csv and "
                "counterfactual-cap-inc.csv."
            ),
        },
    }

    # Build canonical serialized farm_task_rows list.
    farm_task_rows_out: list[dict[str, Any]] = []
    for r in farm_rows_sorted:
        farm_task_rows_out.append(
            {
                "site_id": r["site_id"],
                "regime_id": r["regime_id"],
                "task_id": r["task_id"],
                "repo": r["repo"],
                "zone_id": r["zone_id"],
                "safety_class": r["safety_class"],
                "required_skills": list(r["required_skills"]),
                "longevity_hallmarks": list(r["longevity_hallmarks"]),
                "demand_hours": fmt_decimal(r["demand_hours"]),
                "automated_hours": fmt_decimal(r["automated_hours"]),
                "crew_hours": fmt_decimal(r["crew_hours"]),
                "unallocated_hours": fmt_decimal(r["unallocated_hours"]),
                "assigned_capabilities": list(r["assigned_capabilities"]),
                "assigned_performer_classes": list(r["assigned_performer_classes"]),
                "cap_inc_unlock_requirements": list(r["cap_inc_unlock_requirements"]),
            }
        )

    cap03_05_only_frac, cap03_05_only_pct = _ratio_str(
        port_farm_auto + cap03_05_only_unlockable, port_farm_dem
    )
    cap03_05_02_frac, cap03_05_02_pct = _ratio_str(
        port_farm_auto + cap03_05_02_unlockable, port_farm_dem
    )

    counterfactual_cap_inc_farm_lift = {
        "source_csv": "examples/settlement-004/allocation/counterfactual-cap-inc.csv",
        "source_csv_sha256": cf_sha,
        "boundary_flags": {
            "counterfactual_simulation_only": True,
            "readiness": "R0",
            "physical_operation_authorized": False,
            "sterile_fluid_path": False,
            "sustainability": "not_assessed",
            "physical_flight_ready": False,
            "habitability_assessed": False,
            "gates_status": "BG-001..015 UNRESOLVED",
        },
        "cap_inc_farm_skill_increments": [
            {
                "cap_inc_id": "CAP-INC-03",
                "skill_id": "planting_harvesting",
                "increment_label": SKILL_TO_CAP_INC["planting_harvesting"]["increment_label"],
                "baseline_farm_crew_hours_per_week": fmt_decimal(plant_crew_total),
                "site_count": len({r["site_id"] for r in plant_rows}),
                "task_unit_count": len(plant_rows),
                "co_requisite_cap_inc_ids": [],
                "hours_by_regime": {
                    REGIME_FLORIDA_FIELD: site_farm_by_id[FLORIDA_SITE_ID]["farm_cap_inc_crew_hours"][
                        "cap_inc_03_planting_harvesting_hours"
                    ],
                    REGIME_ENCLOSED_CEA: fmt_decimal(
                        sum(
                            (
                                Decimal(
                                    site_farm_by_id[s]["farm_cap_inc_crew_hours"][
                                        "cap_inc_03_planting_harvesting_hours"
                                    ]
                                )
                                for s in ENCLOSED_CEA_SITES
                            ),
                            Decimal("0"),
                        )
                    ),
                    REGIME_DEEP_SPACE_CAPILLARY: site_farm_by_id[DEEP_SPACE_SITE_ID][
                        "farm_cap_inc_crew_hours"
                    ]["cap_inc_03_planting_harvesting_hours"],
                },
            },
            {
                "cap_inc_id": "CAP-INC-05",
                "skill_id": "irrigation_maintenance",
                "increment_label": SKILL_TO_CAP_INC["irrigation_maintenance"]["increment_label"],
                "baseline_farm_crew_hours_per_week": fmt_decimal(irrig_crew_total),
                "single_skill_unlockable_hours_per_week": fmt_decimal(irrig_only_total),
                "co_requisite_gated_hours_per_week": fmt_decimal(irrig_liq_total),
                "site_count": len({r["site_id"] for r in irrig_rows}),
                "task_unit_count": len(irrig_rows),
                "co_requisite_cap_inc_ids_on_deep_space_ship": ["CAP-INC-02"],
                "hours_by_regime": {
                    REGIME_FLORIDA_FIELD: site_farm_by_id[FLORIDA_SITE_ID]["farm_cap_inc_crew_hours"][
                        "cap_inc_05_irrigation_maintenance_hours"
                    ],
                    REGIME_ENCLOSED_CEA: fmt_decimal(
                        sum(
                            (
                                Decimal(
                                    site_farm_by_id[s]["farm_cap_inc_crew_hours"][
                                        "cap_inc_05_irrigation_maintenance_hours"
                                    ]
                                )
                                for s in ENCLOSED_CEA_SITES
                            ),
                            Decimal("0"),
                        )
                    ),
                    REGIME_DEEP_SPACE_CAPILLARY: site_farm_by_id[DEEP_SPACE_SITE_ID][
                        "farm_cap_inc_crew_hours"
                    ]["cap_inc_05_irrigation_maintenance_hours"],
                },
            },
            {
                "cap_inc_id": "CAP-INC-02",
                "skill_id": "liquid_handling",
                "increment_label": SKILL_TO_CAP_INC["liquid_handling"]["increment_label"],
                "baseline_farm_crew_hours_per_week": fmt_decimal(irrig_liq_total),
                "site_count": len({r["site_id"] for r in irrig_liq_rows}),
                "task_unit_count": len(irrig_liq_rows),
                "co_requisite_cap_inc_ids": ["CAP-INC-05"],
                "hours_by_regime": {
                    REGIME_FLORIDA_FIELD: "0",
                    REGIME_ENCLOSED_CEA: "0",
                    REGIME_DEEP_SPACE_CAPILLARY: fmt_decimal(irrig_liq_total),
                },
            },
        ],
        "theoretical_farm_unlock_ceilings": {
            "baseline_farm_automated_hours": fmt_decimal(port_farm_auto),
            "baseline_farm_automation_fraction": port_farm_auto_frac,
            "baseline_farm_automation_pct": port_farm_auto_pct,
            "cap_inc_03_plus_05_only_unlockable_hours": fmt_decimal(cap03_05_only_unlockable),
            "cap_inc_03_plus_05_only_max_farm_automation_fraction": cap03_05_only_frac,
            "cap_inc_03_plus_05_only_max_farm_automation_pct": cap03_05_only_pct,
            "cap_inc_03_plus_05_plus_02_unlockable_hours": fmt_decimal(cap03_05_02_unlockable),
            "cap_inc_03_plus_05_plus_02_max_farm_automation_fraction": cap03_05_02_frac,
            "cap_inc_03_plus_05_plus_02_max_farm_automation_pct": cap03_05_02_pct,
            "s3_irreducible_farm_crew_hours": "0",
        },
        "portfolio_scenarios": cf_portfolio_scenarios,
        "methodology_and_caveat_note": (
            "counterfactual-cap-inc.csv reports site-level and portfolio-level aggregates "
            "across baseline_r0, post_cap_inc_same_fleet, and post_cap_inc_with_fleet_relief "
            "(not per-task post-CAP-INC re-assignments). Whenever a site reaches its exact "
            "S3_crew_judgement_only floor (residual_le_s2_crew_hours == 0), 100% of its <= S2 "
            "farm crew hours are mathematically guaranteed absorbed by automation "
            "(earth-surface-rural-florida 14 h/wk and deep-space-ship 5 h/wk in both "
            "same_fleet and fleet_relief; plus 5/6 enclosed CEA sites totaling 67.5 h/wk in "
            "fleet_relief -> 86.5 h/wk guaranteed portfolio floor). On humanoid-saturated sites "
            "(all 6 enclosed CEA sites in same_fleet; orbital-station alone in fleet_relief), "
            "farm tasks compete with life-support and bio-lab tasks for finite humanoid capacity; "
            "exact pigeonhole bounds [max(0, farm_crew - residual_le_s2), min(farm_crew, "
            "site_crew_freed)] are reported without fabricating unrecorded per-task splits. "
            "All counterfactual outputs remain simulation-only at readiness=R0 with "
            "physical_operation_authorized=false, sterile_fluid_path=false, "
            "sustainability=not_assessed, physical_flight_ready=false, and BG-001..015 UNRESOLVED."
        ),
    }

    doc: dict[str, Any] = {
        "schema": CEA_COMPARISON_SCHEMA,
        "scenario_id": PINNED_SCENARIO_V4_ID,
        "scenario_sha256": scenario_sha,
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "horizon": "week",
        "generated_by": generated_by,
        "synthetic": True,
        "status": "declared_assumption",
        "sustainability": "not_assessed",
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "physical_operation_authorized": False,
        "sterile_fluid_path": False,
        "readiness": "R0",
        "agronomic_claim_allowed": False,
        "food_security_claim_allowed": False,
        "electrical_design_claim_allowed": False,
        "autonomous_field_equipment_readiness_claimed": False,
        "gates_status": "BG-001..015 UNRESOLVED",
        "disclaimer": (
            "AI-assisted personal hobby and learning Phase 4 settlement-004 agricultural "
            "regime comparison for rural-florida-agriculture (farm zone). Extracts all 23 "
            "zone_id=='farm' rows from the vendored Phase 3 hub allocation across all 9 sites "
            "to compare (1) rural Florida open-air subtropical field operations with midday "
            "solar-surplus charging, (2) 6 terrestrial/planetary subsurface and enclosed CEA "
            "habitats across 3 scale tiers, and (3) deep-space-ship microgravity capillary "
            "hydroponics tied to habitat-resource-sandbox Ledger 4 "
            "(microgravity_fluid_and_ventilation_separation) and Ledger 2 "
            "(zero_local_isru_collection), alongside simulation-only R0 CAP-INC-03/05/02 "
            "counterfactual lift from counterfactual-cap-inc.csv. All numbers are synthetic "
            "and illustrative (declared_assumption). BG-001..015 remain UNRESOLVED, "
            "sustainability remains not_assessed, physical_flight_ready remains false, "
            "habitability_assessed remains false, sterile_fluid_path remains false, and "
            "physical_operation_authorized remains false. No flight, agronomic, electrical, "
            "food-security, food-safety, yield, nutritional, storm-certification, "
            "sustainability, physical, construction, or habitation readiness is claimed."
        ),
        "gates": [
            (
                "Owner review and approval of synthetic settlement-004 Phase 4 three-regime "
                "agricultural comparison pending (AI-assisted personal hobby and learning prototype)."
            ),
            (
                "BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, "
                "nonHabitable=true, constructionAuthorized=false, physical_operation_authorized=false)."
            ),
            "Sustainability remains not_assessed across all 9 settlement-004 sites and all farm fixtures.",
            (
                "deep-space-ship microgravity capillary hydroponics metrics (Ledger 4 "
                "41.9625 L/day makeup, 0.121110 kW porous-tube delivery/degasser overhead; "
                "Ledger 2 zero local ISRU) are comparative transit bookkeeping only with "
                "physical_flight_ready=false and habitability_assessed=false."
            ),
            (
                "Counterfactual CAP-INC-03/05/02 farm automation lift from counterfactual-cap-inc.csv "
                "is strictly simulation-only at readiness=R0 with physical_operation_authorized=false "
                "and sterile_fluid_path=false; hardware end-effectors and fluid paths remain unbuilt "
                "and unverified."
            ),
            (
                "Rural Florida midday solar-surplus charging (78 kWh/wk = 7.6381% of 170.2 kWh/day "
                "baseline curtailed solar, 0 kWh battery SoC impact) does not eliminate the honest "
                "4-hour storm autonomy gap on the 90 kWh indoor battery (26.5 kWh baseline / "
                "39.3 kWh wet-season critical load shed)."
            ),
            (
                "Plant trait evidence linkage (docs/plant-trait-evidence-linkage.md) remains "
                "evidence-only with substitutes_for_environmental_control=false."
            ),
        ],
        "provenance": {
            "hub_repo": PINNED_HUB_REPO,
            "hub_commit": PINNED_HUB_COMMIT_V4,
            "hub_commit_full": PINNED_HUB_COMMIT_V4_FULL,
            "inputs": {
                "scenario": {
                    "path": "examples/settlement-004/scenario.json",
                    "bytes": len(scen_raw),
                    "sha256": scenario_sha,
                },
                "task_assignments_csv": {
                    "path": "examples/settlement-004/allocation/task-assignments.csv",
                    "bytes": len(ta_raw),
                    "sha256": ta_sha,
                },
                "site_summary_csv": {
                    "path": "examples/settlement-004/allocation/site-summary.csv",
                    "bytes": len(ss_raw),
                    "sha256": ss_sha,
                },
                "counterfactual_cap_inc_csv": {
                    "path": "examples/settlement-004/allocation/counterfactual-cap-inc.csv",
                    "bytes": len(cf_raw),
                    "sha256": cf_sha,
                },
                "solar_microgrid_coupling": {
                    "path": "examples/settlement-004/solar-microgrid-coupling.json",
                    "bytes": len(coup_raw),
                    "sha256": coup_sha,
                },
                "operations_contribution": {
                    "path": "examples/settlement-004/operations-contribution.json",
                    "bytes": len(ops_raw),
                    "sha256": ops_sha,
                },
                "farm_operations_tasks": {
                    "path": "examples/settlement-003/farm-operations-tasks.json",
                    "bytes": len(ft_raw),
                    "sha256": ft_sha,
                },
                "settlement_002_contribution": {
                    "path": "examples/settlement-002/contribution.json",
                    "bytes": len(s2_raw),
                    "sha256": s2_sha,
                },
            },
            "deep_space_ledger_2_and_4_reference": dict(DEEP_SPACE_LEDGER_2_AND_4_REF),
        },
        "portfolio_farm_summary": portfolio_farm_summary,
        "regime_comparison": regime_comparison,
        "site_farm_matrix": site_farm_matrix,
        "farm_task_rows": farm_task_rows_out,
        "counterfactual_cap_inc_farm_lift": counterfactual_cap_inc_farm_lift,
    }

    if errors := validate_deep_space_cea_comparison(doc, scenario, scenario_sha):
        raise OperationsError(
            "built invalid settlement-004 deep-space CEA comparison: " + "; ".join(errors)
        )
    return doc


def validate_deep_space_cea_comparison(
    doc: dict[str, Any],
    scenario: dict[str, Any],
    scenario_sha256: str,
) -> list[str]:
    """Validate structural, mathematical, and boundary invariants of the comparison doc."""
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["comparison document must be a JSON object"]

    if doc.get("schema") != CEA_COMPARISON_SCHEMA:
        errors.append(f"schema must be {CEA_COMPARISON_SCHEMA!r}")
    if doc.get("scenario_id") != scenario.get("scenario_id"):
        errors.append("scenario_id mismatch")
    if doc.get("scenario_sha256") != scenario_sha256:
        errors.append("scenario_sha256 mismatch")
    if doc.get("repo") != REPO_NAME:
        errors.append(f"repo must be {REPO_NAME!r}")
    if doc.get("zone_id") != ZONE_ID:
        errors.append(f"zone_id must be {ZONE_ID!r}")
    if doc.get("horizon") != "week":
        errors.append("horizon must be 'week'")

    # Strict non-readiness boundary flags.
    if doc.get("synthetic") is not True:
        errors.append("synthetic must be true")
    if doc.get("status") != "declared_assumption":
        errors.append("status must be 'declared_assumption'")
    if doc.get("sustainability") != "not_assessed":
        errors.append("sustainability must remain 'not_assessed'")
    if doc.get("physical_flight_ready") is not False:
        errors.append("physical_flight_ready must remain false")
    if doc.get("habitability_assessed") is not False:
        errors.append("habitability_assessed must remain false")
    if doc.get("physical_operation_authorized") is not False:
        errors.append("physical_operation_authorized must remain false")
    if doc.get("sterile_fluid_path") is not False:
        errors.append("sterile_fluid_path must remain false")
    if doc.get("readiness") != "R0":
        errors.append("readiness must remain 'R0'")
    if doc.get("agronomic_claim_allowed") is not False:
        errors.append("agronomic_claim_allowed must remain false")
    if doc.get("food_security_claim_allowed") is not False:
        errors.append("food_security_claim_allowed must remain false")
    if doc.get("electrical_design_claim_allowed") is not False:
        errors.append("electrical_design_claim_allowed must remain false")
    if doc.get("autonomous_field_equipment_readiness_claimed") is not False:
        errors.append("autonomous_field_equipment_readiness_claimed must remain false")
    if doc.get("gates_status") != "BG-001..015 UNRESOLVED":
        errors.append("gates_status must remain 'BG-001..015 UNRESOLVED'")

    # Check farm_task_rows vs portfolio_farm_summary vs site_farm_matrix vs regimes.
    farm_rows = doc.get("farm_task_rows")
    summary = doc.get("portfolio_farm_summary")
    site_matrix = doc.get("site_farm_matrix")
    regimes = doc.get("regime_comparison")
    cf_lift = doc.get("counterfactual_cap_inc_farm_lift")

    if not isinstance(farm_rows, list) or not isinstance(summary, dict):
        errors.append("farm_task_rows and portfolio_farm_summary are required")
        return errors
    if not isinstance(site_matrix, list) or not isinstance(regimes, dict):
        errors.append("site_farm_matrix and regime_comparison are required")
        return errors
    if not isinstance(cf_lift, dict):
        errors.append("counterfactual_cap_inc_farm_lift is required")
        return errors

    expected_sites = [s["site_id"] for s in scenario.get("sites", [])]
    matrix_sites = [entry.get("site_id") for entry in site_matrix]
    if matrix_sites != expected_sites:
        errors.append("site_farm_matrix must cover all 9 scenario sites in canonical order")

    row_dem = Decimal("0")
    row_auto = Decimal("0")
    row_crew = Decimal("0")
    row_unalloc = Decimal("0")
    per_site_from_rows: dict[str, list[Decimal]] = {
        sid: [Decimal("0"), Decimal("0"), Decimal("0"), Decimal("0")] for sid in expected_sites
    }
    for row in farm_rows:
        if row.get("zone_id") != ZONE_ID:
            errors.append(f"non-farm row found in farm_task_rows: {row.get('task_id')!r}")
            continue
        sid = row.get("site_id")
        if sid not in per_site_from_rows:
            errors.append(f"unknown site_id in farm_task_rows: {sid!r}")
            continue
        dem = Decimal(str(row["demand_hours"]))
        auto = Decimal(str(row["automated_hours"]))
        crew = Decimal(str(row["crew_hours"]))
        unalloc = Decimal(str(row["unallocated_hours"]))
        if auto + crew + unalloc != dem:
            errors.append(f"row conservation failed for {sid}/{row.get('task_id')}")
        row_dem += dem
        row_auto += auto
        row_crew += crew
        row_unalloc += unalloc
        per_site_from_rows[sid][0] += dem
        per_site_from_rows[sid][1] += auto
        per_site_from_rows[sid][2] += crew
        per_site_from_rows[sid][3] += unalloc

    if len(farm_rows) != summary.get("farm_task_unit_count"):
        errors.append("portfolio_farm_summary.farm_task_unit_count mismatch")
    if fmt_decimal(row_dem) != summary.get("farm_demand_hours_per_week"):
        errors.append("portfolio_farm_summary.farm_demand_hours_per_week mismatch")
    if fmt_decimal(row_auto) != summary.get("farm_automated_hours_per_week"):
        errors.append("portfolio_farm_summary.farm_automated_hours_per_week mismatch")
    if fmt_decimal(row_crew) != summary.get("farm_crew_hours_per_week"):
        errors.append("portfolio_farm_summary.farm_crew_hours_per_week mismatch")
    if fmt_decimal(row_unalloc) != summary.get("farm_unallocated_hours_per_week"):
        errors.append("portfolio_farm_summary.farm_unallocated_hours_per_week mismatch")

    for entry in site_matrix:
        sid = entry["site_id"]
        if sid in per_site_from_rows:
            d, a, c, u = per_site_from_rows[sid]
            if (
                entry.get("farm_demand_hours") != fmt_decimal(d)
                or entry.get("farm_automated_hours") != fmt_decimal(a)
                or entry.get("farm_crew_hours") != fmt_decimal(c)
                or entry.get("farm_unallocated_hours") != fmt_decimal(u)
            ):
                errors.append(f"site_farm_matrix[{sid}] farm sums disagree with farm_task_rows")

    # Regime totals must sum exactly to portfolio farm totals.
    reg_dem = Decimal("0")
    reg_auto = Decimal("0")
    reg_crew = Decimal("0")
    reg_units = 0
    for rid in AGRICULTURAL_REGIME_IDS:
        reg = regimes.get(rid)
        if not isinstance(reg, dict) or not isinstance(reg.get("workload"), dict):
            errors.append(f"missing regime_comparison[{rid!r}]")
            continue
        wl = reg["workload"]
        reg_dem += Decimal(str(wl["farm_demand_hours_per_week"]))
        reg_auto += Decimal(str(wl["farm_automated_hours_per_week"]))
        reg_crew += Decimal(str(wl["farm_crew_hours_per_week"]))
        reg_units += int(wl["farm_task_unit_count"])
    if reg_units != len(farm_rows):
        errors.append("regime farm_task_unit_count sum mismatch")
    if fmt_decimal(reg_dem) != summary.get("farm_demand_hours_per_week"):
        errors.append("regime farm demand sum mismatch")
    if fmt_decimal(reg_auto) != summary.get("farm_automated_hours_per_week"):
        errors.append("regime farm automated sum mismatch")
    if fmt_decimal(reg_crew) != summary.get("farm_crew_hours_per_week"):
        errors.append("regime farm crew sum mismatch")

    # Verify Florida seasonal weighted conservation.
    fl_reg = regimes.get(REGIME_FLORIDA_FIELD, {})
    fl_seas = fl_reg.get("seasonal_parcel_hours", {})
    if isinstance(fl_seas, dict) and all(
        k in fl_seas for k in ("baseline_hours_per_week", "wet_season_hours_per_week", "dry_season_hours_per_week")
    ):
        b = Decimal(str(fl_seas["baseline_hours_per_week"]))
        w = Decimal(str(fl_seas["wet_season_hours_per_week"]))
        d = Decimal(str(fl_seas["dry_season_hours_per_week"]))
        if (WET_SEASON_MONTH_COUNT * w + DRY_SEASON_MONTH_COUNT * d) / TOTAL_MONTH_COUNT != b:
            errors.append("Florida seasonal parcel hours do not conserve annual weighted baseline")
    else:
        errors.append("missing Florida seasonal_parcel_hours")

    # Verify deep-space-ship Ledger 2 & 4 zero local ISRU invariants.
    ds_reg = regimes.get(REGIME_DEEP_SPACE_CAPILLARY, {})
    l24 = ds_reg.get("ledger_2_and_4_coupling", {})
    if (
        l24.get("ledger_2_id") != "zero_local_isru_collection"
        or l24.get("ledger_4_id") != "microgravity_fluid_and_ventilation_separation"
        or l24.get("zero_local_isru") is not True
        or l24.get("local_water_l_per_hour") != "0"
        or l24.get("local_o2_kg_per_hour") != "0"
        or l24.get("local_regolith_kg_per_hour") != "0"
    ):
        errors.append("deep-space-ship zero_local_isru invariants violated")

    # Verify counterfactual boundary flags.
    cf_flags = cf_lift.get("boundary_flags", {})
    if (
        cf_flags.get("counterfactual_simulation_only") is not True
        or cf_flags.get("readiness") != "R0"
        or cf_flags.get("physical_operation_authorized") is not False
        or cf_flags.get("sterile_fluid_path") is not False
        or cf_flags.get("sustainability") != "not_assessed"
        or cf_flags.get("physical_flight_ready") is not False
        or cf_flags.get("habitability_assessed") is not False
        or cf_flags.get("gates_status") != "BG-001..015 UNRESOLVED"
    ):
        errors.append("counterfactual_cap_inc_farm_lift.boundary_flags violated")

    return errors


def emit_deep_space_cea_comparison(
    out_path: Path | str = DEFAULT_CEA_COMPARISON_OUT_PATH,
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V4_PATH,
    expected_scenario_sha256: str | None = None,
    task_assignments_path: Path | str = DEFAULT_TASK_ASSIGNMENTS_V4_PATH,
    expected_task_assignments_sha256: str | None = None,
    site_summary_path: Path | str = DEFAULT_SITE_SUMMARY_V4_PATH,
    expected_site_summary_sha256: str | None = None,
    counterfactual_path: Path | str = DEFAULT_COUNTERFACTUAL_V4_PATH,
    expected_counterfactual_sha256: str | None = None,
    solar_coupling_path: Path | str = DEFAULT_SOLAR_COUPLING_OUT_PATH,
    expected_solar_coupling_sha256: str | None = None,
    operations_contribution_path: Path | str = DEFAULT_OPERATIONS_V4_OUT_PATH,
    expected_operations_contribution_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    settlement_v2_contribution_path: Path | str = DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
    expected_settlement_v2_contribution_sha256: str | None = None,
    generated_by: str = GENERATED_BY_CEA_COMPARISON_DEFAULT,
) -> tuple[bytes, dict[str, Any]]:
    """Build, validate, and write canonical ``floridafarm-deep-space-cea-comparison/1`` JSON."""
    target = Path(out_path)
    check_safe_output_path(target)
    input_paths = [
        Path(scenario_path),
        Path(task_assignments_path),
        Path(site_summary_path),
        Path(counterfactual_path),
        Path(solar_coupling_path),
        Path(operations_contribution_path),
        Path(farm_tasks_path),
        Path(settlement_v2_contribution_path),
    ]
    resolved_inputs = {p.resolve() for p in input_paths}
    if target.resolve() in resolved_inputs:
        raise OperationsError("output path must be distinct from all input files")

    doc = build_deep_space_cea_comparison(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        task_assignments_path=task_assignments_path,
        expected_task_assignments_sha256=expected_task_assignments_sha256,
        site_summary_path=site_summary_path,
        expected_site_summary_sha256=expected_site_summary_sha256,
        counterfactual_path=counterfactual_path,
        expected_counterfactual_sha256=expected_counterfactual_sha256,
        solar_coupling_path=solar_coupling_path,
        expected_solar_coupling_sha256=expected_solar_coupling_sha256,
        operations_contribution_path=operations_contribution_path,
        expected_operations_contribution_sha256=expected_operations_contribution_sha256,
        farm_tasks_path=farm_tasks_path,
        expected_farm_tasks_sha256=expected_farm_tasks_sha256,
        settlement_v2_contribution_path=settlement_v2_contribution_path,
        expected_settlement_v2_contribution_sha256=expected_settlement_v2_contribution_sha256,
        generated_by=generated_by,
    )
    payload = canonical_json_bytes(doc)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    return payload, doc


__all__ = [
    "AGRICULTURAL_REGIME_IDS",
    "CEA_COMPARISON_SCHEMA",
    "COUNTERFACTUAL_SCENARIO_ORDER",
    "DEEP_SPACE_LEDGER_2_AND_4_REF",
    "DEEP_SPACE_SITE_ID",
    "DEFAULT_CEA_COMPARISON_OUT_PATH",
    "DEFAULT_COUNTERFACTUAL_V4_PATH",
    "DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH",
    "DEFAULT_SITE_SUMMARY_V4_PATH",
    "DEFAULT_TASK_ASSIGNMENTS_V4_PATH",
    "ENCLOSED_CEA_SCALE_TIERS",
    "ENCLOSED_CEA_SITES",
    "FLORIDA_SITE_ID",
    "GENERATED_BY_CEA_COMPARISON_DEFAULT",
    "PINNED_COUNTERFACTUAL_V4_BYTES",
    "PINNED_COUNTERFACTUAL_V4_SHA256",
    "PINNED_HUB_COMMIT_V4",
    "PINNED_HUB_COMMIT_V4_FULL",
    "PINNED_HUB_REPO",
    "PINNED_OPERATIONS_V4_BYTES",
    "PINNED_OPERATIONS_V4_SHA256",
    "PINNED_SETTLEMENT_V2_CONTRIBUTION_BYTES",
    "PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256",
    "PINNED_SITE_SUMMARY_V4_BYTES",
    "PINNED_SITE_SUMMARY_V4_SHA256",
    "PINNED_SOLAR_COUPLING_V4_BYTES",
    "PINNED_SOLAR_COUPLING_V4_SHA256",
    "PINNED_TASK_ASSIGNMENTS_V4_BYTES",
    "PINNED_TASK_ASSIGNMENTS_V4_SHA256",
    "REGIME_DEEP_SPACE_CAPILLARY",
    "REGIME_ENCLOSED_CEA",
    "REGIME_FLORIDA_FIELD",
    "REGIME_UNCREWED_NONE",
    "SITE_TO_REGIME",
    "UNCREWED_SITE_ID",
    "build_deep_space_cea_comparison",
    "emit_deep_space_cea_comparison",
    "validate_deep_space_cea_comparison",
]
