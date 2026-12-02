"""Synthetic settlement-003 rural Florida weekly operations calendar emitter.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-003`` (``earth-surface-rural-florida``).

Consumes the frozen Phase 3 hub allocation CSVs vendored from
``habitat-resource-sandbox`` (commit ``00508c63``):

- ``examples/settlement-003/allocation/task-assignments.csv``
- ``examples/settlement-003/allocation/site-summary.csv``

together with this repository's frozen Phase 2 parcel task catalog
(``examples/settlement-003/farm-operations-tasks.json``), dry-yard solar-surplus
schedule fixture (``config/yard-schedule-example.json``), and elevated rural
Florida humid/storm indoor simulator fixture
(``config/florida-elevated-humid-storm.json``) to emit the deterministic,
canonical Mon-Sat weekly operations calendar
``examples/settlement-003/weekly-operations-calendar.json``
(schema ``floridafarm-weekly-operations-calendar/1``).

All daily slot times, midday solar-surplus charging blocks, and wet/dry seasonal
variants are synthetic and illustrative (``declared_assumption``). ``BG-001..015``
remain UNRESOLVED and ``sustainability`` remains ``not_assessed``. No agronomic,
electrical, food-security, storm-certification, sustainability, or autonomous
field-equipment readiness is claimed.
"""

from __future__ import annotations

import csv
from decimal import Decimal
import io
from pathlib import Path
from typing import Any

from .farm_operations import (
    DEFAULT_FARM_TASKS_PATH,
    DEFAULT_SCENARIO_V3_PATH,
    DRY_SEASON_MONTH_COUNT,
    DRY_SEASON_MONTHS,
    FLORIDA_SITE_ID,
    PINNED_SCENARIO_V3_SHA256,
    TOTAL_MONTH_COUNT,
    WET_SEASON_MONTH_COUNT,
    WET_SEASON_MONTHS,
    validate_farm_operations_tasks,
)
from .indoor import load_indoor_scenario, simulate_day
from .settlement import (
    DEFAULT_INDOOR_CONFIG_PATH,
    DEFAULT_YARD_TASKS_PATH,
    REPO_NAME,
    REPO_ROOT,
    ZONE_ID,
    check_safe_output_path,
)
from .settlement_operations import (
    OperationsError,
    SCENARIO_ID,
    canonical_json,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    load_strict_json,
    parse_nonneg_decimal_str,
    sha256_bytes,
)

CALENDAR_SCHEMA = "floridafarm-weekly-operations-calendar/1"

PINNED_HUB_REPO = "habitat-resource-sandbox"
PINNED_HUB_COMMIT = "00508c63"
PINNED_HUB_COMMIT_FULL = "00508c633b061a24d91ae31a1419dea5dae83966"

PINNED_TASK_ASSIGNMENTS_BYTES = 58040
PINNED_TASK_ASSIGNMENTS_SHA256 = (
    "0e73d982f5144aea876083c8b609c3e941a16a8ce5a08a9a8041407f1d7d1d12"
)
PINNED_SITE_SUMMARY_BYTES = 1371
PINNED_SITE_SUMMARY_SHA256 = (
    "5d8506448738a1e22b480001dc7b0a85fac595ae87d881731caa9fc5fa060d74"
)
PINNED_FARM_TASKS_BYTES = 16226
PINNED_FARM_TASKS_SHA256 = (
    "3d9b6ab6e8be44a99de552fd6c87ce22aa9fc5c05b51da4e26e9010bb0c0075e"
)
PINNED_OPERATIONS_CONTRIBUTION_BYTES = 12580
PINNED_OPERATIONS_CONTRIBUTION_SHA256 = (
    "060cced164d3326b0cce23c1f724e732efbc2a6c3afd5b0e9a3483e629b92ff2"
)
PINNED_YARD_SCHEDULE_BYTES = 1684
PINNED_YARD_SCHEDULE_SHA256 = (
    "3b18d6f02ec45c535ce85f0fc7e872a9446ed20c96039746a1b19b2a357cf27e"
)
PINNED_INDOOR_STORM_BYTES = 5702
PINNED_INDOOR_STORM_SHA256 = (
    "f618d06f130c80cc2fb6ac6c2b030e44db43638f13c6240e56da19a1f73508ee"
)

DEFAULT_TASK_ASSIGNMENTS_PATH = (
    REPO_ROOT
    / "examples"
    / "settlement-003"
    / "allocation"
    / "task-assignments.csv"
)
DEFAULT_SITE_SUMMARY_PATH = (
    REPO_ROOT / "examples" / "settlement-003" / "allocation" / "site-summary.csv"
)
DEFAULT_CALENDAR_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-003" / "weekly-operations-calendar.json"
)

GENERATED_BY_CALENDAR_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-operations-calendar "
    "--out examples/settlement-003/weekly-operations-calendar.json"
)

OPERATING_DAYS: tuple[str, ...] = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
)
REST_DAY = "Sunday"

ACTIVE_PERFORMER_CLASSES: tuple[str, ...] = (
    "construction_equipment",
    "crew",
    "drone",
    "fabrication_bay",
    "humanoid",
    "software_agent",
)

ALL_MONTHS: tuple[str, ...] = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)

SEASON_IDS: tuple[str, ...] = ("baseline", "wet_season", "dry_season")

# Outdoor tasks exposed to Florida convective weather; in wet_season (Jun-Sep)
# all outdoor work is scheduled strictly in early-morning slots (<= 10:00, 600 min)
# ahead of midday charging and afternoon thunderstorms (15:00-19:00 outage window).
OUTDOOR_TASK_IDS: frozenset[str] = frozenset(
    {
        "follow-me-drone-agent:preflight-airframe-sensor-checks",
        "follow-me-drone-agent:surface-perimeter-spot-inspection",
        "rural-florida-agriculture:parcel-fencing-post-holes",
        "rural-florida-agriculture:parcel-hurricane-prep-debris-clearance",
        "rural-florida-agriculture:parcel-irrigation-line-maintenance",
        "rural-florida-agriculture:parcel-irrigation-trenching",
        "rural-florida-agriculture:parcel-palmetto-scrub-clearing",
        "rural-florida-agriculture:parcel-planting-harvesting",
        "rural-florida-agriculture:parcel-raised-bed-shaping",
        "rural-florida-agriculture:parcel-retention-pond-ditch-maintenance",
        "rural-florida-agriculture:parcel-weekly-crop-scouting",
    }
)

WET_SEASON_OUTDOOR_CUTOFF_MINUTE = 600  # 10:00 local, ahead of afternoon storms

# Daily midday solar-surplus charging blocks (Mon-Sat) aligned strictly with
# config/yard-schedule-example.json (600-750, 10:00-12:30 active window) and
# config/florida-elevated-humid-storm.json (540-840, 09:00-14:00 curtailed solar).
DAILY_CHARGING_SPECS: tuple[dict[str, Any], ...] = (
    {
        "slug": "ctl01-midday-solar-charge",
        "asset_label": "OCE-CTL-01 electric tracked loader (BF-001)",
        "performer_class": "construction_equipment",
        "capability_id": "open-construction-equipment:ctl01-construction-equipment",
        "charger_id": "yard-charger-1",
        "zone": "dry-yard-staging-pad-A",
        "start_minute": 600,
        "end_minute": 690,
        "power_kw": Decimal("8"),
        "grounding_ref": "config/yard-schedule-example.json#bf001-dry-yard-loader-staging",
    },
    {
        "slug": "drone-battery-midday-solar-charge",
        "asset_label": "Follow-me drone battery packs",
        "performer_class": "drone",
        "capability_id": "follow-me-drone-agent:drone-earth-surface-rural-florida",
        "charger_id": "yard-charger-3-drone-dock",
        "zone": "dry-yard-drone-pad",
        "start_minute": 690,
        "end_minute": 750,
        "power_kw": Decimal("1"),
        "grounding_ref": "config/yard-schedule-example.json (active solar-surplus window 600-750)",
    },
)

