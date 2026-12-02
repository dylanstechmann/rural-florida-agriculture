"""Synthetic settlement-005 compound microgrid stress analysis and operations contribution emitter.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-005``. Emits two deterministic, canonical JSON
artifacts without modifying any frozen ``settlement-001``..``settlement-004`` or
``config/florida-elevated-humid-storm.json`` files:

1. ``examples/settlement-005/compound-microgrid-stress.json``
   (``floridafarm-compound-microgrid-stress/1``): Extends the Florida elevated
   humid-storm microgrid model (``config/florida-elevated-humid-storm.json``:
   ``90 kWh`` battery, ``35 kWh`` floor, ``49.5 kWh`` deliverable at ``0.9``
   discharge efficiency, ``15:00-19:00`` 4h storm outage; ``444``/``355.2``/
   ``488.4`` kWh/day solar and ``170.2``/``78``/``217.4`` kWh/day curtailed solar
   across ``baseline``/``wet_season``/``dry_season`` with exact
   ``(4 * wet + 8 * dry) / 12 == baseline`` annual conservation) by layering ALL
   5 active cross-repo Florida campus loads into the midday solar window
   ``[09:00, 14:00]``:
   - ``CTL-01`` charging (``open-construction-equipment``): ``12 kWh/day``
     (``72 kWh/wk`` Mon-Sat)
   - ``follow-me-drone-agent`` dock: ``1 kWh/op-day`` reserved (``6 kWh/wk``),
     explicitly reconciled against modeled actual ``0.250729 kWh/op-day``
     (``1.504376 kWh/wk`` = ``25.0729%``)
   - ``open-construction-equipment`` terrestrial fabrication bay:
     ``5.65 kWh/day`` (``3.6`` fab + ``2.05`` maint)
   - ``humanoid-robotics`` Pocket Pal charging: ``8 kWh/day`` baseline
     (``28 h/wk`` = ``4 h/day`` @ ``2 kWh/h``) AND ``+1``-unit stress variant
     ``20 kWh/day`` (``+42 h/wk`` = ``+12 kWh/day``)
   - ``bioprinting-workbench`` (sole active ``bio-lab`` repo):
     ``4.701548 kWh/day`` reference bench load modeled in TWO cases:
     (a) deferrable midday ``[09:00, 14:00]`` vs (b) continuous 24h
     non-deferrable across the ``15:00-19:00`` 4h storm outage.
   Proves ``31.351548 kWh/day`` (base) and ``43.351548 kWh/day`` (``+1`` Pocket
   Pal) midday compound loads absorb ``0 kWh`` extra grid import and ``0 kWh``
   battery SoC degradation across all 3 seasons (``40.1943%`` / ``55.5789%`` of
   wet-season ``78 kWh/day`` curtailed solar, leaving ``46.648452`` /
   ``34.648452 kWh/day`` headroom) ONLY IF scheduled inside ``[09:00, 14:00]``,
   whereas running ``bioprinting-workbench`` continuously across the 4h
   ``15:00-19:00`` storm outage adds ``+0.783591 kWh`` directly to critical load
   shed (on top of ``26.5``/``39.3``/``20.1`` kWh critical shed).
2. ``examples/settlement-005/operations-contribution.json``
   (``operations-contribution/3``): Canonical ``settlement-005`` operations
   contribution preserving the 17 farm tasks (9 Florida parcel + 6 scale-tiered
   CEA across 6 crewed habitats + 2 comparative ``deep-space-ship`` capillary
   hydroponics tasks tied to Ledger 4), with zero retired dependencies,
   ``capabilities: []``, and ``longevity_links: []``.

All quantities, task hours, seasonal parameters, campus load profiles, and
battery reserve headroom metrics are synthetic and illustrative (``R0``
simulation-only, ``declared_assumption``, ``agronomic_ready: false``).
``BG-001..015`` remain UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, and ``habitability_assessed``
remains ``false``. No flight, agronomic, electrical, food-security, food-safety,
storm-certification, sustainability, clinical, wet-lab, physical, construction,
or habitation readiness is claimed.
"""

from __future__ import annotations

import copy
from decimal import Decimal
from pathlib import Path
from typing import Any

from .farm_operations import (
    CEA_TASK_SPECS,
    CREWED_HABITAT_SITES,
    DEFAULT_FARM_TASKS_PATH,
    DRY_SEASON_MONTH_COUNT,
    DRY_SEASON_MONTHS,
    FLORIDA_SITE_ID,
    PARCEL_TASKS_SOURCE_REF,
    TOTAL_MONTH_COUNT,
    WET_SEASON_MONTH_COUNT,
    WET_SEASON_MONTHS,
)
from .indoor import load_indoor_scenario, simulate_day
from .operations_calendar import (
    ALL_MONTHS,
    DEFAULT_CALENDAR_OUT_PATH,
    OPERATING_DAYS,
    PINNED_FARM_TASKS_BYTES,
    PINNED_FARM_TASKS_SHA256,
    PINNED_INDOOR_STORM_BYTES,
    PINNED_INDOOR_STORM_SHA256,
    REST_DAY,
    SEASON_IDS,
)
from .settlement import (
    DEFAULT_INDOOR_CONFIG_PATH,
    REPO_NAME,
    REPO_ROOT,
    ZONE_ID,
    check_safe_output_path,
)
from .settlement_005_contract import (
    BIO_LAB_REPOS,
    CONTRIBUTION_SCHEMA,
    ContractError,
    RETIRED_REPOS,
    SCENARIO_ID,
    canonical_json_bytes,
    canonicalize_contribution,
    fmt_decimal,
    load_scenario,
    load_strict_json,
    parse_nonneg_decimal_str,
    sha256_bytes,
    validate_contribution,
)

COMPOUND_STRESS_SCHEMA = "floridafarm-compound-microgrid-stress/1"

PINNED_SCENARIO_V5_ID = SCENARIO_ID
PINNED_SCENARIO_V5_BYTES = 15581
PINNED_SCENARIO_V5_SHA256 = (
    "0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217"
)

PINNED_CONTRACT_V5_BYTES = 66976
PINNED_CONTRACT_V5_SHA256 = (
    "e7835fac2ac0c7d4af753f0c92c229546ca0ee2c5e6a015a1b4ac8db3dfd5607"
)

PINNED_CALENDAR_V3_BYTES = 276924
PINNED_CALENDAR_V3_SHA256 = (
    "7e386f9f5b0c5b27afd4e6c11fa18d2fbcb75dbadc5c2591d6164c62da29825e"
)

PINNED_SOLAR_COUPLING_V4_BYTES = 35886
PINNED_SOLAR_COUPLING_V4_SHA256 = (
    "f787a6227b1c9f4cd49d62c3a7e3e7530e243e961572f957b82acb2d4d50b4bf"
)

DEEP_SPACE_SITE_ID = "deep-space-ship"
DEHUMIDIFICATION_LOAD_NAME = "dehumidification (synthetic load)"

DEFAULT_SCENARIO_V5_PATH = REPO_ROOT / "examples" / "settlement-005" / "scenario.json"
DEFAULT_CONTRACT_V5_PATH = (
    REPO_ROOT / "src" / "floridafarm" / "settlement_005_contract.py"
)
DEFAULT_SOLAR_COUPLING_V4_PATH = (
    REPO_ROOT / "examples" / "settlement-004" / "solar-microgrid-coupling.json"
)
DEFAULT_COMPOUND_STRESS_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-005" / "compound-microgrid-stress.json"
)
DEFAULT_OPERATIONS_V5_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-005" / "operations-contribution.json"
)

GENERATED_BY_COMPOUND_STRESS_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-compound-microgrid-stress "
    "--out examples/settlement-005/compound-microgrid-stress.json"
)
GENERATED_BY_V5_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-settlement-005 "
    "--out examples/settlement-005/operations-contribution.json"
)

# Midday solar-surplus scheduling envelope [09:00, 14:00].
MIDDAY_WINDOW_START_MINUTE = 540
MIDDAY_WINDOW_END_MINUTE = 840
STORM_OUTAGE_START_MINUTE = 900
STORM_OUTAGE_END_MINUTE = 1140

# Active cross-repo Florida campus load constants (all synthetic declared_assumption).
CTL01_DAILY_KWH = Decimal("12")
CTL01_POWER_KW = Decimal("8")
CTL01_START_MINUTE = 600
CTL01_END_MINUTE = 690

DRONE_RESERVED_DAILY_KWH = Decimal("1")
DRONE_RESERVED_POWER_KW = Decimal("1")
DRONE_START_MINUTE = 690
DRONE_END_MINUTE = 750
# Exact rational basis from follow-me-drone-agent:
# 12 packs * 22.2 Wh * 0.80 usable / 0.85 charger efficiency = 213.12 / 850 kWh/op-day
# = 0.2507294117647... kWh/op-day (rounds to 0.250729) -> * 6 op-days = 1.50437647... (rounds to 1.504376).
DRONE_MODELED_ACTUAL_EXACT_KWH_PER_OP_DAY = Decimal("213.12") / Decimal("850")
DRONE_MODELED_ACTUAL_DAILY_KWH = Decimal("0.250729")
DRONE_MODELED_ACTUAL_WEEKLY_KWH = Decimal("1.504376")

OCE_FAB_DAILY_KWH = Decimal("3.6")
OCE_FAB_POWER_KW = Decimal("1.44")  # 3.6 kWh / 2.5 h (BAY-FAB-01)
OCE_FAB_START_MINUTE = 690  # 11:30
OCE_FAB_END_MINUTE = 840  # 14:00

OCE_MAINT_DAILY_KWH = Decimal("2.05")
OCE_MAINT_POWER_KW = Decimal("0.82")  # 2.05 kWh / 2.5 h (BAY-MAINT-01)
OCE_MAINT_START_MINUTE = 540  # 09:00
OCE_MAINT_END_MINUTE = 690  # 11:30

OCE_BAY_TOTAL_DAILY_KWH = OCE_FAB_DAILY_KWH + OCE_MAINT_DAILY_KWH  # 5.65 kWh/day

POCKET_PAL_BASE_HOURS_PER_WEEK = Decimal("28")
POCKET_PAL_BASE_HOURS_PER_DAY = Decimal("4")
POCKET_PAL_KWH_PER_OP_HOUR = Decimal("2")
POCKET_PAL_BASE_DAILY_KWH = Decimal("8")  # 4 h/day * 2 kWh/h
POCKET_PAL_BASE_POWER_KW = Decimal("2")  # 2 kW * 4 h in [10:00, 14:00]
POCKET_PAL_BASE_START_MINUTE = 600  # 10:00
POCKET_PAL_BASE_END_MINUTE = 840  # 14:00

POCKET_PAL_PLUS1_DELTA_HOURS_PER_WEEK = Decimal("42")
POCKET_PAL_PLUS1_DELTA_HOURS_PER_DAY = Decimal("6")
POCKET_PAL_PLUS1_DELTA_DAILY_KWH = Decimal("12")  # 6 h/day * 2 kWh/h
POCKET_PAL_PLUS1_TOTAL_DAILY_KWH = POCKET_PAL_BASE_DAILY_KWH + POCKET_PAL_PLUS1_DELTA_DAILY_KWH  # 20 kWh/day
POCKET_PAL_PLUS1_DELTA_POWER_KW = Decimal("4")  # 4 kW * 3 h in peak solar core [10:00, 13:00]
POCKET_PAL_PLUS1_DELTA_START_MINUTE = 600  # 10:00
POCKET_PAL_PLUS1_DELTA_END_MINUTE = 780  # 13:00

BIOPRINT_DAILY_KWH = Decimal("4.701548")
BIOPRINT_MIDDAY_START_MINUTE = 600  # 10:00 (4h inside [09:00, 14:00] => exact 1.175387 kW)
BIOPRINT_MIDDAY_END_MINUTE = 840  # 14:00
BIOPRINT_MIDDAY_HOURS = Decimal("4")
BIOPRINT_CONTINUOUS_HOURS = Decimal("24")
BIOPRINT_OUTAGE_4H_KWH = BIOPRINT_DAILY_KWH / Decimal("6")  # 0.783591333... -> 0.783591

BASE_MIDDAY_COMPOUND_KWH = (
    CTL01_DAILY_KWH
    + DRONE_RESERVED_DAILY_KWH
    + OCE_BAY_TOTAL_DAILY_KWH
    + POCKET_PAL_BASE_DAILY_KWH
    + BIOPRINT_DAILY_KWH
)  # 31.351548 kWh/day

PLUS1_MIDDAY_COMPOUND_KWH = (
    BASE_MIDDAY_COMPOUND_KWH + POCKET_PAL_PLUS1_DELTA_DAILY_KWH
)  # 43.351548 kWh/day

SCENARIO_CASE_IDS: tuple[str, ...] = (
    "base_midday_deferrable",
    "plus1_pocket_pal_midday_deferrable",
    "base_bio_continuous_24h",
    "plus1_pocket_pal_bio_continuous_24h",
)

# Operating profiles coupled against config/florida-elevated-humid-storm.json.
# Exact annual conservation: (4 * wet_season + 8 * dry_season) / 12 == baseline.
_SEASONAL_MICROGRID_PROFILES: dict[str, dict[str, Any]] = {
    "baseline": {
        "label": "Baseline annual reference (unmodified florida-elevated-humid-storm.json)",
        "months": list(ALL_MONTHS),
        "month_count": 12,
        "parameter_basis": "reference_fixture",
        "solar_scale": Decimal("1"),
        "dehumidification_kw": Decimal("15"),
        "outage_intervals": (15, 16, 17, 18),
        "rationale": (
            "Unmodified reference fixture config/florida-elevated-humid-storm.json "
            "(444 kWh/day solar, 170.2 kWh/day curtailed solar, 15 kW humid "
            "dehumidification / 20 kW base critical load, and 15:00-19:00 4-hour "
            "convective storm grid outage)."
        ),
    },
    "wet_season": {
        "label": "Wet season (Jun-Sep, humid convective storm profile)",
        "months": list(WET_SEASON_MONTHS),
        "month_count": int(WET_SEASON_MONTH_COUNT),
        "parameter_basis": "declared_assumption_seasonal_scaling",
        "solar_scale": Decimal("0.8"),
        "dehumidification_kw": Decimal("18"),
        "outage_intervals": (15, 16, 17, 18),
        "rationale": (
            "Synthetic Jun-Sep humid convective storm stress profile applying 0.8x "
            "solar attenuation (355.2 kWh/day, 78 kWh/day curtailed solar) for "
            "afternoon cloud build-up and elevated 18 kW dehumidification (23 kW "
            "base critical load) alongside the daily 15:00-19:00 4-hour convective "
            "storm grid outage."
        ),
    },
    "dry_season": {
        "label": "Dry season (Oct-May, clear-sky lower-humidity profile)",
        "months": list(DRY_SEASON_MONTHS),
        "month_count": int(DRY_SEASON_MONTH_COUNT),
        "parameter_basis": "declared_assumption_seasonal_scaling",
        "solar_scale": Decimal("1.1"),
        "dehumidification_kw": Decimal("13.5"),
        "outage_intervals": (),
        "rationale": (
            "Synthetic Oct-May clearer-sky dry-season profile applying 1.1x solar "
            "(488.4 kWh/day, 217.4 kWh/day curtailed solar) and reduced 13.5 kW "
            "dehumidification (18.5 kW base critical load) with nominal all-day "
            "grid availability; 2-hour (15:00-17:00) and 4-hour (15:00-19:00) "
            "contingency outages are evaluated separately in outage_sensitivity."
        ),
    },
}

