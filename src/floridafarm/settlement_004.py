"""Synthetic settlement-004 solar-microgrid coupling and operations contribution emitter.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-004``. Emits two deterministic, canonical JSON
artifacts without modifying any frozen ``settlement-001``, ``settlement-002``, or
``settlement-003`` outputs:

1. ``examples/settlement-004/solar-microgrid-coupling.json``
   (``floridafarm-solar-microgrid-coupling/1``): Couples the Mon-Sat CTL-01
   (``72 kWh/wk``) and follow-me drone (``6 kWh/wk``) midday solar-surplus
   charging schedule (``78 kWh/wk``, ``13 kWh/day`` inside ``[600, 750]`` min)
   from ``examples/settlement-003/weekly-operations-calendar.json`` directly
   against ``config/florida-elevated-humid-storm.json`` (``170.2 kWh/day``
   curtailed solar, ``15:00-19:00`` convective storm grid outage) across
   ``baseline``, ``wet_season`` (Jun-Sep), and ``dry_season`` (Oct-May)
   operating profiles, quantifying charging share of curtailed solar
   (``7.6381%`` baseline) and battery reserve headroom transparently.
2. ``examples/settlement-004/operations-contribution.json``
   (``operations-contribution/2``): Canonical ``settlement-004`` operations
   contribution preserving the 15 ``settlement-003`` tasks (9 rural Florida
   parcel tasks + 6 scale-tiered CEA tasks across the 6 crewed habitats) plus
   2 dedicated ``deep-space-ship`` capillary/porous-tube microgravity
   hydroponics tasks tied to ``habitat-resource-sandbox`` Ledger 4
   (``microgravity_fluid_and_ventilation_separation``).

All quantities, task hours, seasonal microgrid factors, charging shares, and
battery reserve headroom metrics are synthetic and illustrative
(``declared_assumption``). ``BG-001..015`` remain UNRESOLVED,
``sustainability`` remains ``not_assessed``, ``physical_flight_ready`` remains
``false``, and ``habitability_assessed`` remains ``false``. No flight,
agronomic, electrical, food-security, food-safety, storm-certification,
sustainability, physical, construction, or habitation readiness is claimed.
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
    PINNED_SCENARIO_V3_SHA256,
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
from .settlement_004_contract import (
    CONTRIBUTION_SCHEMA,
    OperationsError,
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

SOLAR_COUPLING_SCHEMA = "floridafarm-solar-microgrid-coupling/1"

PINNED_SCENARIO_V4_ID = SCENARIO_ID
PINNED_SCENARIO_V4_BYTES = 12094
PINNED_SCENARIO_V4_SHA256 = (
    "a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b"
)

PINNED_CONTRACT_V4_BYTES = 47100
PINNED_CONTRACT_V4_SHA256 = (
    "79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47"
)

PINNED_CALENDAR_V3_BYTES = 276924
PINNED_CALENDAR_V3_SHA256 = (
    "7e386f9f5b0c5b27afd4e6c11fa18d2fbcb75dbadc5c2591d6164c62da29825e"
)

DEEP_SPACE_SITE_ID = "deep-space-ship"
DEHUMIDIFICATION_LOAD_NAME = "dehumidification (synthetic load)"

DEFAULT_SCENARIO_V4_PATH = REPO_ROOT / "examples" / "settlement-004" / "scenario.json"
DEFAULT_CONTRACT_V4_PATH = (
    REPO_ROOT / "src" / "floridafarm" / "settlement_004_contract.py"
)
DEFAULT_SOLAR_COUPLING_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-004" / "solar-microgrid-coupling.json"
)
DEFAULT_OPERATIONS_V4_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-004" / "operations-contribution.json"
)

GENERATED_BY_COUPLING_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-solar-microgrid-coupling "
    "--out examples/settlement-004/solar-microgrid-coupling.json"
)
GENERATED_BY_V4_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-settlement-004 "
    "--out examples/settlement-004/operations-contribution.json"
)

# Operating profiles coupled against config/florida-elevated-humid-storm.json.
# Annual month-weighted solar_scale and dehumidification_kw satisfy:
#   (4 * wet_season + 8 * dry_season) / 12 == baseline
# exactly: (4 * 0.8 + 8 * 1.1) / 12 = 1.0 and (4 * 18 + 8 * 13.5) / 12 = 15.0 kW.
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
            "dehumidification / 20 kW total critical load, and 15:00-19:00 4-hour "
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
            "solar attenuation (355.2 kWh/day) for afternoon cloud build-up and "
            "elevated 18 kW dehumidification (23 kW critical load) alongside the "
            "daily 15:00-19:00 4-hour convective storm grid outage."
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
            "(488.4 kWh/day) and reduced 13.5 kW dehumidification (18.5 kW critical "
            "load) with nominal all-day grid availability; 2-hour (15:00-17:00) and "
            "4-hour (15:00-19:00) contingency outages are evaluated separately in "
            "outage_sensitivity."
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

# Two dedicated deep-space-ship microgravity capillary/porous-tube hydroponics
# tasks aligned with habitat-resource-sandbox Ledger 4
# (microgravity_fluid_and_ventilation_separation in
# examples/settlement-004/deep-space-ship-ledgers-v2.json).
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
        raise OperationsError(f"invalid minute of day: {minute!r}")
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


def _extract_calendar_charging_summary(
    calendar_doc: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Extract and cross-check Mon-Sat charging blocks from the settlement-003 calendar."""
    if not isinstance(calendar_doc, dict):
        raise OperationsError("weekly operations calendar must be a JSON object")
    if calendar_doc.get("schema") != "floridafarm-weekly-operations-calendar/1":
        raise OperationsError(
            f"unexpected calendar schema: {calendar_doc.get('schema')!r}"
        )
    if calendar_doc.get("operating_days") != list(OPERATING_DAYS):
        raise OperationsError("calendar operating_days must match Monday..Saturday")

    seasons = calendar_doc.get("seasons")
    if not isinstance(seasons, dict) or not set(SEASON_IDS).issubset(seasons.keys()):
        raise OperationsError("calendar missing required baseline/wet_season/dry_season entries")

    canonical_blocks: list[dict[str, Any]] | None = None
    for season_id in SEASON_IDS:
        days = seasons[season_id].get("days")
        if not isinstance(days, list) or len(days) != len(OPERATING_DAYS):
            raise OperationsError(f"calendar seasons.{season_id}.days must have 6 operating days")
        for day_obj in days:
            blocks = day_obj.get("charging_blocks")
            if not isinstance(blocks, list) or len(blocks) != 2:
                raise OperationsError(
                    f"calendar {season_id} {day_obj.get('day')} expected 2 charging blocks"
                )
            normalized = [
                {
                    "asset_label": str(b["asset_label"]),
                    "performer_class": str(b["performer_class"]),
                    "capability_id": str(b["capability_id"]),
                    "charger_id": str(b["charger_id"]),
                    "zone": str(b["zone"]),
                    "start_minute": int(b["start_minute"]),
                    "end_minute": int(b["end_minute"]),
                    "start_hhmm": str(b["start_hhmm"]),
                    "end_hhmm": str(b["end_hhmm"]),
                    "hours": fmt_decimal(parse_nonneg_decimal_str(b["hours"])),
                    "power_kw": fmt_decimal(parse_nonneg_decimal_str(b["power_kw"])),
                    "energy_kwh": fmt_decimal(parse_nonneg_decimal_str(b["energy_kwh"])),
                    "grounding_ref": str(b["grounding_ref"]),
                }
                for b in blocks
            ]
            normalized.sort(key=lambda item: (item["start_minute"], item["end_minute"]))
            if canonical_blocks is None:
                canonical_blocks = normalized
            elif normalized != canonical_blocks:
                raise OperationsError(
                    f"calendar {season_id} {day_obj.get('day')} charging blocks diverge from baseline template"
                )

    assert canonical_blocks is not None
    days_count = Decimal(len(OPERATING_DAYS))
    win_start = min(b["start_minute"] for b in canonical_blocks)
    win_end = max(b["end_minute"] for b in canonical_blocks)
    if (win_start, win_end) != (600, 750):
        raise OperationsError(
            f"expected charging window [600, 750], got [{win_start}, {win_end}]"
        )

    daily_kwh = sum((parse_nonneg_decimal_str(b["energy_kwh"]) for b in canonical_blocks), Decimal("0"))
    daily_h = sum((parse_nonneg_decimal_str(b["hours"]) for b in canonical_blocks), Decimal("0"))

    # Compute exact hourly interval demand across the 24 60-minute intervals.
    hourly_demand: list[dict[str, Any]] = []
    for idx in range(24):
        iv_start = idx * 60
        iv_end = iv_start + 60
        ctl01_kwh = Decimal("0")
        drone_kwh = Decimal("0")
        for b in canonical_blocks:
            left = max(iv_start, b["start_minute"])
            right = min(iv_end, b["end_minute"])
            if left >= right:
                continue
            draw = parse_nonneg_decimal_str(b["power_kw"]) * (Decimal(right - left) / Decimal(60))
            if b["performer_class"] == "construction_equipment":
                ctl01_kwh += draw
            elif b["performer_class"] == "drone":
                drone_kwh += draw
            else:
                raise OperationsError(
                    f"unexpected charging performer_class: {b['performer_class']!r}"
                )
        total_iv = ctl01_kwh + drone_kwh
        if total_iv > 0:
            hourly_demand.append(
                {
                    "interval_index": idx,
                    "start_minute": iv_start,
                    "end_minute": iv_end,
                    "start_hhmm": _fmt_hhmm(iv_start),
                    "end_hhmm": _fmt_hhmm(iv_end),
                    "ctl01_charging_kwh": fmt_decimal(ctl01_kwh),
                    "drone_charging_kwh": fmt_decimal(drone_kwh),
                    "total_charging_kwh": fmt_decimal(total_iv),
                }
            )

    assets = []
    for b in canonical_blocks:
        e_day = parse_nonneg_decimal_str(b["energy_kwh"])
        h_day = parse_nonneg_decimal_str(b["hours"])
        assets.append(
            {
                **b,
                "daily_hours": fmt_decimal(h_day),
                "weekly_hours": fmt_decimal(h_day * days_count),
                "daily_energy_kwh": fmt_decimal(e_day),
                "weekly_energy_kwh": fmt_decimal(e_day * days_count),
            }
        )

    summary = {
        "source_calendar_schema": calendar_doc["schema"],
        "window_start_minute": win_start,
        "window_end_minute": win_end,
        "window_start_hhmm": _fmt_hhmm(win_start),
        "window_end_hhmm": _fmt_hhmm(win_end),
        "window_duration_hours": fmt_decimal(Decimal(win_end - win_start) / Decimal(60)),
        "operating_days_per_week": len(OPERATING_DAYS),
        "rest_days_per_week": 1,
        "rest_day": REST_DAY,
        "daily_charging_hours": fmt_decimal(daily_h),
        "weekly_charging_hours": fmt_decimal(daily_h * days_count),
        "daily_charging_kwh": fmt_decimal(daily_kwh),
        "weekly_charging_kwh": fmt_decimal(daily_kwh * days_count),
        "all_seasons_consistent": True,
        "assets": assets,
        "hourly_interval_demand": hourly_demand,
    }
    return summary, canonical_blocks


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
        raise OperationsError(
            f"indoor fixture missing continuous load {DEHUMIDIFICATION_LOAD_NAME!r}"
        )
    outage_set = set(outage_intervals)
    cfg["grid"]["available_by_interval"] = [
        idx not in outage_set for idx in range(cfg["intervals"]["count"])
    ]
    return cfg