# Deterministic Mon-Sat slot plans keyed by (season_id, task_id) -> tuple of
# (day, start_minute, end_minute). Every plan is validated against the parsed
# CSV + farm-operations-tasks.json seasonal demand_hours so no slot total can
# ever drift from the authoritative upstream demand.
_SEASONAL_SLOT_PLANS: dict[str, dict[str, tuple[tuple[str, int, int], ...]]] = {
    "baseline": {
        # --- construction_equipment (23 h/wk; charging 600-690 Mon-Sat) ---
        "rural-florida-agriculture:parcel-palmetto-scrub-clearing": (
            ("Monday", 420, 600),
            ("Monday", 690, 750),
        ),
        "rural-florida-agriculture:parcel-fencing-post-holes": (
            ("Tuesday", 420, 600),
            ("Tuesday", 690, 750),
        ),
        "rural-florida-agriculture:parcel-irrigation-trenching": (
            ("Wednesday", 420, 600),
        ),
        "rural-florida-agriculture:parcel-raised-bed-shaping": (
            ("Thursday", 420, 600),
            ("Thursday", 690, 750),
        ),
        "rural-florida-agriculture:parcel-retention-pond-ditch-maintenance": (
            ("Friday", 420, 600),
            ("Friday", 690, 750),
        ),
        "rural-florida-agriculture:parcel-hurricane-prep-debris-clearance": (
            ("Saturday", 420, 600),
            ("Saturday", 690, 750),
        ),
        # --- drone (5 h/wk; charging 690-750 Mon-Sat) ---
        "rural-florida-agriculture:parcel-weekly-crop-scouting": (
            ("Monday", 420, 480),
            ("Wednesday", 420, 450),
            ("Friday", 420, 450),
        ),
        "follow-me-drone-agent:surface-perimeter-spot-inspection": (
            ("Tuesday", 420, 480),
            ("Thursday", 420, 480),
            ("Saturday", 420, 480),
        ),
        # --- crew outdoor (17.5 h/wk) ---
        "follow-me-drone-agent:preflight-airframe-sensor-checks": (
            ("Monday", 375, 420),
            ("Tuesday", 390, 420),
            ("Wednesday", 390, 420),
            ("Thursday", 390, 420),
            ("Friday", 390, 420),
            ("Saturday", 375, 420),
        ),
        "rural-florida-agriculture:parcel-planting-harvesting": (
            ("Monday", 450, 570),
            ("Tuesday", 450, 570),
            ("Wednesday", 450, 540),
            ("Thursday", 450, 540),
            ("Friday", 450, 540),
            ("Saturday", 450, 540),
        ),
        "rural-florida-agriculture:parcel-irrigation-line-maintenance": (
            ("Monday", 570, 630),
            ("Wednesday", 570, 630),
            ("Friday", 570, 630),
            ("Saturday", 570, 630),
        ),
    },
    "wet_season": {
        # --- construction_equipment (21.5 h/wk; ALL 06:00-10:00 pre-storm) ---
        "rural-florida-agriculture:parcel-palmetto-scrub-clearing": (
            ("Monday", 360, 480),
        ),
        "rural-florida-agriculture:parcel-fencing-post-holes": (
            ("Tuesday", 360, 480),
        ),
        "rural-florida-agriculture:parcel-irrigation-trenching": (
            ("Wednesday", 360, 450),
        ),
        "rural-florida-agriculture:parcel-raised-bed-shaping": (
            ("Thursday", 360, 480),
        ),
        "rural-florida-agriculture:parcel-retention-pond-ditch-maintenance": (
            ("Tuesday", 480, 570),
            ("Thursday", 480, 570),
            ("Friday", 360, 540),
        ),
        "rural-florida-agriculture:parcel-hurricane-prep-debris-clearance": (
            ("Monday", 480, 570),
            ("Wednesday", 450, 570),
            ("Friday", 540, 570),
            ("Saturday", 360, 600),
        ),
        # --- drone (5.5 h/wk; earlier 06:45 pre-storm launch) ---
        "rural-florida-agriculture:parcel-weekly-crop-scouting": (
            ("Monday", 405, 465),
            ("Wednesday", 405, 450),
            ("Friday", 405, 450),
        ),
        "follow-me-drone-agent:surface-perimeter-spot-inspection": (
            ("Tuesday", 405, 465),
            ("Thursday", 405, 465),
            ("Saturday", 405, 465),
        ),
        # --- crew outdoor (14.5 h/wk; ALL finish <= 09:30 pre-storm) ---
        "follow-me-drone-agent:preflight-airframe-sensor-checks": (
            ("Monday", 360, 405),
            ("Tuesday", 375, 405),
            ("Wednesday", 375, 405),
            ("Thursday", 375, 405),
            ("Friday", 375, 405),
            ("Saturday", 360, 405),
        ),
        "rural-florida-agriculture:parcel-planting-harvesting": (
            ("Monday", 420, 510),
            ("Tuesday", 420, 510),
            ("Wednesday", 420, 510),
            ("Thursday", 420, 495),
            ("Friday", 420, 495),
            ("Saturday", 420, 480),
        ),
        "rural-florida-agriculture:parcel-irrigation-line-maintenance": (
            ("Monday", 525, 570),
            ("Wednesday", 525, 570),
            ("Friday", 510, 555),
            ("Saturday", 510, 555),
        ),
    },
    "dry_season": {
        # --- construction_equipment (23.75 h/wk; expanded dry-season blocks) ---
        "rural-florida-agriculture:parcel-palmetto-scrub-clearing": (
            ("Monday", 420, 600),
            ("Monday", 690, 810),
        ),
        "rural-florida-agriculture:parcel-fencing-post-holes": (
            ("Tuesday", 420, 600),
            ("Tuesday", 690, 810),
        ),
        "rural-florida-agriculture:parcel-irrigation-trenching": (
            ("Wednesday", 420, 600),
            ("Wednesday", 690, 735),
        ),
        "rural-florida-agriculture:parcel-raised-bed-shaping": (
            ("Thursday", 420, 600),
            ("Thursday", 690, 810),
        ),
        "rural-florida-agriculture:parcel-retention-pond-ditch-maintenance": (
            ("Friday", 420, 600),
        ),
        "rural-florida-agriculture:parcel-hurricane-prep-debris-clearance": (
            ("Saturday", 420, 540),
        ),
        # --- drone (4.75 h/wk) ---
        "rural-florida-agriculture:parcel-weekly-crop-scouting": (
            ("Monday", 420, 465),
            ("Wednesday", 420, 450),
            ("Friday", 420, 450),
        ),
        "follow-me-drone-agent:surface-perimeter-spot-inspection": (
            ("Tuesday", 420, 480),
            ("Thursday", 420, 480),
            ("Saturday", 420, 480),
        ),
        # --- crew outdoor (19 h/wk) ---
        "follow-me-drone-agent:preflight-airframe-sensor-checks": (
            ("Monday", 375, 420),
            ("Tuesday", 390, 420),
            ("Wednesday", 390, 420),
            ("Thursday", 390, 420),
            ("Friday", 390, 420),
            ("Saturday", 375, 420),
        ),
        "rural-florida-agriculture:parcel-planting-harvesting": (
            ("Monday", 450, 570),
            ("Tuesday", 450, 570),
            ("Wednesday", 450, 570),
            ("Thursday", 450, 570),
            ("Friday", 450, 540),
            ("Saturday", 450, 540),
        ),
        "rural-florida-agriculture:parcel-irrigation-line-maintenance": (
            ("Monday", 585, 660),
            ("Wednesday", 585, 660),
            ("Friday", 570, 630),
            ("Saturday", 570, 630),
        ),
    },
}

# Constant indoor/sheltered elevated-campus tasks shared across all 3 seasons
# (39.25 h/wk total; every slot finishes <= 15:00 ahead of the 15:00-19:00
# synthetic storm grid outage window).
_CONSTANT_INDOOR_SLOT_PLAN: dict[str, tuple[tuple[str, int, int], ...]] = {
    # --- crew indoor governance, evidence adjudication, and STEM training (10.5 h/wk) ---
    "aerial-workload-study:human-coverage-gap-exception-review": (
        ("Monday", 780, 840),
    ),
    "base-editing-evidence:human-evidence-adjudication-signoff": (
        ("Tuesday", 780, 870),
    ),
    "regen-workbench:evidence-desk-curation-governance": (
        ("Wednesday", 780, 900),
    ),
    "uniStemCourseSimulators:crew-stem-habitat-operations-training": (
        ("Thursday", 780, 900),
        ("Friday", 780, 900),
    ),
    "uniStemCourseSimulators:geroscience-curriculum-evidence-training": (
        ("Saturday", 780, 900),
    ),
    # --- fabrication_bay indoor workshop (11.25 h/wk) ---
    "follow-me-drone-agent:battery-and-propeller-maintenance": (
        ("Monday", 780, 870),
        ("Thursday", 780, 870),
    ),
    "humanoid-robotics:actuator-seal-maintenance": (
        ("Tuesday", 780, 870),
        ("Friday", 690, 780),
    ),
    "open-construction-equipment:ctl01-fleet-preventive-maintenance": (
        ("Wednesday", 750, 870),
        ("Friday", 780, 870),
        ("Saturday", 765, 870),
    ),
    # --- humanoid indoor bay / detached-implement checks (6 h/wk) ---
    "open-construction-equipment:ctl01-implement-coupler-inspection": (
        ("Monday", 510, 570),
        ("Thursday", 510, 570),
        ("Saturday", 540, 570),
    ),
    "open-construction-equipment:fabrication-bay-tooling-maintenance": (
        ("Tuesday", 510, 600),
        ("Wednesday", 510, 570),
        ("Friday", 510, 570),
    ),
    # --- software_agent automated evidence & dispatch audits (11.5 h/wk) ---
    "aerial-workload-study:automated-coverage-gap-dispatch-audit": (
        ("Monday", 480, 540),
        ("Wednesday", 480, 540),
        ("Friday", 480, 540),
        ("Saturday", 510, 540),
    ),
    "uniStemCourseSimulators:catalog-and-lab-validator-checks": (
        ("Tuesday", 480, 540),
        ("Thursday", 480, 540),
    ),
    "base-editing-evidence:automated-variant-offtarget-audit": (
        ("Tuesday", 570, 630),
        ("Thursday", 570, 630),
    ),
    "base-editing-evidence:crop-trait-evidence-boundary-audit": (
        ("Wednesday", 570, 630),
    ),
    "regen-workbench:desk-sha256-pin-verification": (
        ("Monday", 570, 630),
        ("Friday", 570, 630),
        ("Saturday", 570, 630),
    ),
}

