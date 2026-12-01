"""Synthetic settlement-003 farm operations task catalog and contribution emitter.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-003``. Emits two deterministic, canonical JSON
artifacts:

1. ``examples/settlement-003/farm-operations-tasks.json``
   (``synthetic-farm-operations-tasks/1``): Florida parcel operations task catalog
   for ``earth-surface-rural-florida`` with wet-season (Jun-Sep) and dry-season
   (Oct-May) weekly hour multipliers grounded in this repository's campus, storm,
   yard, and machinery fixtures.
2. ``examples/settlement-003/operations-contribution.json``
   (``operations-contribution/1``): Canonical ``settlement-003`` operations
   contribution covering the 9 rural Florida parcel tasks plus scale-tiered
   controlled-environment agriculture (CEA) tasks across the 6 crewed habitat
   sites (``earth-subsurface``, ``moon-subsurface``, ``mars-subsurface``,
   ``earth-underwater``, ``orbital-station``, ``sky-island``).

All quantities, weekly hours, seasonal factors, and cross-zone links are
synthetic and illustrative (``declared_assumption``). ``BG-001..015`` remain
UNRESOLVED, ``sustainability`` remains ``not_assessed``, and ``deep-space-ship``
remains ``exploratory_deferred``. No agronomic, food-security, food-safety,
storm-certification, sustainability, physical, construction, or habitation
readiness is claimed.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from .config import load_scenario as load_campus_config
from .model import zone_footprint_m2
from .settlement import (
    DEFAULT_CAMPUS_CONFIG_PATH,
    REPO_NAME,
    REPO_ROOT,
    ZONE_ID,
    check_safe_output_path,
)
from .settlement_operations import (
    CONTRIBUTION_SCHEMA,
    OperationsError,
    SCENARIO_ID,
    canonical_json_bytes,
    canonicalize_contribution,
    fmt_decimal,
    load_scenario,
    parse_nonneg_decimal_str,
    sha256_bytes,
    validate_contribution,
)

FARM_TASKS_SCHEMA = "synthetic-farm-operations-tasks/1"

PINNED_SCENARIO_V3_ID = SCENARIO_ID
PINNED_SCENARIO_V3_BYTES = 11221
PINNED_SCENARIO_V3_SHA256 = (
    "c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6"
)

PINNED_OPERATIONS_MODULE_BYTES = 43666
PINNED_OPERATIONS_MODULE_SHA256 = (
    "fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402"
)

FLORIDA_SITE_ID = "earth-surface-rural-florida"
CREWED_HABITAT_SITES: tuple[str, ...] = (
    "earth-subsurface",
    "earth-underwater",
    "mars-subsurface",
    "moon-subsurface",
    "orbital-station",
    "sky-island",
)

WET_SEASON_MONTHS: tuple[str, ...] = ("Jun", "Jul", "Aug", "Sep")
DRY_SEASON_MONTHS: tuple[str, ...] = (
    "Oct",
    "Nov",
    "Dec",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
)
WET_SEASON_MONTH_COUNT = Decimal(len(WET_SEASON_MONTHS))
DRY_SEASON_MONTH_COUNT = Decimal(len(DRY_SEASON_MONTHS))
TOTAL_MONTH_COUNT = Decimal(12)

DEFAULT_SCENARIO_V3_PATH = REPO_ROOT / "examples" / "settlement-003" / "scenario.json"
DEFAULT_FARM_TASKS_PATH = (
    REPO_ROOT / "examples" / "settlement-003" / "farm-operations-tasks.json"
)
DEFAULT_OPERATIONS_CONTRIBUTION_PATH = (
    REPO_ROOT / "examples" / "settlement-003" / "operations-contribution.json"
)
OPERATIONS_MODULE_PATH = (
    REPO_ROOT / "src" / "floridafarm" / "settlement_operations.py"
)

PARCEL_TASKS_SOURCE_REF = "examples/settlement-003/farm-operations-tasks.json"
CEA_PLANTING_SOURCE_REF = "examples/settlement-002/contribution.json"
CEA_IRRIGATION_SOURCE_REF = "config/florida-elevated-humid-storm.json"

GENERATED_BY_V3_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-settlement-003 "
    "--out examples/settlement-003/operations-contribution.json "
    "--tasks-out examples/settlement-003/farm-operations-tasks.json"
)

REFERENCE_PARCEL_CREW_HOURS_PER_WEEK = Decimal("80")

# Nine synthetic rural Florida parcel operations tasks. Each task's wet-season
# (Jun-Sep, 4 months) and dry-season (Oct-May, 8 months) factors satisfy
# (4 * wet_factor + 8 * dry_factor) / 12 == 1 so the annual month-weighted mean
# equals baseline_hours_per_week exactly.
PARCEL_TASK_SPECS: tuple[dict[str, Any], ...] = (
    {
        "slug": "parcel-palmetto-scrub-clearing",
        "title": "Florida parcel palmetto and scrub clearing",
        "category": "land_clearing",
        "required_skills": ("earthmoving_bulk",),
        "safety_class": "S2_human_in_loop",
        "expected_performer_classes": ("construction_equipment", "crew"),
        "baseline_hours_per_week": Decimal("4"),
        "wet_season_factor": Decimal("0.5"),
        "dry_season_factor": Decimal("1.25"),
        "seasonal_rationale": (
            "Concentrated in dry season (Oct-May) when sandy soil bears tracked "
            "loader/excavator clearing cleanly; throttled in wet season (Jun-Sep) "
            "to limit rutting and sediment runoff on saturated ground."
        ),
        "grounding_refs": (
            "config/machinery-schedule-example.json",
            "config/scenario.json",
        ),
    },
    {
        "slug": "parcel-fencing-post-holes",
        "title": "Florida parcel perimeter fencing and post-hole installation",
        "category": "perimeter_fencing",
        "required_skills": ("material_transport", "trenching"),
        "safety_class": "S2_human_in_loop",
        "expected_performer_classes": ("construction_equipment", "crew"),
        "baseline_hours_per_week": Decimal("4"),
        "wet_season_factor": Decimal("0.5"),
        "dry_season_factor": Decimal("1.25"),
        "seasonal_rationale": (
            "Primary fence-line post-hole work and post/wire staging occur in dry "
            "season (Oct-May) above the lowered seasonal water table; wet season "
            "(Jun-Sep) shifts to spot fence repair only."
        ),
        "grounding_refs": (
            "config/machinery-schedule-example.json",
            "config/yard-schedule-example.json",
        ),
    },
    {
        "slug": "parcel-irrigation-trenching",
        "title": "Florida parcel irrigation header and lateral trenching",
        "category": "irrigation_install",
        "required_skills": ("trenching",),
        "safety_class": "S2_human_in_loop",
        "expected_performer_classes": ("construction_equipment", "crew"),
        "baseline_hours_per_week": Decimal("3"),
        "wet_season_factor": Decimal("0.5"),
        "dry_season_factor": Decimal("1.25"),
        "seasonal_rationale": (
            "Trenching for header/lateral lines is scheduled mostly in dry season "
            "(Oct-May) to avoid high water-table seepage and trench-wall slumping "
            "during Jun-Sep convective rains."
        ),
        "grounding_refs": (
            "config/machinery-schedule-example.json",
            "docs/water-energy-model.md",
        ),
    },
    {
        "slug": "parcel-irrigation-line-maintenance",
        "title": "Florida parcel irrigation line flushing, emitter, and valve maintenance",
        "category": "irrigation_maintenance",
        "required_skills": ("irrigation_maintenance",),
        "safety_class": "S1_supervised_low_risk",
        "expected_performer_classes": ("humanoid", "crew"),
        "baseline_hours_per_week": Decimal("4"),
        "wet_season_factor": Decimal("0.75"),
        "dry_season_factor": Decimal("1.125"),
        "seasonal_rationale": (
            "Higher emitter, filter, and valve servicing load during dry-season "
            "(Oct-May) active irrigation runs; steady baseline flushing continues "
            "through wet season (Jun-Sep) to curb biofilm and sediment buildup."
        ),
        "grounding_refs": (
            "config/florida-elevated-humid-storm.json",
            "docs/water-energy-model.md",
        ),
    },
    {
        "slug": "parcel-raised-bed-shaping",
        "title": "Florida parcel raised-bed and drainage-swale grading",
        "category": "bed_preparation",
        "required_skills": ("grading",),
        "safety_class": "S1_supervised_low_risk",
        "expected_performer_classes": ("construction_equipment", "crew"),
        "baseline_hours_per_week": Decimal("4"),
        "wet_season_factor": Decimal("0.5"),
        "dry_season_factor": Decimal("1.25"),
        "seasonal_rationale": (
            "Raised-bed shaping and swale re-profiling peak in dry season "
            "(Oct-May) before winter fresh-market planting cycles; limited to "
            "washout touch-ups during Jun-Sep wet-season downpours."
        ),
        "grounding_refs": (
            "config/scenario.json",
            "config/yard-schedule-example.json",
        ),
    },
    {
        "slug": "parcel-planting-harvesting",
        "title": "Florida parcel and screenhouse planting, pruning, and harvesting",
        "category": "crop_production",
        "required_skills": ("planting_harvesting",),
        "safety_class": "S1_supervised_low_risk",
        "expected_performer_classes": ("humanoid", "crew"),
        "baseline_hours_per_week": Decimal("10"),
        "wet_season_factor": Decimal("0.8"),
        "dry_season_factor": Decimal("1.1"),
        "seasonal_rationale": (
            "Higher harvest and transplanting tempo in dry/cool season (Oct-May) "
            "aligned with Florida winter fresh-market demand; moderate humid-season "
            "(Jun-Sep) pruning, protected screenhouse care, and fast-turn crops."
        ),
        "grounding_refs": (
            "config/scenario.json",
            "docs/crop-system-matrix.md",
        ),
    },
    {
        "slug": "parcel-weekly-crop-scouting",
        "title": "Florida parcel weekly aerial and canopy crop scouting",
        "category": "crop_scouting",
        "required_skills": ("crop_scouting",),
        "safety_class": "S1_supervised_low_risk",
        "expected_performer_classes": ("drone", "crew"),
        "baseline_hours_per_week": Decimal("2"),
        "wet_season_factor": Decimal("1.25"),
        "dry_season_factor": Decimal("0.875"),
        "seasonal_rationale": (
            "Elevated weekly scouting cadence in wet season (Jun-Sep) for humid "
            "fungal/pest pressure, standing water, and citrus screenhouse mesh "
            "checks; steady lower-frequency sweeps during dry season (Oct-May)."
        ),
        "grounding_refs": (
            "docs/crop-system-matrix.md",
            "docs/resilience-and-automation.md",
        ),
    },
    {
        "slug": "parcel-retention-pond-ditch-maintenance",
        "title": "Florida parcel retention pond and drainage ditch maintenance",
        "category": "drainage_maintenance",
        "required_skills": ("earthmoving_bulk", "grading"),
        "safety_class": "S2_human_in_loop",
        "expected_performer_classes": ("construction_equipment", "crew"),
        "baseline_hours_per_week": Decimal("4"),
        "wet_season_factor": Decimal("1.5"),
        "dry_season_factor": Decimal("0.75"),
        "seasonal_rationale": (
            "Intensifies in wet season (Jun-Sep) to clear silted swales, outfall "
            "structures, and retention-pond berms during daily convective storms; "
            "dry season (Oct-May) performs routine slope and sediment upkeep."
        ),
        "grounding_refs": (
            "config/machinery-schedule-example.json",
            "docs/resilience-and-automation.md",
        ),
    },
    {
        "slug": "parcel-hurricane-prep-debris-clearance",
        "title": "Florida parcel hurricane prep, strap checks, and post-storm debris clearance",
        "category": "storm_preparedness",
        "required_skills": ("lifting_heavy", "material_transport"),
        "safety_class": "S2_human_in_loop",
        "expected_performer_classes": ("construction_equipment", "crew"),
        "baseline_hours_per_week": Decimal("4"),
        "wet_season_factor": Decimal("2"),
        "dry_season_factor": Decimal("0.5"),
        "seasonal_rationale": (
            "Doubles during Jun-Sep Atlantic hurricane/wet season for storm-mode "
            "tie-downs, screenhouse shutter/strap checks, ballast verification, "
            "and downed-limb/debris removal; low baseline drills and brush haulage "
            "in Oct-May dry season."
        ),
        "grounding_refs": (
            "config/scenario.json",
            "config/storm-sequence-example.json",
            "docs/resilience-and-automation.md",
        ),
    },
)

# Controlled-environment agriculture (CEA) operations tasks across the 6 crewed
# habitat sites, grouped into the same three indoor zone-scale tiers used in
# settlement-002 (4/4 indoor zones = 1.0x, 2/4 = 0.5x, 1/4 = 0.25x). Uncrewed
# satellite-platform and exploratory_deferred deep-space-ship receive zero tasks.
CEA_TASK_SPECS: tuple[dict[str, Any], ...] = (
    {
        "slug": "cea-full-planting-harvesting",
        "title": "Controlled-environment 4-zone farm seeding, pruning, and harvesting",
        "site_ids": ("earth-subsurface", "mars-subsurface", "moon-subsurface"),
        "required_skills": ("planting_harvesting",),
        "safety_class": "S1_supervised_low_risk",
        "hours_per_week": Decimal("12"),
        "source_ref": CEA_PLANTING_SOURCE_REF,
        "scale_tier": "full_4_zones_1.0x",
    },
    {
        "slug": "cea-full-irrigation-maintenance",
        "title": "Controlled-environment 4-zone farm nutrient and recirculation irrigation maintenance",
        "site_ids": ("earth-subsurface", "mars-subsurface", "moon-subsurface"),
        "required_skills": ("irrigation_maintenance",),
        "safety_class": "S2_human_in_loop",
        "hours_per_week": Decimal("6"),
        "source_ref": CEA_IRRIGATION_SOURCE_REF,
        "scale_tier": "full_4_zones_1.0x",
    },
    {
        "slug": "cea-compact-half-planting-harvesting",
        "title": "Compact 2-zone controlled-environment farm seeding, pruning, and harvesting",
        "site_ids": ("earth-underwater",),
        "required_skills": ("planting_harvesting",),
        "safety_class": "S1_supervised_low_risk",
        "hours_per_week": Decimal("6"),
        "source_ref": CEA_PLANTING_SOURCE_REF,
        "scale_tier": "compact_2_zones_0.5x",
    },
    {
        "slug": "cea-compact-half-irrigation-maintenance",
        "title": "Compact 2-zone controlled-environment farm irrigation-loop maintenance",
        "site_ids": ("earth-underwater",),
        "required_skills": ("irrigation_maintenance",),
        "safety_class": "S2_human_in_loop",
        "hours_per_week": Decimal("3"),
        "source_ref": CEA_IRRIGATION_SOURCE_REF,
        "scale_tier": "compact_2_zones_0.5x",
    },
    {
        "slug": "cea-compact-quarter-planting-harvesting",
        "title": "Compact 1-zone controlled-environment farm seeding, pruning, and harvesting",
        "site_ids": ("orbital-station", "sky-island"),
        "required_skills": ("planting_harvesting",),
        "safety_class": "S1_supervised_low_risk",
        "hours_per_week": Decimal("3"),
        "source_ref": CEA_PLANTING_SOURCE_REF,
        "scale_tier": "compact_1_zone_0.25x",
    },
    {
        "slug": "cea-compact-quarter-irrigation-maintenance",
        "title": "Compact 1-zone controlled-environment farm irrigation-loop maintenance",
        "site_ids": ("orbital-station", "sky-island"),
        "required_skills": ("irrigation_maintenance",),
        "safety_class": "S2_human_in_loop",
        "hours_per_week": Decimal("1.5"),
        "source_ref": CEA_IRRIGATION_SOURCE_REF,
        "scale_tier": "compact_1_zone_0.25x",
    },
)


def _is_safe_relpath(ref: Any) -> bool:
    if not isinstance(ref, str) or not ref or ref != ref.strip():
        return False
    if ref.startswith("/") or "\\" in ref or "\x00" in ref:
        return False
    return not any(part in ("", ".", "..") for part in ref.split("/"))


def _check_expected_sha(actual: str, expected: str | None, label: str) -> None:
    if expected is None:
        return
    if actual != expected.lower():
        raise OperationsError(
            f"{label} SHA-256 mismatch: expected {expected.lower()}, got {actual}"
        )


def build_farm_operations_tasks(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V3_PATH,
    expected_scenario_sha256: str | None = None,
    campus_config_path: Path | str = DEFAULT_CAMPUS_CONFIG_PATH,
    generated_by: str = GENERATED_BY_V3_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> dict[str, Any]:
    """Build the canonical ``synthetic-farm-operations-tasks/1`` parcel catalog."""
    scenario_file = Path(scenario_path)
    scenario, scenario_sha = load_scenario(scenario_file)
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "scenario")

    campus_cfg = load_campus_config(campus_config_path)
    climate = campus_cfg["climate"]
    campus = campus_cfg["campus"]

    parcel_tasks: list[dict[str, Any]] = []
    baseline_total = Decimal("0")
    wet_total = Decimal("0")
    dry_total = Decimal("0")
    weighted_total = Decimal("0")

    by_safety: dict[str, dict[str, Decimal]] = {}
    by_skill: dict[str, dict[str, Any]] = {}

    for spec in PARCEL_TASK_SPECS:
        baseline = spec["baseline_hours_per_week"]
        wet_factor = spec["wet_season_factor"]
        dry_factor = spec["dry_season_factor"]
        wet_hours = baseline * wet_factor
        dry_hours = baseline * dry_factor
        annual_weighted = (
            WET_SEASON_MONTH_COUNT * wet_hours + DRY_SEASON_MONTH_COUNT * dry_hours
        ) / TOTAL_MONTH_COUNT

        baseline_total += baseline
        wet_total += wet_hours
        dry_total += dry_hours
        weighted_total += annual_weighted

        safety = spec["safety_class"]
        if safety not in by_safety:
            by_safety[safety] = {
                "task_count": Decimal("0"),
                "baseline": Decimal("0"),
                "wet": Decimal("0"),
                "dry": Decimal("0"),
            }
        by_safety[safety]["task_count"] += Decimal("1")
        by_safety[safety]["baseline"] += baseline
        by_safety[safety]["wet"] += wet_hours
        by_safety[safety]["dry"] += dry_hours

        skills_sorted = sorted(spec["required_skills"])
        for skill in skills_sorted:
            if skill not in by_skill:
                by_skill[skill] = {
                    "task_count": 0,
                    "baseline": Decimal("0"),
                    "wet": Decimal("0"),
                    "dry": Decimal("0"),
                }
            by_skill[skill]["task_count"] += 1
            by_skill[skill]["baseline"] += baseline
            by_skill[skill]["wet"] += wet_hours
            by_skill[skill]["dry"] += dry_hours

        parcel_tasks.append(
            {
                "task_id": f"{REPO_NAME}:{spec['slug']}",
                "title": spec["title"],
                "category": spec["category"],
                "zone_id": ZONE_ID,
                "site_id": FLORIDA_SITE_ID,
                "required_skills": skills_sorted,
                "safety_class": safety,
                "expected_performer_classes": sorted(spec["expected_performer_classes"]),
                "baseline_hours_per_week": fmt_decimal(baseline),
                "wet_season_factor": fmt_decimal(wet_factor),
                "dry_season_factor": fmt_decimal(dry_factor),
                "wet_season_hours_per_week": fmt_decimal(wet_hours),
                "dry_season_hours_per_week": fmt_decimal(dry_hours),
                "annual_weighted_hours_per_week": fmt_decimal(annual_weighted),
                "seasonal_rationale": spec["seasonal_rationale"],
                "status": "declared_assumption",
                "grounding_refs": sorted(spec["grounding_refs"]),
            }
        )

    parcel_tasks.sort(key=lambda item: item["task_id"])

    summary_by_safety = {
        safety: {
            "task_count": int(vals["task_count"]),
            "baseline_hours_per_week": fmt_decimal(vals["baseline"]),
            "wet_season_hours_per_week": fmt_decimal(vals["wet"]),
            "dry_season_hours_per_week": fmt_decimal(vals["dry"]),
        }
        for safety, vals in sorted(by_safety.items())
    }
    summary_by_skill = {
        skill: {
            "task_count": vals["task_count"],
            "baseline_hours_per_week": fmt_decimal(vals["baseline"]),
            "wet_season_hours_per_week": fmt_decimal(vals["wet"]),
            "dry_season_hours_per_week": fmt_decimal(vals["dry"]),
        }
        for skill, vals in sorted(by_skill.items())
    }

    catalog: dict[str, Any] = {
        "schema": FARM_TASKS_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "site_id": FLORIDA_SITE_ID,
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "horizon": scenario["horizon"],
        "synthetic": True,
        "status": "declared_assumption",
        "agronomic_claim_allowed": False,
        "food_security_claim_allowed": False,
        "physical_operation_authorized": False,
        "sustainability": "not_assessed",
        "generated_by": generated_by,
        "disclaimer": (
            "AI-assisted personal hobby and learning Florida parcel operations task "
            "catalog for settlement-003 (earth-surface-rural-florida). All weekly "
            "hours and wet/dry seasonal factors are synthetic illustrative "
            "declared_assumption placeholders. BG-001..015 remain UNRESOLVED and "
            "sustainability remains not_assessed. No agronomic, food-security, "
            "food-safety, storm-certification, sustainability, or physical "
            "operation readiness is claimed."
        ),
        "climate_context": {
            "source_ref": "config/scenario.json",
            "location_placeholder": campus_cfg["scenario"]["location_placeholder"],
            "annual_rainfall_mm": climate["annual_rainfall_mm"],
            "design_hurricane_category_placeholder": climate[
                "design_hurricane_category_placeholder"
            ],
            "freeze_events_per_year": climate["freeze_events_per_year"],
            "humid_season_months": climate["humid_season_months"],
            "raised_floor_height_m": campus["raised_floor_height_m"],
            "indoor_grow_zone_footprint_m2": zone_footprint_m2(campus_cfg),
            "packhouse_area_m2": campus["packhouse_area_m2"],
            "screenhouse_area_m2": campus["screenhouse_area_m2"],
        },
        "seasons": {
            "wet_season": {
                "label": "Wet season (Jun-Sep)",
                "months": list(WET_SEASON_MONTHS),
                "month_count": int(WET_SEASON_MONTH_COUNT),
                "notes": (
                    "Humid subtropical convective rain and peak Atlantic hurricane "
                    "window: elevated drainage/retention-pond maintenance, hurricane "
                    "prep and debris clearance, and weekly pest/disease crop scouting; "
                    "reduced heavy earthworks and trenching on saturated soils."
                ),
            },
            "dry_season": {
                "label": "Dry season (Oct-May)",
                "months": list(DRY_SEASON_MONTHS),
                "month_count": int(DRY_SEASON_MONTH_COUNT),
                "notes": (
                    "Lower rainfall and water table: primary window for palmetto/scrub "
                    "clearing, perimeter fencing, irrigation trenching, raised-bed "
                    "shaping, and Florida winter fresh-market planting and harvesting."
                ),
            },
            "annual_weighted_formula": (
                "(4 * wet_season_hours_per_week + 8 * dry_season_hours_per_week) / 12"
            ),
        },
        "tasks": parcel_tasks,
        "summary": {
            "task_count": len(parcel_tasks),
            "baseline_hours_per_week_total": fmt_decimal(baseline_total),
            "wet_season_hours_per_week_total": fmt_decimal(wet_total),
            "dry_season_hours_per_week_total": fmt_decimal(dry_total),
            "annual_weighted_hours_per_week_total": fmt_decimal(weighted_total),
            "by_safety_class": summary_by_safety,
            "by_skill": summary_by_skill,
            "by_skill_note": (
                "Multi-skill tasks appear under each required skill bucket; do not "
                "sum across skills for total parcel hours (use the explicit total fields)."
            ),
            "reference_parcel_crew_hours_per_week": fmt_decimal(
                REFERENCE_PARCEL_CREW_HOURS_PER_WEEK
            ),
            "reference_parcel_crew_note": (
                "Baseline 80 h/wk terrestrial field-site crew capacity is declared by "
                "habitat-resource-sandbox alongside OCE construction equipment, "
                "follow-me drone, and humanoid robotics capabilities; "
                "rural-florida-agriculture declares no performer capabilities."
            ),
        },
        "cea_habitat_scaling_reference": {
            "source_ref": CEA_PLANTING_SOURCE_REF,
            "tiers": [
                {
                    "scale_tier": "full_4_zones_1.0x",
                    "site_ids": [
                        "earth-subsurface",
                        "mars-subsurface",
                        "moon-subsurface",
                    ],
                    "planting_harvesting_hours_per_week": "12",
                    "irrigation_maintenance_hours_per_week": "6",
                },
                {
                    "scale_tier": "compact_2_zones_0.5x",
                    "site_ids": ["earth-underwater"],
                    "planting_harvesting_hours_per_week": "6",
                    "irrigation_maintenance_hours_per_week": "3",
                },
                {
                    "scale_tier": "compact_1_zone_0.25x",
                    "site_ids": ["orbital-station", "sky-island"],
                    "planting_harvesting_hours_per_week": "3",
                    "irrigation_maintenance_hours_per_week": "1.5",
                },
            ],
            "uncrewed_or_deferred_sites": [
                "deep-space-ship",
                "satellite-platform",
            ],
        },
    }

    errors = validate_farm_operations_tasks(
        catalog, scenario, scenario_sha, repo_root=repo_root
    )
    if errors:
        raise OperationsError(
            "built invalid farm operations task catalog: " + "; ".join(errors)
        )
    return catalog


def validate_farm_operations_tasks(
    obj: Any,
    scenario: dict[str, Any],
    scenario_sha256: str,
    *,
    repo_root: Path | None = None,
) -> list[str]:
    """Validate a ``synthetic-farm-operations-tasks/1`` catalog against a scenario."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["farm operations tasks root must be a JSON object"]

    if obj.get("schema") != FARM_TASKS_SCHEMA:
        errors.append(f"schema must be {FARM_TASKS_SCHEMA!r}")
    if obj.get("scenario_id") != scenario["scenario_id"]:
        errors.append(f"scenario_id must match {scenario['scenario_id']!r}")
    if obj.get("scenario_sha256") != scenario_sha256:
        errors.append("scenario_sha256 mismatch")
    if obj.get("site_id") != FLORIDA_SITE_ID:
        errors.append(f"site_id must be {FLORIDA_SITE_ID!r}")
    if obj.get("repo") != REPO_NAME:
        errors.append(f"repo must be {REPO_NAME!r}")
    if obj.get("zone_id") != ZONE_ID:
        errors.append(f"zone_id must be {ZONE_ID!r}")
    if obj.get("horizon") != scenario["horizon"]:
        errors.append(f"horizon must be {scenario['horizon']!r}")
    if obj.get("synthetic") is not True:
        errors.append("synthetic must be true")
    if obj.get("agronomic_claim_allowed") is not False:
        errors.append("agronomic_claim_allowed must be false")
    if obj.get("food_security_claim_allowed") is not False:
        errors.append("food_security_claim_allowed must be false")
    if obj.get("physical_operation_authorized") is not False:
        errors.append("physical_operation_authorized must be false")
    if obj.get("sustainability") != "not_assessed":
        errors.append("sustainability must be 'not_assessed'")

    seasons = obj.get("seasons")
    if not isinstance(seasons, dict):
        errors.append("seasons must be an object")
    else:
        wet = seasons.get("wet_season", {})
        dry = seasons.get("dry_season", {})
        wet_months = wet.get("months")
        dry_months = dry.get("months")
        if wet_months != list(WET_SEASON_MONTHS):
            errors.append(f"wet_season.months must be {list(WET_SEASON_MONTHS)!r}")
        if dry_months != list(DRY_SEASON_MONTHS):
            errors.append(f"dry_season.months must be {list(DRY_SEASON_MONTHS)!r}")
        if wet.get("month_count") != 4 or dry.get("month_count") != 8:
            errors.append("wet/dry month_count must be 4 and 8")

    declared_skills = {s["skill_id"] for s in scenario["skills"]}
    declared_safety = set(scenario["safety_classes"])
    declared_performers = set(scenario["performer_classes"])
    declared_sites = {s["site_id"] for s in scenario["sites"]}
    if FLORIDA_SITE_ID not in declared_sites:
        errors.append(f"scenario missing site {FLORIDA_SITE_ID!r}")

    tasks = obj.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        errors.append("tasks must be a non-empty list")
        return errors

    seen_ids: set[str] = set()
    sum_base = Decimal("0")
    sum_wet = Decimal("0")
    sum_dry = Decimal("0")
    sum_weighted = Decimal("0")
    root_resolved = repo_root.resolve() if repo_root is not None else None

    for idx, task in enumerate(tasks):
        prefix = f"tasks[{idx}]"
        if not isinstance(task, dict):
            errors.append(f"{prefix} must be an object")
            continue
        tid = task.get("task_id")
        if not isinstance(tid, str) or not tid.startswith(f"{REPO_NAME}:"):
            errors.append(f"{prefix}.task_id must start with '{REPO_NAME}:'")
        elif tid in seen_ids:
            errors.append(f"duplicate task_id {tid!r}")
        else:
            seen_ids.add(tid)

        if task.get("site_id") != FLORIDA_SITE_ID:
            errors.append(f"{prefix}.site_id must be {FLORIDA_SITE_ID!r}")
        if task.get("zone_id") != ZONE_ID:
            errors.append(f"{prefix}.zone_id must be {ZONE_ID!r}")
        if task.get("safety_class") not in declared_safety:
            errors.append(f"{prefix}.safety_class not declared in scenario")
        skills = task.get("required_skills")
        if not isinstance(skills, list) or not skills or not all(s in declared_skills for s in skills):
            errors.append(f"{prefix}.required_skills must be non-empty declared skills")
        performers = task.get("expected_performer_classes")
        if (
            not isinstance(performers, list)
            or not performers
            or not all(p in declared_performers for p in performers)
        ):
            errors.append(f"{prefix}.expected_performer_classes must be declared performer classes")

        try:
            base_h = parse_nonneg_decimal_str(task.get("baseline_hours_per_week"))
            wet_f = parse_nonneg_decimal_str(task.get("wet_season_factor"))
            dry_f = parse_nonneg_decimal_str(task.get("dry_season_factor"))
            wet_h = parse_nonneg_decimal_str(task.get("wet_season_hours_per_week"))
            dry_h = parse_nonneg_decimal_str(task.get("dry_season_hours_per_week"))
            weighted_h = parse_nonneg_decimal_str(task.get("annual_weighted_hours_per_week"))
        except ValueError as exc:
            errors.append(f"{prefix}: {exc}")
            continue

        if wet_f <= 0 or dry_f <= 0:
            errors.append(f"{prefix}: seasonal factors must be strictly positive")
        if fmt_decimal(base_h * wet_f) != fmt_decimal(wet_h):
            errors.append(f"{prefix}: wet_season_hours_per_week mismatch")
        if fmt_decimal(base_h * dry_f) != fmt_decimal(dry_h):
            errors.append(f"{prefix}: dry_season_hours_per_week mismatch")
        expected_weighted = (
            WET_SEASON_MONTH_COUNT * wet_h + DRY_SEASON_MONTH_COUNT * dry_h
        ) / TOTAL_MONTH_COUNT
        if fmt_decimal(expected_weighted) != fmt_decimal(weighted_h):
            errors.append(f"{prefix}: annual_weighted_hours_per_week formula mismatch")
        if fmt_decimal(weighted_h) != fmt_decimal(base_h):
            errors.append(
                f"{prefix}: annual_weighted_hours_per_week must equal baseline_hours_per_week"
            )

        sum_base += base_h
        sum_wet += wet_h
        sum_dry += dry_h
        sum_weighted += weighted_h

        refs = task.get("grounding_refs")
        if not isinstance(refs, list) or not refs:
            errors.append(f"{prefix}.grounding_refs must be a non-empty list")
        else:
            for ref in refs:
                if not _is_safe_relpath(ref):
                    errors.append(f"{prefix}.grounding_refs invalid path: {ref!r}")
                elif root_resolved is not None:
                    candidate = root_resolved / ref
                    if not candidate.is_file():
                        errors.append(
                            f"{prefix}.grounding_refs missing file under repo_root: {ref!r}"
                        )
                    else:
                        try:
                            candidate.resolve().relative_to(root_resolved)
                        except ValueError:
                            errors.append(
                                f"{prefix}.grounding_refs escapes repo_root: {ref!r}"
                            )

    summary = obj.get("summary")
    if not isinstance(summary, dict):
        errors.append("summary must be an object")
    else:
        if summary.get("task_count") != len(tasks):
            errors.append("summary.task_count mismatch")
        if summary.get("baseline_hours_per_week_total") != fmt_decimal(sum_base):
            errors.append("summary.baseline_hours_per_week_total mismatch")
        if summary.get("wet_season_hours_per_week_total") != fmt_decimal(sum_wet):
            errors.append("summary.wet_season_hours_per_week_total mismatch")
        if summary.get("dry_season_hours_per_week_total") != fmt_decimal(sum_dry):
            errors.append("summary.dry_season_hours_per_week_total mismatch")
        if summary.get("annual_weighted_hours_per_week_total") != fmt_decimal(sum_weighted):
            errors.append("summary.annual_weighted_hours_per_week_total mismatch")

    return errors


