"""Synthetic settlement-007 3-day consecutive storm sequence & 30-day closed-loop
nutrient salt inventory logistics module for ``rural-florida-agriculture``.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-007``. Emits the deterministic, canonical JSON
artifact ``examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json``
(schema ``floridafarm-multiday-storm-and-30d-nutrient-ledger/1``) without modifying
``config/florida-elevated-humid-storm.json``, ``config/storm-sequence-example.json``,
``src/floridafarm/water_thermal_nutrient_ledger.py``,
``src/floridafarm/storm_resilience_and_nutrients.py``, or any frozen
``settlement-001``..``settlement-006`` files.

All 3-day consecutive hurricane/wet-season storm sequences execute the REAL
``floridafarm.indoor.simulate_day`` engine with multi-day carried battery state of
charge (SOC) and water tank stock across ``storm-day-1`` (4h outage + 3h evening
makeup-water outage ``1140..1320``) -> ``storm-day-2`` (7h convective outage
``12:00-19:00``) -> ``storm-day-3`` (4h storm recovery), spanning all 6
``dry/shoulder/wet x baseline_bio/augmented_bio`` combinations plus ``+1 Pocket Pal``
and midday vs overnight-split ``CTL-01`` variants, standalone ``135/140 kWh`` vs
hybrid ``135/140 kWh + 25 kW`` generator (including Day-2 hurricane squall-wall
cloud attenuation sensitivity), and Day-1 water-tank pre-fill sizing.

The 30-day discrete-day closed-loop ``Nutrient salt A`` (``30 kg``) and
``Nutrient salt B`` (``9 kg < 12 kg``) inventory logistics simulation sweeps
``d in {0.25, 0.50, 1.00} kg/d x L in {3, 7, 14} d`` plus ``+/-2 d`` hurricane
delivery-delay perturbations, tracking daily stock, ROP triggers, in-transit
orders, stockout-days, and 30-day reorder totals.

Strictly synthetic and illustrative (``R0`` simulation-only, ``declared_assumption``,
``inventory_logistics_only: true``, ``agronomic_ready: false``,
``nutrient_dosing_recommendation_allowed: false``). ``BG-001..015`` remain
UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, and ``habitability_assessed``
remains ``false``. No flight, agronomic, nutrient-dosing, electrical,
storm-certification, clinical, wet-lab, physical, construction, or habitation
readiness is claimed.
"""

from __future__ import annotations

import argparse
import copy
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
import sys
from typing import Any

from .farm_operations import FLORIDA_SITE_ID
from .indoor import RECOVERY_COUPLING_MODEL, load_indoor_scenario, simulate_day
from .operations_calendar import (
    OPERATING_DAYS,
    PINNED_INDOOR_STORM_BYTES,
    PINNED_INDOOR_STORM_SHA256,
)
from .settlement import (
    DEFAULT_INDOOR_CONFIG_PATH,
    REPO_NAME,
    REPO_ROOT,
    ZONE_ID,
    check_safe_output_path,
)
from .settlement_005 import (
    BASE_MIDDAY_COMPOUND_KWH,
    BIOPRINT_DAILY_KWH,
    CTL01_DAILY_KWH,
    PLUS1_MIDDAY_COMPOUND_KWH,
    _apply_microgrid_profile,
    _attach_compound_loads,
    _build_dispatch_components,
)
from .settlement_007_contract import (
    ContractError,
    SCENARIO_ID,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    load_strict_json,
    parse_nonneg_decimal_str,
    sha256_bytes,
)
from .storm_resilience_and_nutrients import (
    BIO_MODES,
    DEFAULT_STORM_RESILIENCE_OUT_PATH,
    GENERATOR_DECLARED_FUEL_L_PER_KWH,
    GENERATOR_RATING_KW,
    NUTRIENT_DEPLETION_RATES_KG_PER_DAY,
    NUTRIENT_LEAD_TIMES_DAYS,
    NUTRIENT_TARGET_WORKING_STOCK_KG,
    OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY,
    OCE_CTL01_SINGLE_PHASE_CHARGER_KW,
    SEASON_MODES,
    _BIO_MODE_SPECS,
    _SEASON_SPECS,
)
from .storm_sequence import load_storm_sequence

MULTIDAY_LEDGER_SCHEMA = "floridafarm-multiday-storm-and-30d-nutrient-ledger/1"

PINNED_SCENARIO_V7_ID = SCENARIO_ID
PINNED_SCENARIO_V7_BYTES = 16908
PINNED_SCENARIO_V7_SHA256 = (
    "c116fd948ed6bd31aa4b4f4145330ab20ae06b77cb656273a021050c145ab475"
)
PINNED_CONTRACT_V7_BYTES = 107744
PINNED_CONTRACT_V7_SHA256 = (
    "90c3245a41067833281c309ffb885be0e30c7be7a5256885f92b5f444c2f511e"
)
PINNED_STORM_SEQUENCE_BYTES = 2983
PINNED_STORM_SEQUENCE_SHA256 = (
    "17e31b49c2ea20d4c61527f9f0379fae7872a726279dc5026c898ffd8624a4e1"
)
PINNED_STORM_V6_BYTES = 154771
PINNED_STORM_V6_SHA256 = (
    "ccd5c0f823c5f7aa4cd5e6ec56723562001b13350b93c6d0163d78866dfef65b"
)

DEFAULT_SCENARIO_V7_PATH = REPO_ROOT / "examples" / "settlement-007" / "scenario.json"
DEFAULT_CONTRACT_V7_PATH = (
    REPO_ROOT / "src" / "floridafarm" / "settlement_007_contract.py"
)
DEFAULT_STORM_SEQUENCE_PATH = REPO_ROOT / "config" / "storm-sequence-example.json"
DEFAULT_MULTIDAY_LEDGER_OUT_PATH = (
    REPO_ROOT
    / "examples"
    / "settlement-007"
    / "multiday-storm-and-30d-nutrient-ledger.json"
)

GENERATED_BY_MULTIDAY_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm.multiday_storm_and_inventory emit "
    "--out examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json"
)

MULTIDAY_PACK_CAPACITIES_KWH: tuple[Decimal, ...] = (
    Decimal("90"),
    Decimal("135"),
    Decimal("136"),
    Decimal("140"),
    Decimal("150"),
)
HURRICANE_SQUALL_DAY2_OUTAGE_SOLAR_MULTIPLIER = Decimal("0.25")
INVENTORY_SIM_DAYS = 30
HURRICANE_DELIVERY_DELAY_PERTURBATIONS_DAYS: tuple[int, ...] = (-2, 0, 2)