_SEASON_METADATA: dict[str, dict[str, Any]] = {
    "baseline": {
        "label": "Baseline annual-weighted (site-summary.csv reference)",
        "months": list(ALL_MONTHS),
        "month_count": 12,
        "scheduling_policy": (
            "Annual-weighted baseline matching site-summary.csv exactly (84.75 h/wk: "
            "39 h/wk parcel + 45.75 h/wk cross-repo support/research/training; 56.75 h/wk "
            "automated + 28 h/wk crew). Schedules CTL-01 morning/midday blocks around the "
            "10:00-11:30 solar-surplus charging window and follow-me drone flights in calm "
            "early morning ahead of the 11:30-12:30 battery recharge block."
        ),
    },
    "wet_season": {
        "label": "Wet season (Jun-Sep)",
        "months": list(WET_SEASON_MONTHS),
        "month_count": int(WET_SEASON_MONTH_COUNT),
        "scheduling_policy": (
            "Applies exact Jun-Sep wet-season multipliers from farm-operations-tasks.json "
            "to the 9 parcel tasks (39 -> 35 h/wk parcel; 80.75 h/wk total), doubling "
            "hurricane prep/debris clearance (4 -> 8 h/wk), raising pond/ditch maintenance "
            "(4 -> 6 h/wk) and crop scouting (2 -> 2.5 h/wk), and throttling saturated-soil "
            "clearing/fencing/trenching/bed-shaping by 0.5x. All outdoor field slots "
            "(construction_equipment, drone, and outdoor crew tasks) run strictly in early "
            "morning (06:00-10:00) ahead of midday solar charging (10:00-12:30) and "
            "afternoon Florida convective thunderstorms (15:00-19:00 outage window)."
        ),
    },
    "dry_season": {
        "label": "Dry season (Oct-May)",
        "months": list(DRY_SEASON_MONTHS),
        "month_count": int(DRY_SEASON_MONTH_COUNT),
        "scheduling_policy": (
            "Applies exact Oct-May dry-season multipliers from farm-operations-tasks.json "
            "to the 9 parcel tasks (39 -> 41 h/wk parcel; 86.75 h/wk total), expanding "
            "clearing, perimeter fencing, irrigation trenching, raised-bed shaping (1.25x), "
            "irrigation servicing (1.125x), and winter fresh-market planting/harvesting "
            "(1.1x) while keeping CTL-01 (23.75 h/wk) within its 24 h/wk pool capacity "
            "and preserving daily 10:00-12:30 midday solar-surplus charging blocks."
        ),
    },
}


def _fmt_hhmm(minute: int) -> str:
    if not isinstance(minute, int) or isinstance(minute, bool) or not 0 <= minute <= 1440:
        raise OperationsError(f"invalid minute of day: {minute!r}")
    return f"{minute // 60:02d}:{minute % 60:02d}"


def _minutes_to_hours(start_minute: int, end_minute: int) -> Decimal:
    if end_minute <= start_minute:
        raise OperationsError(
            f"slot end_minute ({end_minute}) must exceed start_minute ({start_minute})"
        )
    return Decimal(end_minute - start_minute) / Decimal(60)


def _check_expected_sha(actual: str, expected: str | None, label: str) -> None:
    if expected is None:
        return
    if actual != expected.lower():
        raise OperationsError(
            f"{label} SHA-256 mismatch: expected {expected.lower()}, got {actual}"
        )


def _repo_relpath(path: Path) -> str:
    resolved = path.resolve()
    root = REPO_ROOT.resolve()
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_single_assigned_capability(raw: str, expected_hours: Decimal, task_id: str) -> str:
    entries = [part.strip() for part in raw.split(";") if part.strip()]
    if len(entries) != 1 or "=" not in entries[0]:
        raise OperationsError(
            f"task {task_id!r} expected single assigned capability entry, got {raw!r}"
        )
    cap_id, hours_str = entries[0].split("=", 1)
    cap_id = cap_id.strip()
    if not cap_id:
        raise OperationsError(f"task {task_id!r} has empty capability_id in {raw!r}")
    cap_hours = parse_nonneg_decimal_str(hours_str.strip())
    if cap_hours != expected_hours:
        raise OperationsError(
            f"task {task_id!r} capability hours ({fmt_decimal(cap_hours)}) != "
            f"demand_hours ({fmt_decimal(expected_hours)})"
        )
    return cap_id


def _load_site_summary_row(
    site_summary_path: Path, expected_sha256: str | None = None
) -> tuple[dict[str, str], bytes, str]:
    raw = site_summary_path.read_bytes()
    digest = sha256_bytes(raw)
    _check_expected_sha(digest, expected_sha256, "site-summary.csv")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))
    matches = [row for row in reader if row.get("site_id") == FLORIDA_SITE_ID]
    if len(matches) != 1:
        raise OperationsError(
            f"{site_summary_path}: expected 1 row for {FLORIDA_SITE_ID!r}, found {len(matches)}"
        )
    return matches[0], raw, digest


def _load_florida_task_assignments(
    task_assignments_path: Path, expected_sha256: str | None = None
) -> tuple[list[dict[str, Any]], bytes, str]:
    raw = task_assignments_path.read_bytes()
    digest = sha256_bytes(raw)
    _check_expected_sha(digest, expected_sha256, "task-assignments.csv")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))

    tasks: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for row in reader:
        if row.get("site_id") != FLORIDA_SITE_ID:
            continue
        task_id = (row.get("task_id") or "").strip()
        if not task_id or task_id in seen_ids:
            raise OperationsError(f"invalid or duplicate task_id {task_id!r} in {task_assignments_path}")
        seen_ids.add(task_id)

        demand = parse_nonneg_decimal_str(row.get("demand_hours"))
        automated = parse_nonneg_decimal_str(row.get("automated_hours"))
        crew = parse_nonneg_decimal_str(row.get("crew_hours"))
        unallocated = parse_nonneg_decimal_str(row.get("unallocated_hours"))
        if automated + crew + unallocated != demand:
            raise OperationsError(
                f"task {task_id!r}: automated + crew + unallocated != demand_hours"
            )
        if unallocated != Decimal("0"):
            raise OperationsError(
                f"task {task_id!r}: expected 0 unallocated_hours, got {fmt_decimal(unallocated)}"
            )

        classes = [
            c.strip()
            for c in (row.get("assigned_performer_classes") or "").split(";")
            if c.strip()
        ]
        if len(classes) != 1 or classes[0] not in ACTIVE_PERFORMER_CLASSES:
            raise OperationsError(
                f"task {task_id!r}: unexpected assigned_performer_classes {row.get('assigned_performer_classes')!r}"
            )
        performer_class = classes[0]
        if performer_class == "crew" and (crew != demand or automated != Decimal("0")):
            raise OperationsError(f"task {task_id!r}: crew performer class mismatch")
        if performer_class != "crew" and (automated != demand or crew != Decimal("0")):
            raise OperationsError(f"task {task_id!r}: automated performer class mismatch")

        capability_id = _parse_single_assigned_capability(
            row.get("assigned_capabilities") or "", demand, task_id
        )
        skills = sorted(
            s.strip() for s in (row.get("required_skills") or "").split(";") if s.strip()
        )
        if not skills:
            raise OperationsError(f"task {task_id!r}: missing required_skills")

        tasks.append(
            {
                "task_id": task_id,
                "repo": (row.get("repo") or "").strip(),
                "zone_id": (row.get("zone_id") or "").strip(),
                "safety_class": (row.get("safety_class") or "").strip(),
                "required_skills": skills,
                "demand_hours": demand,
                "automated_hours": automated,
                "crew_hours": crew,
                "unallocated_hours": unallocated,
                "performer_class": performer_class,
                "capability_id": capability_id,
            }
        )

    if not tasks:
        raise OperationsError(
            f"{task_assignments_path}: no rows found for {FLORIDA_SITE_ID!r}"
        )
    tasks.sort(key=lambda t: t["task_id"])
    return tasks, raw, digest