def _attach_charging_timers(
    indoor_cfg: dict[str, Any], charging_blocks: list[dict[str, Any]]
) -> dict[str, Any]:
    coupled_cfg = copy.deepcopy(indoor_cfg)
    for b in charging_blocks:
        coupled_cfg["timers"].append(
            {
                "name": f"coupled midday solar charge: {b['charger_id']} ({b['performer_class']})",
                "power_kw": float(parse_nonneg_decimal_str(b["power_kw"])),
                "criticality": "noncritical",
                "source_label": (
                    "coupled from examples/settlement-003/weekly-operations-calendar.json "
                    "(synthetic midday solar-surplus charging block)"
                ),
                "schedule": [
                    {
                        "start_minute": int(b["start_minute"]),
                        "end_minute": int(b["end_minute"]),
                    }
                ],
            }
        )
    return coupled_cfg


def _evaluate_profile_simulation(
    base_indoor_cfg: dict[str, Any],
    charging_blocks: list[dict[str, Any]],
    *,
    solar_scale: Decimal,
    dehumidification_kw: Decimal,
    outage_intervals: tuple[int, ...],
) -> dict[str, Any]:
    """Run paired uncoupled vs directly-coupled indoor microgrid simulations."""
    uncoupled_cfg = _apply_microgrid_profile(
        base_indoor_cfg,
        solar_scale=solar_scale,
        dehumidification_kw=dehumidification_kw,
        outage_intervals=outage_intervals,
    )
    coupled_cfg = _attach_charging_timers(uncoupled_cfg, charging_blocks)

    sim_u = simulate_day(uncoupled_cfg)
    sim_c = simulate_day(coupled_cfg)
    eu = sim_u["energy_summary"]
    ec = sim_c["energy_summary"]
    wc = sim_c["water_summary"]
    bat_cfg = uncoupled_cfg["battery"]

    floor_kwh = _dec(bat_cfg["minimum_charge_kwh"])
    cap_kwh = _dec(bat_cfg["capacity_kwh"])
    discharge_eff = _dec(bat_cfg["discharge_efficiency"])

    curt_before = _dec(eu["solar_curtailed_kwh"])
    curt_after = _dec(ec["solar_curtailed_kwh"])
    solar_avail = _dec(eu["solar_available_kwh"])
    charge_req = sum((parse_nonneg_decimal_str(b["energy_kwh"]) for b in charging_blocks), Decimal("0"))

    # Per-interval curtailed-solar deduction check (no double counting).
    surplus_ledger: list[dict[str, Any]] = []
    credited_total = Decimal("0")
    unserved_total = Decimal("0")
    for idx, (iv_u, iv_c) in enumerate(zip(sim_u["intervals"], sim_c["intervals"])):
        iv_start = int(iv_u["start_minute"])
        iv_end = int(iv_u["end_minute"])
        curt_u = _dec(iv_u["solar_curtailed_kwh"])
        ctl01_req = Decimal("0")
        drone_req = Decimal("0")
        for b in charging_blocks:
            left = max(iv_start, int(b["start_minute"]))
            right = min(iv_end, int(b["end_minute"]))
            if left >= right:
                continue
            draw = parse_nonneg_decimal_str(b["power_kw"]) * (Decimal(right - left) / Decimal(60))
            if b["performer_class"] == "construction_equipment":
                ctl01_req += draw
            else:
                drone_req += draw
        req_iv = ctl01_req + drone_req
        credited_iv = min(req_iv, curt_u)
        unserved_iv = req_iv - credited_iv
        credited_total += credited_iv
        unserved_total += unserved_iv

        if curt_u > 0 or req_iv > 0:
            curt_c = _dec(iv_c["solar_curtailed_kwh"])
            if fmt_decimal(curt_u - credited_iv) != fmt_decimal(curt_c):
                raise OperationsError(
                    f"interval {idx}: coupled curtailed solar ({fmt_decimal(curt_c)}) != "
                    f"uncoupled ({fmt_decimal(curt_u)}) - credited ({fmt_decimal(credited_iv)})"
                )
            iv_share = (credited_iv / curt_u) if curt_u > 0 else Decimal("0")
            surplus_ledger.append(
                {
                    "interval_index": idx,
                    "start_minute": iv_start,
                    "end_minute": iv_end,
                    "start_hhmm": _fmt_hhmm(iv_start),
                    "end_hhmm": _fmt_hhmm(iv_end),
                    "grid_available": bool(iv_c["grid_available"]),
                    "solar_available_kwh": fmt_decimal(_dec(iv_u["solar_available_kwh"])),
                    "curtailed_before_charging_kwh": fmt_decimal(curt_u),
                    "ctl01_charging_kwh": fmt_decimal(ctl01_req),
                    "drone_charging_kwh": fmt_decimal(drone_req),
                    "total_charging_kwh": fmt_decimal(req_iv),
                    "charging_credited_kwh": fmt_decimal(credited_iv),
                    "charging_unserved_kwh": fmt_decimal(unserved_iv),
                    "curtailed_after_charging_kwh": fmt_decimal(curt_c),
                    "interval_charging_share_pct": _pct_from_fraction(iv_share),
                    "battery_charge_end_kwh": fmt_decimal(_dec(iv_c["battery_charge_end_kwh"])),
                }
            )

    max_bat_delta = max(
        abs(_dec(iv_c["battery_charge_end_kwh"]) - _dec(iv_u["battery_charge_end_kwh"]))
        for iv_u, iv_c in zip(sim_u["intervals"], sim_c["intervals"])
    )
    extra_grid = _dec(ec["grid_to_loads_kwh"]) - _dec(eu["grid_to_loads_kwh"])

    share_curt = (credited_total / curt_before) if curt_before > 0 else Decimal("0")
    share_solar = (credited_total / solar_avail) if solar_avail > 0 else Decimal("0")

    init_soc = _dec(ec["battery_initial_charge_kwh"])
    soc_1000 = _dec(sim_c["intervals"][9]["battery_charge_end_kwh"])
    soc_1300 = _dec(sim_c["intervals"][12]["battery_charge_end_kwh"])
    soc_1500 = _dec(sim_c["intervals"][14]["battery_charge_end_kwh"])
    min_soc = min(_dec(iv["battery_charge_end_kwh"]) for iv in sim_c["intervals"])
    final_soc = _dec(ec["battery_final_charge_kwh"])

    outage_crit_req = sum(
        (_dec(iv["requested_critical_kwh"]) for iv in sim_c["intervals"] if not iv["grid_available"]),
        Decimal("0"),
    )
    outage_bat_deliv = sum(
        (_dec(iv["battery_to_loads_kwh"]) for iv in sim_c["intervals"] if not iv["grid_available"]),
        Decimal("0"),
    )

    crit_load_kw = sum(
        (_dec(ld["power_kw"]) for ld in uncoupled_cfg["continuous_loads"] if ld["criticality"] == "critical"),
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

    return {
        "critical_load_kw": fmt_decimal(crit_load_kw),
        "outage_window": outage_win,
        "daily_coupling": {
            "solar_available_kwh": fmt_decimal(solar_avail),
            "indoor_solar_to_loads_kwh": fmt_decimal(_dec(eu["solar_to_loads_kwh"])),
            "indoor_solar_to_battery_kwh": fmt_decimal(_dec(eu["solar_to_battery_kwh"])),
            "curtailed_solar_before_charging_kwh": fmt_decimal(curt_before),
            "charging_requested_kwh": fmt_decimal(charge_req),
            "charging_credited_from_curtailed_solar_kwh": fmt_decimal(credited_total),
            "charging_unserved_kwh": fmt_decimal(unserved_total),
            "charging_fully_served_by_curtailed_solar": unserved_total == 0,
            "curtailed_solar_after_charging_kwh": fmt_decimal(curt_after),
            "charging_share_of_curtailed_solar_fraction": fmt_decimal(share_curt),
            "charging_share_of_curtailed_solar_pct": _pct_from_fraction(share_curt),
            "charging_share_of_total_solar_fraction": fmt_decimal(share_solar),
            "charging_share_of_total_solar_pct": _pct_from_fraction(share_solar),
            "additional_grid_import_from_charging_kwh": fmt_decimal(extra_grid),
            "max_battery_soc_delta_from_charging_kwh": fmt_decimal(max_bat_delta),
            "energy_balance_max_residual_kwh": fmt_decimal(_dec(ec["energy_balance_max_residual_kwh"])),
            "surplus_interval_ledger": surplus_ledger,
        },
        "battery_reserve_headroom": {
            "capacity_kwh": fmt_decimal(cap_kwh),
            "minimum_reserve_floor_kwh": fmt_decimal(floor_kwh),
            "initial_soc_kwh": fmt_decimal(init_soc),
            "initial_headroom_kwh": fmt_decimal(init_soc - floor_kwh),
            "pre_charging_soc_at_1000_kwh": fmt_decimal(soc_1000),
            "pre_charging_headroom_at_1000_kwh": fmt_decimal(soc_1000 - floor_kwh),
            "post_charging_soc_at_1300_kwh": fmt_decimal(soc_1300),
            "post_charging_headroom_at_1300_kwh": fmt_decimal(soc_1300 - floor_kwh),
            "pre_storm_soc_at_1500_kwh": fmt_decimal(soc_1500),
            "pre_storm_headroom_at_1500_kwh": fmt_decimal(soc_1500 - floor_kwh),
            "pre_storm_deliverable_kwh": fmt_decimal((soc_1500 - floor_kwh) * discharge_eff),
            "charging_induced_headroom_delta_kwh": fmt_decimal(max_bat_delta),
            "minimum_daily_soc_kwh": fmt_decimal(min_soc),
            "minimum_daily_headroom_kwh": fmt_decimal(min_soc - floor_kwh),
            "reaches_reserve_floor": min_soc <= floor_kwh,
            "outage_intervals": int(ec["outage_intervals"]),
            "outage_critical_requested_kwh": fmt_decimal(outage_crit_req),
            "outage_battery_delivered_kwh": fmt_decimal(outage_bat_deliv),
            "outage_critical_shed_kwh": fmt_decimal(_dec(ec["shed_critical_kwh"])),
            "outage_noncritical_shed_kwh": fmt_decimal(_dec(ec["shed_noncritical_kwh"])),
            "end_of_day_soc_kwh": fmt_decimal(final_soc),
            "end_of_day_headroom_kwh": fmt_decimal(final_soc - floor_kwh),
            "battery_recovery_target_met": bool(ec["battery_recovery_target_met"]),
            "grid_to_battery_recovery_kwh": fmt_decimal(_dec(ec["grid_to_battery_kwh"])),
            "water_power_coupled_shortfall_l": fmt_decimal(_dec(wc["shortfall_l"])),
        },
    }


def build_solar_microgrid_coupling(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V4_PATH,
    expected_scenario_sha256: str | None = None,
    calendar_path: Path | str = DEFAULT_CALENDAR_OUT_PATH,
    expected_calendar_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    generated_by: str = GENERATED_BY_COUPLING_DEFAULT,
) -> dict[str, Any]:
    """Build the canonical ``floridafarm-solar-microgrid-coupling/1`` artifact."""
    scen_file = Path(scenario_path)
    cal_file = Path(calendar_path)
    indoor_file = Path(indoor_config_path)

    scenario, scenario_sha = load_scenario(scen_file)
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "scenario")
    scenario_bytes = len(scen_file.read_bytes())

    calendar_doc, cal_raw = load_strict_json(cal_file)
    cal_sha = sha256_bytes(cal_raw)
    _check_expected_sha(cal_sha, expected_calendar_sha256, "weekly-operations-calendar")

    indoor_raw = indoor_file.read_bytes()
    indoor_sha = sha256_bytes(indoor_raw)
    _check_expected_sha(indoor_sha, expected_indoor_config_sha256, "indoor-storm fixture")
    indoor_cfg = load_indoor_scenario(indoor_file)

    charging_summary, charging_blocks = _extract_calendar_charging_summary(calendar_doc)
    ctl01_daily = next(
        parse_nonneg_decimal_str(b["energy_kwh"])
        for b in charging_blocks
        if b["performer_class"] == "construction_equipment"
    )
    drone_daily = next(
        parse_nonneg_decimal_str(b["energy_kwh"])
        for b in charging_blocks
        if b["performer_class"] == "drone"
    )
    op_days_dec = Decimal(len(OPERATING_DAYS))
    week_days_dec = Decimal(7)
    weekly_charge = (ctl01_daily + drone_daily) * op_days_dec

    bat_cfg = indoor_cfg["battery"]
    cap_kwh = _dec(bat_cfg["capacity_kwh"])
    init_kwh = _dec(bat_cfg["initial_charge_kwh"])
    floor_kwh = _dec(bat_cfg["minimum_charge_kwh"])
    rec_kwh = _dec(bat_cfg["recovery_target_charge_kwh"])
    dis_eff = _dec(bat_cfg["discharge_efficiency"])

    profiles: dict[str, dict[str, Any]] = {}
    for season_id in SEASON_IDS:
        spec = _SEASONAL_MICROGRID_PROFILES[season_id]
        eval_res = _evaluate_profile_simulation(
            indoor_cfg,
            charging_blocks,
            solar_scale=spec["solar_scale"],
            dehumidification_kw=spec["dehumidification_kw"],
            outage_intervals=spec["outage_intervals"],
        )
        cal_sum = calendar_doc["seasons"][season_id]["summary"]
        daily_c = eval_res["daily_coupling"]
        headroom = eval_res["battery_reserve_headroom"]

        curt_day = parse_nonneg_decimal_str(daily_c["curtailed_solar_before_charging_kwh"])
        op6_curt_before = curt_day * op_days_dec
        op6_curt_after = op6_curt_before - weekly_charge
        op6_share = (weekly_charge / op6_curt_before) if op6_curt_before > 0 else Decimal("0")
        week7_curt_before = curt_day * week_days_dec
        week7_curt_after = week7_curt_before - weekly_charge
        week7_share = (weekly_charge / week7_curt_before) if week7_curt_before > 0 else Decimal("0")

        if headroom["reaches_reserve_floor"]:
            autonomy_note = (
                f"Midday solar-surplus charging ({daily_c['charging_credited_from_curtailed_solar_kwh']} "
                f"kWh/day = {daily_c['charging_share_of_curtailed_solar_pct']}% of "
                f"{daily_c['curtailed_solar_before_charging_kwh']} kWh/day curtailed solar) "
                "causes 0 kWh battery reduction (pre-storm SoC stays at 90 kWh / 55 kWh "
                "headroom above the 35 kWh floor). Honest autonomy gap: during the 4-hour "
                "15:00-19:00 storm grid outage, the 90 kWh battery still reaches its 35 kWh "
                f"reserve floor (0 kWh trough headroom) with {headroom['outage_critical_shed_kwh']} "
                "kWh critical load shed, independent of midday charging."
            )
        else:
            autonomy_note = (
                f"Midday solar-surplus charging ({daily_c['charging_credited_from_curtailed_solar_kwh']} "
                f"kWh/day = {daily_c['charging_share_of_curtailed_solar_pct']}% of "
                f"{daily_c['curtailed_solar_before_charging_kwh']} kWh/day curtailed solar) "
                "causes 0 kWh battery reduction and 0 kWh extra grid import. With grid up "
                f"all day, minimum battery reserve headroom remains {headroom['minimum_daily_headroom_kwh']} "
                "kWh above the 35 kWh floor (0 kWh critical shed)."
            )

        profile_entry: dict[str, Any] = {
            "profile_id": season_id,
            "label": spec["label"],
            "months": list(spec["months"]),
            "month_count": spec["month_count"],
            "parameter_basis": spec["parameter_basis"],
            "microgrid_parameters": {
                "solar_scale": fmt_decimal(spec["solar_scale"]),
                "dehumidification_kw": fmt_decimal(spec["dehumidification_kw"]),
                "total_critical_load_kw": eval_res["critical_load_kw"],
                "storm_outage_intervals": list(spec["outage_intervals"]),
                "storm_outage_window": eval_res["outage_window"],
                "rationale": spec["rationale"],
            },
            "calendar_workload_reference": {
                "total_work_hours_per_week": cal_sum["total_work_hours"],
                "parcel_work_hours_per_week": cal_sum["parcel_work_hours"],
                "cross_repo_work_hours_per_week": cal_sum["cross_repo_work_hours"],
                "ctl01_work_hours_per_week": cal_sum["hours_by_performer_class"][
                    "construction_equipment"
                ],
                "drone_work_hours_per_week": cal_sum["hours_by_performer_class"]["drone"],
                "latest_outdoor_end_minute": cal_sum["latest_outdoor_end_minute"],
                "latest_outdoor_end_hhmm": cal_sum["latest_outdoor_end_hhmm"],
                "latest_work_end_minute": cal_sum["latest_work_end_minute"],
                "latest_work_end_hhmm": cal_sum["latest_work_end_hhmm"],
            },
            "daily_operating_day_coupling": daily_c,
            "battery_reserve_headroom": {
                **headroom,
                "honest_autonomy_note": autonomy_note,
            },
            "weekly_rollup": {
                "operating_days": len(OPERATING_DAYS),
                "rest_days": 1,
                "ctl01_weekly_charging_kwh": fmt_decimal(ctl01_daily * op_days_dec),
                "drone_weekly_charging_kwh": fmt_decimal(drone_daily * op_days_dec),
                "operating_days_charging_kwh": fmt_decimal(weekly_charge),
                "operating_days_curtailed_solar_before_charging_kwh": fmt_decimal(op6_curt_before),
                "operating_days_curtailed_solar_after_charging_kwh": fmt_decimal(op6_curt_after),
                "operating_days_charging_share_fraction": fmt_decimal(op6_share),
                "operating_days_charging_share_pct": _pct_from_fraction(op6_share),
                "full_week_7d_curtailed_solar_before_charging_kwh": fmt_decimal(week7_curt_before),
                "full_week_7d_curtailed_solar_after_charging_kwh": fmt_decimal(week7_curt_after),
                "full_week_7d_charging_share_fraction": fmt_decimal(week7_share),
                "full_week_7d_charging_share_pct": _pct_from_fraction(week7_share),
            },
        }

        if season_id == "dry_season":
            contingencies = []
            for case_id, case_label, outage_iv in _DRY_SEASON_CONTINGENCY_CASES:
                c_res = _evaluate_profile_simulation(
                    indoor_cfg,
                    charging_blocks,
                    solar_scale=spec["solar_scale"],
                    dehumidification_kw=spec["dehumidification_kw"],
                    outage_intervals=outage_iv,
                )
                c_head = c_res["battery_reserve_headroom"]
                c_day = c_res["daily_coupling"]
                contingencies.append(
                    {
                        "case_id": case_id,
                        "label": case_label,
                        "outage_intervals": list(outage_iv),
                        "outage_window": c_res["outage_window"],
                        "charging_credited_kwh": c_day["charging_credited_from_curtailed_solar_kwh"],
                        "charging_share_of_curtailed_solar_pct": c_day[
                            "charging_share_of_curtailed_solar_pct"
                        ],
                        "charging_induced_headroom_delta_kwh": c_head[
                            "charging_induced_headroom_delta_kwh"
                        ],
                        "pre_storm_headroom_kwh": c_head["pre_storm_headroom_at_1500_kwh"],
                        "minimum_daily_soc_kwh": c_head["minimum_daily_soc_kwh"],
                        "minimum_daily_headroom_kwh": c_head["minimum_daily_headroom_kwh"],
                        "reaches_reserve_floor": c_head["reaches_reserve_floor"],
                        "outage_critical_shed_kwh": c_head["outage_critical_shed_kwh"],
                        "water_power_coupled_shortfall_l": c_head[
                            "water_power_coupled_shortfall_l"
                        ],
                        "battery_recovery_target_met": c_head["battery_recovery_target_met"],
                    }
                )
            profile_entry["outage_sensitivity"] = contingencies

        profiles[season_id] = profile_entry

    # Storm-window counterfactual: shifting the 13 kWh/day charging load into
    # 15:00-19:00 ([900, 1140]) finds 0 kWh curtailed solar available.
    base_sim = simulate_day(indoor_cfg)
    storm_window_curtailed = sum(
        (_dec(iv["solar_curtailed_kwh"]) for iv in base_sim["intervals"] if not iv["grid_available"]),
        Decimal("0"),
    )
    storm_counterfactual = {
        "window_start_minute": 900,
        "window_end_minute": 1140,
        "window_start_hhmm": "15:00",
        "window_end_hhmm": "19:00",
        "charging_requested_kwh": charging_summary["daily_charging_kwh"],
        "curtailed_solar_available_in_window_kwh": fmt_decimal(storm_window_curtailed),
        "charging_credited_kwh": "0",
        "charging_unserved_kwh": charging_summary["daily_charging_kwh"],
        "reference_contrast": "config/yard-schedule-example.json#bf001-storm-standby-contrast",
        "note": (
            "Attempting to charge CTL-01 and drone batteries during the 15:00-19:00 "
            "convective storm outage yields 0 kWh curtailed solar credit (100% unserved "
            "under curtailed-solar-only dispatch), confirming why midday [600, 750] "
            "charging avoids grid outage overlap and preserves pre-storm battery SoC."
        ),
    }

    base_p = profiles["baseline"]
    wet_p = profiles["wet_season"]
    dry_p = profiles["dry_season"]
    annual_weighted_check = {
        "formula": "(4 * wet_season + 8 * dry_season) / 12",
        "wet_season_months": int(WET_SEASON_MONTH_COUNT),
        "dry_season_months": int(DRY_SEASON_MONTH_COUNT),
        "solar_scale": _conservation_entry(
            parse_nonneg_decimal_str(base_p["microgrid_parameters"]["solar_scale"]),
            parse_nonneg_decimal_str(wet_p["microgrid_parameters"]["solar_scale"]),
            parse_nonneg_decimal_str(dry_p["microgrid_parameters"]["solar_scale"]),
        ),
        "daily_solar_available_kwh": _conservation_entry(
            parse_nonneg_decimal_str(base_p["daily_operating_day_coupling"]["solar_available_kwh"]),
            parse_nonneg_decimal_str(wet_p["daily_operating_day_coupling"]["solar_available_kwh"]),
            parse_nonneg_decimal_str(dry_p["daily_operating_day_coupling"]["solar_available_kwh"]),
        ),
        "dehumidification_kw": _conservation_entry(
            parse_nonneg_decimal_str(base_p["microgrid_parameters"]["dehumidification_kw"]),
            parse_nonneg_decimal_str(wet_p["microgrid_parameters"]["dehumidification_kw"]),
            parse_nonneg_decimal_str(dry_p["microgrid_parameters"]["dehumidification_kw"]),
        ),
        "weekly_charging_kwh": _conservation_entry(
            parse_nonneg_decimal_str(base_p["weekly_rollup"]["operating_days_charging_kwh"]),
            parse_nonneg_decimal_str(wet_p["weekly_rollup"]["operating_days_charging_kwh"]),
            parse_nonneg_decimal_str(dry_p["weekly_rollup"]["operating_days_charging_kwh"]),
        ),
        "calendar_work_hours_per_week": _conservation_entry(
            parse_nonneg_decimal_str(
                base_p["calendar_workload_reference"]["total_work_hours_per_week"]
            ),
            parse_nonneg_decimal_str(
                wet_p["calendar_workload_reference"]["total_work_hours_per_week"]
            ),
            parse_nonneg_decimal_str(
                dry_p["calendar_workload_reference"]["total_work_hours_per_week"]
            ),
        ),
        "curtailed_solar_nonlinearity_note": (
            "Daily curtailed solar is a piecewise-nonlinear simulator output of solar "
            "generation minus loads and battery charging (weighted mean "
            f"{fmt_decimal(_weighted_annual(parse_nonneg_decimal_str(wet_p['daily_operating_day_coupling']['curtailed_solar_before_charging_kwh']), parse_nonneg_decimal_str(dry_p['daily_operating_day_coupling']['curtailed_solar_before_charging_kwh'])))} "
            f"kWh/day vs unmodified baseline {base_p['daily_operating_day_coupling']['curtailed_solar_before_charging_kwh']} kWh/day); "
            "reported directly from simulate_day without artificial linearization."
        ),
    }

    site_meta = next(s for s in scenario["sites"] if s["site_id"] == FLORIDA_SITE_ID)
    doc: dict[str, Any] = {
        "schema": SOLAR_COUPLING_SCHEMA,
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
            "AI-assisted personal hobby and learning solar-microgrid charging coupling "
            "analysis for settlement-004 (earth-surface-rural-florida). Couples the "
            "Mon-Sat CTL-01 (72 kWh/wk) and follow-me drone (6 kWh/wk) midday "
            "solar-surplus charging blocks (78 kWh/wk, 13 kWh/day inside [600, 750] "
            "min) from examples/settlement-003/weekly-operations-calendar.json "
            "directly against config/florida-elevated-humid-storm.json across "
            "baseline, wet-season (Jun-Sep), and dry-season (Oct-May) operating "
            "profiles. All quantities are synthetic and illustrative "
            "(declared_assumption). BG-001..015 remain UNRESOLVED and sustainability "
            "remains not_assessed. No electrical, agronomic, food-security, "
            "storm-certification, sustainability, or physical operation readiness is claimed."
        ),
        "gates": [
            (
                "Owner review and approval of synthetic settlement-004 solar-microgrid "
                "coupling analysis pending (AI-assisted personal hobby and learning prototype)."
            ),
            (
                "BG-001..015 remain UNRESOLVED (human authority required; "
                "constructionAuthorized=false, physical_operation_authorized=false)."
            ),
            (
                "Sustainability remains not_assessed across all 9 settlement-004 sites "
                "and farm fixtures."
            ),
            (
                "Honest storm-autonomy gap: while midday charging uses only 7.6381% of "
                "baseline curtailed solar (13 / 170.2 kWh/day) and causes 0 kWh battery "
                "SoC degradation, the 90 kWh battery (35 kWh reserve floor, 49.5 kWh "
                "deliverable) still hits 0 kWh trough headroom during the 4-hour "
                "15:00-19:00 storm outage (26.5 kWh critical shed in baseline, 39.3 kWh "
                "in wet season)."
            ),
            (
                "No electrical engineering, inverter/charger sizing, storm-certification, "
                "agronomic, or autonomous field-equipment readiness is claimed."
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
            }
        },
        "charging_schedule_summary": charging_summary,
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
                "start_minute": 900,
                "end_minute": 1140,
                "start_hhmm": "15:00",
                "end_hhmm": "19:00",
                "duration_hours": "4",
            },
        },
        "profiles": profiles,
        "annual_weighted_check": annual_weighted_check,
        "storm_window_counterfactual": storm_counterfactual,
    }

    errors = validate_solar_microgrid_coupling(doc, scenario, scenario_sha)
    if errors:
        raise OperationsError(
            "built invalid solar-microgrid coupling artifact: " + "; ".join(errors)
        )
    return doc