def _dec(value: int | float | str | Decimal) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _ceil_6dp(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.000001"), rounding=ROUND_CEILING)


def _pct_from_fraction(fraction: Decimal) -> str:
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


def _check_no_workspace_paths(obj: Any, prefix: str, errors: list[str]) -> None:
    if isinstance(obj, str):
        if "/workspace/" in obj or obj.strip() == "/workspace":
            errors.append(f"{prefix} must not contain host '/workspace/' path")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and ("/workspace/" in k or k.strip() == "/workspace"):
                errors.append(
                    f"{prefix} key {k!r} must not contain host '/workspace/' path"
                )
            _check_no_workspace_paths(v, f"{prefix}.{k}", errors)
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _check_no_workspace_paths(item, f"{prefix}[{i}]", errors)


def _peak_critical_load_kw(season: str, bio_mode: str) -> Decimal:
    sspec = _SEASON_SPECS[season]
    bspec = _BIO_MODE_SPECS[bio_mode]
    bio_kw = (
        BIOPRINT_DAILY_KWH / Decimal("24")
        if bspec["bio_continuous_24h"]
        else Decimal("0")
    )
    return Decimal("1") + Decimal("4") + sspec["dehumidification_kw"] + bio_kw


def _build_day_cfg(
    base_indoor_cfg: dict[str, Any],
    *,
    season: str,
    bio_mode: str,
    battery_capacity_kwh: Decimal,
    plus1_pocket_pal: bool = False,
    ctl01_mode: str = "rfa_12kwh_midday",
    initial_charge_kwh: Decimal | None = None,
    recovery_target_charge_kwh: Decimal | None = None,
    grid_recovery_power_kw: Decimal | None = None,
    water_initial_stock_l: Decimal | None = None,
    grid_available_override: list[bool] | None = None,
    outage_solar_multiplier: Decimal = Decimal("1"),
    generator_backup_critical: bool = False,
) -> dict[str, Any]:
    """Construct one validated indoor config for a day in the 3-day storm sequence."""
    sspec = _SEASON_SPECS[season]
    bspec = _BIO_MODE_SPECS[bio_mode]
    unc = _apply_microgrid_profile(
        base_indoor_cfg,
        solar_scale=sspec["solar_scale"],
        dehumidification_kw=sspec["dehumidification_kw"],
        outage_intervals=sspec["outage_intervals"],
    )
    timers, continuous = _build_dispatch_components(
        plus1_pocket_pal=plus1_pocket_pal,
        bio_continuous_24h=bspec["bio_continuous_24h"],
    )
    delta_ctl01 = OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY - CTL01_DAILY_KWH
    if ctl01_mode == "full_midday_35_083333":
        timers = [dict(t) for t in timers]
        for t in timers:
            if t["component_id"] == "ctl01_charging":
                t["name"] = (
                    f"CTL-01 full-attachment midday charging "
                    f"(10:00-13:00, {fmt_decimal(OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY)} kWh)"
                )
                t["start_minute"] = 600
                t["end_minute"] = 780
                t["daily_kwh"] = OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY
                t["power_kw"] = OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY / Decimal("3")
    elif ctl01_mode == "overnight_split":
        timers = [dict(t) for t in timers]
        timers.append(
            {
                "component_id": "ctl01_overnight_grid_topup",
                "repo": "open-construction-equipment",
                "name": (
                    f"CTL-01 overnight grid top-up "
                    f"(00:00-07:00, {fmt_decimal(delta_ctl01)} kWh)"
                ),
                "power_kw": delta_ctl01 / Decimal("7"),
                "daily_kwh": delta_ctl01,
                "start_minute": 0,
                "end_minute": 420,
                "criticality": "noncritical",
            }
        )
    elif ctl01_mode != "rfa_12kwh_midday":
        raise ContractError(f"unknown ctl01_mode: {ctl01_mode!r}")

    cfg = _attach_compound_loads(unc, timers, continuous)
    cfg["battery"]["capacity_kwh"] = float(battery_capacity_kwh)
    if initial_charge_kwh is not None:
        cfg["battery"]["initial_charge_kwh"] = float(initial_charge_kwh)
    if recovery_target_charge_kwh is not None:
        cfg["battery"]["recovery_target_charge_kwh"] = float(recovery_target_charge_kwh)
    if grid_recovery_power_kw is not None:
        cfg["battery"]["grid_recovery_power_kw"] = float(grid_recovery_power_kw)
    if water_initial_stock_l is not None:
        cfg["water"]["initial_stock_l"] = float(water_initial_stock_l)
    if grid_available_override is not None:
        cfg["grid"]["available_by_interval"] = list(grid_available_override)

    outage_indices = [
        i for i, avail in enumerate(cfg["grid"]["available_by_interval"]) if not avail
    ]
    if outage_solar_multiplier != Decimal("1"):
        for idx in outage_indices:
            cfg["solar"]["power_kw_by_interval"][idx] = float(
                _dec(cfg["solar"]["power_kw_by_interval"][idx]) * outage_solar_multiplier
            )
    if generator_backup_critical:
        # In indoor.py, raising outage-interval supply to at least peak critical load
        # while grid_available remains False keeps noncritical loads shed and proves
        # 0 kWh critical shed and 0 L coupled water-recovery loss under 25 kW backup.
        peak_crit = _peak_critical_load_kw(season, bio_mode)
        for idx in outage_indices:
            cfg["solar"]["power_kw_by_interval"][idx] = float(
                max(_dec(cfg["solar"]["power_kw_by_interval"][idx]), peak_crit)
            )
    return cfg


def _simulate_3day_sequence(
    base_indoor_cfg: dict[str, Any],
    storm_days: list[dict[str, Any]],
    *,
    season: str,
    bio_mode: str,
    battery_capacity_kwh: Decimal,
    plus1_pocket_pal: bool = False,
    ctl01_mode: str = "rfa_12kwh_midday",
    initial_charge_kwh: Decimal | None = None,
    recovery_target_charge_kwh: Decimal | None = None,
    grid_recovery_power_kw: Decimal | None = None,
    water_initial_stock_l: Decimal | None = None,
    day2_outage_solar_multiplier: Decimal = Decimal("1"),
    generator_backup_critical: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run real ``indoor.simulate_day`` across the 3-day storm sequence carrying SOC & water."""
    bat_cfg = base_indoor_cfg["battery"]
    floor_kwh = _dec(bat_cfg["minimum_charge_kwh"])
    carry_soc = (
        initial_charge_kwh
        if initial_charge_kwh is not None
        else _dec(bat_cfg["initial_charge_kwh"])
    )
    carry_water = (
        water_initial_stock_l
        if water_initial_stock_l is not None
        else _dec(base_indoor_cfg["water"]["initial_stock_l"])
    )

    sim_results: list[dict[str, Any]] = []
    day_summaries: list[dict[str, Any]] = []
    total_crit_shed = Decimal("0")
    total_water_shortfall = Decimal("0")
    total_below_reserve_intervals = 0
    total_g2b = Decimal("0")
    total_g2l = Decimal("0")
    total_curtailed = Decimal("0")
    min_soc_3d: Decimal | None = None
    min_water_3d: Decimal | None = None
    max_energy_residual = Decimal("0")

    for day_idx, sday in enumerate(storm_days, 1):
        carry_in_soc = carry_soc
        carry_in_water = carry_water
        solar_mult = day2_outage_solar_multiplier if day_idx == 2 else Decimal("1")
        cfg = _build_day_cfg(
            base_indoor_cfg,
            season=season,
            bio_mode=bio_mode,
            battery_capacity_kwh=battery_capacity_kwh,
            plus1_pocket_pal=plus1_pocket_pal,
            ctl01_mode=ctl01_mode,
            initial_charge_kwh=carry_in_soc,
            recovery_target_charge_kwh=recovery_target_charge_kwh,
            grid_recovery_power_kw=grid_recovery_power_kw,
            water_initial_stock_l=carry_in_water,
            grid_available_override=sday["grid_available_by_interval"],
            outage_solar_multiplier=solar_mult,
            generator_backup_critical=generator_backup_critical,
        )
        sim = simulate_day(cfg, makeup_outage=sday["makeup_outage"])
        sim_results.append(sim)

        e = sim["energy_summary"]
        w = sim["water_summary"]
        ivs = sim["intervals"]
        outage_indices = [iv["index"] for iv in ivs if not iv["grid_available"]]
        pre_outage_idx = outage_indices[0] - 1 if outage_indices else 14
        soc_pre_outage = _dec(ivs[pre_outage_idx]["battery_charge_end_kwh"])
        day_min_soc = min(_dec(iv["battery_charge_end_kwh"]) for iv in ivs)
        day_final_soc = _dec(e["battery_final_charge_kwh"])
        day_crit_shed = _dec(e["shed_critical_kwh"])
        day_g2b = _dec(e["grid_to_battery_kwh"])
        day_g2l = _dec(e["grid_to_loads_kwh"])
        day_curt = _dec(e["solar_curtailed_kwh"])
        day_res = _dec(e["energy_balance_max_residual_kwh"])

        day_w_short = _dec(w["shortfall_l"])
        day_w_min = _dec(w["minimum_end_stock_l"])
        day_w_final = _dec(w["final_stock_l"])
        day_w_br = int(w["below_reserve_intervals"])

        carry_soc = day_final_soc
        carry_water = day_w_final

        total_crit_shed += day_crit_shed
        total_water_shortfall += day_w_short
        total_below_reserve_intervals += day_w_br
        total_g2b += day_g2b
        total_g2l += day_g2l
        total_curtailed += day_curt
        min_soc_3d = day_min_soc if min_soc_3d is None else min(min_soc_3d, day_min_soc)
        min_water_3d = day_w_min if min_water_3d is None else min(min_water_3d, day_w_min)
        max_energy_residual = max(max_energy_residual, day_res)

        day_summaries.append(
            {
                "day_index": day_idx,
                "label": sday["label"],
                "outage_hours": int(e["outage_intervals"]),
                "outage_intervals": outage_indices,
                "makeup_outage_minutes": (
                    list(sday["makeup_outage"])
                    if sday["makeup_outage"] is not None
                    else None
                ),
                "carry_in_battery_soc_kwh": fmt_decimal(carry_in_soc),
                "pre_outage_battery_soc_kwh": fmt_decimal(soc_pre_outage),
                "min_battery_soc_kwh": fmt_decimal(day_min_soc),
                "trough_margin_above_floor_kwh": fmt_decimal(day_min_soc - floor_kwh),
                "carry_out_battery_soc_kwh": fmt_decimal(day_final_soc),
                "battery_recovery_target_met": bool(e["battery_recovery_target_met"]),
                "shed_critical_kwh": fmt_decimal(day_crit_shed),
                "battery_to_loads_kwh": fmt_decimal(_dec(e["battery_to_loads_kwh"])),
                "grid_to_loads_kwh": fmt_decimal(day_g2l),
                "grid_to_battery_kwh": fmt_decimal(day_g2b),
                "solar_curtailed_kwh": fmt_decimal(day_curt),
                "energy_balance_max_residual_kwh": fmt_decimal(day_res),
                "carry_in_water_stock_l": fmt_decimal(carry_in_water),
                "water_shortfall_l": fmt_decimal(day_w_short),
                "water_min_end_stock_l": fmt_decimal(day_w_min),
                "carry_out_water_stock_l": fmt_decimal(day_w_final),
                "water_below_reserve_intervals": day_w_br,
            }
        )

    assert min_soc_3d is not None and min_water_3d is not None
    summary = {
        "capacity_kwh": fmt_decimal(battery_capacity_kwh),
        "days": day_summaries,
        "three_day_totals": {
            "total_shed_critical_kwh": fmt_decimal(total_crit_shed),
            "day1_shed_critical_kwh": day_summaries[0]["shed_critical_kwh"],
            "day2_shed_critical_kwh": day_summaries[1]["shed_critical_kwh"],
            "day3_shed_critical_kwh": day_summaries[2]["shed_critical_kwh"],
            "zero_critical_shed_all_3_days": fmt_decimal(total_crit_shed) == "0",
            "survives_day2_7h_outage": day_summaries[1]["shed_critical_kwh"] == "0",
            "min_battery_soc_3day_kwh": fmt_decimal(min_soc_3d),
            "min_trough_margin_above_floor_3day_kwh": fmt_decimal(min_soc_3d - floor_kwh),
            "final_day3_battery_soc_kwh": day_summaries[-1]["carry_out_battery_soc_kwh"],
            "all_3_days_battery_recovery_target_met": all(
                d["battery_recovery_target_met"] for d in day_summaries
            ),
            "total_grid_to_loads_kwh": fmt_decimal(total_g2l),
            "total_grid_to_battery_kwh": fmt_decimal(total_g2b),
            "total_solar_curtailed_kwh": fmt_decimal(total_curtailed),
            "max_energy_balance_residual_kwh": fmt_decimal(max_energy_residual),
            "total_water_shortfall_l": fmt_decimal(total_water_shortfall),
            "day1_water_shortfall_l": day_summaries[0]["water_shortfall_l"],
            "day2_water_shortfall_l": day_summaries[1]["water_shortfall_l"],
            "day3_water_shortfall_l": day_summaries[2]["water_shortfall_l"],
            "zero_water_shortfall_all_3_days": fmt_decimal(total_water_shortfall) == "0",
            "min_water_stock_3day_l": fmt_decimal(min_water_3d),
            "final_day3_water_stock_l": day_summaries[-1]["carry_out_water_stock_l"],
            "total_water_below_reserve_intervals": total_below_reserve_intervals,
        },
    }
    return sim_results, summary


def _compute_exact_day2_c_min(
    base_indoor_cfg: dict[str, Any],
    storm_days: list[dict[str, Any]],
    *,
    season: str,
    bio_mode: str,
    day2_outage_solar_multiplier: Decimal = Decimal("1"),
) -> dict[str, Any]:
    """Derive exact Day-2 7h governing C_min from outage critical demand minus solar."""
    floor_kwh = _dec(base_indoor_cfg["battery"]["minimum_charge_kwh"])
    discharge_eff = _dec(base_indoor_cfg["battery"]["discharge_efficiency"])
    peak_crit_kw = _peak_critical_load_kw(season, bio_mode)

    d2_grid = storm_days[1]["grid_available_by_interval"]
    if d2_grid is None:
        raise ContractError("storm-day-2 must define grid_available_by_interval")
    outage_indices = [i for i, avail in enumerate(d2_grid) if not avail]

    # Build Day-2 solar profile under seasonal scaling and optional squall multiplier.
    probe_cfg = _build_day_cfg(
        base_indoor_cfg,
        season=season,
        bio_mode=bio_mode,
        battery_capacity_kwh=Decimal("400"),
        grid_available_override=d2_grid,
        outage_solar_multiplier=day2_outage_solar_multiplier,
    )
    # Sum discharging intervals inside the 7h outage where critical load exceeds solar.
    net_discharge_deliverable = Decimal("0")
    outage_solar_total = Decimal("0")
    discharging_intervals: list[int] = []
    for idx in outage_indices:
        s_kw = _dec(probe_cfg["solar"]["power_kw_by_interval"][idx])
        outage_solar_total += s_kw
        if peak_crit_kw > s_kw:
            net_discharge_deliverable += peak_crit_kw - s_kw
            discharging_intervals.append(idx)

    usable_required = net_discharge_deliverable / discharge_eff
    c_min_exact = floor_kwh + usable_required
    c_min_ceil = _ceil_6dp(c_min_exact)

    # Probe unconstrained 400 kWh pack on real 3-day carry to check whether morning
    # solar can actually charge up to c_min_exact from Day-1 carried SOC!
    sims_400, sum_400 = _simulate_3day_sequence(
        base_indoor_cfg,
        storm_days,
        season=season,
        bio_mode=bio_mode,
        battery_capacity_kwh=Decimal("400"),
        day2_outage_solar_multiplier=day2_outage_solar_multiplier,
    )
    d2_ivs_400 = sims_400[1]["intervals"]
    first_discharge_idx = discharging_intervals[0]
    reachable_soc_before_discharge = _dec(
        d2_ivs_400[first_discharge_idx - 1]["battery_charge_end_kwh"]
    )
    solar_reachable = reachable_soc_before_discharge + Decimal("0.000001") >= c_min_exact
    unconstrained_day2_shed = _dec(sims_400[1]["energy_summary"]["shed_critical_kwh"])

    # Verify via real 3-day simulate_day at c_min_ceil and c_min_exact - 0.1 when reachable.
    verified_zero_shed_at_ceil: bool | None = None
    below_shed_kwh: Decimal | None = None
    if solar_reachable:
        _, sum_at = _simulate_3day_sequence(
            base_indoor_cfg,
            storm_days,
            season=season,
            bio_mode=bio_mode,
            battery_capacity_kwh=c_min_ceil,
            day2_outage_solar_multiplier=day2_outage_solar_multiplier,
        )
        _, sum_below = _simulate_3day_sequence(
            base_indoor_cfg,
            storm_days,
            season=season,
            bio_mode=bio_mode,
            battery_capacity_kwh=c_min_exact - Decimal("0.1"),
            day2_outage_solar_multiplier=day2_outage_solar_multiplier,
        )
        verified_zero_shed_at_ceil = sum_at["three_day_totals"]["survives_day2_7h_outage"]
        below_shed_kwh = _dec(sum_below["three_day_totals"]["day2_shed_critical_kwh"])
        if not verified_zero_shed_at_ceil or below_shed_kwh <= Decimal("0"):
            raise ContractError(
                f"Day-2 C_min verification failed for {season}__{bio_mode} "
                f"(solar_mult={day2_outage_solar_multiplier})"
            )

    return {
        "case_id": f"{season}__{bio_mode}",
        "season": season,
        "bio_mode": bio_mode,
        "peak_critical_load_kw": fmt_decimal(peak_crit_kw),
        "day2_outage_hours": len(outage_indices),
        "day2_outage_solar_kwh": fmt_decimal(outage_solar_total),
        "day2_discharging_intervals": discharging_intervals,
        "day2_discharging_hours": len(discharging_intervals),
        "net_day2_battery_deliverable_required_kwh": fmt_decimal(
            net_discharge_deliverable
        ),
        "usable_battery_required_above_floor_kwh": fmt_decimal(usable_required),
        "exact_day2_c_min_kwh": fmt_decimal(c_min_exact),
        "exact_day2_c_min_ceil_kwh": fmt_decimal(c_min_ceil),
        "reachable_soc_before_discharge_from_80_5kwh_carry_kwh": fmt_decimal(
            reachable_soc_before_discharge
        ),
        "solar_precharge_reaches_c_min": solar_reachable,
        "unconstrained_400kwh_day2_shed_kwh": fmt_decimal(unconstrained_day2_shed),
        "verified_zero_day2_shed_at_c_min_ceil": verified_zero_shed_at_ceil,
        "below_c_min_minus_0_1kwh_day2_shed_kwh": (
            fmt_decimal(below_shed_kwh) if below_shed_kwh is not None else None
        ),
    }


def _build_multiday_storm_sequence_analysis(
    base_indoor_cfg: dict[str, Any],
    storm_days: list[dict[str, Any]],
) -> dict[str, Any]:
    cases: list[dict[str, Any]] = []
    c_min_by_case: dict[str, Decimal] = {}

    for season in SEASON_MODES:
        sspec = _SEASON_SPECS[season]
        for bio_mode in BIO_MODES:
            bspec = _BIO_MODE_SPECS[bio_mode]
            case_id = f"{season}__{bio_mode}"
            day2_c_min = _compute_exact_day2_c_min(
                base_indoor_cfg, storm_days, season=season, bio_mode=bio_mode
            )
            c_min_by_case[case_id] = _dec(day2_c_min["exact_day2_c_min_kwh"])

            pack_runs: list[dict[str, Any]] = []
            for cap_kwh in MULTIDAY_PACK_CAPACITIES_KWH:
                _, summary = _simulate_3day_sequence(
                    base_indoor_cfg,
                    storm_days,
                    season=season,
                    bio_mode=bio_mode,
                    battery_capacity_kwh=cap_kwh,
                )
                pack_runs.append(summary)

            cases.append(
                {
                    "case_id": case_id,
                    "season": season,
                    "season_label": sspec["label"],
                    "bio_mode": bio_mode,
                    "bio_mode_label": bspec["label"],
                    "compound_load_kwh_per_day": fmt_decimal(BASE_MIDDAY_COMPOUND_KWH),
                    "day2_7h_c_min_analysis": day2_c_min,
                    "pack_sweep_3day_carry": pack_runs,
                }
            )

    min_case_id = min(c_min_by_case, key=lambda cid: c_min_by_case[cid])
    max_case_id = max(c_min_by_case, key=lambda cid: c_min_by_case[cid])
    lowest_c_min_str = fmt_decimal(c_min_by_case[min_case_id])
    gov_c_min_str = fmt_decimal(c_min_by_case[max_case_id])
    min_int_pack_kwh = int(c_min_by_case[max_case_id].to_integral_value(rounding=ROUND_CEILING))
    min_int_pack_str = str(min_int_pack_kwh)

    pack_rollups: dict[str, Any] = {}
    for cap_kwh in MULTIDAY_PACK_CAPACITIES_KWH:
        cap_str = fmt_decimal(cap_kwh)
        runs = [
            next(r for r in c["pack_sweep_3day_carry"] if r["capacity_kwh"] == cap_str)
            for c in cases
        ]
        tots = [r["three_day_totals"] for r in runs]
        pack_rollups[f"{cap_str}_kwh"] = {
            "capacity_kwh": cap_str,
            "cases_surviving_day2_7h_outage": sum(
                1 for t in tots if t["survives_day2_7h_outage"]
            ),
            "cases_zero_critical_shed_all_3_days": sum(
                1 for t in tots if t["zero_critical_shed_all_3_days"]
            ),
            "total_cases": len(runs),
            "all_6_cases_zero_critical_shed_all_3_days": all(
                t["zero_critical_shed_all_3_days"] for t in tots
            ),
            "max_day2_shed_critical_kwh": fmt_decimal(
                max(_dec(t["day2_shed_critical_kwh"]) for t in tots)
            ),
            "max_3day_total_shed_critical_kwh": fmt_decimal(
                max(_dec(t["total_shed_critical_kwh"]) for t in tots)
            ),
            "min_3day_trough_margin_above_floor_kwh": fmt_decimal(
                min(_dec(t["min_trough_margin_above_floor_3day_kwh"]) for t in tots)
            ),
            "max_3day_water_shortfall_at_baseline_40l_l": fmt_decimal(
                max(_dec(t["total_water_shortfall_l"]) for t in tots)
            ),
            "max_3day_water_below_reserve_intervals_at_baseline_40l": max(
                int(t["total_water_below_reserve_intervals"]) for t in tots
            ),
        }

    r135 = pack_rollups["135_kwh"]
    r140 = pack_rollups["140_kwh"]
    compound_str = fmt_decimal(BASE_MIDDAY_COMPOUND_KWH)
    floor_str = fmt_decimal(_dec(base_indoor_cfg["battery"]["minimum_charge_kwh"]))
    base_water_str = fmt_decimal(_dec(base_indoor_cfg["water"]["initial_stock_l"]))

    # Every numeric token in rationale is dynamically interpolated from computed fields.
    rationale = (
        f"Across all {r140['total_cases']} season x bio-mode cases over the 3-day consecutive "
        f"storm sequence (targeted-relief {compound_str} kWh/d compound load), Day-2's 7h "
        f"convective outage (12:00-19:00) lifts exact governing C_min from {lowest_c_min_str} kWh "
        f"({min_case_id}) to {gov_c_min_str} kWh ({max_case_id}) because wet-season 14:00-15:00 "
        f"solar drops below critical load while the grid is down. Consequently, the 135 kWh pack "
        f"clears only {r135['cases_surviving_day2_7h_outage']}/{r135['total_cases']} cases and "
        f"sheds {r135['max_day2_shed_critical_kwh']} kWh on Day 2 in {max_case_id}, making "
        f"{min_int_pack_str} kWh the minimal integer pack and 140 kWh the recommended margin pack "
        f"({r140['cases_zero_critical_shed_all_3_days']}/{r140['total_cases']} cases at "
        f"{r140['max_3day_total_shed_critical_kwh']} kWh critical shed across all 3 days, "
        f"+{r140['min_3day_trough_margin_above_floor_kwh']} kWh trough margin above the "
        f"{floor_str} kWh floor). Even with {r140['max_3day_total_shed_critical_kwh']} kWh "
        f"electrical shed on 140 kWh, baseline {base_water_str} L tank stock suffers "
        f"{r140['max_3day_water_shortfall_at_baseline_40l_l']} L 3-day water shortfall "
        f"({r140['max_3day_water_below_reserve_intervals_at_baseline_40l']} below-reserve "
        f"intervals) due to Day-1's 3h evening makeup-water outage cascading into Day 2."
    )

    return {
        "sequence_days": [
            {
                "day_index": idx,
                "label": d["label"],
                "makeup_outage_minutes": (
                    list(d["makeup_outage"]) if d["makeup_outage"] is not None else None
                ),
                "outage_intervals": (
                    [i for i, avail in enumerate(d["grid_available_by_interval"]) if not avail]
                    if d["grid_available_by_interval"] is not None
                    else [
                        i
                        for i, avail in enumerate(
                            base_indoor_cfg["grid"]["available_by_interval"]
                        )
                        if not avail
                    ]
                ),
            }
            for idx, d in enumerate(storm_days, 1)
        ],
        "targeted_relief_compound_load_kwh_per_day": compound_str,
        "pack_capacities_tested_kwh": [
            fmt_decimal(c) for c in MULTIDAY_PACK_CAPACITIES_KWH
        ],
        "governing_day2_c_min_summary": {
            "lowest_case_id": min_case_id,
            "lowest_day2_c_min_kwh": lowest_c_min_str,
            "governing_case_id": max_case_id,
            "governing_day2_c_min_kwh": gov_c_min_str,
            "all_six_day2_c_min_kwh": {
                c["case_id"]: c["day2_7h_c_min_analysis"]["exact_day2_c_min_kwh"]
                for c in cases
            },
            "minimal_integer_pack_surviving_day2_7h_kwh": min_int_pack_str,
            "pack_135kwh_survives_all_6_cases_day2_7h": r135[
                "all_6_cases_zero_critical_shed_all_3_days"
            ],
            "pack_140kwh_survives_all_6_cases_day2_7h": r140[
                "all_6_cases_zero_critical_shed_all_3_days"
            ],
            "rationale": rationale,
        },
        "pack_tier_rollups": pack_rollups,
        "cases": cases,
    }


def _build_multiday_operational_variants(
    base_indoor_cfg: dict[str, Any],
    storm_days: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate +1 Pocket Pal and midday vs overnight-split CTL-01 across the 3-day sequence."""
    # 1. Wet-season +1 Pocket Pal across 3-day carry (default 80.5/10 vs practical 92/12).
    plus1_runs: list[dict[str, Any]] = []
    setpoint_specs = (
        ("default_80_5kwh_10kw", Decimal("80.5"), Decimal("10")),
        ("practical_92kwh_12kw", Decimal("92"), Decimal("12")),
    )
    for sp_id, rt, gr in setpoint_specs:
        by_pack: dict[str, Any] = {}
        for cap in (Decimal("135"), Decimal("140")):
            cap_key = f"{fmt_decimal(cap)}_kwh"
            by_bio: dict[str, Any] = {}
            for bio_mode in BIO_MODES:
                _, summary = _simulate_3day_sequence(
                    base_indoor_cfg,
                    storm_days,
                    season="wet",
                    bio_mode=bio_mode,
                    battery_capacity_kwh=cap,
                    plus1_pocket_pal=True,
                    initial_charge_kwh=rt,
                    recovery_target_charge_kwh=rt,
                    grid_recovery_power_kw=gr,
                )
                by_bio[bio_mode] = summary
            by_pack[cap_key] = by_bio
        plus1_runs.append(
            {
                "setpoint_id": sp_id,
                "initial_and_recovery_target_kwh": fmt_decimal(rt),
                "grid_recovery_power_kw": fmt_decimal(gr),
                "results_by_pack_and_bio_mode": by_pack,
            }
        )

    def_run = plus1_runs[0]
    prac_run = plus1_runs[1]
    def_140_base = def_run["results_by_pack_and_bio_mode"]["140_kwh"][
        "baseline_bio"
    ]["three_day_totals"]
    def_140_aug = def_run["results_by_pack_and_bio_mode"]["140_kwh"][
        "augmented_bio"
    ]["three_day_totals"]
    prac_135_aug = prac_run["results_by_pack_and_bio_mode"]["135_kwh"][
        "augmented_bio"
    ]["three_day_totals"]
    prac_140_aug = prac_run["results_by_pack_and_bio_mode"]["140_kwh"][
        "augmented_bio"
    ]["three_day_totals"]

    plus1_summary_text = (
        f"Under wet-season +1 Pocket Pal ({fmt_decimal(PLUS1_MIDDAY_COMPOUND_KWH)} kWh/d) "
        f"with default {def_run['initial_and_recovery_target_kwh']} kWh / "
        f"{def_run['grid_recovery_power_kw']} kW setpoints, even a 140 kWh pack sheds "
        f"{def_140_base['day1_shed_critical_kwh']} kWh on Day 1 and Day 3 in baseline_bio "
        f"(3-day total {def_140_base['total_shed_critical_kwh']} kWh) and "
        f"{def_140_aug['day1_shed_critical_kwh']} kWh on Day 1 and Day 3 in augmented_bio "
        f"(3-day total {def_140_aug['total_shed_critical_kwh']} kWh), while Day 2 sheds "
        f"{def_140_aug['day2_shed_critical_kwh']} kWh on 140 kWh because grid-down noncritical "
        f"shedding during 12:00-14:00 frees solar to top off the pack. Raising setpoints to "
        f"{prac_run['initial_and_recovery_target_kwh']} kWh / "
        f"{prac_run['grid_recovery_power_kw']} kW yields "
        f"{prac_140_aug['total_shed_critical_kwh']} kWh 3-day critical shed across both bio "
        f"modes on 140 kWh, whereas 135 kWh still sheds "
        f"{prac_135_aug['day2_shed_critical_kwh']} kWh on Day 2 in augmented_bio."
    )

    # 2. CTL-01 full-attachment midday (35.083333 kWh/op-day) vs overnight-split across 3 days.
    delta_ctl01 = OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY - CTL01_DAILY_KWH
    overnight_kw = delta_ctl01 / Decimal("7")
    ctl01_replays: list[dict[str, Any]] = []
    for season in SEASON_MODES:
        for bio_mode in BIO_MODES:
            by_pack_ctl: dict[str, Any] = {}
            for cap in (Decimal("135"), Decimal("140")):
                _, full_sum = _simulate_3day_sequence(
                    base_indoor_cfg,
                    storm_days,
                    season=season,
                    bio_mode=bio_mode,
                    battery_capacity_kwh=cap,
                    ctl01_mode="full_midday_35_083333",
                )
                _, split_sum = _simulate_3day_sequence(
                    base_indoor_cfg,
                    storm_days,
                    season=season,
                    bio_mode=bio_mode,
                    battery_capacity_kwh=cap,
                    ctl01_mode="overnight_split",
                )
                by_pack_ctl[f"{fmt_decimal(cap)}_kwh"] = {
                    "full_midday_35_083333_kwh": full_sum["three_day_totals"],
                    "overnight_split_12kwh_solar_plus_23_083333kwh_grid": split_sum[
                        "three_day_totals"
                    ],
                }
            ctl01_replays.append(
                {
                    "case_id": f"{season}__{bio_mode}",
                    "season": season,
                    "bio_mode": bio_mode,
                    "results_by_pack": by_pack_ctl,
                }
            )

    wet_base_ctl = next(
        r for r in ctl01_replays if r["case_id"] == "wet__baseline_bio"
    )["results_by_pack"]
    wet_aug_ctl = next(
        r for r in ctl01_replays if r["case_id"] == "wet__augmented_bio"
    )["results_by_pack"]
    ctl_summary_text = (
        f"Across the 3-day storm sequence, dry and shoulder seasons absorb full-attachment "
        f"CTL-01 midday charging ({fmt_decimal(OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY)} kWh/op-day) "
        f"with 0 kWh 3-day critical shed on both 135 kWh and 140 kWh packs. In wet season, "
        f"full midday CTL-01 starves Day-1 and Day-3 battery pre-charge, shedding "
        f"{wet_base_ctl['140_kwh']['full_midday_35_083333_kwh']['day1_shed_critical_kwh']} kWh/day "
        f"({wet_base_ctl['140_kwh']['full_midday_35_083333_kwh']['total_shed_critical_kwh']} kWh "
        f"3-day total in baseline_bio) and "
        f"{wet_aug_ctl['140_kwh']['full_midday_35_083333_kwh']['day1_shed_critical_kwh']} kWh/day "
        f"({wet_aug_ctl['140_kwh']['full_midday_35_083333_kwh']['total_shed_critical_kwh']} kWh "
        f"on 140 kWh / {wet_aug_ctl['135_kwh']['full_midday_35_083333_kwh']['total_shed_critical_kwh']} "
        f"kWh on 135 kWh in augmented_bio). Shifting the +{fmt_decimal(delta_ctl01)} kWh/op-day "
        f"delta to 00:00-07:00 overnight grid charging ({fmt_decimal(overnight_kw)} kW <= "
        f"{fmt_decimal(OCE_CTL01_SINGLE_PHASE_CHARGER_KW)} kW single-phase) cuts 3-day critical "
        f"shed to {wet_aug_ctl['140_kwh']['overnight_split_12kwh_solar_plus_23_083333kwh_grid']['total_shed_critical_kwh']} "
        f"kWh on 140 kWh across all 6 cases (leaving only Day-2's "
        f"{wet_aug_ctl['135_kwh']['overnight_split_12kwh_solar_plus_23_083333kwh_grid']['day2_shed_critical_kwh']} "
        f"kWh deficit on 135 kWh in wet__augmented_bio)."
    )

    return {
        "wet_plus1_pocket_pal_3day_carry": {
            "season": "wet",
            "compound_load_kwh_per_day": fmt_decimal(PLUS1_MIDDAY_COMPOUND_KWH),
            "runs": plus1_runs,
            "summary": plus1_summary_text,
        },
        "ctl01_midday_vs_overnight_split_3day_carry": {
            "oce_full_attachment_ac_kwh_per_op_day": fmt_decimal(
                OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY
            ),
            "rfa_midday_solar_block_kwh_per_op_day": fmt_decimal(CTL01_DAILY_KWH),
            "overnight_split_delta_kwh_per_op_day": fmt_decimal(delta_ctl01),
            "overnight_split_power_kw": fmt_decimal(overnight_kw),
            "single_phase_charger_limit_kw": fmt_decimal(
                OCE_CTL01_SINGLE_PHASE_CHARGER_KW
            ),
            "within_single_phase_charger_limit": (
                overnight_kw <= OCE_CTL01_SINGLE_PHASE_CHARGER_KW
            ),
            "cases": ctl01_replays,
            "summary": ctl_summary_text,
        },
    }


def _compute_3day_water_prefill_for_config(
    base_indoor_cfg: dict[str, Any],
    storm_days: list[dict[str, Any]],
    *,
    season: str,
    bio_mode: str,
    battery_capacity_kwh: Decimal,
    day2_outage_solar_multiplier: Decimal = Decimal("1"),
    generator_backup_critical: bool = False,
) -> dict[str, Any]:
    """Measure exact Day-1 water pre-fill eliminating 3-day shortfall & below-reserve intervals."""
    tank_cap = _dec(base_indoor_cfg["water"]["capacity_l"])
    reserve_l = _dec(base_indoor_cfg["water"]["reserve_l"])
    probe_water = Decimal("600")

    probe_sims, _ = _simulate_3day_sequence(
        base_indoor_cfg,
        storm_days,
        season=season,
        bio_mode=bio_mode,
        battery_capacity_kwh=battery_capacity_kwh,
        water_initial_stock_l=probe_water,
        day2_outage_solar_multiplier=day2_outage_solar_multiplier,
        generator_backup_critical=generator_backup_critical,
    )
    min_probe_stock = min(
        _dec(s["water_summary"]["minimum_end_stock_l"]) for s in probe_sims
    )
    max_3day_drawdown = probe_water - min_probe_stock
    prefill_zero_ceil = _ceil_6dp(max_3day_drawdown)
    prefill_reserve_ceil = _ceil_6dp(max_3day_drawdown + reserve_l)

    _, ver_zero = _simulate_3day_sequence(
        base_indoor_cfg,
        storm_days,
        season=season,
        bio_mode=bio_mode,
        battery_capacity_kwh=battery_capacity_kwh,
        water_initial_stock_l=prefill_zero_ceil,
        day2_outage_solar_multiplier=day2_outage_solar_multiplier,
        generator_backup_critical=generator_backup_critical,
    )
    _, ver_res = _simulate_3day_sequence(
        base_indoor_cfg,
        storm_days,
        season=season,
        bio_mode=bio_mode,
        battery_capacity_kwh=battery_capacity_kwh,
        water_initial_stock_l=prefill_reserve_ceil,
        day2_outage_solar_multiplier=day2_outage_solar_multiplier,
        generator_backup_critical=generator_backup_critical,
    )
    if (
        not ver_zero["three_day_totals"]["zero_water_shortfall_all_3_days"]
        or not ver_res["three_day_totals"]["zero_water_shortfall_all_3_days"]
        or ver_res["three_day_totals"]["total_water_below_reserve_intervals"] != 0
    ):
        raise ContractError(
            f"3-day water pre-fill verification failed for {season}__{bio_mode} "
            f"cap={battery_capacity_kwh} gen={generator_backup_critical}"
        )

    return {
        "max_3day_cumulative_drawdown_l": fmt_decimal(max_3day_drawdown),
        "min_day1_prefill_zero_shortfall_3day_l": fmt_decimal(prefill_zero_ceil),
        "min_day1_prefill_zero_below_reserve_3day_l": fmt_decimal(prefill_reserve_ceil),
        "tank_fill_fraction_zero_shortfall_pct": _pct_from_fraction(
            prefill_zero_ceil / tank_cap
        ),
        "tank_fill_fraction_reserve_protected_pct": _pct_from_fraction(
            prefill_reserve_ceil / tank_cap
        ),
        "verified_zero_shortfall_total_l": ver_zero["three_day_totals"][
            "total_water_shortfall_l"
        ],
        "verified_reserve_protected_min_stock_l": ver_res["three_day_totals"][
            "min_water_stock_3day_l"
        ],
        "verified_reserve_protected_below_reserve_intervals": ver_res[
            "three_day_totals"
        ]["total_water_below_reserve_intervals"],
    }


def _build_hybrid_generator_and_water_prefill_comparison(
    base_indoor_cfg: dict[str, Any],
    storm_days: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare standalone 135/140 kWh vs hybrid 135/140 kWh + 25 kW generator & water pre-fill."""
    tank_cap_l = _dec(base_indoor_cfg["water"]["capacity_l"])
    base_init_water_l = _dec(base_indoor_cfg["water"]["initial_stock_l"])
    reserve_water_l = _dec(base_indoor_cfg["water"]["reserve_l"])

    def _eval_regime(
        regime_id: str, solar_mult: Decimal
    ) -> dict[str, Any]:
        cases_out: list[dict[str, Any]] = []
        for season in SEASON_MODES:
            for bio_mode in BIO_MODES:
                case_id = f"{season}__{bio_mode}"
                peak_crit_kw = _peak_critical_load_kw(season, bio_mode)
                gen_headroom_kw = GENERATOR_RATING_KW - peak_crit_kw
                if gen_headroom_kw <= Decimal("0"):
                    raise ContractError(f"25 kW generator rating exceeded in {case_id}")

                day2_c_min = _compute_exact_day2_c_min(
                    base_indoor_cfg,
                    storm_days,
                    season=season,
                    bio_mode=bio_mode,
                    day2_outage_solar_multiplier=solar_mult,
                )

                # Compute net critical energy deficit across all 3 days if generator serves
                # 100% of net critical deficit without battery discharge (full-outage gen-only).
                net_outage_crit_3day = Decimal("0")
                for day_idx, sday in enumerate(storm_days, 1):
                    d_mult = solar_mult if day_idx == 2 else Decimal("1")
                    d_cfg = _build_day_cfg(
                        base_indoor_cfg,
                        season=season,
                        bio_mode=bio_mode,
                        battery_capacity_kwh=Decimal("140"),
                        grid_available_override=sday["grid_available_by_interval"],
                        outage_solar_multiplier=d_mult,
                    )
                    for idx, avail in enumerate(d_cfg["grid"]["available_by_interval"]):
                        if not avail:
                            s_kw = _dec(d_cfg["solar"]["power_kw_by_interval"][idx])
                            if peak_crit_kw > s_kw:
                                net_outage_crit_3day += peak_crit_kw - s_kw

                # Evaluate standalone 90, 135, 140 kWh packs and hybrid + 25 kW generator.
                packs_out: dict[str, Any] = {}
                for cap in (Decimal("90"), Decimal("135"), Decimal("140")):
                    _, stand_sum = _simulate_3day_sequence(
                        base_indoor_cfg,
                        storm_days,
                        season=season,
                        bio_mode=bio_mode,
                        battery_capacity_kwh=cap,
                        day2_outage_solar_multiplier=solar_mult,
                    )
                    stand_tot = stand_sum["three_day_totals"]
                    stand_shed_3d = _dec(stand_tot["total_shed_critical_kwh"])
                    stand_shed_d2 = _dec(stand_tot["day2_shed_critical_kwh"])

                    # Verify hybrid (25 kW generator covers any battery-shed critical load).
                    _, hyb_sum = _simulate_3day_sequence(
                        base_indoor_cfg,
                        storm_days,
                        season=season,
                        bio_mode=bio_mode,
                        battery_capacity_kwh=cap,
                        water_initial_stock_l=Decimal("94"),
                        day2_outage_solar_multiplier=solar_mult,
                        generator_backup_critical=True,
                    )
                    hyb_tot = hyb_sum["three_day_totals"]
                    if (
                        hyb_tot["total_shed_critical_kwh"] != "0"
                        or hyb_tot["total_water_shortfall_l"] != "0"
                        or hyb_tot["total_water_below_reserve_intervals"] != 0
                    ):
                        raise ContractError(
                            f"hybrid 25 kW generator verification failed in {regime_id}/{case_id}/{cap}"
                        )

                    water_stand = _compute_3day_water_prefill_for_config(
                        base_indoor_cfg,
                        storm_days,
                        season=season,
                        bio_mode=bio_mode,
                        battery_capacity_kwh=cap,
                        day2_outage_solar_multiplier=solar_mult,
                        generator_backup_critical=False,
                    )
                    water_hyb = _compute_3day_water_prefill_for_config(
                        base_indoor_cfg,
                        storm_days,
                        season=season,
                        bio_mode=bio_mode,
                        battery_capacity_kwh=cap,
                        day2_outage_solar_multiplier=solar_mult,
                        generator_backup_critical=True,
                    )

                    packs_out[f"{fmt_decimal(cap)}_kwh"] = {
                        "capacity_kwh": fmt_decimal(cap),
                        "standalone_day2_shed_critical_kwh": fmt_decimal(stand_shed_d2),
                        "standalone_3day_shed_critical_kwh": fmt_decimal(stand_shed_3d),
                        "standalone_3day_water_shortfall_at_40l_l": stand_tot[
                            "total_water_shortfall_l"
                        ],
                        "standalone_water_prefill_3day": water_stand,
                        "hybrid_25kw_generator_energy_required_3day_kwh": fmt_decimal(
                            stand_shed_3d
                        ),
                        "hybrid_25kw_generator_day2_energy_kwh": fmt_decimal(
                            stand_shed_d2
                        ),
                        "hybrid_25kw_illustrative_fuel_3day_l": fmt_decimal(
                            stand_shed_3d * GENERATOR_DECLARED_FUEL_L_PER_KWH
                        ),
                        "hybrid_25kw_illustrative_fuel_day2_l": fmt_decimal(
                            stand_shed_d2 * GENERATOR_DECLARED_FUEL_L_PER_KWH
                        ),
                        "hybrid_25kw_equivalent_full_load_hours_3day": fmt_decimal(
                            stand_shed_3d / peak_crit_kw
                        ),
                        "hybrid_25kw_verified_3day_shed_critical_kwh": hyb_tot[
                            "total_shed_critical_kwh"
                        ],
                        "hybrid_25kw_water_prefill_3day": water_hyb,
                    }

                cases_out.append(
                    {
                        "case_id": case_id,
                        "season": season,
                        "bio_mode": bio_mode,
                        "peak_critical_load_kw": fmt_decimal(peak_crit_kw),
                        "generator_rating_kw": fmt_decimal(GENERATOR_RATING_KW),
                        "generator_headroom_kw": fmt_decimal(gen_headroom_kw),
                        "generator_peak_utilization_pct": _pct_from_fraction(
                            peak_crit_kw / GENERATOR_RATING_KW
                        ),
                        "day2_7h_c_min_analysis": day2_c_min,
                        "generator_only_3day_net_outage_kwh": fmt_decimal(
                            net_outage_crit_3day
                        ),
                        "generator_only_3day_illustrative_fuel_l": fmt_decimal(
                            net_outage_crit_3day * GENERATOR_DECLARED_FUEL_L_PER_KWH
                        ),
                        "by_pack": packs_out,
                    }
                )

        max_135_fuel = max(
            _dec(c["by_pack"]["135_kwh"]["hybrid_25kw_illustrative_fuel_3day_l"])
            for c in cases_out
        )
        max_140_fuel = max(
            _dec(c["by_pack"]["140_kwh"]["hybrid_25kw_illustrative_fuel_3day_l"])
            for c in cases_out
        )
        max_90_fuel = max(
            _dec(c["by_pack"]["90_kwh"]["hybrid_25kw_illustrative_fuel_3day_l"])
            for c in cases_out
        )
        max_gen_only_fuel = max(
            _dec(c["generator_only_3day_illustrative_fuel_l"]) for c in cases_out
        )
        min_gen_only_fuel = min(
            _dec(c["generator_only_3day_illustrative_fuel_l"]) for c in cases_out
        )
        max_135_shed = max(
            _dec(c["by_pack"]["135_kwh"]["standalone_3day_shed_critical_kwh"])
            for c in cases_out
        )
        max_140_shed = max(
            _dec(c["by_pack"]["140_kwh"]["standalone_3day_shed_critical_kwh"])
            for c in cases_out
        )
        return {
            "regime_id": regime_id,
            "day2_outage_solar_multiplier": fmt_decimal(solar_mult),
            "max_standalone_3day_shed_135kwh_kwh": fmt_decimal(max_135_shed),
            "max_standalone_3day_shed_140kwh_kwh": fmt_decimal(max_140_shed),
            "max_hybrid_3day_fuel_135kwh_l": fmt_decimal(max_135_fuel),
            "max_hybrid_3day_fuel_140kwh_l": fmt_decimal(max_140_fuel),
            "max_hybrid_3day_fuel_90kwh_l": fmt_decimal(max_90_fuel),
            "generator_only_3day_fuel_range_l": {
                "min": fmt_decimal(min_gen_only_fuel),
                "max": fmt_decimal(max_gen_only_fuel),
            },
            "cases": cases_out,
        }

    nominal_regime = _eval_regime("nominal_storm_sequence", Decimal("1"))
    squall_regime = _eval_regime(
        "hurricane_squall_0_25x_day2_outage_solar",
        HURRICANE_SQUALL_DAY2_OUTAGE_SOLAR_MULTIPLIER,
    )

    nom_wet_aug = next(
        c for c in nominal_regime["cases"] if c["case_id"] == "wet__augmented_bio"
    )
    sq_wet_base = next(
        c for c in squall_regime["cases"] if c["case_id"] == "wet__baseline_bio"
    )
    sq_wet_aug = next(
        c for c in squall_regime["cases"] if c["case_id"] == "wet__augmented_bio"
    )

    water_140_hyb = nom_wet_aug["by_pack"]["140_kwh"]["hybrid_25kw_water_prefill_3day"]
    water_135_stand = nom_wet_aug["by_pack"]["135_kwh"]["standalone_water_prefill_3day"]
    water_90_stand = nom_wet_aug["by_pack"]["90_kwh"]["standalone_water_prefill_3day"]

    tradeoff_summary = (
        f"Within the existing {fmt_decimal(GENERATOR_RATING_KW)} kW bus (peak "
        f"{nom_wet_aug['peak_critical_load_kw']} kW = "
        f"{nom_wet_aug['generator_peak_utilization_pct']}% utilization, "
        f"+{nom_wet_aug['generator_headroom_kw']} kW headroom; declared-assumption "
        f"{fmt_decimal(GENERATOR_DECLARED_FUEL_L_PER_KWH)} L/kWh fuel rate): "
        f"(1) Across the nominal 3-day storm sequence, hybrid 135 kWh + 25 kW generator "
        f"closes Day-2's {nominal_regime['max_standalone_3day_shed_135kwh_kwh']} kWh "
        f"wet__augmented_bio deficit using {nominal_regime['max_hybrid_3day_fuel_135kwh_l']} L "
        f"fuel, while hybrid 140 kWh + 25 kW burns {nominal_regime['max_hybrid_3day_fuel_140kwh_l']} L "
        f"(vs {nominal_regime['generator_only_3day_fuel_range_l']['min']}-"
        f"{nominal_regime['generator_only_3day_fuel_range_l']['max']} L for 3-day generator-only "
        f"operation). "
        f"(2) Under severe Day-2 hurricane squall cloud attenuation "
        f"({squall_regime['day2_outage_solar_multiplier']}x outage solar during 12:00-19:00), "
        f"wet morning solar caps pre-outage battery SOC at "
        f"{sq_wet_base['day2_7h_c_min_analysis']['reachable_soc_before_discharge_from_80_5kwh_carry_kwh']}-"
        f"{sq_wet_aug['day2_7h_c_min_analysis']['reachable_soc_before_discharge_from_80_5kwh_carry_kwh']} kWh "
        f"vs {sq_wet_base['day2_7h_c_min_analysis']['exact_day2_c_min_kwh']}-"
        f"{sq_wet_aug['day2_7h_c_min_analysis']['exact_day2_c_min_kwh']} kWh required, causing "
        f"{squall_regime['max_standalone_3day_shed_140kwh_kwh']} kWh standalone shed on both "
        f"135 kWh and 140 kWh packs; hybrid 135/140 kWh + 25 kW generator holds 0 kWh critical "
        f"shed using {squall_regime['max_hybrid_3day_fuel_140kwh_l']} L Day-2 fuel. "
        f"(3) Across Day-1's 3h evening makeup-water outage (1140..1320) cascading into Day 2, "
        f"pre-filling the {fmt_decimal(tank_cap_l)} L tank at Day-1 start to >= "
        f"{water_140_hyb['min_day1_prefill_zero_shortfall_3day_l']} L "
        f"({water_140_hyb['tank_fill_fraction_zero_shortfall_pct']}%) eliminates all 3-day water "
        f"shortfall and >= {water_140_hyb['min_day1_prefill_zero_below_reserve_3day_l']} L "
        f"({water_140_hyb['tank_fill_fraction_reserve_protected_pct']}%) protects the "
        f"{fmt_decimal(reserve_water_l)} L reserve across all 72h for 140 kWh or hybrid 135/140 kWh "
        f"+ 25 kW (vs {water_135_stand['min_day1_prefill_zero_shortfall_3day_l']}/"
        f"{water_135_stand['min_day1_prefill_zero_below_reserve_3day_l']} L on standalone 135 kWh "
        f"and {water_90_stand['min_day1_prefill_zero_shortfall_3day_l']}/"
        f"{water_90_stand['min_day1_prefill_zero_below_reserve_3day_l']} L on standalone 90 kWh)."
    )

    return {
        "generator_rating_kw": fmt_decimal(GENERATOR_RATING_KW),
        "declared_assumption_fuel_rate_l_per_kwh": fmt_decimal(
            GENERATOR_DECLARED_FUEL_L_PER_KWH
        ),
        "water_tank_parameters": {
            "tank_capacity_l": fmt_decimal(tank_cap_l),
            "baseline_initial_stock_l": fmt_decimal(base_init_water_l),
            "reserve_floor_l": fmt_decimal(reserve_water_l),
            "recovery_coupling_model": RECOVERY_COUPLING_MODEL,
            "day1_makeup_outage_minutes": list(storm_days[0]["makeup_outage"]),
        },
        "water_prefill_3day_governing_targets": {
            "zero_shed_140kwh_or_hybrid_zero_shortfall_l": water_140_hyb[
                "min_day1_prefill_zero_shortfall_3day_l"
            ],
            "zero_shed_140kwh_or_hybrid_reserve_protected_l": water_140_hyb[
                "min_day1_prefill_zero_below_reserve_3day_l"
            ],
            "standalone_135kwh_zero_shortfall_l": water_135_stand[
                "min_day1_prefill_zero_shortfall_3day_l"
            ],
            "standalone_135kwh_reserve_protected_l": water_135_stand[
                "min_day1_prefill_zero_below_reserve_3day_l"
            ],
            "standalone_90kwh_zero_shortfall_l": water_90_stand[
                "min_day1_prefill_zero_shortfall_3day_l"
            ],
            "standalone_90kwh_reserve_protected_l": water_90_stand[
                "min_day1_prefill_zero_below_reserve_3day_l"
            ],
        },
        "nominal_3day_sequence": nominal_regime,
        "hurricane_squall_day2_sensitivity": squall_regime,
        "tradeoff_summary": tradeoff_summary,
    }


def _simulate_30d_inventory_trajectory(
    *,
    initial_stock_kg: Decimal,
    reserve_kg: Decimal,
    target_working_stock_kg: Decimal,
    depletion_rate_kg_per_day: Decimal,
    nominal_lead_time_days: int,
    delivery_delay_days: int,
    horizon_days: int = INVENTORY_SIM_DAYS,
) -> dict[str, Any]:
    """Run discrete-day closed-loop (ROP, S) inventory logistics simulation."""
    actual_lead = nominal_lead_time_days + delivery_delay_days
    if actual_lead < 1:
        raise ContractError(
            f"actual_lead_time_days must be >= 1, got {actual_lead} "
            f"(L={nominal_lead_time_days}, delay={delivery_delay_days})"
        )
    rop_kg = reserve_kg + depletion_rate_kg_per_day * Decimal(nominal_lead_time_days)
    order_up_to_kg = target_working_stock_kg + depletion_rate_kg_per_day * Decimal(
        nominal_lead_time_days
    )

    on_hand = initial_stock_kg
    in_transit: list[tuple[int, Decimal]] = []
    rop_trigger_days: list[int] = []
    order_events: list[dict[str, Any]] = []
    orders_placed = 0
    total_ordered = Decimal("0")
    orders_received = 0
    total_received = Decimal("0")
    total_consumed = Decimal("0")
    total_unmet = Decimal("0")
    stockout_days = 0
    below_reserve_days = 0
    min_closing = on_hand
    daily_closing: list[str] = []
    daily_in_transit: list[str] = []
    daily_ordered: list[str] = []
    daily_arrived: list[str] = []
    daily_unmet: list[str] = []

    for day in range(1, horizon_days + 1):
        arrived_qty = Decimal("0")
        remaining_transit: list[tuple[int, Decimal]] = []
        for arr_day, qty in in_transit:
            if arr_day == day:
                arrived_qty += qty
                orders_received += 1
                total_received += qty
            else:
                remaining_transit.append((arr_day, qty))
        in_transit = remaining_transit
        on_hand += arrived_qty

        in_transit_qty = sum((q for _, q in in_transit), Decimal("0"))
        inv_pos = on_hand + in_transit_qty
        ordered_qty = Decimal("0")
        rop_triggered = inv_pos <= rop_kg
        if rop_triggered:
            ordered_qty = order_up_to_kg - inv_pos
            order_arrival_day = day + actual_lead
            in_transit.append((order_arrival_day, ordered_qty))
            rop_trigger_days.append(day)
            order_events.append(
                {
                    "order_day": day,
                    "arrival_day": order_arrival_day,
                    "qty_kg": fmt_decimal(ordered_qty),
                    "received_within_horizon": order_arrival_day <= horizon_days,
                }
            )
            orders_placed += 1
            total_ordered += ordered_qty
            in_transit_qty += ordered_qty

        consumed = min(on_hand, depletion_rate_kg_per_day)
        unmet = depletion_rate_kg_per_day - consumed
        on_hand -= consumed
        total_consumed += consumed
        total_unmet += unmet
        if unmet > Decimal("0"):
            stockout_days += 1
        if on_hand < reserve_kg:
            below_reserve_days += 1
        if on_hand < min_closing:
            min_closing = on_hand

        daily_closing.append(fmt_decimal(on_hand))
        daily_in_transit.append(fmt_decimal(in_transit_qty))
        daily_ordered.append(fmt_decimal(ordered_qty))
        daily_arrived.append(fmt_decimal(arrived_qty))
        daily_unmet.append(fmt_decimal(unmet))

    # Strict mass-conservation invariant across the 30-day horizon.
    expected_closing = initial_stock_kg + total_received - total_consumed
    expected_demand = depletion_rate_kg_per_day * Decimal(horizon_days)
    if expected_closing != on_hand or (total_consumed + total_unmet) != expected_demand:
        raise ContractError("30-day inventory mass conservation failed")

    in_transit_end_kg = sum((q for _, q in in_transit), Decimal("0"))
    return {
        "depletion_rate_kg_per_day": fmt_decimal(depletion_rate_kg_per_day),
        "nominal_lead_time_days": nominal_lead_time_days,
        "delivery_delay_days": delivery_delay_days,
        "actual_lead_time_days": actual_lead,
        "reorder_point_rop_kg": fmt_decimal(rop_kg),
        "order_up_to_target_kg": fmt_decimal(order_up_to_kg),
        "rop_trigger_days": rop_trigger_days,
        "order_events": order_events,
        "orders_placed_count": orders_placed,
        "total_ordered_30d_kg": fmt_decimal(total_ordered),
        "orders_received_count": orders_received,
        "total_received_30d_kg": fmt_decimal(total_received),
        "in_transit_end_day30_orders_count": len(in_transit),
        "in_transit_end_day30_kg": fmt_decimal(in_transit_end_kg),
        "total_demand_30d_kg": fmt_decimal(expected_demand),
        "total_consumed_30d_kg": fmt_decimal(total_consumed),
        "total_unmet_demand_30d_kg": fmt_decimal(total_unmet),
        "stockout_days": stockout_days,
        "below_reserve_days": below_reserve_days,
        "min_closing_stock_kg": fmt_decimal(min_closing),
        "closing_stock_day30_kg": fmt_decimal(on_hand),
        "mass_balance_verified": True,
        "daily_series": {
            "closing_stock_kg": daily_closing,
            "in_transit_end_kg": daily_in_transit,
            "ordered_kg": daily_ordered,
            "arrived_kg": daily_arrived,
            "unmet_demand_kg": daily_unmet,
        },
    }


def _build_nutrient_30d_closed_loop_inventory_sim(
    base_indoor_cfg: dict[str, Any],
) -> dict[str, Any]:
    sim_base = simulate_day(base_indoor_cfg)
    chem_by_name = {item["name"]: item for item in sim_base["chemical_inventory"]}
    salt_a_name = "Nutrient salt A (synthetic inventory label)"
    salt_b_name = "Nutrient salt B (synthetic inventory label)"
    for required_name in (salt_a_name, salt_b_name):
        if required_name not in chem_by_name:
            raise ContractError(
                f"config/florida-elevated-humid-storm.json missing {required_name!r}"
            )

    salt_a = chem_by_name[salt_a_name]
    salt_b = chem_by_name[salt_b_name]
    if _dec(salt_a["stock_amount"]) != Decimal("30") or _dec(salt_a["reserve_amount"]) != Decimal("12"):
        raise ContractError("Nutrient salt A drifted from 30 kg / 12 kg baseline")
    if _dec(salt_b["stock_amount"]) != Decimal("9") or _dec(salt_b["reserve_amount"]) != Decimal("12"):
        raise ContractError("Nutrient salt B drifted from 9 kg / 12 kg baseline")

    items_out: dict[str, Any] = {}
    for item_key, rec in (("nutrient_salt_a", salt_a), ("nutrient_salt_b", salt_b)):
        init_stock = _dec(rec["stock_amount"])
        reserve = _dec(rec["reserve_amount"])
        runs: list[dict[str, Any]] = []
        for d_rate in NUTRIENT_DEPLETION_RATES_KG_PER_DAY:
            for lead_nom in NUTRIENT_LEAD_TIMES_DAYS:
                for delay_d in HURRICANE_DELIVERY_DELAY_PERTURBATIONS_DAYS:
                    runs.append(
                        _simulate_30d_inventory_trajectory(
                            initial_stock_kg=init_stock,
                            reserve_kg=reserve,
                            target_working_stock_kg=NUTRIENT_TARGET_WORKING_STOCK_KG,
                            depletion_rate_kg_per_day=d_rate,
                            nominal_lead_time_days=lead_nom,
                            delivery_delay_days=delay_d,
                            horizon_days=INVENTORY_SIM_DAYS,
                        )
                    )

        nominal_runs = [r for r in runs if r["delivery_delay_days"] == 0]
        delayed_runs = [r for r in runs if r["delivery_delay_days"] == 2]
        expedited_runs = [r for r in runs if r["delivery_delay_days"] == -2]

        items_out[item_key] = {
            "inventory_name": rec["name"],
            "provenance": rec["provenance"],
            "source_label": rec["source_label"],
            "unit": rec["unit"],
            "initial_stock_kg": fmt_decimal(init_stock),
            "reserve_kg": fmt_decimal(reserve),
            "initial_stock_minus_reserve_kg": fmt_decimal(init_stock - reserve),
            "baseline_reserve_status": rec["reserve_status"],
            "total_trajectories": len(runs),
            "trajectories_with_stockout": sum(
                1 for r in runs if r["stockout_days"] > 0
            ),
            "max_stockout_days_nominal": max(r["stockout_days"] for r in nominal_runs),
            "max_stockout_days_delay_minus_2d": max(
                r["stockout_days"] for r in expedited_runs
            ),
            "max_stockout_days_delay_plus_2d": max(
                r["stockout_days"] for r in delayed_runs
            ),
            "max_below_reserve_days_nominal": max(
                r["below_reserve_days"] for r in nominal_runs
            ),
            "max_below_reserve_days_delay_plus_2d": max(
                r["below_reserve_days"] for r in delayed_runs
            ),
            "total_ordered_30d_range_kg": {
                "min": fmt_decimal(min(_dec(r["total_ordered_30d_kg"]) for r in runs)),
                "max": fmt_decimal(max(_dec(r["total_ordered_30d_kg"]) for r in runs)),
            },
            "trajectories": runs,
        }

    sa = items_out["nutrient_salt_a"]
    sb = items_out["nutrient_salt_b"]
    sb_d1_l14_m2 = next(
        r
        for r in sb["trajectories"]
        if r["depletion_rate_kg_per_day"] == "1"
        and r["nominal_lead_time_days"] == 14
        and r["delivery_delay_days"] == -2
    )
    sb_d1_l14_0 = next(
        r
        for r in sb["trajectories"]
        if r["depletion_rate_kg_per_day"] == "1"
        and r["nominal_lead_time_days"] == 14
        and r["delivery_delay_days"] == 0
    )
    sb_d1_l14_p2 = next(
        r
        for r in sb["trajectories"]
        if r["depletion_rate_kg_per_day"] == "1"
        and r["nominal_lead_time_days"] == 14
        and r["delivery_delay_days"] == 2
    )
    sb_d1_l7_p2 = next(
        r
        for r in sb["trajectories"]
        if r["depletion_rate_kg_per_day"] == "1"
        and r["nominal_lead_time_days"] == 7
        and r["delivery_delay_days"] == 2
    )
    sa_d1_l14_p2 = next(
        r
        for r in sa["trajectories"]
        if r["depletion_rate_kg_per_day"] == "1"
        and r["nominal_lead_time_days"] == 14
        and r["delivery_delay_days"] == 2
    )

    logistics_summary = (
        f"Across all {sa['total_trajectories']} trajectories per salt "
        f"({INVENTORY_SIM_DAYS}-day discrete-day closed-loop ROP = reserve + d * L, "
        f"order-up-to S = {fmt_decimal(NUTRIENT_TARGET_WORKING_STOCK_KG)} + d * L, "
        f"with +/-2 d hurricane delivery-delay perturbations): Nutrient salt A "
        f"({sa['initial_stock_kg']} kg initial vs {sa['reserve_kg']} kg reserve) sustains "
        f"{sa['trajectories_with_stockout']} stockout trajectories (max "
        f"{sa['max_below_reserve_days_delay_plus_2d']} below-reserve days at d=1 kg/d "
        f"under +2 d delay, dipping to {sa_d1_l14_p2['min_closing_stock_kg']} kg; 30d orders "
        f"{sa['total_ordered_30d_range_kg']['min']}-{sa['total_ordered_30d_range_kg']['max']} kg). "
        f"Nutrient salt B ({sb['initial_stock_kg']} kg < {sb['reserve_kg']} kg, "
        f"{sb['initial_stock_minus_reserve_kg']} kg deficit) triggers an immediate Day-1 "
        f"reorder across all {sb['total_trajectories']} runs (30d orders "
        f"{sb['total_ordered_30d_range_kg']['min']}-{sb['total_ordered_30d_range_kg']['max']} kg), "
        f"incurring stockouts in {sb['trajectories_with_stockout']} trajectories—all at "
        f"d=1 kg/d, L=14 d ({sb_d1_l14_m2['stockout_days']} d / "
        f"{sb_d1_l14_m2['total_unmet_demand_30d_kg']} kg unmet at -2 d, "
        f"{sb_d1_l14_0['stockout_days']} d / {sb_d1_l14_0['total_unmet_demand_30d_kg']} kg "
        f"at 0 d, and {sb_d1_l14_p2['stockout_days']} d / "
        f"{sb_d1_l14_p2['total_unmet_demand_30d_kg']} kg at +2 d), while d=1 kg/d, L=7 d "
        f"under +2 d hurricane delay reaches {sb_d1_l7_p2['min_closing_stock_kg']} kg "
        f"({sb_d1_l7_p2['below_reserve_days']} below-reserve days, "
        f"{sb_d1_l7_p2['stockout_days']} stockout days) with zero remaining delay buffer. "
        f"Strictly inventory procurement bookkeeping only: "
        f"nutrient_dosing_recommendation_allowed=false, agronomic_ready=false, "
        f"inventory_logistics_only=true."
    )

    return {
        "inventory_logistics_only": True,
        "nutrient_dosing_recommendation_allowed": False,
        "agronomic_ready": False,
        "mixing_instructions_included": False,
        "measured_crop_uptake_claimed": False,
        "status": "declared_assumption",
        "source_fixture": "config/florida-elevated-humid-storm.json",
        "horizon_days": INVENTORY_SIM_DAYS,
        "policy": "discrete-day closed-loop (ROP, S) on inventory_position = on_hand + in_transit; lost-demand (no backorder) during stockout",
        "rop_formula": "ROP = reserve + d * L_nominal",
        "order_up_to_formula": "S = target_working_stock + d * L_nominal",
        "depletion_rates_kg_per_day": [
            fmt_decimal(d) for d in NUTRIENT_DEPLETION_RATES_KG_PER_DAY
        ],
        "nominal_lead_times_days": list(NUTRIENT_LEAD_TIMES_DAYS),
        "hurricane_delivery_delay_perturbations_days": list(
            HURRICANE_DELIVERY_DELAY_PERTURBATIONS_DAYS
        ),
        "target_working_stock_kg": fmt_decimal(NUTRIENT_TARGET_WORKING_STOCK_KG),
        "summary": {
            "total_trajectories_simulated": sa["total_trajectories"]
            + sb["total_trajectories"],
            "salt_a_stockout_trajectories": sa["trajectories_with_stockout"],
            "salt_b_stockout_trajectories": sb["trajectories_with_stockout"],
            "salt_b_d1_l14_stockout_days_by_delay": {
                "-2d": sb_d1_l14_m2["stockout_days"],
                "0d": sb_d1_l14_0["stockout_days"],
                "+2d": sb_d1_l14_p2["stockout_days"],
            },
            "salt_b_d1_l7_plus2d_min_closing_stock_kg": sb_d1_l7_p2[
                "min_closing_stock_kg"
            ],
            "salt_b_d1_l7_plus2d_below_reserve_days": sb_d1_l7_p2["below_reserve_days"],
            "salt_a_d1_l14_plus2d_min_closing_stock_kg": sa_d1_l14_p2[
                "min_closing_stock_kg"
            ],
            "narrative": logistics_summary,
        },
        "items": items_out,
    }


def build_multiday_storm_and_inventory(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V7_PATH,
    expected_scenario_sha256: str | None = PINNED_SCENARIO_V7_SHA256,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = PINNED_INDOOR_STORM_SHA256,
    storm_sequence_path: Path | str = DEFAULT_STORM_SEQUENCE_PATH,
    expected_storm_sequence_sha256: str | None = PINNED_STORM_SEQUENCE_SHA256,
    storm_v6_path: Path | str = DEFAULT_STORM_RESILIENCE_OUT_PATH,
    expected_storm_v6_sha256: str | None = PINNED_STORM_V6_SHA256,
    generated_by: str = GENERATED_BY_MULTIDAY_DEFAULT,
) -> dict[str, Any]:
    """Build and strictly validate ``floridafarm-multiday-storm-and-30d-nutrient-ledger/1``."""
    scen_file = Path(scenario_path)
    indoor_file = Path(indoor_config_path)
    seq_file = Path(storm_sequence_path)
    storm_v6_file = Path(storm_v6_path)

    scenario, scenario_sha = load_scenario(scen_file)
    scenario_bytes = len(scen_file.read_bytes())
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "settlement-007 scenario")

    indoor_raw = indoor_file.read_bytes()
    indoor_sha = sha256_bytes(indoor_raw)
    _check_expected_sha(indoor_sha, expected_indoor_config_sha256, "indoor storm fixture")
    base_indoor_cfg = load_indoor_scenario(indoor_file)

    seq_raw = seq_file.read_bytes()
    storm_days, seq_sha = load_storm_sequence(seq_file, base_indoor_cfg)
    _check_expected_sha(seq_sha, expected_storm_sequence_sha256, "storm sequence fixture")
    if len(storm_days) != 3:
        raise ContractError(f"expected 3 storm days in {seq_file}, got {len(storm_days)}")

    storm_v6_doc, storm_v6_raw = load_strict_json(storm_v6_file)
    storm_v6_sha = sha256_bytes(storm_v6_raw)
    _check_expected_sha(
        storm_v6_sha, expected_storm_v6_sha256, "settlement-006 storm resilience artifact"
    )
    if (
        not isinstance(storm_v6_doc, dict)
        or storm_v6_doc.get("schema")
        != "floridafarm-storm-resilience-and-nutrient-replenishment/1"
    ):
        raise ContractError(f"unexpected settlement-006 storm schema in {storm_v6_file}")

    multiday_storm = _build_multiday_storm_sequence_analysis(base_indoor_cfg, storm_days)
    variants = _build_multiday_operational_variants(base_indoor_cfg, storm_days)
    hybrid_comp = _build_hybrid_generator_and_water_prefill_comparison(
        base_indoor_cfg, storm_days
    )
    inventory_30d = _build_nutrient_30d_closed_loop_inventory_sim(base_indoor_cfg)

    gov = multiday_storm["governing_day2_c_min_summary"]
    r135 = multiday_storm["pack_tier_rollups"]["135_kwh"]
    r140 = multiday_storm["pack_tier_rollups"]["140_kwh"]
    wp_gov = hybrid_comp["water_prefill_3day_governing_targets"]
    sq_reg = hybrid_comp["hurricane_squall_day2_sensitivity"]
    nom_reg = hybrid_comp["nominal_3day_sequence"]
    inv_sum = inventory_30d["summary"]
    sb_so = inv_sum["salt_b_d1_l14_stockout_days_by_delay"]

    doc: dict[str, Any] = {
        "schema": MULTIDAY_LEDGER_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "site_id": FLORIDA_SITE_ID,
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "operating_days": list(OPERATING_DAYS),
        "generated_by": generated_by,
        "synthetic": True,
        "simulation_only": True,
        "readiness": "R0",
        "inventory_logistics_only": True,
        "agronomic_ready": False,
        "agronomic_claim_allowed": False,
        "nutrient_dosing_recommendation_allowed": False,
        "electrical_design_claim_allowed": False,
        "autonomous_field_equipment_readiness_claimed": False,
        "physical_operation_authorized": False,
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "sustainability": "not_assessed",
        "disclaimer": (
            "AI-assisted personal hobby and learning 3-day consecutive storm sequence "
            "(carried SOC and water stock) and 30-day closed-loop Nutrient salt A & B "
            "inventory logistics study for rural-florida-agriculture under settlement-007. "
            "Every simulation run executes floridafarm.indoor.simulate_day against frozen "
            "config/florida-elevated-humid-storm.json and config/storm-sequence-example.json "
            "(both unmodified). Strictly synthetic and illustrative (R0 simulation-only, "
            "declared_assumption, inventory_logistics_only=true, agronomic_ready=false, "
            "nutrient_dosing_recommendation_allowed=false). BG-001..015 remain UNRESOLVED, "
            "sustainability remains not_assessed, physical_flight_ready remains false, and "
            "habitability_assessed remains false. No flight, agronomic, nutrient-dosing, "
            "electrical, storm-certification, clinical, wet-lab, physical, construction, "
            "or habitation readiness is claimed."
        ),
        "gates": [
            (
                "Owner review and approval of synthetic settlement-007 3-day consecutive storm "
                "sequence and 30-day closed-loop Nutrient salt A & B inventory simulation pending "
                "(AI-assisted personal hobby and learning prototype; R0 simulation-only)."
            ),
            (
                "BG-001..015 remain UNRESOLVED (human authority required; "
                "constructionBlocked=true, nonHabitable=true, constructionAuthorized=false, "
                "physical_operation_authorized=false)."
            ),
            (
                "Sustainability remains not_assessed across all 9 settlement-007 sites; "
                "agronomic_ready=false; nutrient_dosing_recommendation_allowed=false; "
                "inventory_logistics_only=true; electrical_design_claim_allowed=false."
            ),
            (
                "config/florida-elevated-humid-storm.json, config/storm-sequence-example.json, "
                "src/floridafarm/water_thermal_nutrient_ledger.py, and "
                "src/floridafarm/storm_resilience_and_nutrients.py remain frozen and byte-identical; "
                "all 3-day carry runs and 30-day inventory trajectories are analytical overlays only."
            ),
            (
                f"3-day consecutive storm sequence (storm-day-1 4h outage + 3h evening makeup-water "
                f"outage 1140..1320 -> storm-day-2 7h outage 12:00-19:00 -> storm-day-3 4h recovery): "
                f"Day-2 governing C_min rises to {gov['governing_day2_c_min_kwh']} kWh "
                f"({gov['governing_case_id']}); standalone 135 kWh sheds "
                f"{r135['max_day2_shed_critical_kwh']} kWh on Day 2 while standalone 140 kWh clears "
                f"all {r140['total_cases']} nominal cases at {r140['max_3day_total_shed_critical_kwh']} "
                f"kWh critical shed; hybrid 135/140 kWh + {hybrid_comp['generator_rating_kw']} kW "
                f"generator requires {nom_reg['max_hybrid_3day_fuel_135kwh_l']}/"
                f"{nom_reg['max_hybrid_3day_fuel_140kwh_l']} L nominal fuel and "
                f"{sq_reg['max_hybrid_3day_fuel_135kwh_l']}/{sq_reg['max_hybrid_3day_fuel_140kwh_l']} L "
                f"under {sq_reg['day2_outage_solar_multiplier']}x hurricane squall-wall cloud cover; "
                f"Day-1 water pre-fill >= {wp_gov['zero_shed_140kwh_or_hybrid_zero_shortfall_l']} L "
                f"(zero 3-day shortfall) and >= {wp_gov['zero_shed_140kwh_or_hybrid_reserve_protected_l']} L "
                f"(zero 72h below-reserve intervals) is required across Day-1's makeup outage."
            ),
            (
                f"{INVENTORY_SIM_DAYS}-day discrete-day closed-loop Nutrient salt A "
                f"({inventory_30d['items']['nutrient_salt_a']['initial_stock_kg']} kg) & "
                f"Nutrient salt B ({inventory_30d['items']['nutrient_salt_b']['initial_stock_kg']} kg "
                f"< {inventory_30d['items']['nutrient_salt_b']['reserve_kg']} kg) simulation "
                f"({inv_sum['total_trajectories_simulated']} trajectories across +/-2 d hurricane "
                f"delivery-delay perturbations): Salt A incurs "
                f"{inv_sum['salt_a_stockout_trajectories']} stockout trajectories; Salt B incurs "
                f"{inv_sum['salt_b_stockout_trajectories']} stockout trajectories at d=1 kg/d, L=14 d "
                f"({sb_so['-2d']}/{sb_so['0d']}/{sb_so['+2d']} stockout days for -2/0/+2 d delay). "
                f"Procurement bookkeeping only (nutrient_dosing_recommendation_allowed=false, "
                f"agronomic_ready=false, inventory_logistics_only=true)."
            ),
        ],
        "provenance": {
            "inputs": {
                "scenario_v7": {
                    "path": _repo_relpath(scen_file),
                    "schema": scenario["schema"],
                    "bytes": scenario_bytes,
                    "sha256": scenario_sha,
                },
                "indoor_storm_fixture": {
                    "path": _repo_relpath(indoor_file),
                    "version": base_indoor_cfg["scenario"]["version"],
                    "bytes": len(indoor_raw),
                    "sha256": indoor_sha,
                },
                "storm_sequence_fixture": {
                    "path": _repo_relpath(seq_file),
                    "schema": "synthetic-farm-storm-sequence-input/1",
                    "bytes": len(seq_raw),
                    "sha256": seq_sha,
                },
                "settlement_006_storm_resilience": {
                    "path": _repo_relpath(storm_v6_file),
                    "schema": storm_v6_doc["schema"],
                    "bytes": len(storm_v6_raw),
                    "sha256": storm_v6_sha,
                },
            },
        },
        "multiday_storm_sequence_analysis": multiday_storm,
        "multiday_operational_variants": variants,
        "hybrid_generator_and_water_prefill_comparison": hybrid_comp,
        "nutrient_30d_closed_loop_inventory_sim": inventory_30d,
    }

    errors = validate_multiday_storm_and_inventory(doc, scenario, scenario_sha)
    if errors:
        raise ContractError(
            "built invalid multiday-storm-and-30d-nutrient-ledger artifact: "
            + "; ".join(errors),
            errors=errors,
        )
    return doc


def validate_multiday_storm_and_inventory(
    obj: Any,
    scenario: dict[str, Any],
    scenario_sha256: str,
) -> list[str]:
    """Validate a ``floridafarm-multiday-storm-and-30d-nutrient-ledger/1`` document."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["multiday ledger root must be a JSON object"]

    _check_no_workspace_paths(obj, "multiday_ledger", errors)

    if obj.get("schema") != MULTIDAY_LEDGER_SCHEMA:
        errors.append(f"schema must be {MULTIDAY_LEDGER_SCHEMA!r}")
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

    for bool_key, expected in (
        ("synthetic", True),
        ("simulation_only", True),
        ("inventory_logistics_only", True),
        ("agronomic_ready", False),
        ("agronomic_claim_allowed", False),
        ("nutrient_dosing_recommendation_allowed", False),
        ("electrical_design_claim_allowed", False),
        ("autonomous_field_equipment_readiness_claimed", False),
        ("physical_operation_authorized", False),
        ("physical_flight_ready", False),
        ("habitability_assessed", False),
    ):
        if obj.get(bool_key) is not expected:
            errors.append(f"{bool_key} must be {expected}")
    if obj.get("readiness") != "R0":
        errors.append("readiness must be 'R0'")
    if obj.get("sustainability") != "not_assessed":
        errors.append("sustainability must be 'not_assessed'")

    # 1. Multiday storm sequence checks.
    ms = obj.get("multiday_storm_sequence_analysis", {})
    cases = ms.get("cases", [])
    if len(cases) != 6:
        errors.append(f"expected 6 multiday cases, got {len(cases)}")
    gov = ms.get("governing_day2_c_min_summary", {})
    if gov.get("governing_case_id") != "wet__augmented_bio":
        errors.append("governing_case_id must be 'wet__augmented_bio'")
    if gov.get("pack_135kwh_survives_all_6_cases_day2_7h") is not False:
        errors.append("135 kWh must fail Day-2 7h outage in wet__augmented_bio")
    if gov.get("pack_140kwh_survives_all_6_cases_day2_7h") is not True:
        errors.append("140 kWh must survive Day-2 7h outage across all 6 nominal cases")
    if gov.get("minimal_integer_pack_surviving_day2_7h_kwh") != "136":
        errors.append("minimal integer pack surviving Day-2 7h must be '136'")

    # 2. Hybrid generator & water pre-fill checks.
    hyb = obj.get("hybrid_generator_and_water_prefill_comparison", {})
    wp = hyb.get("water_prefill_3day_governing_targets", {})
    if wp.get("zero_shed_140kwh_or_hybrid_zero_shortfall_l") != "54":
        errors.append("zero-shed 3-day zero-shortfall water prefill must be '54'")
    if wp.get("zero_shed_140kwh_or_hybrid_reserve_protected_l") != "94":
        errors.append("zero-shed 3-day reserve-protected water prefill must be '94'")

    # 3. 30-day closed-loop nutrient inventory simulation checks.
    inv = obj.get("nutrient_30d_closed_loop_inventory_sim", {})
    if (
        inv.get("inventory_logistics_only") is not True
        or inv.get("nutrient_dosing_recommendation_allowed") is not False
        or inv.get("agronomic_ready") is not False
        or inv.get("horizon_days") != INVENTORY_SIM_DAYS
    ):
        errors.append("30d inventory sim violated guardrails or horizon")
    items = inv.get("items", {})
    for key in ("nutrient_salt_a", "nutrient_salt_b"):
        trajs = items.get(key, {}).get("trajectories", [])
        if len(trajs) != 27:
            errors.append(f"{key} must have 27 (d, L, delay) trajectories, got {len(trajs)}")
        for tr in trajs:
            ds = tr.get("daily_series", {})
            for series_key in (
                "closing_stock_kg",
                "in_transit_end_kg",
                "ordered_kg",
                "arrived_kg",
                "unmet_demand_kg",
            ):
                if len(ds.get(series_key, [])) != INVENTORY_SIM_DAYS:
                    errors.append(
                        f"{key} trajectory daily_series.{series_key} must have {INVENTORY_SIM_DAYS} rows"
                    )
            init_s = parse_nonneg_decimal_str(items[key]["initial_stock_kg"])
            rec_s = parse_nonneg_decimal_str(tr["total_received_30d_kg"])
            cons_s = parse_nonneg_decimal_str(tr["total_consumed_30d_kg"])
            unmet_s = parse_nonneg_decimal_str(tr["total_unmet_demand_30d_kg"])
            dem_s = parse_nonneg_decimal_str(tr["total_demand_30d_kg"])
            close_s = parse_nonneg_decimal_str(tr["closing_stock_day30_kg"])
            if fmt_decimal(init_s + rec_s - cons_s) != fmt_decimal(close_s):
                errors.append(f"{key} mass conservation failed")
            if fmt_decimal(cons_s + unmet_s) != fmt_decimal(dem_s):
                errors.append(f"{key} demand conservation failed")
            if ds.get("closing_stock_kg", [None])[-1] != fmt_decimal(close_s):
                errors.append(f"{key} day-30 closing stock mismatch vs daily_series")

    return errors


def emit_multiday_storm_and_inventory(
    out_path: Path | str = DEFAULT_MULTIDAY_LEDGER_OUT_PATH,
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V7_PATH,
    expected_scenario_sha256: str | None = PINNED_SCENARIO_V7_SHA256,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = PINNED_INDOOR_STORM_SHA256,
    storm_sequence_path: Path | str = DEFAULT_STORM_SEQUENCE_PATH,
    expected_storm_sequence_sha256: str | None = PINNED_STORM_SEQUENCE_SHA256,
    storm_v6_path: Path | str = DEFAULT_STORM_RESILIENCE_OUT_PATH,
    expected_storm_v6_sha256: str | None = PINNED_STORM_V6_SHA256,
    generated_by: str = GENERATED_BY_MULTIDAY_DEFAULT,
) -> tuple[bytes, dict[str, Any]]:
    """Build, validate, and write canonical multiday-storm-and-30d-nutrient-ledger JSON."""
    out_file = Path(out_path)
    check_safe_output_path(out_file)
    for inp in (
        Path(scenario_path),
        Path(indoor_config_path),
        Path(storm_sequence_path),
        Path(storm_v6_path),
    ):
        if out_file.resolve() == inp.resolve():
            raise ContractError(f"output path must be distinct from input: {out_file}")

    doc = build_multiday_storm_and_inventory(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        indoor_config_path=indoor_config_path,
        expected_indoor_config_sha256=expected_indoor_config_sha256,
        storm_sequence_path=storm_sequence_path,
        expected_storm_sequence_sha256=expected_storm_sequence_sha256,
        storm_v6_path=storm_v6_path,
        expected_storm_v6_sha256=expected_storm_v6_sha256,
        generated_by=generated_by,
    )
    payload = canonical_json_bytes(doc)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_bytes(payload)
    return payload, doc


def _cmd_emit(args: argparse.Namespace) -> int:
    try:
        payload, _ = emit_multiday_storm_and_inventory(
            args.out,
            scenario_path=args.scenario,
            expected_scenario_sha256=args.expect_scenario_sha256,
            indoor_config_path=args.indoor_config,
            storm_sequence_path=args.storm_sequence,
            storm_v6_path=args.storm_v6,
        )
    except (OSError, ContractError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {args.out} ({len(payload)} bytes, sha256={sha256_bytes(payload)})")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    out_file = Path(args.out)
    try:
        doc = build_multiday_storm_and_inventory(
            scenario_path=args.scenario,
            expected_scenario_sha256=args.expect_scenario_sha256,
            indoor_config_path=args.indoor_config,
            storm_sequence_path=args.storm_sequence,
            storm_v6_path=args.storm_v6,
        )
        rebuilt_bytes = canonical_json_bytes(doc)
        committed_bytes = out_file.read_bytes()
    except (OSError, ContractError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if rebuilt_bytes != committed_bytes:
        print(
            f"DRIFT: {out_file} differs from re-emitted bytes "
            f"(committed={sha256_bytes(committed_bytes)}, rebuilt={sha256_bytes(rebuilt_bytes)})",
            file=sys.stderr,
        )
        return 2
    gov = doc["multiday_storm_sequence_analysis"]["governing_day2_c_min_summary"]
    inv = doc["nutrient_30d_closed_loop_inventory_sim"]["summary"]
    print(
        f"OK: {out_file} ({len(committed_bytes)} bytes, sha256={sha256_bytes(committed_bytes)[:12]}, "
        f"Day2_C_min={gov['lowest_day2_c_min_kwh']}..{gov['governing_day2_c_min_kwh']} kWh, "
        f"30d_trajs={inv['total_trajectories_simulated']}, "
        f"saltB_stockout_trajs={inv['salt_b_stockout_trajectories']})"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="floridafarm.multiday_storm_and_inventory",
        description=(
            "Emit or verify settlement-007 3-day consecutive storm sequence "
            "and 30-day closed-loop nutrient salt inventory logistics ledger."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn, help_txt in (
        ("emit", _cmd_emit, "Emit canonical multiday-storm-and-30d-nutrient-ledger.json."),
        ("check", _cmd_check, "Verify committed multiday-storm-and-30d-nutrient-ledger.json."),
    ):
        p = sub.add_parser(name, help=help_txt)
        p.add_argument("--out", type=Path, default=DEFAULT_MULTIDAY_LEDGER_OUT_PATH)
        p.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V7_PATH)
        p.add_argument("--expect-scenario-sha256", default=PINNED_SCENARIO_V7_SHA256)
        p.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH)
        p.add_argument("--storm-sequence", type=Path, default=DEFAULT_STORM_SEQUENCE_PATH)
        p.add_argument("--storm-v6", type=Path, default=DEFAULT_STORM_RESILIENCE_OUT_PATH)
        p.set_defaults(func=fn)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


__all__ = [
    "DEFAULT_CONTRACT_V7_PATH",
    "DEFAULT_MULTIDAY_LEDGER_OUT_PATH",
    "DEFAULT_SCENARIO_V7_PATH",
    "DEFAULT_STORM_SEQUENCE_PATH",
    "GENERATED_BY_MULTIDAY_DEFAULT",
    "HURRICANE_DELIVERY_DELAY_PERTURBATIONS_DAYS",
    "HURRICANE_SQUALL_DAY2_OUTAGE_SOLAR_MULTIPLIER",
    "INVENTORY_SIM_DAYS",
    "MULTIDAY_LEDGER_SCHEMA",
    "MULTIDAY_PACK_CAPACITIES_KWH",
    "PINNED_CONTRACT_V7_BYTES",
    "PINNED_CONTRACT_V7_SHA256",
    "PINNED_SCENARIO_V7_BYTES",
    "PINNED_SCENARIO_V7_ID",
    "PINNED_SCENARIO_V7_SHA256",
    "PINNED_STORM_SEQUENCE_BYTES",
    "PINNED_STORM_SEQUENCE_SHA256",
    "PINNED_STORM_V6_BYTES",
    "PINNED_STORM_V6_SHA256",
    "build_multiday_storm_and_inventory",
    "emit_multiday_storm_and_inventory",
    "validate_multiday_storm_and_inventory",
]


if __name__ == "__main__":
    raise SystemExit(main())