def _verify_tasks_match_site_summary(
    tasks: list[dict[str, Any]], site_row: dict[str, str]
) -> None:
    if int(site_row["task_unit_count"]) != len(tasks):
        raise OperationsError(
            f"site-summary.csv task_unit_count ({site_row['task_unit_count']}) != "
            f"filtered task-assignments count ({len(tasks)})"
        )
    total_demand = sum((t["demand_hours"] for t in tasks), Decimal("0"))
    total_auto = sum((t["automated_hours"] for t in tasks), Decimal("0"))
    total_crew = sum((t["crew_hours"] for t in tasks), Decimal("0"))
    total_unalloc = sum((t["unallocated_hours"] for t in tasks), Decimal("0"))

    checks = (
        ("total_demand_hours", total_demand),
        ("automated_hours", total_auto),
        ("crew_hours", total_crew),
        ("unallocated_hours", total_unalloc),
    )
    for col, actual in checks:
        expected = parse_nonneg_decimal_str(site_row[col])
        if actual != expected:
            raise OperationsError(
                f"site-summary.csv {col} ({fmt_decimal(expected)}) != "
                f"task-assignments sum ({fmt_decimal(actual)})"
            )

    class_col_map = {
        "crew": "crew_class_hours",
        "humanoid": "humanoid_hours",
        "drone": "drone_hours",
        "construction_equipment": "construction_equipment_hours",
        "fabrication_bay": "fabrication_bay_hours",
        "software_agent": "software_agent_hours",
    }
    for pclass, col in class_col_map.items():
        actual = sum(
            (t["demand_hours"] for t in tasks if t["performer_class"] == pclass),
            Decimal("0"),
        )
        expected = parse_nonneg_decimal_str(site_row[col])
        if actual != expected:
            raise OperationsError(
                f"site-summary.csv {col} ({fmt_decimal(expected)}) != "
                f"task-assignments sum for {pclass} ({fmt_decimal(actual)})"
            )