_DRY_SEASON_CONTINGENCY_CASES: tuple[tuple[str, str, tuple[int, ...]], ...] = (
    (
        "dry_2h_contingency_1500_1700",
        "Dry-season 2-hour afternoon grid contingency outage (15:00-17:00)",
        (15, 16),
    ),
    (
        "dry_4h_storm_1500_1900",
        "Dry-season 4-hour full storm outage comparison (15:00-19:00)",
        (15, 16, 17, 18),
    ),
)

_SCENARIO_CASE_SPECS: dict[str, dict[str, Any]] = {
    "base_midday_deferrable": {
        "label": (
            "Base Florida campus compound load (31.351548 kWh/day) fully scheduled "
            "inside midday solar window [09:00, 14:00]"
        ),
        "pocket_pal_variant": "baseline_28h_wk",
        "bioprinting_mode": "deferrable_midday",
        "plus1_pocket_pal": False,
        "bio_continuous_24h": False,
    },
    "plus1_pocket_pal_midday_deferrable": {
        "label": (
            "+1 Pocket Pal stress compound load (43.351548 kWh/day) fully scheduled "
            "inside midday solar window [09:00, 14:00]"
        ),
        "pocket_pal_variant": "plus1_unit_70h_wk",
        "bioprinting_mode": "deferrable_midday",
        "plus1_pocket_pal": True,
        "bio_continuous_24h": False,
    },
    "base_bio_continuous_24h": {
        "label": (
            "Base campus midday loads (26.65 kWh/day) + continuous 24h non-deferrable "
            "bioprinting-workbench critical bench load (4.701548 kWh/day across 15:00-19:00 storm outage)"
        ),
        "pocket_pal_variant": "baseline_28h_wk",
        "bioprinting_mode": "continuous_24h_non_deferrable",
        "plus1_pocket_pal": False,
        "bio_continuous_24h": True,
    },
    "plus1_pocket_pal_bio_continuous_24h": {
        "label": (
            "+1 Pocket Pal campus midday loads (38.65 kWh/day) + continuous 24h "
            "non-deferrable bioprinting-workbench critical bench load (4.701548 kWh/day across 15:00-19:00 storm outage)"
        ),
        "pocket_pal_variant": "plus1_unit_70h_wk",
        "bioprinting_mode": "continuous_24h_non_deferrable",
        "plus1_pocket_pal": True,
        "bio_continuous_24h": True,
    },
}

# Two dedicated deep-space-ship microgravity capillary/porous-tube hydroponics
# tasks preserved identically from settlement-004 and tied to habitat-resource-sandbox
# Ledger 4 (microgravity_fluid_and_ventilation_separation).
DEEP_SPACE_HYDRO_TASK_SPECS: tuple[dict[str, Any], ...] = (
    {
        "slug": "deep-space-capillary-hydroponics-planting-harvesting",
        "title": (
            "Deep-space microgravity capillary porous-tube hydroponics seeding, "
            "pruning, and harvesting (Ledger 4 microgravity_fluid_and_ventilation_separation)"
        ),
        "site_ids": (DEEP_SPACE_SITE_ID,),
        "required_skills": ("planting_harvesting",),
        "safety_class": "S1_supervised_low_risk",
        "hours_per_week": Decimal("3"),
        "source_ref": "docs/crop-system-matrix.md",
    },
    {
        "slug": "deep-space-capillary-hydroponics-irrigation-maintenance",
        "title": (
            "Deep-space microgravity porous-tube capillary root-zone irrigation, "
            "negative matric-pressure (0.5-3.0 kPa), and membrane degasser "
            "liquid-handling maintenance (Ledger 4 microgravity_fluid_and_ventilation_separation)"
        ),
        "site_ids": (DEEP_SPACE_SITE_ID,),
        "required_skills": ("irrigation_maintenance", "liquid_handling"),
        "safety_class": "S2_human_in_loop",
        "hours_per_week": Decimal("2"),
        "source_ref": "docs/water-energy-model.md",
    },
)


def _fmt_hhmm(minute: int) -> str:
    if not isinstance(minute, int) or isinstance(minute, bool) or not 0 <= minute <= 1440:
        raise ContractError(f"invalid minute of day: {minute!r}")
    return f"{minute // 60:02d}:{minute % 60:02d}"


def _dec(value: int | float | str | Decimal) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _pct_from_fraction(fraction: Decimal) -> str:
    """Format a 6-dp ratio as an exact matching percentage string (100 * rounded fraction)."""
    return fmt_decimal(Decimal(fmt_decimal(fraction)) * Decimal("100"))


def _check_expected_sha(actual: str, expected: str | None, label: str) -> None:
    if expected is None:
        return
    if actual != expected.lower():
        raise ContractError(
            f"{label} SHA-256 mismatch: expected {expected.lower()}, got {actual}"
        )


def _repo_relpath(path: Path) -> str:
    resolved = path.resolve()
    root = REPO_ROOT.resolve()
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _weighted_annual(wet: Decimal, dry: Decimal) -> Decimal:
    return (
        WET_SEASON_MONTH_COUNT * wet + DRY_SEASON_MONTH_COUNT * dry
    ) / TOTAL_MONTH_COUNT


def _conservation_entry(base: Decimal, wet: Decimal, dry: Decimal) -> dict[str, Any]:
    weighted = _weighted_annual(wet, dry)
    return {
        "baseline": fmt_decimal(base),
        "wet_season": fmt_decimal(wet),
        "dry_season": fmt_decimal(dry),
        "annual_weighted": fmt_decimal(weighted),
        "matches_baseline": fmt_decimal(weighted) == fmt_decimal(base),
    }


def _apply_microgrid_profile(
    base_indoor_cfg: dict[str, Any],
    *,
    solar_scale: Decimal,
    dehumidification_kw: Decimal,
    outage_intervals: tuple[int, ...],
) -> dict[str, Any]:
    cfg = copy.deepcopy(base_indoor_cfg)
    cfg["solar"]["power_kw_by_interval"] = [
        float((_dec(v) * solar_scale).quantize(Decimal("0.000001")))
        for v in cfg["solar"]["power_kw_by_interval"]
    ]
    matched_dehum = False
    for load in cfg["continuous_loads"]:
        if load["name"] == DEHUMIDIFICATION_LOAD_NAME:
            load["power_kw"] = float(dehumidification_kw)
            matched_dehum = True
    if not matched_dehum:
        raise ContractError(
            f"indoor fixture missing continuous load {DEHUMIDIFICATION_LOAD_NAME!r}"
        )
    outage_set = set(outage_intervals)
    cfg["grid"]["available_by_interval"] = [
        idx not in outage_set for idx in range(cfg["intervals"]["count"])
    ]
    return cfg


def _extract_and_verify_calendar_charging(calendar_doc: dict[str, Any]) -> None:
    """Verify settlement-003 calendar anchors CTL-01 (12 kWh/d) and drone dock (1 kWh/d)."""
    if not isinstance(calendar_doc, dict):
        raise ContractError("weekly operations calendar must be a JSON object")
    if calendar_doc.get("schema") != "floridafarm-weekly-operations-calendar/1":
        raise ContractError(
            f"unexpected calendar schema: {calendar_doc.get('schema')!r}"
        )
    if calendar_doc.get("operating_days") != list(OPERATING_DAYS):
        raise ContractError("calendar operating_days must match Monday..Saturday")
    seasons = calendar_doc.get("seasons")
    if not isinstance(seasons, dict) or not set(SEASON_IDS).issubset(seasons.keys()):
        raise ContractError("calendar missing required baseline/wet_season/dry_season entries")
    days = seasons["baseline"].get("days")
    if not isinstance(days, list) or len(days) != len(OPERATING_DAYS):
        raise ContractError("calendar baseline.days must have 6 operating days")
    blocks = days[0].get("charging_blocks", [])
    by_class = {b["performer_class"]: b for b in blocks}
    if "construction_equipment" not in by_class or "drone" not in by_class:
        raise ContractError("calendar missing CTL-01 or drone charging blocks")
    ctl = by_class["construction_equipment"]
    drn = by_class["drone"]
    if (
        parse_nonneg_decimal_str(ctl["energy_kwh"]) != CTL01_DAILY_KWH
        or int(ctl["start_minute"]) != CTL01_START_MINUTE
        or int(ctl["end_minute"]) != CTL01_END_MINUTE
    ):
        raise ContractError("calendar CTL-01 charging block drifted from 12 kWh in [600, 690]")
    if (
        parse_nonneg_decimal_str(drn["energy_kwh"]) != DRONE_RESERVED_DAILY_KWH
        or int(drn["start_minute"]) != DRONE_START_MINUTE
        or int(drn["end_minute"]) != DRONE_END_MINUTE
    ):
        raise ContractError("calendar drone dock block drifted from 1 kWh in [690, 750]")