def validate_solar_microgrid_coupling(
    obj: Any,
    scenario: dict[str, Any],
    scenario_sha256: str,
) -> list[str]:
    """Validate a ``floridafarm-solar-microgrid-coupling/1`` object strictly."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["solar-microgrid coupling root must be a JSON object"]

    if obj.get("schema") != SOLAR_COUPLING_SCHEMA:
        errors.append(f"schema must be {SOLAR_COUPLING_SCHEMA!r}")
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

    cs = obj.get("charging_schedule_summary")
    if not isinstance(cs, dict):
        errors.append("charging_schedule_summary must be an object")
        return errors
    if (cs.get("window_start_minute"), cs.get("window_end_minute")) != (600, 750):
        errors.append("charging_schedule_summary window must be [600, 750]")
    if cs.get("daily_charging_kwh") != "13" or cs.get("weekly_charging_kwh") != "78":
        errors.append("charging_schedule_summary must report 13 kWh/day and 78 kWh/wk")

    profiles = obj.get("profiles")
    if not isinstance(profiles, dict) or set(profiles.keys()) != set(SEASON_IDS):
        errors.append(f"profiles must contain exactly {list(SEASON_IDS)!r}")
        return errors

    for season_id in SEASON_IDS:
        prof = profiles[season_id]
        if not isinstance(prof, dict):
            errors.append(f"profiles.{season_id} must be an object")
            continue
        dc = prof.get("daily_operating_day_coupling", {})
        bh = prof.get("battery_reserve_headroom", {})
        wr = prof.get("weekly_rollup", {})
        try:
            before = parse_nonneg_decimal_str(dc.get("curtailed_solar_before_charging_kwh"))
            req = parse_nonneg_decimal_str(dc.get("charging_requested_kwh"))
            cred = parse_nonneg_decimal_str(dc.get("charging_credited_from_curtailed_solar_kwh"))
            unserv = parse_nonneg_decimal_str(dc.get("charging_unserved_kwh"))
            after = parse_nonneg_decimal_str(dc.get("curtailed_solar_after_charging_kwh"))
            share_f = parse_nonneg_decimal_str(dc.get("charging_share_of_curtailed_solar_fraction"))
            share_p = parse_nonneg_decimal_str(dc.get("charging_share_of_curtailed_solar_pct"))
        except ValueError as exc:
            errors.append(f"profiles.{season_id}.daily_operating_day_coupling: {exc}")
            continue

        if cred + unserv != req:
            errors.append(f"profiles.{season_id}: credited + unserved != requested")
        if fmt_decimal(before - cred) != fmt_decimal(after):
            errors.append(f"profiles.{season_id}: curtailed_before - credited != curtailed_after")
        expected_share_f = (cred / before) if before > 0 else Decimal("0")
        if fmt_decimal(expected_share_f) != fmt_decimal(share_f):
            errors.append(f"profiles.{season_id}: charging_share_of_curtailed_solar_fraction mismatch")
        if _pct_from_fraction(expected_share_f) != fmt_decimal(share_p):
            errors.append(f"profiles.{season_id}: charging_share_of_curtailed_solar_pct mismatch")
        if dc.get("additional_grid_import_from_charging_kwh") != "0":
            errors.append(f"profiles.{season_id}: expected 0 additional grid import from charging")
        if bh.get("charging_induced_headroom_delta_kwh") != "0":
            errors.append(f"profiles.{season_id}: expected 0 charging-induced headroom delta")
        if wr.get("ctl01_weekly_charging_kwh") != "72" or wr.get("drone_weekly_charging_kwh") != "6":
            errors.append(f"profiles.{season_id}.weekly_rollup: expected 72 CTL-01 + 6 drone kWh/wk")
        if wr.get("operating_days_charging_kwh") != "78":
            errors.append(f"profiles.{season_id}.weekly_rollup: expected 78 kWh/wk total charging")

    base_dc = profiles["baseline"].get("daily_operating_day_coupling", {})
    if base_dc.get("curtailed_solar_before_charging_kwh") != "170.2":
        errors.append("baseline daily curtailed solar must be 170.2 kWh")
    if base_dc.get("charging_share_of_curtailed_solar_pct") != "7.6381":
        errors.append("baseline charging share must be 7.6381%")

    awc = obj.get("annual_weighted_check", {})
    for key in (
        "solar_scale",
        "daily_solar_available_kwh",
        "dehumidification_kw",
        "weekly_charging_kwh",
        "calendar_work_hours_per_week",
    ):
        entry = awc.get(key)
        if not isinstance(entry, dict) or entry.get("matches_baseline") is not True:
            errors.append(f"annual_weighted_check.{key} failed conservation")

    return errors


def emit_solar_microgrid_coupling(
    out_path: Path | str = DEFAULT_SOLAR_COUPLING_OUT_PATH,
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V4_PATH,
    expected_scenario_sha256: str | None = None,
    calendar_path: Path | str = DEFAULT_CALENDAR_OUT_PATH,
    expected_calendar_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    generated_by: str = GENERATED_BY_COUPLING_DEFAULT,
) -> tuple[bytes, dict[str, Any]]:
    """Build, validate, and write canonical ``floridafarm-solar-microgrid-coupling/1`` JSON."""
    out_file = Path(out_path)
    check_safe_output_path(out_file)

    input_paths = [Path(scenario_path), Path(calendar_path), Path(indoor_config_path)]
    out_resolved = out_file.resolve()
    for inp in input_paths:
        if out_resolved == inp.resolve():
            raise OperationsError(
                f"output path must be distinct from all input files: {out_file}"
            )

    doc = build_solar_microgrid_coupling(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        calendar_path=calendar_path,
        expected_calendar_sha256=expected_calendar_sha256,
        indoor_config_path=indoor_config_path,
        expected_indoor_config_sha256=expected_indoor_config_sha256,
        generated_by=generated_by,
    )
    payload = canonical_json_bytes(doc)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_bytes(payload)
    return payload, doc


def build_settlement_004_contribution(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V4_PATH,
    expected_scenario_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    generated_by: str = GENERATED_BY_V4_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> dict[str, Any]:
    """Build the canonical ``operations-contribution/2`` object for ``settlement-004``."""
    scen_file = Path(scenario_path)
    farm_file = Path(farm_tasks_path)

    scenario, scenario_sha = load_scenario(scen_file)
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "scenario")

    farm_tasks_doc, farm_tasks_raw = load_strict_json(farm_file)
    farm_tasks_sha = sha256_bytes(farm_tasks_raw)
    _check_expected_sha(farm_tasks_sha, expected_farm_tasks_sha256, "farm-operations-tasks")
    if not isinstance(farm_tasks_doc, dict) or not isinstance(farm_tasks_doc.get("tasks"), list):
        raise OperationsError(f"invalid farm-operations-tasks catalog: {farm_file}")
    if len(farm_tasks_doc["tasks"]) != 9:
        raise OperationsError(
            f"expected 9 rural Florida parcel tasks in {farm_file}, got {len(farm_tasks_doc['tasks'])}"
        )

    contribution_tasks: list[dict[str, Any]] = []
    # 1. Nine rural Florida parcel tasks (identical to settlement-003).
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

    # 2. Six scale-tiered CEA tasks across the 6 crewed habitats (identical to settlement-003).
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

    # 3. Two dedicated deep-space-ship microgravity capillary/porous-tube hydroponics tasks.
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
                "rural-florida-agriculture (farm zone) under settlement-004. Preserves "
                "the 9 rural Florida parcel tasks and 6 scale-tiered controlled-environment "
                "agriculture (CEA) tasks across the 6 crewed habitats from settlement-003 "
                "and adds 2 comparative deep-space-ship capillary/porous-tube microgravity "
                "hydroponics tasks tied to habitat-resource-sandbox Ledger 4 "
                "(microgravity_fluid_and_ventilation_separation). All task hours, "
                "seasonal multipliers, and solar-microgrid coupling metrics are synthetic "
                "and illustrative (declared_assumption). BG-001..015 remain UNRESOLVED, "
                "sustainability remains not_assessed, physical_flight_ready remains "
                "false, and habitability_assessed remains false. No flight, agronomic, "
                "electrical, food-security, food-safety, yield, nutritional, "
                "storm-certification, sustainability, physical, construction, or "
                "habitation readiness is claimed."
            ),
            "tasks": contribution_tasks,
            "capabilities": [],
            "longevity_links": [],
            "longevity_note": (
                "rural-florida-agriculture models synthetic rural Florida parcel "
                "operations, solar-microgrid charging coupling, controlled-environment "
                "agriculture (CEA), and comparative microgravity capillary hydroponics "
                "workflows that support baseline fresh-produce nutrition rather than "
                "direct biological aging-hallmark interventions; structured "
                "evidence_depth-graded longevity links are authored in the bio-lab, "
                "gene-editing-evidence, medical-research, neonatal-support-research, "
                "and training-center repositories. Plant trait-evidence references "
                "(docs/plant-trait-evidence-linkage.md) remain link-only and non-clinical."
            ),
            "gates": [
                (
                    "Owner review and approval of synthetic settlement-004 farm operations "
                    "contribution and solar-microgrid coupling "
                    "(examples/settlement-004/solar-microgrid-coupling.json) pending "
                    "(AI-assisted personal hobby and learning prototype)."
                ),
                (
                    "BG-001..015 remain UNRESOLVED (human authority required; "
                    "constructionBlocked=true, nonHabitable=true, "
                    "constructionAuthorized=false, physical_operation_authorized=false)."
                ),
                (
                    "Sustainability remains not_assessed across all 9 settlement-004 sites "
                    "and farm fixtures."
                ),
                (
                    "deep-space-ship enters comparative_transit_ledger operations "
                    "bookkeeping with 2 synthetic capillary/porous-tube microgravity "
                    "hydroponics tasks (5 h/wk total, linked to habitat-resource-sandbox "
                    "Ledger 4 microgravity_fluid_and_ventilation_separation), with "
                    "physical_flight_ready=false and habitability_assessed=false; uncrewed "
                    "satellite-platform hosts no farm module and receives zero farm tasks."
                ),
                (
                    "Midday solar-surplus charging (78 kWh/wk Mon-Sat, 13 kWh/day inside "
                    "[600, 750] min = 7.6381% of 170.2 kWh/day baseline curtailed solar in "
                    "examples/settlement-004/solar-microgrid-coupling.json) incurs 0 kWh "
                    "battery SoC degradation, while the 90 kWh indoor battery still reaches "
                    "its 35 kWh reserve floor during the 4-hour 15:00-19:00 storm outage "
                    "(26.5 kWh baseline / 39.3 kWh wet-season critical shed)."
                ),
                (
                    "All weekly task hours, seasonal factors, and microgrid coupling "
                    "figures are synthetic illustrative declared_assumption placeholders; "
                    "no flight, agronomic, electrical, food-security, food-safety, "
                    "storm-certification, or sustainability readiness is claimed."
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
                        "charging (72 kWh/wk coupled in "
                        "examples/settlement-004/solar-microgrid-coupling.json), and "
                        "fabrication-bay spares."
                    ),
                },
                {
                    "on_repo": "follow-me-drone-agent",
                    "reason": (
                        "Supervised S1 autonomous aerial crop_scouting flights over the "
                        "rural Florida parcel, citrus screenhouse, and drainage perimeter "
                        "plus midday solar-surplus battery dock charging (6 kWh/wk coupled "
                        "in examples/settlement-004/solar-microgrid-coupling.json)."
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
                        "Operator safety, storm-mode checklist, controlled-environment "
                        "agriculture, and microgravity capillary hydroponics procedure "
                        "training simulations."
                    ),
                },
            ],
        }
    )

    if errors := validate_contribution(
        contribution, scenario, scenario_sha, repo_root=repo_root
    ):
        raise OperationsError(
            "built invalid settlement-004 operations contribution: " + "; ".join(errors)
        )
    return contribution


def emit_settlement_004(
    out_path: Path | str = DEFAULT_OPERATIONS_V4_OUT_PATH,
    *,
    coupling_out_path: Path | str | None = None,
    scenario_path: Path | str = DEFAULT_SCENARIO_V4_PATH,
    expected_scenario_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    calendar_path: Path | str = DEFAULT_CALENDAR_OUT_PATH,
    expected_calendar_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    generated_by: str = GENERATED_BY_V4_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> tuple[bytes, bytes | None, dict[str, Any], dict[str, Any] | None]:
    """Build, validate, and write canonical ``settlement-004`` contribution (and optional coupling)."""
    contrib_target = Path(out_path)
    check_safe_output_path(contrib_target)
    output_targets = [contrib_target]
    input_paths = [Path(scenario_path), Path(farm_tasks_path)]

    coupling_target: Path | None = None
    if coupling_out_path is not None:
        coupling_target = Path(coupling_out_path)
        check_safe_output_path(coupling_target)
        output_targets.append(coupling_target)
        input_paths.extend([Path(calendar_path), Path(indoor_config_path)])

    resolved_inputs = {p.resolve() for p in input_paths}
    resolved_outputs = [p.resolve() for p in output_targets]
    if len(set(resolved_outputs)) != len(resolved_outputs):
        raise OperationsError("output files must have distinct paths")
    for out_res in resolved_outputs:
        if out_res in resolved_inputs:
            raise OperationsError("output path must be distinct from all input files")

    coupling_bytes: bytes | None = None
    coupling_doc: dict[str, Any] | None = None
    if coupling_target is not None:
        coupling_doc = build_solar_microgrid_coupling(
            scenario_path=scenario_path,
            expected_scenario_sha256=expected_scenario_sha256,
            calendar_path=calendar_path,
            expected_calendar_sha256=expected_calendar_sha256,
            indoor_config_path=indoor_config_path,
            expected_indoor_config_sha256=expected_indoor_config_sha256,
        )
        coupling_bytes = canonical_json_bytes(coupling_doc)

    contribution = build_settlement_004_contribution(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        farm_tasks_path=farm_tasks_path,
        expected_farm_tasks_sha256=expected_farm_tasks_sha256,
        generated_by=generated_by,
        repo_root=repo_root,
    )
    contrib_bytes = canonical_json_bytes(contribution)

    if coupling_target is not None and coupling_bytes is not None:
        coupling_target.parent.mkdir(parents=True, exist_ok=True)
        coupling_target.write_bytes(coupling_bytes)

    contrib_target.parent.mkdir(parents=True, exist_ok=True)
    contrib_target.write_bytes(contrib_bytes)

    return contrib_bytes, coupling_bytes, contribution, coupling_doc


__all__ = [
    "CREWED_HABITAT_SITES",
    "DEEP_SPACE_HYDRO_TASK_SPECS",
    "DEEP_SPACE_SITE_ID",
    "DEFAULT_CONTRACT_V4_PATH",
    "DEFAULT_OPERATIONS_V4_OUT_PATH",
    "DEFAULT_SCENARIO_V4_PATH",
    "DEFAULT_SOLAR_COUPLING_OUT_PATH",
    "FLORIDA_SITE_ID",
    "GENERATED_BY_COUPLING_DEFAULT",
    "GENERATED_BY_V4_DEFAULT",
    "PINNED_CALENDAR_V3_BYTES",
    "PINNED_CALENDAR_V3_SHA256",
    "PINNED_CONTRACT_V4_BYTES",
    "PINNED_CONTRACT_V4_SHA256",
    "PINNED_FARM_TASKS_BYTES",
    "PINNED_FARM_TASKS_SHA256",
    "PINNED_INDOOR_STORM_BYTES",
    "PINNED_INDOOR_STORM_SHA256",
    "PINNED_SCENARIO_V3_SHA256",
    "PINNED_SCENARIO_V4_BYTES",
    "PINNED_SCENARIO_V4_ID",
    "PINNED_SCENARIO_V4_SHA256",
    "SOLAR_COUPLING_SCHEMA",
    "build_settlement_004_contribution",
    "build_solar_microgrid_coupling",
    "emit_settlement_004",
    "emit_solar_microgrid_coupling",
    "validate_solar_microgrid_coupling",
]