def _build_solar_surplus_alignment(
    yard_tasks_path: Path,
    expected_yard_tasks_sha256: str | None,
    indoor_config_path: Path,
    expected_indoor_config_sha256: str | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    yard_doc, yard_raw = load_strict_json(yard_tasks_path)
    yard_sha = sha256_bytes(yard_raw)
    _check_expected_sha(yard_sha, expected_yard_tasks_sha256, "yard-schedule fixture")
    if not isinstance(yard_doc, dict) or not isinstance(yard_doc.get("tasks"), list):
        raise OperationsError(f"invalid yard-schedule fixture: {yard_tasks_path}")

    indoor_raw = indoor_config_path.read_bytes()
    indoor_sha = sha256_bytes(indoor_raw)
    _check_expected_sha(indoor_sha, expected_indoor_config_sha256, "indoor-storm fixture")
    indoor_cfg = load_indoor_scenario(indoor_config_path)
    sim = simulate_day(indoor_cfg)

    curtailed_intervals: list[dict[str, Any]] = []
    outage_intervals: list[dict[str, Any]] = []
    curtailed_by_index: dict[int, Decimal] = {}
    for idx, interval in enumerate(sim["intervals"]):
        curtailed = Decimal(str(interval["solar_curtailed_kwh"]))
        if curtailed > 0:
            curtailed_by_index[idx] = curtailed
            curtailed_intervals.append(
                {
                    "interval_index": idx,
                    "start_minute": int(interval["start_minute"]),
                    "end_minute": int(interval["end_minute"]),
                    "start_hhmm": _fmt_hhmm(int(interval["start_minute"])),
                    "end_hhmm": _fmt_hhmm(int(interval["end_minute"])),
                    "curtailed_solar_kwh": fmt_decimal(curtailed),
                    "grid_available": bool(interval["grid_available"]),
                }
            )
        if not interval["grid_available"]:
            outage_intervals.append(interval)

    if not curtailed_intervals:
        raise OperationsError(
            f"{indoor_config_path}: simulated day has no curtailed solar surplus intervals"
        )
    if not outage_intervals:
        raise OperationsError(
            f"{indoor_config_path}: simulated day has no storm grid-outage intervals"
        )

    curtailed_start = min(iv["start_minute"] for iv in curtailed_intervals)
    curtailed_end = max(iv["end_minute"] for iv in curtailed_intervals)
    daily_curtailed_total = sum(curtailed_by_index.values(), Decimal("0"))

    outage_start = min(int(iv["start_minute"]) for iv in outage_intervals)
    outage_end = max(int(iv["end_minute"]) for iv in outage_intervals)

    # Evaluate each task in config/yard-schedule-example.json against curtailed intervals.
    ref_tasks: list[dict[str, Any]] = []
    active_starts: list[int] = []
    active_ends: list[int] = []
    for item in yard_doc["tasks"]:
        s = int(item["start_minute"])
        e = int(item["end_minute"])
        p_kw = Decimal(str(item["power_kw"]))
        dur_h = _minutes_to_hours(s, e)
        e_kwh = p_kw * dur_h
        served = s >= curtailed_start and e <= curtailed_end
        if served:
            active_starts.append(s)
            active_ends.append(e)
        ref_tasks.append(
            {
                "task_id": item["task_id"],
                "component_id": item.get("component_id"),
                "role_class": item["role_class"],
                "charger_id": item.get("charger_id"),
                "zone": item.get("zone"),
                "start_minute": s,
                "end_minute": e,
                "start_hhmm": _fmt_hhmm(s),
                "end_hhmm": _fmt_hhmm(e),
                "duration_hours": fmt_decimal(dur_h),
                "power_kw": fmt_decimal(p_kw),
                "energy_kwh": fmt_decimal(e_kwh),
                "curtailed_solar_served": served,
            }
        )

    if not active_starts:
        raise OperationsError(
            f"{yard_tasks_path}: no tasks fall within simulated curtailed solar window "
            f"[{curtailed_start}, {curtailed_end}]"
        )
    yard_active_start = min(active_starts)
    yard_active_end = max(active_ends)

    # Build and verify daily charging blocks against both windows and per-interval kWh budgets.
    interval_draw_kwh: dict[int, Decimal] = {idx: Decimal("0") for idx in curtailed_by_index}
    daily_template: list[dict[str, Any]] = []
    daily_charge_hours = Decimal("0")
    daily_charge_kwh = Decimal("0")
    for spec in DAILY_CHARGING_SPECS:
        s = int(spec["start_minute"])
        e = int(spec["end_minute"])
        dur_h = _minutes_to_hours(s, e)
        p_kw = spec["power_kw"]
        e_kwh = p_kw * dur_h
        if not (yard_active_start <= s < e <= yard_active_end):
            raise OperationsError(
                f"charging block {spec['slug']!r} [{s}, {e}] outside yard-schedule "
                f"active solar-surplus window [{yard_active_start}, {yard_active_end}]"
            )
        if not (curtailed_start <= s < e <= curtailed_end):
            raise OperationsError(
                f"charging block {spec['slug']!r} [{s}, {e}] outside simulated "
                f"curtailed solar window [{curtailed_start}, {curtailed_end}]"
            )
        for idx, interval in enumerate(sim["intervals"]):
            left = max(s, int(interval["start_minute"]))
            right = min(e, int(interval["end_minute"]))
            if left >= right:
                continue
            if idx not in curtailed_by_index:
                raise OperationsError(
                    f"charging block {spec['slug']!r} overlaps non-surplus interval {idx}"
                )
            draw = p_kw * (Decimal(right - left) / Decimal(60))
            interval_draw_kwh[idx] += draw
            if interval_draw_kwh[idx] > curtailed_by_index[idx]:
                raise OperationsError(
                    f"charging blocks exceed interval {idx} curtailed solar budget"
                )

        daily_charge_hours += dur_h
        daily_charge_kwh += e_kwh
        daily_template.append(
            {
                "block_slug": spec["slug"],
                "asset_label": spec["asset_label"],
                "performer_class": spec["performer_class"],
                "capability_id": spec["capability_id"],
                "charger_id": spec["charger_id"],
                "zone": spec["zone"],
                "start_minute": s,
                "end_minute": e,
                "start_hhmm": _fmt_hhmm(s),
                "end_hhmm": _fmt_hhmm(e),
                "duration_hours": fmt_decimal(dur_h),
                "power_kw": fmt_decimal(p_kw),
                "energy_kwh": fmt_decimal(e_kwh),
                "within_yard_schedule_window": True,
                "within_curtailed_solar_window": True,
                "grounding_ref": spec["grounding_ref"],
                "status": "declared_assumption",
            }
        )

    days_count = Decimal(len(OPERATING_DAYS))
    alignment = {
        "yard_schedule_fixture_path": _repo_relpath(yard_tasks_path),
        "yard_schedule_fixture_schema": yard_doc.get("schema", ""),
        "yard_schedule_fixture_sha256": yard_sha,
        "indoor_storm_fixture_path": _repo_relpath(indoor_config_path),
        "indoor_storm_fixture_version": indoor_cfg["scenario"]["version"],
        "indoor_storm_fixture_sha256": indoor_sha,
        "curtailed_solar_window": {
            "start_minute": curtailed_start,
            "end_minute": curtailed_end,
            "start_hhmm": _fmt_hhmm(curtailed_start),
            "end_hhmm": _fmt_hhmm(curtailed_end),
            "duration_hours": fmt_decimal(_minutes_to_hours(curtailed_start, curtailed_end)),
            "daily_curtailed_solar_kwh": fmt_decimal(daily_curtailed_total),
            "intervals": curtailed_intervals,
        },
        "yard_schedule_active_window": {
            "start_minute": yard_active_start,
            "end_minute": yard_active_end,
            "start_hhmm": _fmt_hhmm(yard_active_start),
            "end_hhmm": _fmt_hhmm(yard_active_end),
            "duration_hours": fmt_decimal(
                _minutes_to_hours(yard_active_start, yard_active_end)
            ),
            "reference_tasks": ref_tasks,
        },
        "storm_outage_window": {
            "start_minute": outage_start,
            "end_minute": outage_end,
            "start_hhmm": _fmt_hhmm(outage_start),
            "end_hhmm": _fmt_hhmm(outage_end),
            "duration_hours": fmt_decimal(_minutes_to_hours(outage_start, outage_end)),
            "curtailed_solar_kwh": "0",
            "grid_available": False,
        },
        "daily_charging_template": daily_template,
        "daily_scheduled_charging_hours": fmt_decimal(daily_charge_hours),
        "weekly_scheduled_charging_hours": fmt_decimal(daily_charge_hours * days_count),
        "daily_scheduled_charging_kwh": fmt_decimal(daily_charge_kwh),
        "weekly_scheduled_charging_kwh": fmt_decimal(daily_charge_kwh * days_count),
        "daily_curtailed_solar_utilization_fraction": fmt_decimal(
            daily_charge_kwh / daily_curtailed_total
        ),
    }
    meta = {
        "yard_bytes": len(yard_raw),
        "yard_sha256": yard_sha,
        "yard_schema": yard_doc.get("schema", ""),
        "indoor_bytes": len(indoor_raw),
        "indoor_sha256": indoor_sha,
        "indoor_version": indoor_cfg["scenario"]["version"],
        "yard_active_start": yard_active_start,
        "yard_active_end": yard_active_end,
        "curtailed_start": curtailed_start,
        "curtailed_end": curtailed_end,
        "outage_start": outage_start,
    }
    return alignment, meta


def _build_season_calendar(
    season_id: str,
    tasks: list[dict[str, Any]],
    parcel_tasks_by_id: dict[str, dict[str, Any]],
    solar_alignment: dict[str, Any],
    storm_outage_start: int,
) -> dict[str, Any]:
    season_plan = _SEASONAL_SLOT_PLANS[season_id]
    meta = _SEASON_METADATA[season_id]
    charging_template = solar_alignment["daily_charging_template"]

    slots_by_day: dict[str, list[dict[str, Any]]] = {day: [] for day in OPERATING_DAYS}
    task_totals: list[dict[str, Any]] = []

    total_work = Decimal("0")
    parcel_work = Decimal("0")
    cross_repo_work = Decimal("0")
    automated_work = Decimal("0")
    crew_work = Decimal("0")
    outdoor_work = Decimal("0")
    indoor_work = Decimal("0")
    hours_by_class: dict[str, Decimal] = {
        pclass: Decimal("0") for pclass in ACTIVE_PERFORMER_CLASSES
    }

    for task in tasks:
        tid = task["task_id"]
        is_parcel = tid in parcel_tasks_by_id
        location_class = "outdoor" if tid in OUTDOOR_TASK_IDS else "indoor"
        base_hours = task["demand_hours"]

        if season_id == "baseline" or not is_parcel:
            factor = Decimal("1")
            target_hours = base_hours
        elif season_id == "wet_season":
            factor = parse_nonneg_decimal_str(parcel_tasks_by_id[tid]["wet_season_factor"])
            target_hours = base_hours * factor
            expected_catalog = parse_nonneg_decimal_str(
                parcel_tasks_by_id[tid]["wet_season_hours_per_week"]
            )
            if target_hours != expected_catalog:
                raise OperationsError(
                    f"wet_season hours mismatch for {tid!r}: "
                    f"{fmt_decimal(target_hours)} vs {fmt_decimal(expected_catalog)}"
                )
        elif season_id == "dry_season":
            factor = parse_nonneg_decimal_str(parcel_tasks_by_id[tid]["dry_season_factor"])
            target_hours = base_hours * factor
            expected_catalog = parse_nonneg_decimal_str(
                parcel_tasks_by_id[tid]["dry_season_hours_per_week"]
            )
            if target_hours != expected_catalog:
                raise OperationsError(
                    f"dry_season hours mismatch for {tid!r}: "
                    f"{fmt_decimal(target_hours)} vs {fmt_decimal(expected_catalog)}"
                )
        else:
            raise OperationsError(f"unknown season_id {season_id!r}")

        if tid in season_plan:
            planned_blocks = season_plan[tid]
        elif tid in _CONSTANT_INDOOR_SLOT_PLAN:
            planned_blocks = _CONSTANT_INDOOR_SLOT_PLAN[tid]
        else:
            raise OperationsError(f"no Mon-Sat slot plan declared for task {tid!r}")

        scheduled_hours = Decimal("0")
        scheduled_days: list[str] = []
        for day, start_min, end_min in planned_blocks:
            if day not in slots_by_day:
                raise OperationsError(f"invalid operating day {day!r} for task {tid!r}")
            dur = _minutes_to_hours(start_min, end_min)
            scheduled_hours += dur
            if day not in scheduled_days:
                scheduled_days.append(day)
            slots_by_day[day].append(
                {
                    "day": day,
                    "start_minute": start_min,
                    "end_minute": end_min,
                    "start_hhmm": _fmt_hhmm(start_min),
                    "end_hhmm": _fmt_hhmm(end_min),
                    "hours": fmt_decimal(dur),
                    "task_id": tid,
                    "repo": task["repo"],
                    "zone_id": task["zone_id"],
                    "is_parcel_task": is_parcel,
                    "location_class": location_class,
                    "performer_class": task["performer_class"],
                    "capability_id": task["capability_id"],
                    "safety_class": task["safety_class"],
                    "required_skills": list(task["required_skills"]),
                }
            )

        if scheduled_hours != target_hours:
            raise OperationsError(
                f"{season_id} task {tid!r}: scheduled_hours ({fmt_decimal(scheduled_hours)}) "
                f"!= demand_hours ({fmt_decimal(target_hours)})"
            )

        total_work += scheduled_hours
        if is_parcel:
            parcel_work += scheduled_hours
        else:
            cross_repo_work += scheduled_hours
        if task["performer_class"] == "crew":
            crew_work += scheduled_hours
        else:
            automated_work += scheduled_hours
        if location_class == "outdoor":
            outdoor_work += scheduled_hours
        else:
            indoor_work += scheduled_hours
        hours_by_class[task["performer_class"]] += scheduled_hours

        task_totals.append(
            {
                "task_id": tid,
                "repo": task["repo"],
                "zone_id": task["zone_id"],
                "is_parcel_task": is_parcel,
                "location_class": location_class,
                "safety_class": task["safety_class"],
                "required_skills": list(task["required_skills"]),
                "performer_class": task["performer_class"],
                "capability_id": task["capability_id"],
                "baseline_hours": fmt_decimal(base_hours),
                "seasonal_factor": fmt_decimal(factor),
                "demand_hours": fmt_decimal(target_hours),
                "scheduled_hours": fmt_decimal(scheduled_hours),
                "slot_count": len(planned_blocks),
                "days": sorted(scheduled_days, key=OPERATING_DAYS.index),
            }
        )

    days_list: list[dict[str, Any]] = []
    hours_by_day: dict[str, str] = {}
    latest_outdoor_end = 0
    latest_work_end = 0
    total_charging_blocks = 0
    total_charging_hours = Decimal("0")
    total_charging_kwh = Decimal("0")

    for day_idx, day in enumerate(OPERATING_DAYS, start=1):
        day_slots = slots_by_day[day]
        day_slots.sort(
            key=lambda s: (
                s["start_minute"],
                s["end_minute"],
                s["performer_class"],
                s["task_id"],
            )
        )
        # Assign deterministic slot IDs after sorting.
        seq_by_class: dict[str, int] = {}
        day_work_total = Decimal("0")
        day_class_totals: dict[str, Decimal] = {
            pclass: Decimal("0") for pclass in ACTIVE_PERFORMER_CLASSES
        }
        intervals_by_class: dict[str, list[tuple[int, int, str]]] = {
            pclass: [] for pclass in ACTIVE_PERFORMER_CLASSES
        }

        for slot in day_slots:
            pclass = slot["performer_class"]
            seq_by_class[pclass] = seq_by_class.get(pclass, 0) + 1
            slot["slot_id"] = (
                f"{season_id}:{day[:3].lower()}:{pclass}:{seq_by_class[pclass]:02d}"
            )
            dur = parse_nonneg_decimal_str(slot["hours"])
            day_work_total += dur
            day_class_totals[pclass] += dur
            intervals_by_class[pclass].append(
                (slot["start_minute"], slot["end_minute"], slot["slot_id"])
            )
            if slot["end_minute"] > latest_work_end:
                latest_work_end = slot["end_minute"]
            if slot["location_class"] == "outdoor" and slot["end_minute"] > latest_outdoor_end:
                latest_outdoor_end = slot["end_minute"]

        day_charging_blocks: list[dict[str, Any]] = []
        day_charge_h = Decimal("0")
        day_charge_kwh = Decimal("0")
        for tmpl in charging_template:
            block_id = f"{season_id}:{day[:3].lower()}:{tmpl['block_slug']}"
            dur = parse_nonneg_decimal_str(tmpl["duration_hours"])
            e_kwh = parse_nonneg_decimal_str(tmpl["energy_kwh"])
            day_charge_h += dur
            day_charge_kwh += e_kwh
            intervals_by_class[tmpl["performer_class"]].append(
                (tmpl["start_minute"], tmpl["end_minute"], block_id)
            )
            day_charging_blocks.append(
                {
                    "block_id": block_id,
                    "day": day,
                    "asset_label": tmpl["asset_label"],
                    "performer_class": tmpl["performer_class"],
                    "capability_id": tmpl["capability_id"],
                    "charger_id": tmpl["charger_id"],
                    "zone": tmpl["zone"],
                    "start_minute": tmpl["start_minute"],
                    "end_minute": tmpl["end_minute"],
                    "start_hhmm": tmpl["start_hhmm"],
                    "end_hhmm": tmpl["end_hhmm"],
                    "hours": tmpl["duration_hours"],
                    "power_kw": tmpl["power_kw"],
                    "energy_kwh": tmpl["energy_kwh"],
                    "within_yard_schedule_window": True,
                    "within_curtailed_solar_window": True,
                    "grounding_ref": tmpl["grounding_ref"],
                }
            )
        day_charging_blocks.sort(
            key=lambda b: (b["start_minute"], b["end_minute"], b["charger_id"])
        )

        # Verify zero overlaps per performer class (across both work slots and charging blocks).
        for pclass, spans in intervals_by_class.items():
            spans.sort()
            for (s1, e1, id1), (s2, e2, id2) in zip(spans, spans[1:]):
                if s2 < e1:
                    raise OperationsError(
                        f"{season_id} {day} {pclass} overlap between {id1} [{s1},{e1}] "
                        f"and {id2} [{s2},{e2}]"
                    )

        total_charging_blocks += len(day_charging_blocks)
        total_charging_hours += day_charge_h
        total_charging_kwh += day_charge_kwh
        hours_by_day[day] = fmt_decimal(day_work_total)
        days_list.append(
            {
                "day": day,
                "day_index": day_idx,
                "work_hours_total": fmt_decimal(day_work_total),
                "hours_by_performer_class": {
                    pclass: fmt_decimal(day_class_totals[pclass])
                    for pclass in ACTIVE_PERFORMER_CLASSES
                },
                "charging_hours_total": fmt_decimal(day_charge_h),
                "charging_energy_kwh_total": fmt_decimal(day_charge_kwh),
                "slots": day_slots,
                "charging_blocks": day_charging_blocks,
            }
        )

    if season_id == "wet_season" and latest_outdoor_end > WET_SEASON_OUTDOOR_CUTOFF_MINUTE:
        raise OperationsError(
            f"wet_season outdoor work ends at minute {latest_outdoor_end}, "
            f"exceeding pre-storm morning cutoff {WET_SEASON_OUTDOOR_CUTOFF_MINUTE}"
        )
    if latest_work_end > storm_outage_start:
        raise OperationsError(
            f"{season_id} work ends at minute {latest_work_end}, overlapping storm outage "
            f"start {storm_outage_start}"
        )

    automation_fraction = (
        automated_work / total_work if total_work > 0 else Decimal("0")
    )

    return {
        "season_id": season_id,
        "label": meta["label"],
        "months": list(meta["months"]),
        "month_count": meta["month_count"],
        "scheduling_policy": meta["scheduling_policy"],
        "summary": {
            "task_unit_count": len(task_totals),
            "parcel_task_count": sum(1 for t in task_totals if t["is_parcel_task"]),
            "cross_repo_task_count": sum(
                1 for t in task_totals if not t["is_parcel_task"]
            ),
            "total_work_hours": fmt_decimal(total_work),
            "parcel_work_hours": fmt_decimal(parcel_work),
            "cross_repo_work_hours": fmt_decimal(cross_repo_work),
            "automated_hours": fmt_decimal(automated_work),
            "crew_hours": fmt_decimal(crew_work),
            "unallocated_hours": "0",
            "automation_fraction": fmt_decimal(automation_fraction),
            "hours_by_performer_class": {
                pclass: fmt_decimal(hours_by_class[pclass])
                for pclass in ACTIVE_PERFORMER_CLASSES
            },
            "hours_by_day": hours_by_day,
            "outdoor_work_hours": fmt_decimal(outdoor_work),
            "indoor_work_hours": fmt_decimal(indoor_work),
            "latest_outdoor_end_minute": latest_outdoor_end,
            "latest_outdoor_end_hhmm": _fmt_hhmm(latest_outdoor_end),
            "latest_work_end_minute": latest_work_end,
            "latest_work_end_hhmm": _fmt_hhmm(latest_work_end),
            "charging_block_count": total_charging_blocks,
            "charging_hours_total": fmt_decimal(total_charging_hours),
            "charging_energy_kwh_total": fmt_decimal(total_charging_kwh),
            "performer_slot_overlaps": 0,
        },
        "task_totals": task_totals,
        "days": days_list,
    }


def _weighted_annual(wet: Decimal, dry: Decimal) -> Decimal:
    return (WET_SEASON_MONTH_COUNT * wet + DRY_SEASON_MONTH_COUNT * dry) / TOTAL_MONTH_COUNT


def _conservation_entry(base: Decimal, wet: Decimal, dry: Decimal) -> dict[str, Any]:
    weighted = _weighted_annual(wet, dry)
    return {
        "baseline": fmt_decimal(base),
        "wet_season": fmt_decimal(wet),
        "dry_season": fmt_decimal(dry),
        "annual_weighted": fmt_decimal(weighted),
        "matches_baseline": fmt_decimal(weighted) == fmt_decimal(base),
    }


def build_weekly_operations_calendar(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V3_PATH,
    expected_scenario_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    task_assignments_path: Path | str = DEFAULT_TASK_ASSIGNMENTS_PATH,
    expected_task_assignments_sha256: str | None = None,
    site_summary_path: Path | str = DEFAULT_SITE_SUMMARY_PATH,
    expected_site_summary_sha256: str | None = None,
    yard_tasks_path: Path | str = DEFAULT_YARD_TASKS_PATH,
    expected_yard_tasks_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    generated_by: str = GENERATED_BY_CALENDAR_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> dict[str, Any]:
    """Build the canonical ``floridafarm-weekly-operations-calendar/1`` document."""
    scen_path = Path(scenario_path)
    farm_path = Path(farm_tasks_path)
    assign_path = Path(task_assignments_path)
    summary_path = Path(site_summary_path)
    yard_path = Path(yard_tasks_path)
    indoor_path = Path(indoor_config_path)

    scenario, scenario_sha = load_scenario(scen_path)
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "scenario")
    scenario_bytes = len(scen_path.read_bytes())

    farm_tasks_doc, farm_tasks_raw = load_strict_json(farm_path)
    farm_tasks_sha = sha256_bytes(farm_tasks_raw)
    _check_expected_sha(farm_tasks_sha, expected_farm_tasks_sha256, "farm-operations-tasks")
    farm_errors = validate_farm_operations_tasks(
        farm_tasks_doc, scenario, scenario_sha, repo_root=repo_root
    )
    if farm_errors:
        raise OperationsError(
            "invalid farm-operations-tasks catalog: " + "; ".join(farm_errors)
        )
    parcel_tasks_by_id = {t["task_id"]: t for t in farm_tasks_doc["tasks"]}

    site_row, site_summary_raw, site_summary_sha = _load_site_summary_row(
        summary_path, expected_site_summary_sha256
    )
    tasks, task_assignments_raw, task_assignments_sha = _load_florida_task_assignments(
        assign_path, expected_task_assignments_sha256
    )
    _verify_tasks_match_site_summary(tasks, site_row)

    # Verify every parcel task from farm-operations-tasks.json appears in task-assignments.csv
    # with the exact same baseline_hours_per_week.
    tasks_by_id = {t["task_id"]: t for t in tasks}
    for tid, ptask in sorted(parcel_tasks_by_id.items()):
        if tid not in tasks_by_id:
            raise OperationsError(
                f"parcel task {tid!r} missing from filtered task-assignments.csv"
            )
        expected_base = parse_nonneg_decimal_str(ptask["baseline_hours_per_week"])
        actual_base = tasks_by_id[tid]["demand_hours"]
        if actual_base != expected_base:
            raise OperationsError(
                f"parcel task {tid!r} baseline mismatch: task-assignments.csv has "
                f"{fmt_decimal(actual_base)}, farm-operations-tasks.json has "
                f"{fmt_decimal(expected_base)}"
            )

    solar_alignment, solar_meta = _build_solar_surplus_alignment(
        yard_path,
        expected_yard_tasks_sha256,
        indoor_path,
        expected_indoor_config_sha256,
    )

    seasons: dict[str, dict[str, Any]] = {}
    for season_id in SEASON_IDS:
        seasons[season_id] = _build_season_calendar(
            season_id,
            tasks,
            parcel_tasks_by_id,
            solar_alignment,
            storm_outage_start=solar_meta["outage_start"],
        )

    base_s = seasons["baseline"]["summary"]
    wet_s = seasons["wet_season"]["summary"]
    dry_s = seasons["dry_season"]["summary"]

    # Check weighted annual conservation across every single task and performer class.
    base_by_task = {t["task_id"]: t for t in seasons["baseline"]["task_totals"]}
    wet_by_task = {t["task_id"]: t for t in seasons["wet_season"]["task_totals"]}
    dry_by_task = {t["task_id"]: t for t in seasons["dry_season"]["task_totals"]}
    all_tasks_conserved = True
    for tid in sorted(base_by_task):
        b_h = parse_nonneg_decimal_str(base_by_task[tid]["scheduled_hours"])
        w_h = parse_nonneg_decimal_str(wet_by_task[tid]["scheduled_hours"])
        d_h = parse_nonneg_decimal_str(dry_by_task[tid]["scheduled_hours"])
        if fmt_decimal(_weighted_annual(w_h, d_h)) != fmt_decimal(b_h):
            all_tasks_conserved = False

    by_class_conservation = {
        pclass: _conservation_entry(
            parse_nonneg_decimal_str(base_s["hours_by_performer_class"][pclass]),
            parse_nonneg_decimal_str(wet_s["hours_by_performer_class"][pclass]),
            parse_nonneg_decimal_str(dry_s["hours_by_performer_class"][pclass]),
        )
        for pclass in ACTIVE_PERFORMER_CLASSES
    }

    site_meta = next(
        s for s in scenario["sites"] if s["site_id"] == FLORIDA_SITE_ID
    )

    calendar: dict[str, Any] = {
        "schema": CALENDAR_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "site_id": FLORIDA_SITE_ID,
        "site_tier": site_meta["tier"],
        "site_title": site_meta["title"],
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "horizon": scenario["horizon"],
        "operating_days": list(OPERATING_DAYS),
        "rest_day": REST_DAY,
        "synthetic": True,
        "status": "declared_assumption",
        "agronomic_claim_allowed": False,
        "electrical_design_claim_allowed": False,
        "autonomous_field_equipment_readiness_claimed": False,
        "physical_operation_authorized": False,
        "sustainability": "not_assessed",
        "generated_by": generated_by,
        "disclaimer": (
            "AI-assisted personal hobby and learning weekly operations calendar for "
            "settlement-003 (earth-surface-rural-florida). All daily work slots, "
            "midday solar-surplus charging blocks, and wet/dry seasonal variants are "
            "synthetic and illustrative (declared_assumption). BG-001..015 remain "
            "UNRESOLVED and sustainability remains not_assessed. No agronomic, "
            "electrical, food-security, storm-certification, sustainability, or "
            "autonomous field-equipment readiness is claimed."
        ),
        "gates": [
            (
                "Owner review and approval of synthetic settlement-003 weekly operations "
                "calendar pending (AI-assisted personal hobby and learning prototype)."
            ),
            (
                "BG-001..015 remain UNRESOLVED (human authority required; "
                "constructionAuthorized=false, physical_operation_authorized=false)."
            ),
            (
                "Sustainability remains not_assessed across all 9 settlement-003 sites "
                "and farm fixtures."
            ),
            (
                "All Mon-Sat slot schedules, midday solar-surplus charging blocks, and "
                "wet/dry seasonal adjustments are synthetic illustrative "
                "declared_assumption placeholders; no agronomic, electrical, "
                "storm-certification, or autonomous field-equipment readiness is claimed."
            ),
        ],
        "provenance": {
            "hub_repo": PINNED_HUB_REPO,
            "hub_commit": PINNED_HUB_COMMIT,
            "hub_commit_full": PINNED_HUB_COMMIT_FULL,
            "inputs": {
                "scenario": {
                    "path": _repo_relpath(scen_path),
                    "schema": scenario["schema"],
                    "bytes": scenario_bytes,
                    "sha256": scenario_sha,
                },
                "farm_operations_tasks": {
                    "path": _repo_relpath(farm_path),
                    "schema": farm_tasks_doc["schema"],
                    "bytes": len(farm_tasks_raw),
                    "sha256": farm_tasks_sha,
                },
                "task_assignments_csv": {
                    "path": _repo_relpath(assign_path),
                    "bytes": len(task_assignments_raw),
                    "sha256": task_assignments_sha,
                },
                "site_summary_csv": {
                    "path": _repo_relpath(summary_path),
                    "bytes": len(site_summary_raw),
                    "sha256": site_summary_sha,
                },
                "yard_schedule_fixture": {
                    "path": _repo_relpath(yard_path),
                    "schema": solar_meta["yard_schema"],
                    "bytes": solar_meta["yard_bytes"],
                    "sha256": solar_meta["yard_sha256"],
                },
                "indoor_storm_fixture": {
                    "path": _repo_relpath(indoor_path),
                    "version": solar_meta["indoor_version"],
                    "bytes": solar_meta["indoor_bytes"],
                    "sha256": solar_meta["indoor_sha256"],
                },
            },
        },
        "baseline_allocation_reference": {
            "task_unit_count": base_s["task_unit_count"],
            "parcel_task_count": base_s["parcel_task_count"],
            "cross_repo_task_count": base_s["cross_repo_task_count"],
            "total_demand_hours": base_s["total_work_hours"],
            "parcel_hours": base_s["parcel_work_hours"],
            "cross_repo_hours": base_s["cross_repo_work_hours"],
            "automated_hours": base_s["automated_hours"],
            "crew_hours": base_s["crew_hours"],
            "unallocated_hours": base_s["unallocated_hours"],
            "automation_fraction": base_s["automation_fraction"],
            "hours_by_performer_class": dict(base_s["hours_by_performer_class"]),
            "site_summary_crosscheck": {
                "site_summary_total_demand_hours": site_row["total_demand_hours"],
                "site_summary_automated_hours": site_row["automated_hours"],
                "site_summary_crew_hours": site_row["crew_hours"],
                "site_summary_unallocated_hours": site_row["unallocated_hours"],
                "site_summary_automation_fraction": site_row["automation_fraction"],
                "exact_match": True,
            },
        },
        "solar_surplus_alignment": solar_alignment,
        "annual_weighted_check": {
            "formula": "(4 * wet_season + 8 * dry_season) / 12",
            "wet_season_months": int(WET_SEASON_MONTH_COUNT),
            "dry_season_months": int(DRY_SEASON_MONTH_COUNT),
            "total_hours": _conservation_entry(
                parse_nonneg_decimal_str(base_s["total_work_hours"]),
                parse_nonneg_decimal_str(wet_s["total_work_hours"]),
                parse_nonneg_decimal_str(dry_s["total_work_hours"]),
            ),
            "parcel_hours": _conservation_entry(
                parse_nonneg_decimal_str(base_s["parcel_work_hours"]),
                parse_nonneg_decimal_str(wet_s["parcel_work_hours"]),
                parse_nonneg_decimal_str(dry_s["parcel_work_hours"]),
            ),
            "cross_repo_hours": _conservation_entry(
                parse_nonneg_decimal_str(base_s["cross_repo_work_hours"]),
                parse_nonneg_decimal_str(wet_s["cross_repo_work_hours"]),
                parse_nonneg_decimal_str(dry_s["cross_repo_work_hours"]),
            ),
            "automated_hours": _conservation_entry(
                parse_nonneg_decimal_str(base_s["automated_hours"]),
                parse_nonneg_decimal_str(wet_s["automated_hours"]),
                parse_nonneg_decimal_str(dry_s["automated_hours"]),
            ),
            "crew_hours": _conservation_entry(
                parse_nonneg_decimal_str(base_s["crew_hours"]),
                parse_nonneg_decimal_str(wet_s["crew_hours"]),
                parse_nonneg_decimal_str(dry_s["crew_hours"]),
            ),
            "by_performer_class": by_class_conservation,
            "all_tasks_conserved": all_tasks_conserved,
        },
        "seasons": seasons,
    }

    errors = validate_weekly_operations_calendar(calendar)
    if errors:
        raise OperationsError(
            "built invalid weekly operations calendar: " + "; ".join(errors)
        )
    return calendar


def validate_weekly_operations_calendar(obj: Any) -> list[str]:
    """Validate a ``floridafarm-weekly-operations-calendar/1`` object strictly."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["calendar root must be a JSON object"]

    if obj.get("schema") != CALENDAR_SCHEMA:
        errors.append(f"schema must be {CALENDAR_SCHEMA!r}")
    if obj.get("scenario_id") != SCENARIO_ID:
        errors.append(f"scenario_id must be {SCENARIO_ID!r}")
    if obj.get("site_id") != FLORIDA_SITE_ID:
        errors.append(f"site_id must be {FLORIDA_SITE_ID!r}")
    if obj.get("repo") != REPO_NAME:
        errors.append(f"repo must be {REPO_NAME!r}")
    if obj.get("zone_id") != ZONE_ID:
        errors.append(f"zone_id must be {ZONE_ID!r}")
    if obj.get("operating_days") != list(OPERATING_DAYS):
        errors.append(f"operating_days must be {list(OPERATING_DAYS)!r}")
    if obj.get("synthetic") is not True:
        errors.append("synthetic must be true")
    if obj.get("agronomic_claim_allowed") is not False:
        errors.append("agronomic_claim_allowed must be false")
    if obj.get("electrical_design_claim_allowed") is not False:
        errors.append("electrical_design_claim_allowed must be false")
    if obj.get("autonomous_field_equipment_readiness_claimed") is not False:
        errors.append("autonomous_field_equipment_readiness_claimed must be false")
    if obj.get("physical_operation_authorized") is not False:
        errors.append("physical_operation_authorized must be false")
    if obj.get("sustainability") != "not_assessed":
        errors.append("sustainability must be 'not_assessed'")

    solar = obj.get("solar_surplus_alignment")
    if not isinstance(solar, dict):
        errors.append("solar_surplus_alignment must be an object")
        return errors
    yard_win = solar.get("yard_schedule_active_window", {})
    curt_win = solar.get("curtailed_solar_window", {})
    storm_win = solar.get("storm_outage_window", {})
    yard_s = yard_win.get("start_minute")
    yard_e = yard_win.get("end_minute")
    curt_s = curt_win.get("start_minute")
    curt_e = curt_win.get("end_minute")
    storm_s = storm_win.get("start_minute")
    if not (
        isinstance(yard_s, int)
        and isinstance(yard_e, int)
        and isinstance(curt_s, int)
        and isinstance(curt_e, int)
        and isinstance(storm_s, int)
        and curt_s <= yard_s < yard_e <= curt_e <= storm_s
    ):
        errors.append("solar_surplus_alignment windows are inconsistent")
        return errors

    seasons = obj.get("seasons")
    if not isinstance(seasons, dict) or set(seasons.keys()) != set(SEASON_IDS):
        errors.append(f"seasons must contain exactly {list(SEASON_IDS)!r}")
        return errors

    season_task_hours: dict[str, dict[str, Decimal]] = {}
    for season_id in SEASON_IDS:
        season = seasons[season_id]
        if not isinstance(season, dict):
            errors.append(f"seasons.{season_id} must be an object")
            continue
        days = season.get("days")
        task_totals = season.get("task_totals")
        summary = season.get("summary")
        if not isinstance(days, list) or [d.get("day") for d in days] != list(OPERATING_DAYS):
            errors.append(f"seasons.{season_id}.days must cover Monday..Saturday in order")
            continue
        if not isinstance(task_totals, list) or not task_totals:
            errors.append(f"seasons.{season_id}.task_totals must be non-empty")
            continue
        if not isinstance(summary, dict):
            errors.append(f"seasons.{season_id}.summary must be an object")
            continue

        slot_sum_by_task: dict[str, Decimal] = {}
        slot_sum_by_class: dict[str, Decimal] = {
            pclass: Decimal("0") for pclass in ACTIVE_PERFORMER_CLASSES
        }
        total_slots_h = Decimal("0")
        for day_obj in days:
            day_name = day_obj["day"]
            spans_by_class: dict[str, list[tuple[int, int]]] = {
                pclass: [] for pclass in ACTIVE_PERFORMER_CLASSES
            }
            day_h = Decimal("0")
            for slot in day_obj.get("slots", []):
                s_min = slot["start_minute"]
                e_min = slot["end_minute"]
                h = parse_nonneg_decimal_str(slot["hours"])
                if fmt_decimal(_minutes_to_hours(s_min, e_min)) != fmt_decimal(h):
                    errors.append(f"{season_id} {day_name} slot {slot.get('slot_id')}: duration mismatch")
                if season_id == "wet_season" and slot.get("location_class") == "outdoor":
                    if e_min > WET_SEASON_OUTDOOR_CUTOFF_MINUTE:
                        errors.append(
                            f"wet_season outdoor slot {slot.get('slot_id')} exceeds pre-storm morning cutoff"
                        )
                if e_min > storm_s:
                    errors.append(
                        f"{season_id} slot {slot.get('slot_id')} overlaps storm outage window"
                    )
                tid = slot["task_id"]
                pclass = slot["performer_class"]
                slot_sum_by_task[tid] = slot_sum_by_task.get(tid, Decimal("0")) + h
                slot_sum_by_class[pclass] = slot_sum_by_class.get(pclass, Decimal("0")) + h
                spans_by_class[pclass].append((s_min, e_min))
                day_h += h
                total_slots_h += h

            if fmt_decimal(day_h) != day_obj.get("work_hours_total"):
                errors.append(f"{season_id} {day_name}: work_hours_total mismatch")

            for block in day_obj.get("charging_blocks", []):
                bs = block["start_minute"]
                be = block["end_minute"]
                if not (yard_s <= bs < be <= yard_e):
                    errors.append(
                        f"{season_id} {day_name} charging block {block.get('block_id')} "
                        f"[{bs},{be}] outside yard-schedule window [{yard_s},{yard_e}]"
                    )
                if not (curt_s <= bs < be <= curt_e):
                    errors.append(
                        f"{season_id} {day_name} charging block {block.get('block_id')} "
                        f"[{bs},{be}] outside curtailed solar window [{curt_s},{curt_e}]"
                    )
                spans_by_class[block["performer_class"]].append((bs, be))

            for pclass, spans in spans_by_class.items():
                spans.sort()
                for (s1, e1), (s2, e2) in zip(spans, spans[1:]):
                    if s2 < e1:
                        errors.append(
                            f"{season_id} {day_name} {pclass}: overlapping spans [{s1},{e1}] & [{s2},{e2}]"
                        )

        if fmt_decimal(total_slots_h) != summary.get("total_work_hours"):
            errors.append(f"{season_id}: summary.total_work_hours mismatch")
        for pclass in ACTIVE_PERFORMER_CLASSES:
            if fmt_decimal(slot_sum_by_class[pclass]) != summary.get(
                "hours_by_performer_class", {}
            ).get(pclass):
                errors.append(
                    f"{season_id}: summary.hours_by_performer_class[{pclass!r}] mismatch"
                )

        season_task_hours[season_id] = {}
        for row in task_totals:
            tid = row["task_id"]
            demand_h = parse_nonneg_decimal_str(row["demand_hours"])
            sched_h = parse_nonneg_decimal_str(row["scheduled_hours"])
            actual_h = slot_sum_by_task.get(tid, Decimal("0"))
            if sched_h != demand_h or actual_h != demand_h:
                errors.append(
                    f"{season_id} task {tid!r}: hours conservation mismatch "
                    f"(demand={fmt_decimal(demand_h)}, scheduled={fmt_decimal(sched_h)}, "
                    f"slots={fmt_decimal(actual_h)})"
                )
            season_task_hours[season_id][tid] = actual_h

    if set(season_task_hours.keys()) == set(SEASON_IDS):
        base_map = season_task_hours["baseline"]
        wet_map = season_task_hours["wet_season"]
        dry_map = season_task_hours["dry_season"]
        if set(base_map) != set(wet_map) or set(base_map) != set(dry_map):
            errors.append("seasonal task sets diverge across baseline/wet/dry")
        else:
            for tid, bh in sorted(base_map.items()):
                weighted = _weighted_annual(wet_map[tid], dry_map[tid])
                if fmt_decimal(weighted) != fmt_decimal(bh):
                    errors.append(
                        f"annual weighted conservation failed for {tid!r}: "
                        f"weighted={fmt_decimal(weighted)} != baseline={fmt_decimal(bh)}"
                    )

    return errors


def emit_operations_calendar(
    out_path: Path | str = DEFAULT_CALENDAR_OUT_PATH,
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V3_PATH,
    expected_scenario_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    task_assignments_path: Path | str = DEFAULT_TASK_ASSIGNMENTS_PATH,
    expected_task_assignments_sha256: str | None = None,
    site_summary_path: Path | str = DEFAULT_SITE_SUMMARY_PATH,
    expected_site_summary_sha256: str | None = None,
    yard_tasks_path: Path | str = DEFAULT_YARD_TASKS_PATH,
    expected_yard_tasks_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    generated_by: str = GENERATED_BY_CALENDAR_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> tuple[bytes, dict[str, Any]]:
    """Build and write canonical ``floridafarm-weekly-operations-calendar/1`` JSON."""
    out_file = Path(out_path)
    check_safe_output_path(out_file)

    input_paths = [
        Path(scenario_path),
        Path(farm_tasks_path),
        Path(task_assignments_path),
        Path(site_summary_path),
        Path(yard_tasks_path),
        Path(indoor_config_path),
    ]
    out_resolved = out_file.resolve()
    for inp in input_paths:
        if out_resolved == inp.resolve():
            raise OperationsError(
                f"output path must be distinct from input files: {out_file}"
            )

    calendar = build_weekly_operations_calendar(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        farm_tasks_path=farm_tasks_path,
        expected_farm_tasks_sha256=expected_farm_tasks_sha256,
        task_assignments_path=task_assignments_path,
        expected_task_assignments_sha256=expected_task_assignments_sha256,
        site_summary_path=site_summary_path,
        expected_site_summary_sha256=expected_site_summary_sha256,
        yard_tasks_path=yard_tasks_path,
        expected_yard_tasks_sha256=expected_yard_tasks_sha256,
        indoor_config_path=indoor_config_path,
        expected_indoor_config_sha256=expected_indoor_config_sha256,
        generated_by=generated_by,
        repo_root=repo_root,
    )
    payload = canonical_json(calendar).encode("utf-8")
    if payload != canonical_json_bytes(calendar):
        raise OperationsError("canonical_json byte serialization mismatch")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_bytes(payload)
    return payload, calendar