def _build_dispatch_components(
    *,
    plus1_pocket_pal: bool,
    bio_continuous_24h: bool,
    use_drone_actual: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (timer_components, continuous_components) for a compound stress case."""
    drone_power_kw = (
        DRONE_MODELED_ACTUAL_DAILY_KWH if use_drone_actual else DRONE_RESERVED_POWER_KW
    )
    drone_energy_kwh = (
        DRONE_MODELED_ACTUAL_DAILY_KWH if use_drone_actual else DRONE_RESERVED_DAILY_KWH
    )

    timers: list[dict[str, Any]] = [
        {
            "component_id": "ctl01_charging",
            "repo": "open-construction-equipment",
            "name": "compound midday: CTL-01 charging (10:00-11:30)",
            "power_kw": CTL01_POWER_KW,
            "daily_kwh": CTL01_DAILY_KWH,
            "start_minute": CTL01_START_MINUTE,
            "end_minute": CTL01_END_MINUTE,
            "criticality": "noncritical",
        },
        {
            "component_id": "drone_dock",
            "repo": "follow-me-drone-agent",
            "name": "compound midday: follow-me-drone-agent dock (11:30-12:30)",
            "power_kw": drone_power_kw,
            "daily_kwh": drone_energy_kwh,
            "start_minute": DRONE_START_MINUTE,
            "end_minute": DRONE_END_MINUTE,
            "criticality": "noncritical",
        },
        {
            "component_id": "oce_fab_bay_maint",
            "repo": "open-construction-equipment",
            "name": "compound midday: OCE BAY-MAINT-01 terrestrial maintenance (09:00-11:30)",
            "power_kw": OCE_MAINT_POWER_KW,
            "daily_kwh": OCE_MAINT_DAILY_KWH,
            "start_minute": OCE_MAINT_START_MINUTE,
            "end_minute": OCE_MAINT_END_MINUTE,
            "criticality": "noncritical",
        },
        {
            "component_id": "oce_fab_bay_fab",
            "repo": "open-construction-equipment",
            "name": "compound midday: OCE BAY-FAB-01 terrestrial fabrication (11:30-14:00)",
            "power_kw": OCE_FAB_POWER_KW,
            "daily_kwh": OCE_FAB_DAILY_KWH,
            "start_minute": OCE_FAB_START_MINUTE,
            "end_minute": OCE_FAB_END_MINUTE,
            "criticality": "noncritical",
        },
        {
            "component_id": "pocket_pal_baseline",
            "repo": "humanoid-robotics",
            "name": "compound midday: Pocket Pal baseline charging (10:00-14:00)",
            "power_kw": POCKET_PAL_BASE_POWER_KW,
            "daily_kwh": POCKET_PAL_BASE_DAILY_KWH,
            "start_minute": POCKET_PAL_BASE_START_MINUTE,
            "end_minute": POCKET_PAL_BASE_END_MINUTE,
            "criticality": "noncritical",
        },
    ]

    if plus1_pocket_pal:
        timers.append(
            {
                "component_id": "pocket_pal_plus1_unit",
                "repo": "humanoid-robotics",
                "name": "compound midday: Pocket Pal +1-unit stress charging (10:00-13:00)",
                "power_kw": POCKET_PAL_PLUS1_DELTA_POWER_KW,
                "daily_kwh": POCKET_PAL_PLUS1_DELTA_DAILY_KWH,
                "start_minute": POCKET_PAL_PLUS1_DELTA_START_MINUTE,
                "end_minute": POCKET_PAL_PLUS1_DELTA_END_MINUTE,
                "criticality": "noncritical",
            }
        )

    continuous: list[dict[str, Any]] = []
    if bio_continuous_24h:
        continuous.append(
            {
                "component_id": "bioprinting_workbench_continuous_24h",
                "repo": "bioprinting-workbench",
                "name": "compound 24h critical: bioprinting-workbench continuous bench load",
                "power_kw": BIOPRINT_DAILY_KWH / BIOPRINT_CONTINUOUS_HOURS,
                "daily_kwh": BIOPRINT_DAILY_KWH,
                "criticality": "critical",
            }
        )
    else:
        timers.append(
            {
                "component_id": "bioprinting_workbench_midday",
                "repo": "bioprinting-workbench",
                "name": "compound midday: bioprinting-workbench deferrable bench load (10:00-14:00)",
                "power_kw": BIOPRINT_DAILY_KWH / BIOPRINT_MIDDAY_HOURS,
                "daily_kwh": BIOPRINT_DAILY_KWH,
                "start_minute": BIOPRINT_MIDDAY_START_MINUTE,
                "end_minute": BIOPRINT_MIDDAY_END_MINUTE,
                "criticality": "noncritical",
            }
        )

    return timers, continuous


def _attach_compound_loads(
    uncoupled_cfg: dict[str, Any],
    timers: list[dict[str, Any]],
    continuous: list[dict[str, Any]],
) -> dict[str, Any]:
    coupled = copy.deepcopy(uncoupled_cfg)
    for item in timers:
        coupled["timers"].append(
            {
                "name": item["name"],
                "power_kw": float(item["power_kw"]),
                "criticality": item["criticality"],
                "source_label": (
                    f"settlement-005 synthetic compound campus load from {item['repo']} "
                    "(R0 declared_assumption)"
                ),
                "schedule": [
                    {
                        "start_minute": int(item["start_minute"]),
                        "end_minute": int(item["end_minute"]),
                    }
                ],
            }
        )
    for item in continuous:
        coupled["continuous_loads"].append(
            {
                "name": item["name"],
                "power_kw": float(item["power_kw"]),
                "criticality": item["criticality"],
                "source_label": (
                    f"settlement-005 synthetic continuous 24h critical bench load from "
                    f"{item['repo']} (R0 declared_assumption)"
                ),
            }
        )
    return coupled


def _interval_component_kwh(
    comp: dict[str, Any], iv_start: int, iv_end: int
) -> Decimal:
    if "start_minute" not in comp:
        return comp["power_kw"] * (Decimal(iv_end - iv_start) / Decimal(60))
    left = max(iv_start, int(comp["start_minute"]))
    right = min(iv_end, int(comp["end_minute"]))
    if left >= right:
        return Decimal("0")
    return comp["power_kw"] * (Decimal(right - left) / Decimal(60))


def _evaluate_compound_case_profile(
    base_indoor_cfg: dict[str, Any],
    *,
    solar_scale: Decimal,
    dehumidification_kw: Decimal,
    outage_intervals: tuple[int, ...],
    plus1_pocket_pal: bool,
    bio_continuous_24h: bool,
    use_drone_actual: bool = False,
) -> dict[str, Any]:
    """Run paired uncoupled vs compound-coupled ``simulate_day`` replays."""
    uncoupled_cfg = _apply_microgrid_profile(
        base_indoor_cfg,
        solar_scale=solar_scale,
        dehumidification_kw=dehumidification_kw,
        outage_intervals=outage_intervals,
    )
    timers, continuous = _build_dispatch_components(
        plus1_pocket_pal=plus1_pocket_pal,
        bio_continuous_24h=bio_continuous_24h,
        use_drone_actual=use_drone_actual,
    )
    coupled_cfg = _attach_compound_loads(uncoupled_cfg, timers, continuous)

    sim_u = simulate_day(uncoupled_cfg)
    sim_c = simulate_day(coupled_cfg)
    eu = sim_u["energy_summary"]
    ec = sim_c["energy_summary"]
    wu = sim_u["water_summary"]
    wc = sim_c["water_summary"]
    bat_cfg = uncoupled_cfg["battery"]

    floor_kwh = _dec(bat_cfg["minimum_charge_kwh"])
    cap_kwh = _dec(bat_cfg["capacity_kwh"])
    discharge_eff = _dec(bat_cfg["discharge_efficiency"])

    curt_before = _dec(eu["solar_curtailed_kwh"])
    curt_after = _dec(ec["solar_curtailed_kwh"])
    curt_used = curt_before - curt_after
    solar_avail = _dec(eu["solar_available_kwh"])

    all_comps = timers + continuous
    compound_requested = sum((c["daily_kwh"] for c in all_comps), Decimal("0"))

    extra_grid_loads = _dec(ec["grid_to_loads_kwh"]) - _dec(eu["grid_to_loads_kwh"])
    extra_grid_battery = _dec(ec["grid_to_battery_kwh"]) - _dec(eu["grid_to_battery_kwh"])
    extra_battery_loads = _dec(ec["battery_to_loads_kwh"]) - _dec(eu["battery_to_loads_kwh"])
    uncoupled_crit_shed = _dec(eu["shed_critical_kwh"])
    coupled_crit_shed = _dec(ec["shed_critical_kwh"])
    inc_crit_shed = coupled_crit_shed - uncoupled_crit_shed
    inc_noncrit_shed = _dec(ec["shed_noncritical_kwh"]) - _dec(eu["shed_noncritical_kwh"])

    # Exact daily compound energy accounting check.
    accounted_total = (
        curt_used
        + extra_grid_loads
        + extra_battery_loads
        + inc_crit_shed
        + inc_noncrit_shed
    )
    if fmt_decimal(accounted_total) != fmt_decimal(compound_requested):
        raise ContractError(
            f"compound daily energy balance mismatch: requested {fmt_decimal(compound_requested)} "
            f"vs accounted {fmt_decimal(accounted_total)}"
        )

    # Per-interval surplus ledger across all intervals with uncoupled curtailed solar or midday load.
    surplus_ledger: list[dict[str, Any]] = []
    for idx, (iv_u, iv_c) in enumerate(zip(sim_u["intervals"], sim_c["intervals"])):
        iv_start = int(iv_u["start_minute"])
        iv_end = int(iv_u["end_minute"])
        curt_u = _dec(iv_u["solar_curtailed_kwh"])
        curt_c = _dec(iv_c["solar_curtailed_kwh"])
        in_midday = MIDDAY_WINDOW_START_MINUTE <= iv_start < MIDDAY_WINDOW_END_MINUTE
        if curt_u <= 0 and not in_midday:
            continue

        ctl01_iv = Decimal("0")
        drone_iv = Decimal("0")
        fab_bay_iv = Decimal("0")
        pocket_pal_iv = Decimal("0")
        bio_iv = Decimal("0")
        for comp in all_comps:
            draw = _interval_component_kwh(comp, iv_start, iv_end)
            cid = comp["component_id"]
            if cid == "ctl01_charging":
                ctl01_iv += draw
            elif cid == "drone_dock":
                drone_iv += draw
            elif cid in ("oce_fab_bay_maint", "oce_fab_bay_fab"):
                fab_bay_iv += draw
            elif cid in ("pocket_pal_baseline", "pocket_pal_plus1_unit"):
                pocket_pal_iv += draw
            elif cid in ("bioprinting_workbench_midday", "bioprinting_workbench_continuous_24h"):
                bio_iv += draw
            else:
                raise ContractError(f"unknown compound load component: {cid!r}")

        req_iv = ctl01_iv + drone_iv + fab_bay_iv + pocket_pal_iv + bio_iv
        curt_delta_iv = curt_u - curt_c
        bat_charge_shift_iv = _dec(iv_c["solar_to_battery_kwh"]) - _dec(iv_u["solar_to_battery_kwh"])
        grid_delta_iv = _dec(iv_c["grid_to_loads_kwh"]) - _dec(iv_u["grid_to_loads_kwh"])
        iv_share = (curt_delta_iv / curt_u) if curt_u > 0 else Decimal("0")

        surplus_ledger.append(
            {
                "interval_index": idx,
                "start_minute": iv_start,
                "end_minute": iv_end,
                "start_hhmm": _fmt_hhmm(iv_start),
                "end_hhmm": _fmt_hhmm(iv_end),
                "grid_available": bool(iv_c["grid_available"]),
                "solar_available_kwh": fmt_decimal(_dec(iv_u["solar_available_kwh"])),
                "curtailed_before_compound_kwh": fmt_decimal(curt_u),
                "ctl01_charging_kwh": fmt_decimal(ctl01_iv),
                "drone_dock_kwh": fmt_decimal(drone_iv),
                "oce_fab_bay_kwh": fmt_decimal(fab_bay_iv),
                "pocket_pal_charging_kwh": fmt_decimal(pocket_pal_iv),
                "bioprinting_workbench_kwh": fmt_decimal(bio_iv),
                "total_compound_load_kwh": fmt_decimal(req_iv),
                "solar_to_battery_shift_kwh": fmt_decimal(bat_charge_shift_iv),
                "curtailed_solar_absorbed_kwh": fmt_decimal(curt_delta_iv),
                "additional_grid_import_kwh": fmt_decimal(grid_delta_iv),
                "curtailed_after_compound_kwh": fmt_decimal(curt_c),
                "interval_curtailed_share_pct": _pct_from_fraction(iv_share),
                "battery_charge_end_kwh": fmt_decimal(_dec(iv_c["battery_charge_end_kwh"])),
            }
        )

    max_bat_delta = max(
        abs(_dec(iv_c["battery_charge_end_kwh"]) - _dec(iv_u["battery_charge_end_kwh"]))
        for iv_u, iv_c in zip(sim_u["intervals"], sim_c["intervals"])
    )

    share_curt = (curt_used / curt_before) if curt_before > 0 else Decimal("0")
    share_solar = (curt_used / solar_avail) if solar_avail > 0 else Decimal("0")

    init_soc = _dec(ec["battery_initial_charge_kwh"])
    soc_0900 = _dec(sim_c["intervals"][8]["battery_charge_end_kwh"])
    soc_1400 = _dec(sim_c["intervals"][13]["battery_charge_end_kwh"])
    soc_1500 = _dec(sim_c["intervals"][14]["battery_charge_end_kwh"])
    min_soc_u = min(_dec(iv["battery_charge_end_kwh"]) for iv in sim_u["intervals"])
    min_soc_c = min(_dec(iv["battery_charge_end_kwh"]) for iv in sim_c["intervals"])
    final_soc = _dec(ec["battery_final_charge_kwh"])

    outage_crit_req_u = sum(
        (_dec(iv["requested_critical_kwh"]) for iv in sim_u["intervals"] if not iv["grid_available"]),
        Decimal("0"),
    )
    outage_crit_req_c = sum(
        (_dec(iv["requested_critical_kwh"]) for iv in sim_c["intervals"] if not iv["grid_available"]),
        Decimal("0"),
    )
    outage_bat_deliv_c = sum(
        (_dec(iv["battery_to_loads_kwh"]) for iv in sim_c["intervals"] if not iv["grid_available"]),
        Decimal("0"),
    )

    base_crit_load_kw = sum(
        (_dec(ld["power_kw"]) for ld in uncoupled_cfg["continuous_loads"] if ld["criticality"] == "critical"),
        Decimal("0"),
    )
    eff_crit_load_kw = sum(
        (_dec(ld["power_kw"]) for ld in coupled_cfg["continuous_loads"] if ld["criticality"] == "critical"),
        Decimal("0"),
    )

    outage_win = (
        {
            "start_minute": min(outage_intervals) * 60,
            "end_minute": (max(outage_intervals) + 1) * 60,
            "start_hhmm": _fmt_hhmm(min(outage_intervals) * 60),
            "end_hhmm": _fmt_hhmm((max(outage_intervals) + 1) * 60),
            "duration_hours": fmt_decimal(Decimal(len(outage_intervals))),
        }
        if outage_intervals
        else {
            "start_minute": None,
            "end_minute": None,
            "start_hhmm": None,
            "end_hhmm": None,
            "duration_hours": "0",
        }
    )

    water_short_u = _dec(wu["shortfall_l"])
    water_short_c = _dec(wc["shortfall_l"])
    water_short_delta = water_short_c - water_short_u

    return {
        "base_critical_load_kw": fmt_decimal(base_crit_load_kw),
        "effective_critical_load_kw": fmt_decimal(eff_crit_load_kw),
        "outage_window": outage_win,
        "daily_coupling": {
            "solar_available_kwh": fmt_decimal(solar_avail),
            "uncoupled_solar_to_loads_kwh": fmt_decimal(_dec(eu["solar_to_loads_kwh"])),
            "uncoupled_solar_to_battery_kwh": fmt_decimal(_dec(eu["solar_to_battery_kwh"])),
            "curtailed_solar_before_compound_kwh": fmt_decimal(curt_before),
            "compound_load_requested_kwh": fmt_decimal(compound_requested),
            "curtailed_solar_absorbed_kwh": fmt_decimal(curt_used),
            "curtailed_solar_after_compound_kwh": fmt_decimal(curt_after),
            "curtailed_solar_headroom_kwh": fmt_decimal(curt_after),
            "compound_share_of_curtailed_solar_fraction": fmt_decimal(share_curt),
            "compound_share_of_curtailed_solar_pct": _pct_from_fraction(share_curt),
            "compound_share_of_total_solar_fraction": fmt_decimal(share_solar),
            "compound_share_of_total_solar_pct": _pct_from_fraction(share_solar),
            "additional_grid_import_for_loads_kwh": fmt_decimal(extra_grid_loads),
            "additional_grid_import_for_battery_recovery_kwh": fmt_decimal(extra_grid_battery),
            "additional_battery_to_loads_kwh": fmt_decimal(extra_battery_loads),
            "incremental_critical_shed_kwh": fmt_decimal(inc_crit_shed),
            "incremental_noncritical_shed_kwh": fmt_decimal(inc_noncrit_shed),
            "max_battery_soc_delta_kwh": fmt_decimal(max_bat_delta),
            "zero_grid_import_and_zero_soc_degradation": (
                fmt_decimal(extra_grid_loads) == "0"
                and fmt_decimal(extra_grid_battery) == "0"
                and fmt_decimal(max_bat_delta) == "0"
                and fmt_decimal(inc_crit_shed) == "0"
            ),
            "energy_balance_max_residual_kwh": fmt_decimal(
                _dec(ec["energy_balance_max_residual_kwh"])
            ),
            "midday_surplus_ledger": surplus_ledger,
        },
        "battery_and_outage_impact": {
            "capacity_kwh": fmt_decimal(cap_kwh),
            "minimum_reserve_floor_kwh": fmt_decimal(floor_kwh),
            "initial_soc_kwh": fmt_decimal(init_soc),
            "soc_at_0900_kwh": fmt_decimal(soc_0900),
            "soc_at_1400_kwh": fmt_decimal(soc_1400),
            "pre_storm_soc_at_1500_kwh": fmt_decimal(soc_1500),
            "pre_storm_headroom_at_1500_kwh": fmt_decimal(soc_1500 - floor_kwh),
            "pre_storm_deliverable_kwh": fmt_decimal((soc_1500 - floor_kwh) * discharge_eff),
            "uncoupled_minimum_daily_soc_kwh": fmt_decimal(min_soc_u),
            "coupled_minimum_daily_soc_kwh": fmt_decimal(min_soc_c),
            "coupled_minimum_daily_headroom_kwh": fmt_decimal(min_soc_c - floor_kwh),
            "max_battery_soc_delta_kwh": fmt_decimal(max_bat_delta),
            "reaches_reserve_floor": min_soc_c <= floor_kwh,
            "outage_intervals": int(ec["outage_intervals"]),
            "uncoupled_outage_critical_requested_kwh": fmt_decimal(outage_crit_req_u),
            "coupled_outage_critical_requested_kwh": fmt_decimal(outage_crit_req_c),
            "outage_battery_delivered_kwh": fmt_decimal(outage_bat_deliv_c),
            "uncoupled_outage_critical_shed_kwh": fmt_decimal(uncoupled_crit_shed),
            "coupled_outage_critical_shed_kwh": fmt_decimal(coupled_crit_shed),
            "incremental_outage_critical_shed_kwh": fmt_decimal(inc_crit_shed),
            "coupled_outage_noncritical_shed_kwh": fmt_decimal(_dec(ec["shed_noncritical_kwh"])),
            "end_of_day_soc_kwh": fmt_decimal(final_soc),
            "end_of_day_headroom_kwh": fmt_decimal(final_soc - floor_kwh),
            "battery_recovery_target_met": bool(ec["battery_recovery_target_met"]),
            "grid_to_battery_recovery_kwh": fmt_decimal(_dec(ec["grid_to_battery_kwh"])),
            "uncoupled_water_power_coupled_shortfall_l": fmt_decimal(water_short_u),
            "coupled_water_power_coupled_shortfall_l": fmt_decimal(water_short_c),
            "incremental_water_shortfall_l": fmt_decimal(water_short_delta),
        },
    }


def _build_campus_load_catalog() -> dict[str, Any]:
    op_days = Decimal(len(OPERATING_DAYS))
    week_days = Decimal(7)
    drone_unused_day = DRONE_RESERVED_DAILY_KWH - DRONE_MODELED_ACTUAL_DAILY_KWH
    drone_unused_wk = (DRONE_RESERVED_DAILY_KWH * op_days) - DRONE_MODELED_ACTUAL_WEEKLY_KWH
    drone_util_frac = DRONE_MODELED_ACTUAL_EXACT_KWH_PER_OP_DAY / DRONE_RESERVED_DAILY_KWH

    base_actual_day = BASE_MIDDAY_COMPOUND_KWH - drone_unused_day
    plus1_actual_day = PLUS1_MIDDAY_COMPOUND_KWH - drone_unused_day

    return {
        "active_bio_lab_repos": list(BIO_LAB_REPOS),
        "retired_bio_lab_repos_excluded": [
            r for r in RETIRED_REPOS if r in ("open-perfusion-rig", "organoid-oxygen-lab", "organoid-phenotyping")
        ],
        "loads": [
            {
                "load_id": "ctl01_charging",
                "repo": "open-construction-equipment",
                "zone_id": "fabrication-yard",
                "asset_label": "OCE-CTL-01 electric tracked loader (BF-001)",
                "criticality_midday": "noncritical",
                "deferrable": True,
                "daily_energy_kwh": fmt_decimal(CTL01_DAILY_KWH),
                "weekly_operating_days_energy_kwh": fmt_decimal(CTL01_DAILY_KWH * op_days),
                "operating_days_per_week": int(op_days),
                "midday_window": {
                    "start_minute": CTL01_START_MINUTE,
                    "end_minute": CTL01_END_MINUTE,
                    "start_hhmm": _fmt_hhmm(CTL01_START_MINUTE),
                    "end_hhmm": _fmt_hhmm(CTL01_END_MINUTE),
                    "duration_hours": "1.5",
                    "power_kw": fmt_decimal(CTL01_POWER_KW),
                },
                "source_ref": "examples/settlement-003/weekly-operations-calendar.json",
                "status": "declared_assumption",
            },
            {
                "load_id": "follow_me_drone_dock",
                "repo": "follow-me-drone-agent",
                "zone_id": "drone-ops",
                "asset_label": "Follow-me drone LiPo charging dock (reserved vs modeled actual)",
                "criticality_midday": "noncritical",
                "deferrable": True,
                "reserved_energy_kwh_per_op_day": fmt_decimal(DRONE_RESERVED_DAILY_KWH),
                "reserved_energy_kwh_per_week": fmt_decimal(DRONE_RESERVED_DAILY_KWH * op_days),
                "modeled_actual_energy_kwh_per_op_day": fmt_decimal(DRONE_MODELED_ACTUAL_DAILY_KWH),
                "modeled_actual_energy_kwh_per_week": fmt_decimal(DRONE_MODELED_ACTUAL_WEEKLY_KWH),
                "modeled_utilization_fraction": fmt_decimal(drone_util_frac),
                "modeled_utilization_pct": _pct_from_fraction(drone_util_frac),
                "unused_reserved_kwh_per_op_day": fmt_decimal(drone_unused_day),
                "unused_reserved_kwh_per_week": fmt_decimal(drone_unused_wk),
                "daily_energy_kwh": fmt_decimal(DRONE_RESERVED_DAILY_KWH),
                "operating_days_per_week": int(op_days),
                "midday_window": {
                    "start_minute": DRONE_START_MINUTE,
                    "end_minute": DRONE_END_MINUTE,
                    "start_hhmm": _fmt_hhmm(DRONE_START_MINUTE),
                    "end_hhmm": _fmt_hhmm(DRONE_END_MINUTE),
                    "duration_hours": "1",
                    "power_kw": fmt_decimal(DRONE_RESERVED_POWER_KW),
                },
                "source_ref": "examples/settlement-003/weekly-operations-calendar.json",
                "cross_repo_reconciliation_ref": "follow-me-drone-agent:examples/settlement-004/spares-fab-coupling.json",
                "status": "declared_assumption",
            },
            {
                "load_id": "oce_terrestrial_fabrication_bay",
                "repo": "open-construction-equipment",
                "zone_id": "fabrication-yard",
                "asset_label": "Terrestrial fabrication & maintenance bay (BAY-MAINT-01 + BAY-FAB-01)",
                "criticality_midday": "noncritical",
                "deferrable": True,
                "daily_energy_kwh": fmt_decimal(OCE_BAY_TOTAL_DAILY_KWH),
                "fabrication_energy_kwh_per_day": fmt_decimal(OCE_FAB_DAILY_KWH),
                "maintenance_energy_kwh_per_day": fmt_decimal(OCE_MAINT_DAILY_KWH),
                "weekly_6op_energy_kwh": fmt_decimal(OCE_BAY_TOTAL_DAILY_KWH * op_days),
                "weekly_7d_energy_kwh": fmt_decimal(OCE_BAY_TOTAL_DAILY_KWH * week_days),
                "sub_blocks": [
                    {
                        "station_id": "BAY-MAINT-01",
                        "role": "equipment_maintenance",
                        "start_minute": OCE_MAINT_START_MINUTE,
                        "end_minute": OCE_MAINT_END_MINUTE,
                        "start_hhmm": _fmt_hhmm(OCE_MAINT_START_MINUTE),
                        "end_hhmm": _fmt_hhmm(OCE_MAINT_END_MINUTE),
                        "duration_hours": "2.5",
                        "power_kw": fmt_decimal(OCE_MAINT_POWER_KW),
                        "daily_energy_kwh": fmt_decimal(OCE_MAINT_DAILY_KWH),
                    },
                    {
                        "station_id": "BAY-FAB-01",
                        "role": "fabrication_bay_time",
                        "start_minute": OCE_FAB_START_MINUTE,
                        "end_minute": OCE_FAB_END_MINUTE,
                        "start_hhmm": _fmt_hhmm(OCE_FAB_START_MINUTE),
                        "end_hhmm": _fmt_hhmm(OCE_FAB_END_MINUTE),
                        "duration_hours": "2.5",
                        "power_kw": fmt_decimal(OCE_FAB_POWER_KW),
                        "daily_energy_kwh": fmt_decimal(OCE_FAB_DAILY_KWH),
                    },
                ],
                "cross_repo_reference": "open-construction-equipment:examples/settlement-002/fab-schedule.json",
                "status": "declared_assumption",
            },
            {
                "load_id": "humanoid_pocket_pal_charging",
                "repo": "humanoid-robotics",
                "zone_id": "robotics-bay",
                "asset_label": "Pocket Pal humanoid charging (baseline 28 h/wk and +1-unit stress 70 h/wk)",
                "criticality_midday": "noncritical",
                "deferrable": True,
                "energy_rate_kwh_per_operating_hour": fmt_decimal(POCKET_PAL_KWH_PER_OP_HOUR),
                "baseline": {
                    "operating_hours_per_week": fmt_decimal(POCKET_PAL_BASE_HOURS_PER_WEEK),
                    "operating_hours_per_day": fmt_decimal(POCKET_PAL_BASE_HOURS_PER_DAY),
                    "daily_energy_kwh": fmt_decimal(POCKET_PAL_BASE_DAILY_KWH),
                    "weekly_7d_energy_kwh": fmt_decimal(POCKET_PAL_BASE_DAILY_KWH * week_days),
                    "midday_window": {
                        "start_minute": POCKET_PAL_BASE_START_MINUTE,
                        "end_minute": POCKET_PAL_BASE_END_MINUTE,
                        "start_hhmm": _fmt_hhmm(POCKET_PAL_BASE_START_MINUTE),
                        "end_hhmm": _fmt_hhmm(POCKET_PAL_BASE_END_MINUTE),
                        "duration_hours": "4",
                        "power_kw": fmt_decimal(POCKET_PAL_BASE_POWER_KW),
                    },
                },
                "plus1_unit_stress": {
                    "incremental_operating_hours_per_week": fmt_decimal(POCKET_PAL_PLUS1_DELTA_HOURS_PER_WEEK),
                    "incremental_operating_hours_per_day": fmt_decimal(POCKET_PAL_PLUS1_DELTA_HOURS_PER_DAY),
                    "incremental_daily_energy_kwh": fmt_decimal(POCKET_PAL_PLUS1_DELTA_DAILY_KWH),
                    "total_operating_hours_per_week": fmt_decimal(
                        POCKET_PAL_BASE_HOURS_PER_WEEK + POCKET_PAL_PLUS1_DELTA_HOURS_PER_WEEK
                    ),
                    "total_daily_energy_kwh": fmt_decimal(POCKET_PAL_PLUS1_TOTAL_DAILY_KWH),
                    "total_weekly_7d_energy_kwh": fmt_decimal(POCKET_PAL_PLUS1_TOTAL_DAILY_KWH * week_days),
                    "incremental_midday_window": {
                        "start_minute": POCKET_PAL_PLUS1_DELTA_START_MINUTE,
                        "end_minute": POCKET_PAL_PLUS1_DELTA_END_MINUTE,
                        "start_hhmm": _fmt_hhmm(POCKET_PAL_PLUS1_DELTA_START_MINUTE),
                        "end_hhmm": _fmt_hhmm(POCKET_PAL_PLUS1_DELTA_END_MINUTE),
                        "duration_hours": "3",
                        "power_kw": fmt_decimal(POCKET_PAL_PLUS1_DELTA_POWER_KW),
                    },
                },
                "cross_repo_reference": "humanoid-robotics:examples/settlement-004/operations-contribution.json",
                "status": "declared_assumption",
            },
            {
                "load_id": "bioprinting_workbench_bench",
                "repo": "bioprinting-workbench",
                "zone_id": "bio-lab",
                "sole_active_bio_lab_repo": True,
                "asset_label": "Bioprinting workbench reference bench load (sole active bio-lab repo)",
                "daily_energy_kwh": fmt_decimal(BIOPRINT_DAILY_KWH),
                "weekly_7d_energy_kwh": fmt_decimal(BIOPRINT_DAILY_KWH * week_days),
                "mode_a_deferrable_midday": {
                    "criticality": "noncritical",
                    "start_minute": BIOPRINT_MIDDAY_START_MINUTE,
                    "end_minute": BIOPRINT_MIDDAY_END_MINUTE,
                    "start_hhmm": _fmt_hhmm(BIOPRINT_MIDDAY_START_MINUTE),
                    "end_hhmm": _fmt_hhmm(BIOPRINT_MIDDAY_END_MINUTE),
                    "duration_hours": fmt_decimal(BIOPRINT_MIDDAY_HOURS),
                    "average_power_kw": fmt_decimal(BIOPRINT_DAILY_KWH / BIOPRINT_MIDDAY_HOURS),
                    "outage_4h_energy_kwh": "0",
                },
                "mode_b_continuous_24h_non_deferrable": {
                    "criticality": "critical",
                    "start_minute": 0,
                    "end_minute": 1440,
                    "start_hhmm": "00:00",
                    "end_hhmm": "24:00",
                    "duration_hours": fmt_decimal(BIOPRINT_CONTINUOUS_HOURS),
                    "average_power_kw": fmt_decimal(BIOPRINT_DAILY_KWH / BIOPRINT_CONTINUOUS_HOURS),
                    "outage_4h_energy_kwh": fmt_decimal(BIOPRINT_OUTAGE_4H_KWH),
                },
                "cross_repo_reference": "bioprinting-workbench:examples/settlement-002/contribution.json",
                "status": "declared_assumption",
            },
        ],
        "compound_totals": {
            "non_bio_base_midday_kwh_per_day": fmt_decimal(
                BASE_MIDDAY_COMPOUND_KWH - BIOPRINT_DAILY_KWH
            ),
            "non_bio_plus1_midday_kwh_per_day": fmt_decimal(
                PLUS1_MIDDAY_COMPOUND_KWH - BIOPRINT_DAILY_KWH
            ),
            "base_midday_reserved_kwh_per_day": fmt_decimal(BASE_MIDDAY_COMPOUND_KWH),
            "plus1_midday_reserved_kwh_per_day": fmt_decimal(PLUS1_MIDDAY_COMPOUND_KWH),
            "base_midday_drone_actual_kwh_per_day": fmt_decimal(base_actual_day),
            "plus1_midday_drone_actual_kwh_per_day": fmt_decimal(plus1_actual_day),
            "bioprinting_daily_kwh": fmt_decimal(BIOPRINT_DAILY_KWH),
            "bioprinting_4h_storm_outage_kwh": fmt_decimal(BIOPRINT_OUTAGE_4H_KWH),
        },
    }


def _evaluate_uniform_midday_overflow(
    base_indoor_cfg: dict[str, Any],
    *,
    daily_kwh: Decimal,
    solar_scale: Decimal,
    dehumidification_kw: Decimal,
    outage_intervals: tuple[int, ...],
) -> dict[str, Any]:
    """Evaluate naive uniform 5h dispatch across [09:00, 14:00] to prove solar-shaping sensitivity."""
    uncoupled = _apply_microgrid_profile(
        base_indoor_cfg,
        solar_scale=solar_scale,
        dehumidification_kw=dehumidification_kw,
        outage_intervals=outage_intervals,
    )
    uniform_cfg = copy.deepcopy(uncoupled)
    uniform_kw = daily_kwh / Decimal("5")
    uniform_cfg["timers"].append(
        {
            "name": "counterfactual naive uniform 5h compound load [09:00, 14:00]",
            "power_kw": float(uniform_kw),
            "criticality": "noncritical",
            "source_label": "synthetic uniform-dispatch sensitivity counterfactual",
            "schedule": [{"start_minute": 540, "end_minute": 840}],
        }
    )
    su = simulate_day(uncoupled)
    sc = simulate_day(uniform_cfg)
    eu, ec = su["energy_summary"], sc["energy_summary"]
    extra_grid = _dec(ec["grid_to_loads_kwh"]) - _dec(eu["grid_to_loads_kwh"])
    curt_used = _dec(eu["solar_curtailed_kwh"]) - _dec(ec["solar_curtailed_kwh"])
    max_bat_delta = max(
        abs(_dec(iv_c["battery_charge_end_kwh"]) - _dec(iv_u["battery_charge_end_kwh"]))
        for iv_u, iv_c in zip(su["intervals"], sc["intervals"])
    )
    soc_1000_u = _dec(su["intervals"][9]["battery_charge_end_kwh"])
    soc_1000_c = _dec(sc["intervals"][9]["battery_charge_end_kwh"])
    overflow_intervals = []
    for idx in range(9, 14):
        iv_u, iv_c = su["intervals"][idx], sc["intervals"][idx]
        dg = _dec(iv_c["grid_to_loads_kwh"]) - _dec(iv_u["grid_to_loads_kwh"])
        db = _dec(iv_u["battery_charge_end_kwh"]) - _dec(iv_c["battery_charge_end_kwh"])
        if dg > 0 or db > 0:
            overflow_intervals.append(
                {
                    "interval_index": idx,
                    "start_hhmm": _fmt_hhmm(idx * 60),
                    "end_hhmm": _fmt_hhmm((idx + 1) * 60),
                    "curtailed_before_kwh": fmt_decimal(_dec(iv_u["solar_curtailed_kwh"])),
                    "uniform_requested_kwh": fmt_decimal(uniform_kw),
                    "grid_overflow_kwh": fmt_decimal(dg),
                    "battery_soc_lag_kwh": fmt_decimal(db),
                }
            )
    return {
        "compound_requested_kwh": fmt_decimal(daily_kwh),
        "uniform_power_kw": fmt_decimal(uniform_kw),
        "curtailed_solar_absorbed_kwh": fmt_decimal(curt_used),
        "additional_grid_import_kwh": fmt_decimal(extra_grid),
        "max_battery_soc_delta_kwh": fmt_decimal(max_bat_delta),
        "uncoupled_soc_at_1000_kwh": fmt_decimal(soc_1000_u),
        "uniform_soc_at_1000_kwh": fmt_decimal(soc_1000_c),
        "overflow_intervals": overflow_intervals,
    }


def build_compound_microgrid_stress(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V5_PATH,
    expected_scenario_sha256: str | None = None,
    calendar_path: Path | str = DEFAULT_CALENDAR_OUT_PATH,
    expected_calendar_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    solar_coupling_v4_path: Path | str = DEFAULT_SOLAR_COUPLING_V4_PATH,
    expected_solar_coupling_v4_sha256: str | None = None,
    generated_by: str = GENERATED_BY_COMPOUND_STRESS_DEFAULT,
) -> dict[str, Any]:
    """Build the canonical ``floridafarm-compound-microgrid-stress/1`` artifact."""
    scen_file = Path(scenario_path)
    cal_file = Path(calendar_path)
    indoor_file = Path(indoor_config_path)
    v4_coup_file = Path(solar_coupling_v4_path)

    scenario, scenario_sha = load_scenario(scen_file)
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "scenario")
    scenario_bytes = len(scen_file.read_bytes())

    calendar_doc, cal_raw = load_strict_json(cal_file)
    cal_sha = sha256_bytes(cal_raw)
    _check_expected_sha(cal_sha, expected_calendar_sha256, "weekly-operations-calendar")
    _extract_and_verify_calendar_charging(calendar_doc)

    indoor_raw = indoor_file.read_bytes()
    indoor_sha = sha256_bytes(indoor_raw)
    _check_expected_sha(indoor_sha, expected_indoor_config_sha256, "indoor-storm fixture")
    indoor_cfg = load_indoor_scenario(indoor_file)

    v4_coup_doc, v4_coup_raw = load_strict_json(v4_coup_file)
    v4_coup_sha = sha256_bytes(v4_coup_raw)
    _check_expected_sha(
        v4_coup_sha, expected_solar_coupling_v4_sha256, "settlement-004 solar-microgrid-coupling"
    )
    if not isinstance(v4_coup_doc, dict) or v4_coup_doc.get("schema") != "floridafarm-solar-microgrid-coupling/1":
        raise ContractError(f"unexpected settlement-004 solar coupling schema in {v4_coup_file}")

    bat_cfg = indoor_cfg["battery"]
    cap_kwh = _dec(bat_cfg["capacity_kwh"])
    init_kwh = _dec(bat_cfg["initial_charge_kwh"])
    floor_kwh = _dec(bat_cfg["minimum_charge_kwh"])
    rec_kwh = _dec(bat_cfg["recovery_target_charge_kwh"])
    dis_eff = _dec(bat_cfg["discharge_efficiency"])

    # Simulate all 4 compound dispatch cases across all 3 seasons (+ dry contingencies).
    scenarios_out: dict[str, Any] = {}
    for case_id in SCENARIO_CASE_IDS:
        cspec = _SCENARIO_CASE_SPECS[case_id]
        profiles_out: dict[str, Any] = {}
        for season_id in SEASON_IDS:
            pspec = _SEASONAL_MICROGRID_PROFILES[season_id]
            eval_res = _evaluate_compound_case_profile(
                indoor_cfg,
                solar_scale=pspec["solar_scale"],
                dehumidification_kw=pspec["dehumidification_kw"],
                outage_intervals=pspec["outage_intervals"],
                plus1_pocket_pal=cspec["plus1_pocket_pal"],
                bio_continuous_24h=cspec["bio_continuous_24h"],
            )
            dc = eval_res["daily_coupling"]
            bi = eval_res["battery_and_outage_impact"]

            if cspec["bio_continuous_24h"]:
                if bi["outage_intervals"] == 4:
                    note = (
                        f"Continuous 24h critical bioprinting-workbench load (4.701548 kWh/day) "
                        f"adds +{bi['incremental_outage_critical_shed_kwh']} kWh directly to critical "
                        f"load shed during the 4h 15:00-19:00 storm outage "
                        f"({bi['uncoupled_outage_critical_shed_kwh']} -> "
                        f"{bi['coupled_outage_critical_shed_kwh']} kWh), adds "
                        f"+{dc['additional_grid_import_for_loads_kwh']} kWh/day grid import outside "
                        f"surplus hours, shifts battery SoC by up to {bi['max_battery_soc_delta_kwh']} kWh, "
                        f"and increases power-coupled water shortfall by +{bi['incremental_water_shortfall_l']} L."
                    )
                else:
                    note = (
                        f"With all-day grid availability, continuous 24h bioprinting-workbench load "
                        f"causes 0 kWh critical shed and 0 kWh battery SoC delta, but forces "
                        f"+{dc['additional_grid_import_for_loads_kwh']} kWh/day additional grid import "
                        f"across non-surplus hours (vs 0 kWh under midday deferrable scheduling)."
                    )
            else:
                if bi["reaches_reserve_floor"]:
                    note = (
                        f"All {dc['compound_load_requested_kwh']} kWh/day of compound campus load "
                        f"scheduled inside [09:00, 14:00] is 100% absorbed by curtailed solar "
                        f"({dc['compound_share_of_curtailed_solar_pct']}% of "
                        f"{dc['curtailed_solar_before_compound_kwh']} kWh/day, leaving "
                        f"{dc['curtailed_solar_headroom_kwh']} kWh/day headroom) with 0 kWh extra "
                        f"grid import and 0 kWh battery SoC degradation. Honest autonomy gap: "
                        f"during the 4h 15:00-19:00 storm outage, the 90 kWh battery still hits "
                        f"the 35 kWh floor with {bi['coupled_outage_critical_shed_kwh']} kWh "
                        f"critical shed (+0 kWh incremental shed from midday campus loads)."
                    )
                else:
                    note = (
                        f"All {dc['compound_load_requested_kwh']} kWh/day of compound campus load "
                        f"scheduled inside [09:00, 14:00] is 100% absorbed by curtailed solar "
                        f"({dc['compound_share_of_curtailed_solar_pct']}% of "
                        f"{dc['curtailed_solar_before_compound_kwh']} kWh/day, leaving "
                        f"{dc['curtailed_solar_headroom_kwh']} kWh/day headroom) with 0 kWh extra "
                        f"grid import, 0 kWh battery SoC degradation, and 0 kWh critical shed."
                    )

            profile_entry: dict[str, Any] = {
                "profile_id": season_id,
                "label": pspec["label"],
                "months": list(pspec["months"]),
                "month_count": pspec["month_count"],
                "parameter_basis": pspec["parameter_basis"],
                "microgrid_parameters": {
                    "solar_scale": fmt_decimal(pspec["solar_scale"]),
                    "dehumidification_kw": fmt_decimal(pspec["dehumidification_kw"]),
                    "base_critical_load_kw": eval_res["base_critical_load_kw"],
                    "effective_critical_load_kw": eval_res["effective_critical_load_kw"],
                    "storm_outage_intervals": list(pspec["outage_intervals"]),
                    "storm_outage_window": eval_res["outage_window"],
                    "rationale": pspec["rationale"],
                },
                "daily_coupling": dc,
                "battery_and_outage_impact": {
                    **bi,
                    "honest_autonomy_note": note,
                },
            }

            if season_id == "dry_season":
                contingencies = []
                for cont_id, cont_label, cont_ivs in _DRY_SEASON_CONTINGENCY_CASES:
                    c_res = _evaluate_compound_case_profile(
                        indoor_cfg,
                        solar_scale=pspec["solar_scale"],
                        dehumidification_kw=pspec["dehumidification_kw"],
                        outage_intervals=cont_ivs,
                        plus1_pocket_pal=cspec["plus1_pocket_pal"],
                        bio_continuous_24h=cspec["bio_continuous_24h"],
                    )
                    c_dc = c_res["daily_coupling"]
                    c_bi = c_res["battery_and_outage_impact"]
                    contingencies.append(
                        {
                            "case_id": cont_id,
                            "label": cont_label,
                            "outage_intervals": list(cont_ivs),
                            "outage_window": c_res["outage_window"],
                            "compound_load_requested_kwh": c_dc["compound_load_requested_kwh"],
                            "curtailed_solar_absorbed_kwh": c_dc["curtailed_solar_absorbed_kwh"],
                            "curtailed_solar_headroom_kwh": c_dc["curtailed_solar_headroom_kwh"],
                            "compound_share_of_curtailed_solar_pct": c_dc[
                                "compound_share_of_curtailed_solar_pct"
                            ],
                            "additional_grid_import_for_loads_kwh": c_dc[
                                "additional_grid_import_for_loads_kwh"
                            ],
                            "additional_grid_import_for_battery_recovery_kwh": c_dc[
                                "additional_grid_import_for_battery_recovery_kwh"
                            ],
                            "max_battery_soc_delta_kwh": c_bi["max_battery_soc_delta_kwh"],
                            "coupled_minimum_daily_soc_kwh": c_bi["coupled_minimum_daily_soc_kwh"],
                            "coupled_minimum_daily_headroom_kwh": c_bi[
                                "coupled_minimum_daily_headroom_kwh"
                            ],
                            "reaches_reserve_floor": c_bi["reaches_reserve_floor"],
                            "uncoupled_outage_critical_shed_kwh": c_bi[
                                "uncoupled_outage_critical_shed_kwh"
                            ],
                            "coupled_outage_critical_shed_kwh": c_bi[
                                "coupled_outage_critical_shed_kwh"
                            ],
                            "incremental_outage_critical_shed_kwh": c_bi[
                                "incremental_outage_critical_shed_kwh"
                            ],
                            "uncoupled_water_power_coupled_shortfall_l": c_bi[
                                "uncoupled_water_power_coupled_shortfall_l"
                            ],
                            "coupled_water_power_coupled_shortfall_l": c_bi[
                                "coupled_water_power_coupled_shortfall_l"
                            ],
                            "incremental_water_shortfall_l": c_bi["incremental_water_shortfall_l"],
                            "battery_recovery_target_met": c_bi["battery_recovery_target_met"],
                        }
                    )
                profile_entry["outage_sensitivity"] = contingencies

            profiles_out[season_id] = profile_entry

        scenarios_out[case_id] = {
            "case_id": case_id,
            "label": cspec["label"],
            "pocket_pal_variant": cspec["pocket_pal_variant"],
            "bioprinting_mode": cspec["bioprinting_mode"],
            "compound_daily_requested_kwh": fmt_decimal(
                PLUS1_MIDDAY_COMPOUND_KWH if cspec["plus1_pocket_pal"] else BASE_MIDDAY_COMPOUND_KWH
            ),
            "profiles": profiles_out,
        }

    # Explicit drone-dock reconciliation (1.0 kWh/op-day reserved vs 0.250729 kWh/op-day modeled actual).
    wet_base_actual = _evaluate_compound_case_profile(
        indoor_cfg,
        solar_scale=Decimal("0.8"),
        dehumidification_kw=Decimal("18"),
        outage_intervals=(15, 16, 17, 18),
        plus1_pocket_pal=False,
        bio_continuous_24h=False,
        use_drone_actual=True,
    )["daily_coupling"]
    wet_plus1_actual = _evaluate_compound_case_profile(
        indoor_cfg,
        solar_scale=Decimal("0.8"),
        dehumidification_kw=Decimal("18"),
        outage_intervals=(15, 16, 17, 18),
        plus1_pocket_pal=True,
        bio_continuous_24h=False,
        use_drone_actual=True,
    )["daily_coupling"]

    op_days = Decimal(len(OPERATING_DAYS))
    drone_unused_day = DRONE_RESERVED_DAILY_KWH - DRONE_MODELED_ACTUAL_DAILY_KWH
    drone_unused_wk = (DRONE_RESERVED_DAILY_KWH * op_days) - DRONE_MODELED_ACTUAL_WEEKLY_KWH
    drone_util_frac = DRONE_MODELED_ACTUAL_EXACT_KWH_PER_OP_DAY / DRONE_RESERVED_DAILY_KWH

    drone_reconciliation = {
        "repo": "follow-me-drone-agent",
        "reserved_dock_kwh_per_op_day": fmt_decimal(DRONE_RESERVED_DAILY_KWH),
        "reserved_dock_kwh_per_week": fmt_decimal(DRONE_RESERVED_DAILY_KWH * op_days),
        "modeled_actual_kwh_per_op_day": fmt_decimal(DRONE_MODELED_ACTUAL_DAILY_KWH),
        "modeled_actual_kwh_per_week": fmt_decimal(DRONE_MODELED_ACTUAL_WEEKLY_KWH),
        "utilization_fraction": fmt_decimal(drone_util_frac),
        "utilization_pct": _pct_from_fraction(drone_util_frac),
        "unused_reserved_headroom_kwh_per_op_day": fmt_decimal(drone_unused_day),
        "unused_reserved_headroom_kwh_per_week": fmt_decimal(drone_unused_wk),
        "exact_rational_note": (
            "12 packs/op-day * (22.2 Wh * 0.80 usable = 17.76 Wh/pack) / 0.85 balance-charger "
            "efficiency = 213.12 / 850 kWh/op-day = 0.250729411765 kWh/op-day (rounds to "
            "0.250729 kWh/op-day); multiplied by 6 Mon-Sat operating days yields "
            "1.504376470588 kWh/wk (rounds to 1.504376 kWh/wk = 25.0729% of the 6 kWh/wk "
            "reserved dock block). Primary compound stress scenarios conservatively retain "
            "the full 1.0 kWh/op-day reserved dock ceiling."
        ),
        "wet_season_midday_comparison": {
            "base_reserved_kwh_per_day": fmt_decimal(BASE_MIDDAY_COMPOUND_KWH),
            "base_reserved_wet_share_pct": scenarios_out["base_midday_deferrable"]["profiles"][
                "wet_season"
            ]["daily_coupling"]["compound_share_of_curtailed_solar_pct"],
            "base_reserved_wet_headroom_kwh": scenarios_out["base_midday_deferrable"]["profiles"][
                "wet_season"
            ]["daily_coupling"]["curtailed_solar_headroom_kwh"],
            "base_modeled_actual_kwh_per_day": wet_base_actual["compound_load_requested_kwh"],
            "base_modeled_actual_wet_share_pct": wet_base_actual[
                "compound_share_of_curtailed_solar_pct"
            ],
            "base_modeled_actual_wet_headroom_kwh": wet_base_actual[
                "curtailed_solar_headroom_kwh"
            ],
            "plus1_reserved_kwh_per_day": fmt_decimal(PLUS1_MIDDAY_COMPOUND_KWH),
            "plus1_reserved_wet_share_pct": scenarios_out["plus1_pocket_pal_midday_deferrable"][
                "profiles"
            ]["wet_season"]["daily_coupling"]["compound_share_of_curtailed_solar_pct"],
            "plus1_reserved_wet_headroom_kwh": scenarios_out[
                "plus1_pocket_pal_midday_deferrable"
            ]["profiles"]["wet_season"]["daily_coupling"]["curtailed_solar_headroom_kwh"],
            "plus1_modeled_actual_kwh_per_day": wet_plus1_actual["compound_load_requested_kwh"],
            "plus1_modeled_actual_wet_share_pct": wet_plus1_actual[
                "compound_share_of_curtailed_solar_pct"
            ],
            "plus1_modeled_actual_wet_headroom_kwh": wet_plus1_actual[
                "curtailed_solar_headroom_kwh"
            ],
        },
    }

    # Scheduling sensitivity counterfactuals proving the "ONLY IF scheduled inside [09:00, 14:00]" bound.
    base_sim = simulate_day(indoor_cfg)
    storm_window_curtailed = sum(
        (_dec(iv["solar_curtailed_kwh"]) for iv in base_sim["intervals"] if not iv["grid_available"]),
        Decimal("0"),
    )
    uniform_wet_base = _evaluate_uniform_midday_overflow(
        indoor_cfg,
        daily_kwh=BASE_MIDDAY_COMPOUND_KWH,
        solar_scale=Decimal("0.8"),
        dehumidification_kw=Decimal("18"),
        outage_intervals=(15, 16, 17, 18),
    )
    uniform_wet_plus1 = _evaluate_uniform_midday_overflow(
        indoor_cfg,
        daily_kwh=PLUS1_MIDDAY_COMPOUND_KWH,
        solar_scale=Decimal("0.8"),
        dehumidification_kw=Decimal("18"),
        outage_intervals=(15, 16, 17, 18),
    )
    scheduling_counterfactuals = {
        "storm_window_1500_1900_counterfactual": {
            "window_start_minute": STORM_OUTAGE_START_MINUTE,
            "window_end_minute": STORM_OUTAGE_END_MINUTE,
            "window_start_hhmm": "15:00",
            "window_end_hhmm": "19:00",
            "curtailed_solar_available_in_window_kwh": fmt_decimal(storm_window_curtailed),
            "base_compound_requested_kwh": fmt_decimal(BASE_MIDDAY_COMPOUND_KWH),
            "base_compound_unserved_kwh": fmt_decimal(BASE_MIDDAY_COMPOUND_KWH),
            "plus1_compound_requested_kwh": fmt_decimal(PLUS1_MIDDAY_COMPOUND_KWH),
            "plus1_compound_unserved_kwh": fmt_decimal(PLUS1_MIDDAY_COMPOUND_KWH),
            "continuous_24h_bioprinting_4h_critical_shed_delta_kwh": fmt_decimal(
                BIOPRINT_OUTAGE_4H_KWH
            ),
            "note": (
                "Curtailed solar is 0 kWh during the 15:00-19:00 storm outage. Shifting deferrable "
                "compound campus loads into 15:00-19:00 leaves 100% unserved under curtailed-solar "
                "dispatch, and running bioprinting-workbench continuously across 15:00-19:00 adds "
                "+0.783591 kWh directly to critical load shed in baseline (26.5 -> 27.283591), "
                "wet season (39.3 -> 40.083591), and dry 4h storm stress (20.1 -> 20.883591)."
            ),
        },
        "wet_season_uniform_midday_5h_overflow": {
            "window_start_minute": MIDDAY_WINDOW_START_MINUTE,
            "window_end_minute": MIDDAY_WINDOW_END_MINUTE,
            "window_start_hhmm": "09:00",
            "window_end_hhmm": "14:00",
            "base_uniform_5h": uniform_wet_base,
            "plus1_uniform_5h": uniform_wet_plus1,
            "note": (
                "Even inside [09:00, 14:00], naive flat uniform 5h dispatch violates the "
                "zero-grid-import / zero-SoC-degradation invariant in wet_season: "
                f"31.351548 kWh/day ({uniform_wet_base['uniform_power_kw']} kW) preempts 09:00-10:00 "
                f"solar battery recharge and lags 10:00 SoC by {uniform_wet_base['max_battery_soc_delta_kwh']} kWh "
                f"({uniform_wet_base['uncoupled_soc_at_1000_kwh']} -> {uniform_wet_base['uniform_soc_at_1000_kwh']} kWh), "
                f"while 43.351548 kWh/day ({uniform_wet_plus1['uniform_power_kw']} kW) both lags 10:00 SoC by "
                f"{uniform_wet_plus1['max_battery_soc_delta_kwh']} kWh and spills "
                f"{uniform_wet_plus1['additional_grid_import_kwh']} kWh onto grid import in 13:00-14:00 "
                "(exceeding the 6.5 kWh curtailed ceiling). Solar-profile-staggered scheduling inside "
                "[09:00, 14:00] avoids both penalties."
            ),
        },
    }

    # Exact (4 * wet + 8 * dry) / 12 == baseline annual conservation check.
    b_p = scenarios_out["base_midday_deferrable"]["profiles"]["baseline"]
    w_p = scenarios_out["base_midday_deferrable"]["profiles"]["wet_season"]
    d_p = scenarios_out["base_midday_deferrable"]["profiles"]["dry_season"]
    annual_weighted_check = {
        "formula": "(4 * wet_season + 8 * dry_season) / 12",
        "wet_season_months": int(WET_SEASON_MONTH_COUNT),
        "dry_season_months": int(DRY_SEASON_MONTH_COUNT),
        "solar_scale": _conservation_entry(
            parse_nonneg_decimal_str(b_p["microgrid_parameters"]["solar_scale"]),
            parse_nonneg_decimal_str(w_p["microgrid_parameters"]["solar_scale"]),
            parse_nonneg_decimal_str(d_p["microgrid_parameters"]["solar_scale"]),
        ),
        "daily_solar_available_kwh": _conservation_entry(
            parse_nonneg_decimal_str(b_p["daily_coupling"]["solar_available_kwh"]),
            parse_nonneg_decimal_str(w_p["daily_coupling"]["solar_available_kwh"]),
            parse_nonneg_decimal_str(d_p["daily_coupling"]["solar_available_kwh"]),
        ),
        "dehumidification_kw": _conservation_entry(
            parse_nonneg_decimal_str(b_p["microgrid_parameters"]["dehumidification_kw"]),
            parse_nonneg_decimal_str(w_p["microgrid_parameters"]["dehumidification_kw"]),
            parse_nonneg_decimal_str(d_p["microgrid_parameters"]["dehumidification_kw"]),
        ),
        "base_midday_compound_kwh_per_day": _conservation_entry(
            BASE_MIDDAY_COMPOUND_KWH,
            BASE_MIDDAY_COMPOUND_KWH,
            BASE_MIDDAY_COMPOUND_KWH,
        ),
        "plus1_midday_compound_kwh_per_day": _conservation_entry(
            PLUS1_MIDDAY_COMPOUND_KWH,
            PLUS1_MIDDAY_COMPOUND_KWH,
            PLUS1_MIDDAY_COMPOUND_KWH,
        ),
        "curtailed_solar_nonlinearity_note": (
            "Daily curtailed solar is a piecewise-nonlinear simulator output of solar "
            "generation minus loads and battery charging (weighted mean "
            f"{fmt_decimal(_weighted_annual(parse_nonneg_decimal_str(w_p['daily_coupling']['curtailed_solar_before_compound_kwh']), parse_nonneg_decimal_str(d_p['daily_coupling']['curtailed_solar_before_compound_kwh'])))} "
            f"kWh/day vs unmodified baseline {b_p['daily_coupling']['curtailed_solar_before_compound_kwh']} kWh/day); "
            "reported directly from simulate_day without artificial linearization."
        ),
    }

    site_meta = next(s for s in scenario["sites"] if s["site_id"] == FLORIDA_SITE_ID)
    doc: dict[str, Any] = {
        "schema": COMPOUND_STRESS_SCHEMA,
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
        "midday_solar_window": {
            "start_minute": MIDDAY_WINDOW_START_MINUTE,
            "end_minute": MIDDAY_WINDOW_END_MINUTE,
            "start_hhmm": _fmt_hhmm(MIDDAY_WINDOW_START_MINUTE),
            "end_hhmm": _fmt_hhmm(MIDDAY_WINDOW_END_MINUTE),
            "duration_hours": "5",
        },
        "synthetic": True,
        "simulation_only": True,
        "readiness": "R0",
        "status": "declared_assumption",
        "agronomic_ready": False,
        "agronomic_claim_allowed": False,
        "electrical_design_claim_allowed": False,
        "autonomous_field_equipment_readiness_claimed": False,
        "physical_operation_authorized": False,
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "sustainability": "not_assessed",
        "generated_by": generated_by,
        "disclaimer": (
            "AI-assisted personal hobby and learning compound solar-microgrid stress analysis "
            "for settlement-005 (earth-surface-rural-florida). Layers all 5 active cross-repo "
            "Florida campus electrical loads (CTL-01 12 kWh/d, follow-me-drone-agent 1 kWh/op-d "
            "reserved reconciled against 0.250729 kWh/op-d modeled actual, OCE terrestrial fab bay "
            "5.65 kWh/d, humanoid-robotics Pocket Pal 8 kWh/d baseline and 20 kWh/d +1-unit "
            "stress, and sole active bio-lab bioprinting-workbench 4.701548 kWh/d in deferrable "
            "midday vs continuous 24h non-deferrable modes) against config/florida-elevated-humid-storm.json "
            "across baseline, wet-season (Jun-Sep), and dry-season (Oct-May) profiles. Strictly "
            "synthetic and illustrative (R0 simulation-only, declared_assumption, agronomic_ready=false). "
            "BG-001..015 remain UNRESOLVED and sustainability remains not_assessed. No electrical, "
            "agronomic, clinical, wet-lab, food-security, storm-certification, sustainability, or "
            "physical operation readiness is claimed."
        ),
        "gates": [
            (
                "Owner review and approval of synthetic settlement-005 compound microgrid stress "
                "analysis pending (AI-assisted personal hobby and learning prototype; R0 simulation-only)."
            ),
            (
                "BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, "
                "nonHabitable=true, constructionAuthorized=false, physical_operation_authorized=false)."
            ),
            (
                "Sustainability remains not_assessed across all 9 settlement-005 sites and farm fixtures; "
                "agronomic_ready=false."
            ),
            (
                "Strict midday scheduling condition: 31.351548 kWh/day (base) and 43.351548 kWh/day "
                "(+1 Pocket Pal) absorb 0 kWh extra grid import and 0 kWh battery SoC degradation across "
                "all 3 seasons (40.1943% / 55.5789% of wet-season 78 kWh/day curtailed solar, leaving "
                "46.648452 / 34.648452 kWh/day headroom) ONLY IF solar-profile-staggered inside [09:00, 14:00]."
            ),
            (
                "Non-deferrable bio-lab storm penalty: running bioprinting-workbench continuously 24h "
                "across the 4h 15:00-19:00 storm outage adds +0.783591 kWh directly to critical load shed "
                "(26.5 -> 27.283591 baseline, 39.3 -> 40.083591 wet season, 20.1 -> 20.883591 dry 4h storm) "
                "plus +2.74257 to +3.526161 kWh/day extra grid import."
            ),
            (
                "Honest storm-autonomy gap: independent of midday loads, the 90 kWh battery (35 kWh "
                "floor, 49.5 kWh deliverable at 0.9 efficiency) still reaches 0 kWh trough headroom during "
                "a 4h 15:00-19:00 convective storm outage."
            ),
            (
                "Zero retired settlement-004 repos referenced as live loads: bioprinting-workbench is "
                "modeled as the sole active bio-lab repository under settlement-005."
            ),
        ],
        "provenance": {
            "inputs": {
                "scenario": {
                    "path": _repo_relpath(scen_file),
                    "schema": scenario["schema"],
                    "bytes": scenario_bytes,
                    "sha256": scenario_sha,
                },
                "weekly_operations_calendar": {
                    "path": _repo_relpath(cal_file),
                    "schema": calendar_doc["schema"],
                    "bytes": len(cal_raw),
                    "sha256": cal_sha,
                },
                "indoor_storm_fixture": {
                    "path": _repo_relpath(indoor_file),
                    "version": indoor_cfg["scenario"]["version"],
                    "bytes": len(indoor_raw),
                    "sha256": indoor_sha,
                },
                "settlement_004_solar_coupling": {
                    "path": _repo_relpath(v4_coup_file),
                    "schema": v4_coup_doc["schema"],
                    "bytes": len(v4_coup_raw),
                    "sha256": v4_coup_sha,
                },
            },
            "cross_repo_load_references": [
                {
                    "repo": "open-construction-equipment",
                    "refs": [
                        "examples/settlement-002/fab-schedule.json",
                        "examples/settlement-002/contribution.json",
                    ],
                    "loads_referenced": [
                        "CTL-01 charging (12 kWh/op-day, 72 kWh/wk Mon-Sat)",
                        "Terrestrial fabrication bay (5.65 kWh/day = 3.6 fab + 2.05 maint)",
                    ],
                },
                {
                    "repo": "follow-me-drone-agent",
                    "refs": [
                        "examples/settlement-002/contribution.json",
                        "examples/settlement-004/spares-fab-coupling.json",
                    ],
                    "loads_referenced": [
                        "Drone dock (1 kWh/op-day reserved / 6 kWh/wk reconciled against 0.250729 kWh/op-day / 1.504376 kWh/wk modeled actual = 25.0729%)",
                    ],
                },
                {
                    "repo": "humanoid-robotics",
                    "refs": [
                        "examples/settlement-002/contribution.json",
                        "examples/settlement-004/operations-contribution.json",
                    ],
                    "loads_referenced": [
                        "Pocket Pal charging baseline (8 kWh/day = 28 h/wk @ 2 kWh/h) and +1-unit stress (20 kWh/day = 70 h/wk, +42 h/wk = +12 kWh/day)",
                    ],
                },
                {
                    "repo": "bioprinting-workbench",
                    "refs": [
                        "examples/settlement-001/contribution.json",
                        "examples/settlement-002/contribution.json",
                    ],
                    "loads_referenced": [
                        "Sole active bio-lab repo reference bench load (4.701548 kWh/day: deferrable midday [09:00, 14:00] vs continuous 24h non-deferrable across 15:00-19:00 storm outage)",
                    ],
                },
            ],
        },
        "microgrid_battery_parameters": {
            "capacity_kwh": fmt_decimal(cap_kwh),
            "initial_charge_kwh": fmt_decimal(init_kwh),
            "minimum_charge_kwh": fmt_decimal(floor_kwh),
            "recovery_target_charge_kwh": fmt_decimal(rec_kwh),
            "usable_capacity_above_floor_kwh": fmt_decimal(cap_kwh - floor_kwh),
            "deliverable_energy_above_floor_kwh": fmt_decimal((cap_kwh - floor_kwh) * dis_eff),
            "initial_headroom_above_floor_kwh": fmt_decimal(init_kwh - floor_kwh),
            "charge_efficiency": fmt_decimal(_dec(bat_cfg["charge_efficiency"])),
            "discharge_efficiency": fmt_decimal(dis_eff),
            "maximum_charge_power_kw": fmt_decimal(_dec(bat_cfg["maximum_charge_power_kw"])),
            "maximum_discharge_power_kw": fmt_decimal(_dec(bat_cfg["maximum_discharge_power_kw"])),
            "grid_recovery_power_kw": fmt_decimal(_dec(bat_cfg["grid_recovery_power_kw"])),
            "reference_storm_outage_window": {
                "start_minute": STORM_OUTAGE_START_MINUTE,
                "end_minute": STORM_OUTAGE_END_MINUTE,
                "start_hhmm": "15:00",
                "end_hhmm": "19:00",
                "duration_hours": "4",
            },
        },
        "campus_load_catalog": _build_campus_load_catalog(),
        "drone_dock_reconciliation": drone_reconciliation,
        "scenarios": scenarios_out,
        "scheduling_sensitivity_counterfactuals": scheduling_counterfactuals,
        "annual_weighted_check": annual_weighted_check,
    }

    errors = validate_compound_microgrid_stress(doc, scenario, scenario_sha)
    if errors:
        raise ContractError(
            "built invalid compound-microgrid-stress artifact: " + "; ".join(errors),
            errors=errors,
        )
    return doc


def validate_compound_microgrid_stress(
    obj: Any,
    scenario: dict[str, Any],
    scenario_sha256: str,
) -> list[str]:
    """Validate a ``floridafarm-compound-microgrid-stress/1`` object strictly."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["compound-microgrid-stress root must be a JSON object"]

    if obj.get("schema") != COMPOUND_STRESS_SCHEMA:
        errors.append(f"schema must be {COMPOUND_STRESS_SCHEMA!r}")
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
    if obj.get("operating_days") != list(OPERATING_DAYS):
        errors.append(f"operating_days must be {list(OPERATING_DAYS)!r}")
    if obj.get("synthetic") is not True:
        errors.append("synthetic must be true")
    if obj.get("simulation_only") is not True:
        errors.append("simulation_only must be true")
    if obj.get("readiness") != "R0":
        errors.append("readiness must be 'R0'")
    if obj.get("agronomic_ready") is not False:
        errors.append("agronomic_ready must be false")
    if obj.get("agronomic_claim_allowed") is not False:
        errors.append("agronomic_claim_allowed must be false")
    if obj.get("electrical_design_claim_allowed") is not False:
        errors.append("electrical_design_claim_allowed must be false")
    if obj.get("autonomous_field_equipment_readiness_claimed") is not False:
        errors.append("autonomous_field_equipment_readiness_claimed must be false")
    if obj.get("physical_operation_authorized") is not False:
        errors.append("physical_operation_authorized must be false")
    if obj.get("physical_flight_ready") is not False:
        errors.append("physical_flight_ready must be false")
    if obj.get("habitability_assessed") is not False:
        errors.append("habitability_assessed must be false")
    if obj.get("sustainability") != "not_assessed":
        errors.append("sustainability must be 'not_assessed'")

    mw = obj.get("midday_solar_window")
    if not isinstance(mw, dict) or (mw.get("start_minute"), mw.get("end_minute")) != (540, 840):
        errors.append("midday_solar_window must be [540, 840] (09:00-14:00)")

    active_repos = set(scenario["contributing_repos"])
    retired_repos = {r["repo"] for r in scenario.get("retired_repos", [])}
    catalog = obj.get("campus_load_catalog")
    if not isinstance(catalog, dict) or not isinstance(catalog.get("loads"), list):
        errors.append("campus_load_catalog.loads must be a list")
        return errors
    if len(catalog["loads"]) != 5:
        errors.append(f"expected 5 campus loads, got {len(catalog['loads'])}")
    for idx, ld in enumerate(catalog["loads"]):
        repo = ld.get("repo")
        if repo in retired_repos:
            errors.append(f"campus_load_catalog.loads[{idx}].repo {repo!r} is retired")
        elif repo not in active_repos:
            errors.append(f"campus_load_catalog.loads[{idx}].repo {repo!r} not in active contributing_repos")

    totals = catalog.get("compound_totals", {})
    if totals.get("base_midday_reserved_kwh_per_day") != "31.351548":
        errors.append("compound_totals.base_midday_reserved_kwh_per_day must be '31.351548'")
    if totals.get("plus1_midday_reserved_kwh_per_day") != "43.351548":
        errors.append("compound_totals.plus1_midday_reserved_kwh_per_day must be '43.351548'")
    if totals.get("bioprinting_4h_storm_outage_kwh") != "0.783591":
        errors.append("compound_totals.bioprinting_4h_storm_outage_kwh must be '0.783591'")

    dr = obj.get("drone_dock_reconciliation", {})
    if (
        dr.get("reserved_dock_kwh_per_op_day") != "1"
        or dr.get("reserved_dock_kwh_per_week") != "6"
        or dr.get("modeled_actual_kwh_per_op_day") != "0.250729"
        or dr.get("modeled_actual_kwh_per_week") != "1.504376"
        or dr.get("utilization_pct") != "25.0729"
    ):
        errors.append("drone_dock_reconciliation figures mismatch expected 1/6 vs 0.250729/1.504376 (25.0729%)")

    scenarios = obj.get("scenarios")
    if not isinstance(scenarios, dict) or set(scenarios.keys()) != set(SCENARIO_CASE_IDS):
        errors.append(f"scenarios must contain exactly {list(SCENARIO_CASE_IDS)!r}")
        return errors

    for case_id in SCENARIO_CASE_IDS:
        case_obj = scenarios[case_id]
        profs = case_obj.get("profiles") if isinstance(case_obj, dict) else None
        if not isinstance(profs, dict) or set(profs.keys()) != set(SEASON_IDS):
            errors.append(f"scenarios.{case_id}.profiles must contain exactly {list(SEASON_IDS)!r}")
            continue
        for season_id in SEASON_IDS:
            dc = profs[season_id].get("daily_coupling", {})
            bi = profs[season_id].get("battery_and_outage_impact", {})
            try:
                before = parse_nonneg_decimal_str(dc.get("curtailed_solar_before_compound_kwh"))
                absorbed = parse_nonneg_decimal_str(dc.get("curtailed_solar_absorbed_kwh"))
                after = parse_nonneg_decimal_str(dc.get("curtailed_solar_after_compound_kwh"))
                share_f = parse_nonneg_decimal_str(dc.get("compound_share_of_curtailed_solar_fraction"))
                share_p = parse_nonneg_decimal_str(dc.get("compound_share_of_curtailed_solar_pct"))
            except ValueError as exc:
                errors.append(f"scenarios.{case_id}.profiles.{season_id}.daily_coupling: {exc}")
                continue
            if fmt_decimal(before - absorbed) != fmt_decimal(after):
                errors.append(
                    f"scenarios.{case_id}.profiles.{season_id}: curtailed_before - absorbed != curtailed_after"
                )
            exp_share = (absorbed / before) if before > 0 else Decimal("0")
            if fmt_decimal(exp_share) != fmt_decimal(share_f):
                errors.append(
                    f"scenarios.{case_id}.profiles.{season_id}: compound_share_of_curtailed_solar_fraction mismatch"
                )
            if _pct_from_fraction(exp_share) != fmt_decimal(share_p):
                errors.append(
                    f"scenarios.{case_id}.profiles.{season_id}: compound_share_of_curtailed_solar_pct mismatch"
                )

            if not _SCENARIO_CASE_SPECS[case_id]["bio_continuous_24h"]:
                if dc.get("additional_grid_import_for_loads_kwh") != "0":
                    errors.append(
                        f"scenarios.{case_id}.profiles.{season_id}: expected 0 extra grid import"
                    )
                if bi.get("max_battery_soc_delta_kwh") != "0":
                    errors.append(
                        f"scenarios.{case_id}.profiles.{season_id}: expected 0 battery SoC delta"
                    )
                if bi.get("incremental_outage_critical_shed_kwh") != "0":
                    errors.append(
                        f"scenarios.{case_id}.profiles.{season_id}: expected 0 incremental critical shed"
                    )
            else:
                if season_id in ("baseline", "wet_season"):
                    if bi.get("incremental_outage_critical_shed_kwh") != "0.783591":
                        errors.append(
                            f"scenarios.{case_id}.profiles.{season_id}: expected +0.783591 kWh critical shed"
                        )
                if season_id == "dry_season":
                    sens = {
                        c["case_id"]: c
                        for c in profs["dry_season"].get("outage_sensitivity", [])
                    }
                    if (
                        sens.get("dry_4h_storm_1500_1900", {}).get(
                            "incremental_outage_critical_shed_kwh"
                        )
                        != "0.783591"
                    ):
                        errors.append(
                            f"scenarios.{case_id}.dry_season.dry_4h: expected +0.783591 kWh critical shed"
                        )

    # Pin key headline wet-season deferrable shares & headroom.
    wet_base = scenarios["base_midday_deferrable"]["profiles"]["wet_season"]["daily_coupling"]
    if (
        wet_base.get("compound_share_of_curtailed_solar_pct") != "40.1943"
        or wet_base.get("curtailed_solar_headroom_kwh") != "46.648452"
    ):
        errors.append("base_midday_deferrable wet_season must report 40.1943% share and 46.648452 kWh headroom")

    wet_plus1 = scenarios["plus1_pocket_pal_midday_deferrable"]["profiles"]["wet_season"]["daily_coupling"]
    if (
        wet_plus1.get("compound_share_of_curtailed_solar_pct") != "55.5789"
        or wet_plus1.get("curtailed_solar_headroom_kwh") != "34.648452"
    ):
        errors.append("plus1_pocket_pal_midday_deferrable wet_season must report 55.5789% share and 34.648452 kWh headroom")

    awc = obj.get("annual_weighted_check", {})
    for key in (
        "solar_scale",
        "daily_solar_available_kwh",
        "dehumidification_kw",
        "base_midday_compound_kwh_per_day",
        "plus1_midday_compound_kwh_per_day",
    ):
        entry = awc.get(key)
        if not isinstance(entry, dict) or entry.get("matches_baseline") is not True:
            errors.append(f"annual_weighted_check.{key} failed conservation")

    return errors


def emit_compound_microgrid_stress(
    out_path: Path | str = DEFAULT_COMPOUND_STRESS_OUT_PATH,
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V5_PATH,
    expected_scenario_sha256: str | None = None,
    calendar_path: Path | str = DEFAULT_CALENDAR_OUT_PATH,
    expected_calendar_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    solar_coupling_v4_path: Path | str = DEFAULT_SOLAR_COUPLING_V4_PATH,
    expected_solar_coupling_v4_sha256: str | None = None,
    generated_by: str = GENERATED_BY_COMPOUND_STRESS_DEFAULT,
) -> tuple[bytes, dict[str, Any]]:
    """Build, validate, and write canonical ``floridafarm-compound-microgrid-stress/1`` JSON."""
    out_file = Path(out_path)
    check_safe_output_path(out_file)

    input_paths = [
        Path(scenario_path),
        Path(calendar_path),
        Path(indoor_config_path),
        Path(solar_coupling_v4_path),
    ]
    out_resolved = out_file.resolve()
    for inp in input_paths:
        if out_resolved == inp.resolve():
            raise ContractError(
                f"output path must be distinct from all input files: {out_file}"
            )

    doc = build_compound_microgrid_stress(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        calendar_path=calendar_path,
        expected_calendar_sha256=expected_calendar_sha256,
        indoor_config_path=indoor_config_path,
        expected_indoor_config_sha256=expected_indoor_config_sha256,
        solar_coupling_v4_path=solar_coupling_v4_path,
        expected_solar_coupling_v4_sha256=expected_solar_coupling_v4_sha256,
        generated_by=generated_by,
    )
    payload = canonical_json_bytes(doc)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_bytes(payload)
    return payload, doc


def build_settlement_005_contribution(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V5_PATH,
    expected_scenario_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    generated_by: str = GENERATED_BY_V5_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> dict[str, Any]:
    """Build the canonical ``operations-contribution/3`` object for ``settlement-005``."""
    scen_file = Path(scenario_path)
    farm_file = Path(farm_tasks_path)

    scenario, scenario_sha = load_scenario(scen_file)
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "scenario")

    farm_tasks_doc, farm_tasks_raw = load_strict_json(farm_file)
    farm_tasks_sha = sha256_bytes(farm_tasks_raw)
    _check_expected_sha(farm_tasks_sha, expected_farm_tasks_sha256, "farm-operations-tasks")
    if not isinstance(farm_tasks_doc, dict) or not isinstance(farm_tasks_doc.get("tasks"), list):
        raise ContractError(f"invalid farm-operations-tasks catalog: {farm_file}")
    if len(farm_tasks_doc["tasks"]) != 9:
        raise ContractError(
            f"expected 9 rural Florida parcel tasks in {farm_file}, got {len(farm_tasks_doc['tasks'])}"
        )

    contribution_tasks: list[dict[str, Any]] = []
    # 1. Nine rural Florida parcel tasks (preserved from settlement-003/004).
    for parcel_task in farm_tasks_doc["tasks"]:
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

    # 2. Six scale-tiered CEA tasks across the 6 crewed habitats (preserved from settlement-003/004).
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

    # 3. Two dedicated deep-space-ship capillary/porous-tube microgravity hydroponics tasks.
    for ds_spec in DEEP_SPACE_HYDRO_TASK_SPECS:
        contribution_tasks.append(
            {
                "task_id": f"{REPO_NAME}:{ds_spec['slug']}",
                "title": ds_spec["title"],
                "zone_id": ZONE_ID,
                "site_ids": list(ds_spec["site_ids"]),
                "required_skills": list(ds_spec["required_skills"]),
                "safety_class": ds_spec["safety_class"],
                "hours_per_week": fmt_decimal(ds_spec["hours_per_week"]),
                "status": "declared_assumption",
                "source_ref": ds_spec["source_ref"],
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
                "rural-florida-agriculture (farm zone) under settlement-005 (14 active "
                "repositories across 10 zones; 6 retired settlement-004 repositories "
                "excluded from live dependencies). Preserves the 17 farm tasks (9 rural "
                "Florida parcel tasks, 6 scale-tiered CEA tasks across the 6 crewed "
                "habitats, and 2 comparative deep-space-ship capillary/porous-tube "
                "microgravity hydroponics tasks tied to habitat-resource-sandbox Ledger 4) "
                "and couples all 5 active cross-repo Florida campus electrical loads in "
                "examples/settlement-005/compound-microgrid-stress.json. Strictly synthetic "
                "and illustrative (R0 simulation-only, declared_assumption, agronomic_ready=false). "
                "BG-001..015 remain UNRESOLVED, sustainability remains not_assessed, "
                "physical_flight_ready remains false, and habitability_assessed remains false. "
                "No flight, agronomic, electrical, clinical, wet-lab, food-security, food-safety, "
                "yield, nutritional, storm-certification, sustainability, physical, construction, "
                "or habitation readiness is claimed."
            ),
            "tasks": contribution_tasks,
            "capabilities": [],
            "longevity_links": [],
            "longevity_note": (
                "rural-florida-agriculture models synthetic rural Florida parcel operations, "
                "compound campus solar-microgrid stress coupling, controlled-environment "
                "agriculture (CEA), and comparative microgravity capillary hydroponics "
                "workflows supporting baseline fresh-produce nutrition rather than direct "
                "biological aging-hallmark interventions; structured evidence_depth-graded "
                "and owner_review_status-annotated longevity links are authored in the active "
                "bio-lab (bioprinting-workbench), gene-editing-evidence, medical-research, "
                "neonatal-support-research, and training-center repositories. Plant "
                "trait-evidence references (docs/plant-trait-evidence-linkage.md) remain "
                "link-only and non-clinical."
            ),
            "gates": [
                (
                    "Owner review and approval of synthetic settlement-005 farm operations "
                    "contribution and compound microgrid stress analysis "
                    "(examples/settlement-005/compound-microgrid-stress.json) pending "
                    "(AI-assisted personal hobby and learning prototype; R0 simulation-only)."
                ),
                (
                    "BG-001..015 remain UNRESOLVED (human authority required; "
                    "constructionBlocked=true, nonHabitable=true, "
                    "constructionAuthorized=false, physical_operation_authorized=false)."
                ),
                (
                    "Sustainability remains not_assessed across all 9 settlement-005 sites "
                    "and farm fixtures; agronomic_ready=false."
                ),
                (
                    "Zero retired settlement-004 repositories are referenced in live "
                    "dependencies; all 8 dependencies target active settlement-005 "
                    "contributing_repos (with bioprinting-workbench as sole active bio-lab repo)."
                ),
                (
                    "deep-space-ship remains in comparative_transit_ledger operations "
                    "bookkeeping with 2 synthetic capillary/porous-tube microgravity "
                    "hydroponics tasks (5 h/wk total, linked to habitat-resource-sandbox "
                    "Ledger 4 microgravity_fluid_and_ventilation_separation), with "
                    "physical_flight_ready=false and habitability_assessed=false; uncrewed "
                    "satellite-platform hosts no farm module and receives zero farm tasks."
                ),
                (
                    "Compound Florida campus midday stress (examples/settlement-005/"
                    "compound-microgrid-stress.json): 31.351548 kWh/day base (40.1943% of "
                    "wet-season 78 kWh/day curtailed solar, 46.648452 kWh/day headroom) and "
                    "43.351548 kWh/day +1 Pocket Pal (55.5789%, 34.648452 kWh/day headroom) "
                    "incur 0 kWh extra grid import and 0 kWh battery SoC degradation ONLY IF "
                    "scheduled inside [09:00, 14:00]; continuous 24h bioprinting-workbench "
                    "operation across the 4h 15:00-19:00 storm outage adds +0.783591 kWh "
                    "directly to critical load shed (on top of 26.5/39.3/20.1 kWh)."
                ),
                (
                    "All weekly task hours, seasonal factors, and compound microgrid coupling "
                    "figures are synthetic illustrative R0 declared_assumption placeholders; "
                    "no flight, agronomic, electrical, clinical, wet-lab, food-security, "
                    "food-safety, storm-certification, or sustainability readiness is claimed."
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
                        "Crew capacity pools across earth-surface-rural-florida (80 h/wk), "
                        "the 6 crewed habitats, and comparative deep-space-ship (144 h/wk), "
                        "power/water utilities alignment, and deep-space-ship Ledger 4 "
                        "microgravity_fluid_and_ventilation_separation (porous-tube capillary "
                        "negative matric pressure 0.5-3.0 kPa, bubble point 15.0 kPa, "
                        "41.9625 L/day crop makeup, 839.25 L/day recirculation, 0.12111 kW "
                        "hydroponic delivery/degasser overhead, and rotary two-phase "
                        "transpiration separation)."
                    ),
                },
                {
                    "on_repo": "open-construction-equipment",
                    "reason": (
                        "Construction equipment (CTL-01 / BF-001..008 concepts) for "
                        "earthmoving_bulk, grading, trenching, lifting_heavy, and "
                        "material_transport Florida parcel tasks, midday solar-surplus "
                        "CTL-01 charging (12 kWh/day, 72 kWh/wk Mon-Sat), and terrestrial "
                        "fabrication bay loads (5.65 kWh/day = 3.6 fab + 2.05 maint) "
                        "coupled in examples/settlement-005/compound-microgrid-stress.json."
                    ),
                },
                {
                    "on_repo": "follow-me-drone-agent",
                    "reason": (
                        "Supervised S1 autonomous aerial crop_scouting flights over the "
                        "rural Florida parcel, citrus screenhouse, and drainage perimeter "
                        "plus midday solar-surplus battery dock charging (1 kWh/op-day / "
                        "6 kWh/wk reserved reconciled against 0.250729 kWh/op-day / "
                        "1.504376 kWh/wk modeled actual = 25.0729% in "
                        "examples/settlement-005/compound-microgrid-stress.json)."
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
                        "Supervised S1/S2 robotic assistance for parcel, controlled-environment, "
                        "and microgravity capillary hydroponics planting_harvesting and "
                        "irrigation_maintenance tasks, plus Florida Pocket Pal midday charging "
                        "(8 kWh/day baseline 28 h/wk and 20 kWh/day +1-unit stress 70 h/wk "
                        "coupled in examples/settlement-005/compound-microgrid-stress.json)."
                    ),
                },
                {
                    "on_repo": "bioprinting-workbench",
                    "reason": (
                        "Sole active bio-lab repository coupled onto the rural Florida campus "
                        "microgrid in examples/settlement-005/compound-microgrid-stress.json "
                        "(4.701548 kWh/day reference bench load evaluated in deferrable midday "
                        "[09:00, 14:00] vs continuous 24h non-deferrable storm-outage +0.783591 "
                        "kWh critical load shed)."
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
                        "Operator safety, storm-mode checklist, controlled-environment "
                        "agriculture, and microgravity capillary hydroponics procedure "
                        "training simulations."
                    ),
                },
            ],
        }
    )

    errors = validate_contribution(
        contribution, scenario, scenario_sha, repo_root=repo_root, raise_on_error=False
    )
    if errors:
        raise ContractError(
            "built invalid settlement-005 operations contribution: " + "; ".join(errors),
            errors=errors,
        )
    return contribution