def build_settlement_003_artifacts(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V3_PATH,
    expected_scenario_sha256: str | None = None,
    campus_config_path: Path | str = DEFAULT_CAMPUS_CONFIG_PATH,
    generated_by: str = GENERATED_BY_V3_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
    verify_contribution_refs: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build canonical ``operations-contribution/1`` and parcel task catalog objects."""
    scenario_file = Path(scenario_path)
    scenario, scenario_sha = load_scenario(scenario_file)
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "scenario")

    farm_tasks = build_farm_operations_tasks(
        scenario_path=scenario_file,
        expected_scenario_sha256=scenario_sha,
        campus_config_path=campus_config_path,
        generated_by=generated_by,
        repo_root=repo_root,
    )

    contribution_tasks: list[dict[str, Any]] = []
    for parcel_task in farm_tasks["tasks"]:
        contribution_tasks.append(
            {
                "task_id": parcel_task["task_id"],
                "title": parcel_task["title"],
                "zone_id": ZONE_ID,
                "site_ids": [FLORIDA_SITE_ID],
                "required_skills": list(parcel_task["required_skills"]),
                "safety_class": parcel_task["safety_class"],
                "hours_per_week": parcel_task["baseline_hours_per_week"],
                "status": "declared_assumption",
                "source_ref": PARCEL_TASKS_SOURCE_REF,
                "longevity_hallmarks": [],
            }
        )

    for cea_spec in CEA_TASK_SPECS:
        contribution_tasks.append(
            {
                "task_id": f"{REPO_NAME}:{cea_spec['slug']}",
                "title": cea_spec["title"],
                "zone_id": ZONE_ID,
                "site_ids": list(cea_spec["site_ids"]),
                "required_skills": list(cea_spec["required_skills"]),
                "safety_class": cea_spec["safety_class"],
                "hours_per_week": fmt_decimal(cea_spec["hours_per_week"]),
                "status": "declared_assumption",
                "source_ref": cea_spec["source_ref"],
                "longevity_hallmarks": [],
            }
        )

    contribution = canonicalize_contribution(
        {
            "schema": CONTRIBUTION_SCHEMA,
            "scenario_id": scenario["scenario_id"],
            "scenario_sha256": scenario_sha,
            "repo": REPO_NAME,
            "zone_id": ZONE_ID,
            "generated_by": generated_by,
            "disclaimer": (
                "AI-assisted personal hobby and learning operations contribution for "
                "rural-florida-agriculture (farm zone) under settlement-003. All "
                "rural Florida parcel task hours, seasonal wet/dry multipliers, and "
                "6-site controlled-environment agriculture (CEA) weekly task hours "
                "are synthetic and illustrative (declared_assumption). BG-001..015 "
                "remain UNRESOLVED, sustainability remains not_assessed, and "
                "deep-space-ship remains exploratory_deferred. No agronomic, "
                "food-security, food-safety, yield, nutritional, storm-certification, "
                "sustainability, physical, construction, or habitation readiness is "
                "claimed."
            ),
            "tasks": contribution_tasks,
            "capabilities": [],
            "longevity_links": [],
            "longevity_note": (
                "rural-florida-agriculture models synthetic rural Florida parcel "
                "operations and controlled-environment agriculture (CEA) crop "
                "workflows that support baseline fresh-produce nutrition rather than "
                "direct biological aging-hallmark interventions; longevity evidence, "
                "experimental models, and hallmark-targeted work live in the bio-lab, "
                "gene-editing-evidence, medical-research, neonatal-support-research, "
                "and training-center repositories. Plant trait-evidence references "
                "(docs/plant-trait-evidence-linkage.md) remain link-only and "
                "non-clinical."
            ),
            "gates": [
                (
                    "Owner review and approval of synthetic settlement-003 Florida "
                    "parcel task catalog and farm operations contribution pending "
                    "(AI-assisted personal hobby and learning prototype)."
                ),
                (
                    "BG-001..015 remain UNRESOLVED (human authority required; "
                    "constructionAuthorized=false, physical_operation_authorized=false)."
                ),
                (
                    "Sustainability remains not_assessed across all 9 settlement-003 "
                    "sites and farm fixtures."
                ),
                (
                    "Integrated deep-space-ship remains exploratory_deferred; "
                    "uncrewed satellite-platform hosts no farm module and receives "
                    "zero farm operations tasks."
                ),
                (
                    "All Florida parcel weekly hours, wet-season (Jun-Sep) and "
                    "dry-season (Oct-May) multipliers, and 6-site CEA task hours are "
                    "synthetic illustrative declared_assumption placeholders; no "
                    "agronomic, food-security, food-safety, storm-certification, or "
                    "sustainability readiness is claimed."
                ),
                (
                    "Plant trait evidence linkage (docs/plant-trait-evidence-linkage.md) "
                    "remains evidence-only with substitutes_for_environmental_control=false."
                ),
            ],
            "dependencies": [
                {
                    "on_repo": "habitat-resource-sandbox",
                    "reason": (
                        "Crew capacity pools (including 80 h/wk terrestrial field-site "
                        "crew on earth-surface-rural-florida and crewed habitat pools), "
                        "power, and water-loop utilities alignment."
                    ),
                },
                {
                    "on_repo": "open-construction-equipment",
                    "reason": (
                        "Construction equipment (CTL-01 / BF-001..008 concepts) for "
                        "earthmoving_bulk, grading, trenching, lifting_heavy, and "
                        "material_transport Florida parcel tasks plus fabrication-bay spares."
                    ),
                },
                {
                    "on_repo": "follow-me-drone-agent",
                    "reason": (
                        "Supervised S1 autonomous aerial crop_scouting flights over "
                        "the rural Florida parcel, citrus screenhouse, and drainage perimeter."
                    ),
                },
                {
                    "on_repo": "aerial-workload-study",
                    "reason": (
                        "Aerial crop-scouting workload budgeting and coverage-gap "
                        "auditing across wet and dry seasons."
                    ),
                },
                {
                    "on_repo": "humanoid-robotics",
                    "reason": (
                        "Supervised S1/S2 robotic assistance for parcel and "
                        "controlled-environment planting_harvesting and "
                        "irrigation_maintenance tasks."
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
                {
                    "on_repo": "uniStemCourseSimulators",
                    "reason": (
                        "Operator safety, storm-mode checklist, and controlled-environment "
                        "agriculture procedure training simulations."
                    ),
                },
            ],
        }
    )

    check_root = repo_root if verify_contribution_refs else None
    if errors := validate_contribution(
        contribution, scenario, scenario_sha, repo_root=check_root
    ):
        raise OperationsError(
            "built invalid settlement-003 operations contribution: " + "; ".join(errors)
        )
    return contribution, farm_tasks


def emit_settlement_003(
    out_path: Path | str = DEFAULT_OPERATIONS_CONTRIBUTION_PATH,
    *,
    tasks_out_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    scenario_path: Path | str = DEFAULT_SCENARIO_V3_PATH,
    expected_scenario_sha256: str | None = None,
    campus_config_path: Path | str = DEFAULT_CAMPUS_CONFIG_PATH,
    repo_root: Path | None = REPO_ROOT,
) -> tuple[bytes, bytes, dict[str, Any], dict[str, Any]]:
    """Build, validate, and write canonical settlement-003 farm JSON artifacts."""
    input_paths = [Path(scenario_path), Path(campus_config_path)]
    contrib_target = Path(out_path)
    tasks_target = Path(tasks_out_path)
    output_paths = [contrib_target, tasks_target]

    for target in output_paths:
        check_safe_output_path(target)

    resolved_inputs = {p.resolve() for p in input_paths}
    resolved_outputs = [p.resolve() for p in output_paths]
    if len(set(resolved_outputs)) != len(resolved_outputs):
        raise OperationsError("output files must have distinct paths")
    for out_resolved in resolved_outputs:
        if out_resolved in resolved_inputs:
            raise OperationsError("output path must be distinct from all input files")

    contribution, farm_tasks = build_settlement_003_artifacts(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        campus_config_path=campus_config_path,
        repo_root=repo_root,
        verify_contribution_refs=False,
    )

    tasks_bytes = canonical_json_bytes(farm_tasks)
    contrib_bytes = canonical_json_bytes(contribution)

    tasks_target.parent.mkdir(parents=True, exist_ok=True)
    tasks_target.write_bytes(tasks_bytes)

    contrib_target.parent.mkdir(parents=True, exist_ok=True)
    contrib_target.write_bytes(contrib_bytes)

    if repo_root is not None and (repo_root / PARCEL_TASKS_SOURCE_REF).exists():
        scenario, scenario_sha = load_scenario(Path(scenario_path))
        if errors := validate_contribution(
            contribution, scenario, scenario_sha, repo_root=repo_root
        ):
            raise OperationsError(
                "emitted settlement-003 contribution failed repo_root validation: "
                + "; ".join(errors)
            )

    return contrib_bytes, tasks_bytes, contribution, farm_tasks