def emit_settlement_005(
    out_path: Path | str = DEFAULT_OPERATIONS_V5_OUT_PATH,
    *,
    stress_out_path: Path | str | None = None,
    scenario_path: Path | str = DEFAULT_SCENARIO_V5_PATH,
    expected_scenario_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    calendar_path: Path | str = DEFAULT_CALENDAR_OUT_PATH,
    expected_calendar_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    solar_coupling_v4_path: Path | str = DEFAULT_SOLAR_COUPLING_V4_PATH,
    expected_solar_coupling_v4_sha256: str | None = None,
    generated_by: str = GENERATED_BY_V5_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> tuple[bytes, bytes | None, dict[str, Any], dict[str, Any] | None]:
    """Build, validate, and write canonical ``settlement-005`` contribution (and optional stress)."""
    contrib_target = Path(out_path)
    check_safe_output_path(contrib_target)
    output_targets = [contrib_target]
    input_paths = [Path(scenario_path), Path(farm_tasks_path)]

    stress_target: Path | None = None
    if stress_out_path is not None:
        stress_target = Path(stress_out_path)
        check_safe_output_path(stress_target)
        output_targets.append(stress_target)
        input_paths.extend(
            [Path(calendar_path), Path(indoor_config_path), Path(solar_coupling_v4_path)]
        )

    resolved_inputs = {p.resolve() for p in input_paths}
    resolved_outputs = [p.resolve() for p in output_targets]
    if len(set(resolved_outputs)) != len(resolved_outputs):
        raise ContractError("output files must have distinct paths")
    for out_res in resolved_outputs:
        if out_res in resolved_inputs:
            raise ContractError("output path must be distinct from all input files")

    stress_bytes: bytes | None = None
    stress_doc: dict[str, Any] | None = None
    if stress_target is not None:
        stress_doc = build_compound_microgrid_stress(
            scenario_path=scenario_path,
            expected_scenario_sha256=expected_scenario_sha256,
            calendar_path=calendar_path,
            expected_calendar_sha256=expected_calendar_sha256,
            indoor_config_path=indoor_config_path,
            expected_indoor_config_sha256=expected_indoor_config_sha256,
            solar_coupling_v4_path=solar_coupling_v4_path,
            expected_solar_coupling_v4_sha256=expected_solar_coupling_v4_sha256,
        )
        stress_bytes = canonical_json_bytes(stress_doc)

    contribution = build_settlement_005_contribution(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        farm_tasks_path=farm_tasks_path,
        expected_farm_tasks_sha256=expected_farm_tasks_sha256,
        generated_by=generated_by,
        repo_root=repo_root,
    )
    contrib_bytes = canonical_json_bytes(contribution)

    if stress_target is not None and stress_bytes is not None:
        stress_target.parent.mkdir(parents=True, exist_ok=True)
        stress_target.write_bytes(stress_bytes)

    contrib_target.parent.mkdir(parents=True, exist_ok=True)
    contrib_target.write_bytes(contrib_bytes)

    return contrib_bytes, stress_bytes, contribution, stress_doc


__all__ = [
    "BASE_MIDDAY_COMPOUND_KWH",
    "BIOPRINT_DAILY_KWH",
    "BIOPRINT_OUTAGE_4H_KWH",
    "COMPOUND_STRESS_SCHEMA",
    "CREWED_HABITAT_SITES",
    "DEEP_SPACE_HYDRO_TASK_SPECS",
    "DEEP_SPACE_SITE_ID",
    "DEFAULT_COMPOUND_STRESS_OUT_PATH",
    "DEFAULT_CONTRACT_V5_PATH",
    "DEFAULT_OPERATIONS_V5_OUT_PATH",
    "DEFAULT_SCENARIO_V5_PATH",
    "DEFAULT_SOLAR_COUPLING_V4_PATH",
    "FLORIDA_SITE_ID",
    "GENERATED_BY_COMPOUND_STRESS_DEFAULT",
    "GENERATED_BY_V5_DEFAULT",
    "PINNED_CALENDAR_V3_BYTES",
    "PINNED_CALENDAR_V3_SHA256",
    "PINNED_CONTRACT_V5_BYTES",
    "PINNED_CONTRACT_V5_SHA256",
    "PINNED_FARM_TASKS_BYTES",
    "PINNED_FARM_TASKS_SHA256",
    "PINNED_INDOOR_STORM_BYTES",
    "PINNED_INDOOR_STORM_SHA256",
    "PINNED_SCENARIO_V5_BYTES",
    "PINNED_SCENARIO_V5_ID",
    "PINNED_SCENARIO_V5_SHA256",
    "PINNED_SOLAR_COUPLING_V4_BYTES",
    "PINNED_SOLAR_COUPLING_V4_SHA256",
    "PLUS1_MIDDAY_COMPOUND_KWH",
    "SCENARIO_CASE_IDS",
    "build_compound_microgrid_stress",
    "build_settlement_005_contribution",
    "emit_compound_microgrid_stress",
    "emit_settlement_005",
    "validate_compound_microgrid_stress",
]
