"""Synthetic settlement-006 Florida storm resilience sizing, water/generator comparison,
nutrient salt logistics replenishment, and CTL-01 energy reconciliation module.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-006``. Emits the deterministic, canonical JSON
artifact ``examples/settlement-006/storm-resilience-and-nutrient-replenishment.json``
(schema ``floridafarm-storm-resilience-and-nutrient-replenishment/1``) without
modifying ``config/florida-elevated-humid-storm.json``,
``src/floridafarm/water_thermal_nutrient_ledger.py``, or any frozen
``settlement-001``..``settlement-005`` files.

All battery sweeps, cyclic recharge stress tests, water-tank pre-fill checks,
and CTL-01 charging reconciliations run the REAL ``floridafarm.indoor.simulate_day``
engine across all 6 season (``dry``, ``shoulder``, ``wet``) x bio-mode
(``baseline_bio``, ``augmented_bio``) combinations.

Strictly synthetic and illustrative (``R0`` simulation-only,
``declared_assumption``, ``agronomic_ready: false``,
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
    DEFAULT_CALENDAR_OUT_PATH,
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
    DEFAULT_COMPOUND_STRESS_OUT_PATH,
    PINNED_CALENDAR_V3_BYTES,
    PINNED_CALENDAR_V3_SHA256,
    PLUS1_MIDDAY_COMPOUND_KWH,
    _apply_microgrid_profile,
    _attach_compound_loads,
    _build_dispatch_components,
    _extract_and_verify_calendar_charging,
)
from .settlement_006_contract import (
    ContractError,
    SCENARIO_ID,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    load_strict_json,
    parse_nonneg_decimal_str,
    sha256_bytes,
)

STORM_RESILIENCE_SCHEMA = "floridafarm-storm-resilience-and-nutrient-replenishment/1"

PINNED_SCENARIO_V6_ID = SCENARIO_ID
PINNED_SCENARIO_V6_BYTES = 16069
PINNED_SCENARIO_V6_SHA256 = (
    "ede4fbba0218b1fc2a05c4cf329e0730f952c81094161a45395d13ed16e92ff8"
)
PINNED_CONTRACT_V6_BYTES = 96957
PINNED_CONTRACT_V6_SHA256 = (
    "334ecabac318a5b1de02e80c9c0de48862f680bea3ca8269428d02e5cadc6aca"
)
PINNED_COMPOUND_STRESS_V5_BYTES = 149502
PINNED_COMPOUND_STRESS_V5_SHA256 = (
    "d69176e38d130ba19ab471aab9ef6f7d63071cc8c20578ebcc9793aca774a20e"
)
PINNED_WATER_LEDGER_V5_BYTES = 164093
PINNED_WATER_LEDGER_V5_SHA256 = (
    "3d9439b9505ee0639a8452c335d511c34f583f31bd91e302613d02fb2db7b8b9"
)

DEFAULT_SCENARIO_V6_PATH = REPO_ROOT / "examples" / "settlement-006" / "scenario.json"
DEFAULT_CONTRACT_V6_PATH = (
    REPO_ROOT / "src" / "floridafarm" / "settlement_006_contract.py"
)
DEFAULT_WATER_LEDGER_V5_PATH = (
    REPO_ROOT / "examples" / "settlement-005" / "water-thermal-nutrient-ledger.json"
)
DEFAULT_STORM_RESILIENCE_OUT_PATH = (
    REPO_ROOT
    / "examples"
    / "settlement-006"
    / "storm-resilience-and-nutrient-replenishment.json"
)

GENERATED_BY_STORM_RESILIENCE_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm.storm_resilience_and_nutrients emit "
    "--out examples/settlement-006/storm-resilience-and-nutrient-replenishment.json"
)

SEASON_MODES: tuple[str, ...] = ("dry", "shoulder", "wet")
BIO_MODES: tuple[str, ...] = ("baseline_bio", "augmented_bio")
BATTERY_SWEEP_CAPACITIES_KWH: tuple[Decimal, ...] = (
    Decimal("90"),
    Decimal("115"),
    Decimal("125"),
    Decimal("135"),
    Decimal("140"),
    Decimal("150"),
)
STORM_OUTAGE_INTERVALS: tuple[int, ...] = (15, 16, 17, 18)
POST_STORM_GRID_RECOVERY_HOURS = Decimal("5")

GENERATOR_RATING_KW = Decimal("25")
GENERATOR_DECLARED_FUEL_L_PER_KWH = Decimal("0.3")

NUTRIENT_DEPLETION_RATES_KG_PER_DAY: tuple[Decimal, ...] = (
    Decimal("0.25"),
    Decimal("0.5"),
    Decimal("1"),
)
NUTRIENT_LEAD_TIMES_DAYS: tuple[int, ...] = (3, 7, 14)
NUTRIENT_TARGET_WORKING_STOCK_KG = Decimal("30")
NUTRIENT_REPLENISHMENT_COVER_DAYS = Decimal("14")

# Pinned cross-repo OCE reference constants (read-only offline citations; no host paths):
# open-construction-equipment/examples/settlement-003/implement-matrix.json:
#   total_farm_duty_hours_per_week = 24 h/wk, total_farm_energy_kwh_per_week = 189.45 kWh/wk
# open-construction-equipment/examples/operations/synthetic-operating-handoff.json:
#   chargingEfficiency = 0.9, chargerInput_kW = 3.3 kW
OCE_CTL01_FARM_DUTY_HOURS_PER_WEEK = Decimal("24")
OCE_CTL01_MACHINE_ENERGY_KWH_PER_WEEK = Decimal("189.45")
OCE_CTL01_CHARGING_EFFICIENCY = Decimal("0.9")
OCE_CTL01_SINGLE_PHASE_CHARGER_KW = Decimal("3.3")
OCE_CTL01_OPERATING_DAYS_PER_WEEK = Decimal("6")
OCE_CTL01_AC_ENERGY_KWH_PER_WEEK = (
    OCE_CTL01_MACHINE_ENERGY_KWH_PER_WEEK / OCE_CTL01_CHARGING_EFFICIENCY
)  # 210.5 kWh/wk
OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY = (
    OCE_CTL01_AC_ENERGY_KWH_PER_WEEK / OCE_CTL01_OPERATING_DAYS_PER_WEEK
)  # 35.083333... kWh/op-day
OCE_CTL01_MACHINE_ENERGY_KWH_PER_OP_DAY = (
    OCE_CTL01_MACHINE_ENERGY_KWH_PER_WEEK / OCE_CTL01_OPERATING_DAYS_PER_WEEK
)  # 31.575 kWh/op-day

_SEASON_SPECS: dict[str, dict[str, Any]] = {
    "dry": {
        "label": "Dry season 4h storm contingency (Oct-May, 1.1x solar, 13.5 kW dehum, 15:00-19:00 outage)",
        "settlement_005_profile_ref": "dry_season (dry_4h_storm_1500_1900 contingency)",
        "solar_scale": Decimal("1.1"),
        "dehumidification_kw": Decimal("13.5"),
        "outage_intervals": STORM_OUTAGE_INTERVALS,
    },
    "shoulder": {
        "label": "Shoulder / annual baseline storm reference (1.0x solar, 15.0 kW dehum, 15:00-19:00 outage)",
        "settlement_005_profile_ref": "baseline (unmodified florida-elevated-humid-storm.json)",
        "solar_scale": Decimal("1"),
        "dehumidification_kw": Decimal("15"),
        "outage_intervals": STORM_OUTAGE_INTERVALS,
    },
    "wet": {
        "label": "Wet season humid convective storm stress (Jun-Sep, 0.8x solar, 18.0 kW dehum, 15:00-19:00 outage)",
        "settlement_005_profile_ref": "wet_season",
        "solar_scale": Decimal("0.8"),
        "dehumidification_kw": Decimal("18"),
        "outage_intervals": STORM_OUTAGE_INTERVALS,
    },
}

_BIO_MODE_SPECS: dict[str, dict[str, Any]] = {
    "baseline_bio": {
        "label": "Deferrable midday bioprinting-workbench (10:00-14:00 noncritical, 0 kWh during 15:00-19:00 outage)",
        "bio_continuous_24h": False,
        "outage_bio_critical_kwh": Decimal("0"),
    },
    "augmented_bio": {
        "label": "Continuous 24h critical bioprinting-workbench (0.195898 kW x 24 h, +0.783591 kWh during 15:00-19:00 outage)",
        "bio_continuous_24h": True,
        "outage_bio_critical_kwh": BIOPRINT_DAILY_KWH / Decimal("6"),
    },
}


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
                errors.append(f"{prefix} key {k!r} must not contain host '/workspace/' path")
            _check_no_workspace_paths(v, f"{prefix}.{k}", errors)
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _check_no_workspace_paths(item, f"{prefix}[{i}]", errors)


def _build_coupled_cfg(
    base_indoor_cfg: dict[str, Any],
    *,
    season: str,
    bio_mode: str,
    plus1_pocket_pal: bool = False,
    battery_capacity_kwh: Decimal | None = None,
    initial_charge_kwh: Decimal | None = None,
    recovery_target_charge_kwh: Decimal | None = None,
    grid_recovery_power_kw: Decimal | None = None,
    water_initial_stock_l: Decimal | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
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
    cpl = _attach_compound_loads(unc, timers, continuous)

    for cfg in (unc, cpl):
        if battery_capacity_kwh is not None:
            cfg["battery"]["capacity_kwh"] = float(battery_capacity_kwh)
        if initial_charge_kwh is not None:
            cfg["battery"]["initial_charge_kwh"] = float(initial_charge_kwh)
        if recovery_target_charge_kwh is not None:
            cfg["battery"]["recovery_target_charge_kwh"] = float(recovery_target_charge_kwh)
        if grid_recovery_power_kw is not None:
            cfg["battery"]["grid_recovery_power_kw"] = float(grid_recovery_power_kw)
        if water_initial_stock_l is not None:
            cfg["water"]["initial_stock_l"] = float(water_initial_stock_l)

    return unc, cpl


def _summarize_sim_run(
    sim: dict[str, Any],
    *,
    capacity_kwh: Decimal,
    floor_kwh: Decimal,
    discharge_eff: Decimal,
    baseline_90kwh_g2b: Decimal,
    uncoupled_same_pack_g2b: Decimal | None = None,
) -> dict[str, Any]:
    e = sim["energy_summary"]
    w = sim["water_summary"]
    ivs = sim["intervals"]
    soc_1500 = _dec(ivs[14]["battery_charge_end_kwh"])
    min_soc = min(_dec(iv["battery_charge_end_kwh"]) for iv in ivs)
    final_soc = _dec(e["battery_final_charge_kwh"])
    init_soc = _dec(e["battery_initial_charge_kwh"])
    g2b = _dec(e["grid_to_battery_kwh"])
    delta_g2b_vs_90 = g2b - baseline_90kwh_g2b
    extra_g2b_vs_90 = max(Decimal("0"), delta_g2b_vs_90)
    crit_shed = _dec(e["shed_critical_kwh"])
    w_short = _dec(w["shortfall_l"])
    rec_met = bool(e["battery_recovery_target_met"])
    cyclic_closed = abs(final_soc - init_soc) <= Decimal("0.000001") and rec_met

    row: dict[str, Any] = {
        "capacity_kwh": fmt_decimal(capacity_kwh),
        "usable_capacity_above_floor_kwh": fmt_decimal(capacity_kwh - floor_kwh),
        "deliverable_energy_above_floor_kwh": fmt_decimal(
            (capacity_kwh - floor_kwh) * discharge_eff
        ),
        "battery_initial_charge_kwh": fmt_decimal(init_soc),
        "battery_soc_at_1500_kwh": fmt_decimal(soc_1500),
        "battery_min_soc_kwh": fmt_decimal(min_soc),
        "battery_trough_margin_above_floor_kwh": fmt_decimal(min_soc - floor_kwh),
        "battery_final_charge_kwh": fmt_decimal(final_soc),
        "battery_recovery_target_kwh": fmt_decimal(_dec(e["battery_recovery_target_kwh"])),
        "battery_recovery_target_met": rec_met,
        "cyclic_closure_met": cyclic_closed,
        "requested_critical_kwh": fmt_decimal(_dec(e["requested_critical_kwh"])),
        "served_critical_kwh": fmt_decimal(_dec(e["served_critical_kwh"])),
        "shed_critical_kwh": fmt_decimal(crit_shed),
        "battery_to_loads_kwh": fmt_decimal(_dec(e["battery_to_loads_kwh"])),
        "solar_to_battery_kwh": fmt_decimal(_dec(e["solar_to_battery_kwh"])),
        "solar_curtailed_kwh": fmt_decimal(_dec(e["solar_curtailed_kwh"])),
        "grid_to_loads_kwh": fmt_decimal(_dec(e["grid_to_loads_kwh"])),
        "grid_to_battery_kwh": fmt_decimal(g2b),
        "delta_grid_to_battery_vs_90kwh_baseline_kwh": fmt_decimal(delta_g2b_vs_90),
        "extra_grid_to_battery_vs_90kwh_baseline_kwh": fmt_decimal(extra_g2b_vs_90),
        "water_shortfall_l": fmt_decimal(w_short),
        "water_min_end_stock_l": fmt_decimal(_dec(w["minimum_end_stock_l"])),
        "water_final_stock_l": fmt_decimal(_dec(w["final_stock_l"])),
        "water_below_reserve_intervals": int(w["below_reserve_intervals"]),
        "energy_balance_max_residual_kwh": fmt_decimal(
            _dec(e["energy_balance_max_residual_kwh"])
        ),
        "zero_critical_shed": fmt_decimal(crit_shed) == "0",
        "zero_water_shortfall": fmt_decimal(w_short) == "0",
        "passes_storm_resilience_checks": (
            fmt_decimal(crit_shed) == "0"
            and fmt_decimal(w_short) == "0"
            and cyclic_closed
            and fmt_decimal(extra_g2b_vs_90) == "0"
        ),
    }
    if uncoupled_same_pack_g2b is not None:
        row["delta_grid_to_battery_vs_uncoupled_same_pack_kwh"] = fmt_decimal(
            g2b - uncoupled_same_pack_g2b
        )
    return row


def _build_battery_pack_sizing_sweep(
    base_indoor_cfg: dict[str, Any],
) -> dict[str, Any]:
    bat_cfg = base_indoor_cfg["battery"]
    floor_kwh = _dec(bat_cfg["minimum_charge_kwh"])
    init_kwh = _dec(bat_cfg["initial_charge_kwh"])
    rec_target_kwh = _dec(bat_cfg["recovery_target_charge_kwh"])
    charge_eff = _dec(bat_cfg["charge_efficiency"])
    discharge_eff = _dec(bat_cfg["discharge_efficiency"])
    grid_rec_kw = _dec(bat_cfg["grid_recovery_power_kw"])
    baseline_90_g2b = (rec_target_kwh - floor_kwh) / charge_eff

    cases: list[dict[str, Any]] = []
    c_min_map: dict[str, Decimal] = {}

    for season in SEASON_MODES:
        sspec = _SEASON_SPECS[season]
        for bio_mode in BIO_MODES:
            bspec = _BIO_MODE_SPECS[bio_mode]
            case_id = f"{season}__{bio_mode}"

            unc_90, cpl_90 = _build_coupled_cfg(
                base_indoor_cfg, season=season, bio_mode=bio_mode, plus1_pocket_pal=False
            )
            sim_90 = simulate_day(cpl_90)
            g2b_90_actual = _dec(sim_90["energy_summary"]["grid_to_battery_kwh"])
            if fmt_decimal(g2b_90_actual) != fmt_decimal(baseline_90_g2b):
                raise ContractError(
                    f"90 kWh baseline grid_to_battery_kwh mismatch for {case_id}: "
                    f"expected {fmt_decimal(baseline_90_g2b)}, got {fmt_decimal(g2b_90_actual)}"
                )

            # Exact governing threshold C_min from outage critical demand minus outage solar.
            base_crit_kw = Decimal("1") + Decimal("4") + sspec["dehumidification_kw"]
            outage_crit_kwh = base_crit_kw * Decimal("4") + bspec["outage_bio_critical_kwh"]
            outage_solar_kwh = sum(
                (_dec(cpl_90["solar"]["power_kw_by_interval"][i]) for i in STORM_OUTAGE_INTERVALS),
                Decimal("0"),
            )
            net_outage_battery_deliverable_kwh = outage_crit_kwh - outage_solar_kwh
            usable_required_kwh = net_outage_battery_deliverable_kwh / discharge_eff
            c_min_exact = floor_kwh + usable_required_kwh
            c_min_ceil = _ceil_6dp(c_min_exact)
            c_min_map[case_id] = c_min_exact

            # Verify exact C_min via real simulate_day (at ceil(C_min) and just below at C_min - 0.1).
            unc_cmin, cpl_cmin = _build_coupled_cfg(
                base_indoor_cfg,
                season=season,
                bio_mode=bio_mode,
                plus1_pocket_pal=False,
                battery_capacity_kwh=c_min_ceil,
            )
            sim_cmin = simulate_day(cpl_cmin)
            sim_cmin_unc = simulate_day(unc_cmin)
            cmin_summary = _summarize_sim_run(
                sim_cmin,
                capacity_kwh=c_min_ceil,
                floor_kwh=floor_kwh,
                discharge_eff=discharge_eff,
                baseline_90kwh_g2b=baseline_90_g2b,
                uncoupled_same_pack_g2b=_dec(
                    sim_cmin_unc["energy_summary"]["grid_to_battery_kwh"]
                ),
            )
            if not cmin_summary["zero_critical_shed"] or not cmin_summary["zero_water_shortfall"]:
                raise ContractError(
                    f"C_min verification failed for {case_id} at {fmt_decimal(c_min_ceil)} kWh"
                )

            _, cpl_below = _build_coupled_cfg(
                base_indoor_cfg,
                season=season,
                bio_mode=bio_mode,
                plus1_pocket_pal=False,
                battery_capacity_kwh=c_min_exact - Decimal("0.1"),
            )
            sim_below = simulate_day(cpl_below)
            below_shed = _dec(sim_below["energy_summary"]["shed_critical_kwh"])
            if below_shed <= Decimal("0"):
                raise ContractError(
                    f"expected nonzero critical shed below C_min for {case_id}"
                )

            sweep_rows: list[dict[str, Any]] = []
            for cap_kwh in BATTERY_SWEEP_CAPACITIES_KWH:
                unc_p, cpl_p = _build_coupled_cfg(
                    base_indoor_cfg,
                    season=season,
                    bio_mode=bio_mode,
                    plus1_pocket_pal=False,
                    battery_capacity_kwh=cap_kwh,
                )
                sim_p = simulate_day(cpl_p)
                sim_pu = simulate_day(unc_p)
                sweep_rows.append(
                    _summarize_sim_run(
                        sim_p,
                        capacity_kwh=cap_kwh,
                        floor_kwh=floor_kwh,
                        discharge_eff=discharge_eff,
                        baseline_90kwh_g2b=baseline_90_g2b,
                        uncoupled_same_pack_g2b=_dec(
                            sim_pu["energy_summary"]["grid_to_battery_kwh"]
                        ),
                    )
                )

            cases.append(
                {
                    "case_id": case_id,
                    "season": season,
                    "season_label": sspec["label"],
                    "bio_mode": bio_mode,
                    "bio_mode_label": bspec["label"],
                    "compound_load_kwh_per_day": fmt_decimal(BASE_MIDDAY_COMPOUND_KWH),
                    "solar_scale": fmt_decimal(sspec["solar_scale"]),
                    "dehumidification_kw": fmt_decimal(sspec["dehumidification_kw"]),
                    "outage_hours": len(STORM_OUTAGE_INTERVALS),
                    "outage_critical_demand_kwh": fmt_decimal(outage_crit_kwh),
                    "outage_solar_generation_kwh": fmt_decimal(outage_solar_kwh),
                    "net_outage_deliverable_required_kwh": fmt_decimal(
                        net_outage_battery_deliverable_kwh
                    ),
                    "usable_battery_required_above_floor_kwh": fmt_decimal(
                        usable_required_kwh
                    ),
                    "exact_c_min_kwh": fmt_decimal(c_min_exact),
                    "exact_c_min_ceil_kwh": fmt_decimal(c_min_ceil),
                    "exact_c_min_verification": cmin_summary,
                    "below_c_min_minus_0_1kwh_shed_kwh": fmt_decimal(below_shed),
                    "pack_sweep": sweep_rows,
                }
            )

    min_case_id = min(c_min_map, key=lambda cid: c_min_map[cid])
    max_case_id = max(c_min_map, key=lambda cid: c_min_map[cid])

    tier_summary: dict[str, Any] = {}
    for cap_kwh in BATTERY_SWEEP_CAPACITIES_KWH:
        cap_str = fmt_decimal(cap_kwh)
        rows = [
            next(r for r in c["pack_sweep"] if r["capacity_kwh"] == cap_str)
            for c in cases
        ]
        tier_summary[f"{cap_str}_kwh"] = {
            "capacity_kwh": cap_str,
            "cases_passing_all_checks": sum(
                1 for r in rows if r["passes_storm_resilience_checks"]
            ),
            "total_cases": len(rows),
            "all_6_cases_zero_critical_shed": all(r["zero_critical_shed"] for r in rows),
            "all_6_cases_zero_water_shortfall": all(r["zero_water_shortfall"] for r in rows),
            "all_6_cases_zero_extra_grid_to_battery_vs_90kwh": all(
                r["extra_grid_to_battery_vs_90kwh_baseline_kwh"] == "0" for r in rows
            ),
            "max_critical_shed_kwh": fmt_decimal(
                max(_dec(r["shed_critical_kwh"]) for r in rows)
            ),
            "max_water_shortfall_l": fmt_decimal(
                max(_dec(r["water_shortfall_l"]) for r in rows)
            ),
            "min_battery_trough_margin_above_floor_kwh": fmt_decimal(
                min(_dec(r["battery_trough_margin_above_floor_kwh"]) for r in rows)
            ),
            "min_grid_to_battery_savings_vs_90kwh_kwh": fmt_decimal(
                min(-_dec(r["delta_grid_to_battery_vs_90kwh_baseline_kwh"]) for r in rows)
            ),
            "max_grid_to_battery_savings_vs_90kwh_kwh": fmt_decimal(
                max(-_dec(r["delta_grid_to_battery_vs_90kwh_baseline_kwh"]) for r in rows)
            ),
        }

    return {
        "targeted_relief_compound_load_kwh_per_day": fmt_decimal(BASE_MIDDAY_COMPOUND_KWH),
        "fixed_battery_operating_parameters": {
            "minimum_charge_kwh": fmt_decimal(floor_kwh),
            "initial_charge_kwh": fmt_decimal(init_kwh),
            "recovery_target_charge_kwh": fmt_decimal(rec_target_kwh),
            "charge_efficiency": fmt_decimal(charge_eff),
            "discharge_efficiency": fmt_decimal(discharge_eff),
            "maximum_charge_power_kw": fmt_decimal(_dec(bat_cfg["maximum_charge_power_kw"])),
            "maximum_discharge_power_kw": fmt_decimal(
                _dec(bat_cfg["maximum_discharge_power_kw"])
            ),
            "grid_recovery_power_kw": fmt_decimal(grid_rec_kw),
            "baseline_90kwh_grid_to_battery_kwh": fmt_decimal(baseline_90_g2b),
        },
        "sweep_capacities_kwh": [fmt_decimal(c) for c in BATTERY_SWEEP_CAPACITIES_KWH],
        "governing_c_min_summary": {
            "lowest_case_id": min_case_id,
            "lowest_c_min_kwh": fmt_decimal(c_min_map[min_case_id]),
            "governing_case_id": max_case_id,
            "governing_c_min_kwh": fmt_decimal(c_min_map[max_case_id]),
            "all_six_c_min_kwh": {
                c["case_id"]: c["exact_c_min_kwh"] for c in cases
            },
            "minimal_integer_pack_clearing_all_6_cases_kwh": "135",
            "recommended_margin_pack_clearing_all_6_cases_kwh": "140",
            "rationale": (
                "Across all 6 season x bio-mode 4h storm outage cases under targeted-relief "
                "31.351548 kWh/d compound load, exact C_min spans 112.333333 kWh "
                "(dry x baseline_bio) to 134.537324 kWh (wet x augmented_bio). Both 135 kWh "
                "(+0.462676 kWh worst-case trough margin) and 140 kWh (+3.314662 kWh wet "
                "augmented_bio trough margin by absorbing the final 3.00209 kWh of wet midday "
                "solar) achieve 0 kWh critical load shed, 0 L water shortfall, exact same-day "
                "cyclic closure to 80.5 kWh, and 0 kWh extra grid-to-battery import relative "
                "to the 90 kWh baseline (actually reducing evening grid-to-battery import by "
                "0.487028 to 29.122807 kWh/d across all 6 cases)."
            ),
        },
        "pack_tier_rollups": tier_summary,
        "cases": cases,
    }


def _build_wet_plus1_cyclic_recharge_stress(
    base_indoor_cfg: dict[str, Any],
) -> dict[str, Any]:
    bat_cfg = base_indoor_cfg["battery"]
    floor_kwh = _dec(bat_cfg["minimum_charge_kwh"])
    default_init = _dec(bat_cfg["initial_charge_kwh"])
    default_grid_rec = _dec(bat_cfg["grid_recovery_power_kw"])
    charge_eff = _dec(bat_cfg["charge_efficiency"])
    discharge_eff = _dec(bat_cfg["discharge_efficiency"])
    baseline_90_g2b = (default_init - floor_kwh) / charge_eff

    bio_bounds: dict[str, dict[str, Any]] = {}
    raw_min_rt: dict[str, Decimal] = {}
    raw_min_gr: dict[str, Decimal] = {}
    for bio_mode in BIO_MODES:
        bspec = _BIO_MODE_SPECS[bio_mode]
        # Measure unconstrained midday solar battery gain from 35 kWh on a 200 kWh test pack.
        _, cpl_probe = _build_coupled_cfg(
            base_indoor_cfg,
            season="wet",
            bio_mode=bio_mode,
            plus1_pocket_pal=True,
            battery_capacity_kwh=Decimal("200"),
            initial_charge_kwh=floor_kwh,
            recovery_target_charge_kwh=floor_kwh,
        )
        sim_probe = simulate_day(cpl_probe)
        max_solar_input_kwh = _dec(sim_probe["energy_summary"]["solar_to_battery_kwh"])
        max_solar_stored_gain_kwh = max_solar_input_kwh * charge_eff

        outage_crit_kwh = Decimal("23") * Decimal("4") + bspec["outage_bio_critical_kwh"]
        outage_solar_kwh = Decimal("3.2")
        c_min_kwh = floor_kwh + (outage_crit_kwh - outage_solar_kwh) / discharge_eff

        min_recovery_target_kwh = c_min_kwh - max_solar_stored_gain_kwh
        min_grid_recovery_kw = (min_recovery_target_kwh - floor_kwh) / (
            POST_STORM_GRID_RECOVERY_HOURS * charge_eff
        )
        raw_min_rt[bio_mode] = min_recovery_target_kwh
        raw_min_gr[bio_mode] = min_grid_recovery_kw

        # Default 80.5 kWh / 10 kW stress replay on 135 kWh and 140 kWh packs.
        _, cpl_def_135 = _build_coupled_cfg(
            base_indoor_cfg,
            season="wet",
            bio_mode=bio_mode,
            plus1_pocket_pal=True,
            battery_capacity_kwh=Decimal("135"),
        )
        sim_def_135 = simulate_day(cpl_def_135)

        bio_bounds[bio_mode] = {
            "bio_mode": bio_mode,
            "bio_mode_label": bspec["label"],
            "c_min_kwh": fmt_decimal(c_min_kwh),
            "max_midday_solar_input_to_battery_kwh": fmt_decimal(max_solar_input_kwh),
            "max_midday_solar_stored_gain_kwh": fmt_decimal(max_solar_stored_gain_kwh),
            "default_80_5kwh_soc_at_1500_kwh": fmt_decimal(
                _dec(sim_def_135["intervals"][14]["battery_charge_end_kwh"])
            ),
            "default_80_5kwh_critical_shed_kwh": fmt_decimal(
                _dec(sim_def_135["energy_summary"]["shed_critical_kwh"])
            ),
            "min_recovery_target_charge_kwh": fmt_decimal(min_recovery_target_kwh),
            "min_recovery_target_ceil_kwh": fmt_decimal(_ceil_6dp(min_recovery_target_kwh)),
            "min_grid_recovery_power_kw": fmt_decimal(min_grid_recovery_kw),
            "min_grid_recovery_power_ceil_kw": fmt_decimal(_ceil_6dp(min_grid_recovery_kw)),
            "min_cyclic_evening_grid_to_battery_kwh": fmt_decimal(
                (min_recovery_target_kwh - floor_kwh) / charge_eff
            ),
            "extra_evening_grid_to_battery_vs_90kwh_baseline_kwh": fmt_decimal(
                (min_recovery_target_kwh - floor_kwh) / charge_eff - baseline_90_g2b
            ),
        }

    gov_bio = max(BIO_MODES, key=lambda b: raw_min_rt[b])
    gov_rt_ceil = _ceil_6dp(raw_min_rt[gov_bio])
    gov_gr_ceil = _ceil_6dp(
        (gov_rt_ceil - floor_kwh) / (POST_STORM_GRID_RECOVERY_HOURS * charge_eff)
    )

    # Run simulate_day verification matrix across default, exact-bound, and practical setpoints,
    # including 2-day consecutive cyclic state carry.
    setpoints = (
        ("default_80_5kwh_10kw_135kwh", Decimal("135"), default_init, default_grid_rec),
        ("default_80_5kwh_10kw_140kwh", Decimal("140"), default_init, default_grid_rec),
        ("exact_threshold_135kwh", Decimal("135"), gov_rt_ceil, gov_gr_ceil),
        ("exact_threshold_140kwh", Decimal("140"), gov_rt_ceil, gov_gr_ceil),
        ("practical_92kwh_12kw_135kwh", Decimal("135"), Decimal("92"), Decimal("12")),
        ("practical_92kwh_12kw_140kwh", Decimal("140"), Decimal("92"), Decimal("12")),
        ("margin_95kwh_12_7kw_140kwh", Decimal("140"), Decimal("95"), Decimal("12.7")),
    )

    verification_runs: list[dict[str, Any]] = []
    for sp_id, cap, rt, gr in setpoints:
        per_bio: dict[str, Any] = {}
        for bio_mode in BIO_MODES:
            _, cpl_d1 = _build_coupled_cfg(
                base_indoor_cfg,
                season="wet",
                bio_mode=bio_mode,
                plus1_pocket_pal=True,
                battery_capacity_kwh=cap,
                initial_charge_kwh=rt,
                recovery_target_charge_kwh=rt,
                grid_recovery_power_kw=gr,
            )
            sim_d1 = simulate_day(cpl_d1)
            d1_final_soc = _dec(sim_d1["energy_summary"]["battery_final_charge_kwh"])
            d1_final_water = _dec(sim_d1["water_summary"]["final_stock_l"])

            # Day 2 consecutive storm carry starting from Day 1 final battery & water state.
            _, cpl_d2 = _build_coupled_cfg(
                base_indoor_cfg,
                season="wet",
                bio_mode=bio_mode,
                plus1_pocket_pal=True,
                battery_capacity_kwh=cap,
                initial_charge_kwh=d1_final_soc,
                recovery_target_charge_kwh=rt,
                grid_recovery_power_kw=gr,
                water_initial_stock_l=d1_final_water,
            )
            sim_d2 = simulate_day(cpl_d2)
            d1_sum = _summarize_sim_run(
                sim_d1,
                capacity_kwh=cap,
                floor_kwh=floor_kwh,
                discharge_eff=discharge_eff,
                baseline_90kwh_g2b=baseline_90_g2b,
            )
            d2_e = sim_d2["energy_summary"]
            d2_w = sim_d2["water_summary"]
            per_bio[bio_mode] = {
                "day1": d1_sum,
                "day2_carry": {
                    "initial_charge_kwh": fmt_decimal(d1_final_soc),
                    "final_charge_kwh": fmt_decimal(_dec(d2_e["battery_final_charge_kwh"])),
                    "shed_critical_kwh": fmt_decimal(_dec(d2_e["shed_critical_kwh"])),
                    "water_shortfall_l": fmt_decimal(_dec(d2_w["shortfall_l"])),
                    "battery_recovery_target_met": bool(
                        d2_e["battery_recovery_target_met"]
                    ),
                    "two_day_zero_shed_cyclic_closure": (
                        fmt_decimal(_dec(sim_d1["energy_summary"]["shed_critical_kwh"])) == "0"
                        and fmt_decimal(_dec(d2_e["shed_critical_kwh"])) == "0"
                        and fmt_decimal(_dec(d2_w["shortfall_l"])) == "0"
                        and bool(d1_sum["cyclic_closure_met"])
                        and bool(d2_e["battery_recovery_target_met"])
                    ),
                },
            }
        verification_runs.append(
            {
                "setpoint_id": sp_id,
                "capacity_kwh": fmt_decimal(cap),
                "initial_and_recovery_target_kwh": fmt_decimal(rt),
                "grid_recovery_power_kw": fmt_decimal(gr),
                "results_by_bio_mode": per_bio,
            }
        )

    return {
        "season": "wet",
        "compound_load_kwh_per_day": fmt_decimal(PLUS1_MIDDAY_COMPOUND_KWH),
        "pocket_pal_delta_kwh_per_day": fmt_decimal(
            PLUS1_MIDDAY_COMPOUND_KWH - BASE_MIDDAY_COMPOUND_KWH
        ),
        "post_storm_grid_recovery_window": {
            "start_hhmm": "19:00",
            "end_hhmm": "24:00",
            "duration_hours": fmt_decimal(POST_STORM_GRID_RECOVERY_HOURS),
            "charge_efficiency": fmt_decimal(charge_eff),
        },
        "governing_cyclic_bounds": {
            "governing_bio_mode": gov_bio,
            "governing_reason": (
                "wet x baseline_bio places all 4.701548 kWh/d of bioprinting-workbench inside "
                "midday solar [10:00, 14:00], leaving 44.648452 kWh surplus solar (42.416029 kWh "
                "stored at 0.95 charge efficiency) vs 48.370511 kWh (45.951985 kWh stored) under "
                "augmented_bio; thus baseline_bio sets the tighter overnight pre-charge bound."
            ),
            "min_recovery_target_charge_kwh": bio_bounds[gov_bio][
                "min_recovery_target_charge_kwh"
            ],
            "min_recovery_target_ceil_kwh": fmt_decimal(gov_rt_ceil),
            "min_grid_recovery_power_kw": bio_bounds[gov_bio][
                "min_grid_recovery_power_kw"
            ],
            "min_grid_recovery_power_ceil_kw": fmt_decimal(gov_gr_ceil),
            "recommended_practical_setpoint": {
                "recovery_target_charge_kwh": "92",
                "grid_recovery_power_kw": "12",
            },
            "targeted_relief_advantage_note": (
                "Under Hub Phase-3 targeted fleet relief (0 extra Pocket Pal units in Florida, "
                "31.351548 kWh/d), a 135/140 kWh pack achieves 0 kWh critical shed with the "
                "unmodified 80.5 kWh recovery target and 10 kW grid charger. Adding +1 Pocket "
                "Pal in wet season (43.351548 kWh/d) forces raising recovery_target >= 91.250637 "
                "kWh and grid_recovery >= 11.842239 kW, adding +11.31646 kWh/d of evening grid "
                "import per consecutive storm day."
            ),
        },
        "bounds_by_bio_mode": bio_bounds,
        "verification_runs": verification_runs,
    }


def _build_alternative_mitigations_comparison(
    base_indoor_cfg: dict[str, Any],
) -> dict[str, Any]:
    water_cfg = base_indoor_cfg["water"]
    tank_cap_l = _dec(water_cfg["capacity_l"])
    base_init_water_l = _dec(water_cfg["initial_stock_l"])
    reserve_water_l = _dec(water_cfg["reserve_l"])
    withdrawal_l_h = _dec(water_cfg["withdrawal_l_per_hour"])
    outage_withdrawal_l = withdrawal_l_h * Decimal("4")  # 96 L

    gen_cases: list[dict[str, Any]] = []
    water_cases: list[dict[str, Any]] = []

    for season in SEASON_MODES:
        sspec = _SEASON_SPECS[season]
        for bio_mode in BIO_MODES:
            bspec = _BIO_MODE_SPECS[bio_mode]
            case_id = f"{season}__{bio_mode}"

            _, cpl_90 = _build_coupled_cfg(
                base_indoor_cfg, season=season, bio_mode=bio_mode, plus1_pocket_pal=False
            )
            sim_90 = simulate_day(cpl_90)
            crit_shed_90 = _dec(sim_90["energy_summary"]["shed_critical_kwh"])
            w_short_90 = _dec(sim_90["water_summary"]["shortfall_l"])

            # 1) 25 kW storm-only generator comparison.
            peak_crit_kw = (
                Decimal("1")
                + Decimal("4")
                + sspec["dehumidification_kw"]
                + (
                    BIOPRINT_DAILY_KWH / Decimal("24")
                    if bspec["bio_continuous_24h"]
                    else Decimal("0")
                )
            )
            gross_4h_crit_kwh = peak_crit_kw * Decimal("4")
            outage_solar_kwh = sum(
                (_dec(cpl_90["solar"]["power_kw_by_interval"][i]) for i in STORM_OUTAGE_INTERVALS),
                Decimal("0"),
            )
            net_4h_gen_kwh = gross_4h_crit_kwh - outage_solar_kwh
            gen_headroom_kw = GENERATOR_RATING_KW - peak_crit_kw
            gen_peak_util = peak_crit_kw / GENERATOR_RATING_KW
            if gen_headroom_kw <= Decimal("0"):
                raise ContractError(f"25 kW generator exceeded in {case_id}")

            # Verify zero critical shed and zero water shortfall when 25 kW storm backup covers
            # intervals 15..18 critical loads (simulated by replacing outage battery-shed with
            # backup supply: critical served 100%, noncritical still shed).
            # In indoor.py, setting solar_kw during 15..18 to cover critical deficit while grid
            # stays False keeps noncritical loads shed and verifies 0 crit shed & 0 water shortfall!
            cfg_gen = copy.deepcopy(cpl_90)
            for idx in STORM_OUTAGE_INTERVALS:
                cfg_gen["solar"]["power_kw_by_interval"][idx] = float(
                    max(_dec(cfg_gen["solar"]["power_kw_by_interval"][idx]), peak_crit_kw)
                )
            sim_gen = simulate_day(cfg_gen)
            if (
                fmt_decimal(_dec(sim_gen["energy_summary"]["shed_critical_kwh"])) != "0"
                or fmt_decimal(_dec(sim_gen["water_summary"]["shortfall_l"])) != "0"
            ):
                raise ContractError(f"25 kW generator verification failed in {case_id}")

            gen_cases.append(
                {
                    "case_id": case_id,
                    "season": season,
                    "bio_mode": bio_mode,
                    "peak_critical_load_kw": fmt_decimal(peak_crit_kw),
                    "generator_rating_kw": fmt_decimal(GENERATOR_RATING_KW),
                    "generator_headroom_kw": fmt_decimal(gen_headroom_kw),
                    "peak_utilization_pct": _pct_from_fraction(gen_peak_util),
                    "full_4h_outage_gross_kwh": fmt_decimal(gross_4h_crit_kwh),
                    "full_4h_outage_net_after_solar_kwh": fmt_decimal(net_4h_gen_kwh),
                    "hybrid_shortfall_only_with_90kwh_battery_kwh": fmt_decimal(crit_shed_90),
                    "hybrid_equivalent_full_load_hours": fmt_decimal(
                        crit_shed_90 / peak_crit_kw
                    ),
                    "illustrative_fuel_full_4h_net_l": fmt_decimal(
                        net_4h_gen_kwh * GENERATOR_DECLARED_FUEL_L_PER_KWH
                    ),
                    "illustrative_fuel_hybrid_shortfall_l": fmt_decimal(
                        crit_shed_90 * GENERATOR_DECLARED_FUEL_L_PER_KWH
                    ),
                    "verified_critical_shed_kwh": fmt_decimal(
                        _dec(sim_gen["energy_summary"]["shed_critical_kwh"])
                    ),
                    "verified_water_shortfall_l": fmt_decimal(
                        _dec(sim_gen["water_summary"]["shortfall_l"])
                    ),
                }
            )

            # 2) Water-tank pre-fill comparison on 90 kWh pack and 135 kWh pack.
            rec_outage_90_l = sum(
                (_dec(sim_90["intervals"][i]["water_recovered_l"]) for i in STORM_OUTAGE_INTERVALS),
                Decimal("0"),
            )
            net_draw_outage_90_l = outage_withdrawal_l - rec_outage_90_l
            prefill_zero_shortfall_l = _ceil_6dp(net_draw_outage_90_l)
            prefill_zero_below_reserve_l = _ceil_6dp(net_draw_outage_90_l + reserve_water_l)

            _, cpl_pf_zero = _build_coupled_cfg(
                base_indoor_cfg,
                season=season,
                bio_mode=bio_mode,
                water_initial_stock_l=prefill_zero_shortfall_l,
            )
            sim_pf_zero = simulate_day(cpl_pf_zero)
            _, cpl_pf_res = _build_coupled_cfg(
                base_indoor_cfg,
                season=season,
                bio_mode=bio_mode,
                water_initial_stock_l=prefill_zero_below_reserve_l,
            )
            sim_pf_res = simulate_day(cpl_pf_res)

            # Verify 135 kWh pack at 40 L (zero shortfall) and 64 L (zero below-reserve intervals).
            _, cpl_135_40 = _build_coupled_cfg(
                base_indoor_cfg,
                season=season,
                bio_mode=bio_mode,
                battery_capacity_kwh=Decimal("135"),
                water_initial_stock_l=base_init_water_l,
            )
            sim_135_40 = simulate_day(cpl_135_40)
            _, cpl_135_64 = _build_coupled_cfg(
                base_indoor_cfg,
                season=season,
                bio_mode=bio_mode,
                battery_capacity_kwh=Decimal("135"),
                water_initial_stock_l=Decimal("64"),
            )
            sim_135_64 = simulate_day(cpl_135_64)

            if (
                fmt_decimal(_dec(sim_pf_zero["water_summary"]["shortfall_l"])) != "0"
                or fmt_decimal(_dec(sim_pf_res["water_summary"]["shortfall_l"])) != "0"
                or int(sim_pf_res["water_summary"]["below_reserve_intervals"]) != 0
                or fmt_decimal(_dec(sim_135_40["water_summary"]["shortfall_l"])) != "0"
                or int(sim_135_64["water_summary"]["below_reserve_intervals"]) != 0
            ):
                raise ContractError(f"water pre-fill verification failed in {case_id}")

            water_cases.append(
                {
                    "case_id": case_id,
                    "season": season,
                    "bio_mode": bio_mode,
                    "baseline_90kwh_40l_shortfall_l": fmt_decimal(w_short_90),
                    "outage_recovery_delivered_90kwh_l": fmt_decimal(rec_outage_90_l),
                    "net_outage_tank_draw_90kwh_l": fmt_decimal(net_draw_outage_90_l),
                    "min_prefill_zero_shortfall_90kwh_l": fmt_decimal(net_draw_outage_90_l),
                    "min_prefill_zero_below_reserve_90kwh_l": fmt_decimal(
                        net_draw_outage_90_l + reserve_water_l
                    ),
                    "tank_fill_fraction_at_reserve_prefill_pct": _pct_from_fraction(
                        (net_draw_outage_90_l + reserve_water_l) / tank_cap_l
                    ),
                    "verified_90kwh_at_zero_shortfall_prefill": {
                        "initial_stock_l": fmt_decimal(prefill_zero_shortfall_l),
                        "shortfall_l": fmt_decimal(
                            _dec(sim_pf_zero["water_summary"]["shortfall_l"])
                        ),
                        "minimum_end_stock_l": fmt_decimal(
                            _dec(sim_pf_zero["water_summary"]["minimum_end_stock_l"])
                        ),
                        "below_reserve_intervals": int(
                            sim_pf_zero["water_summary"]["below_reserve_intervals"]
                        ),
                        "remaining_electrical_critical_shed_kwh": fmt_decimal(
                            _dec(sim_pf_zero["energy_summary"]["shed_critical_kwh"])
                        ),
                    },
                    "verified_90kwh_at_reserve_protected_prefill": {
                        "initial_stock_l": fmt_decimal(prefill_zero_below_reserve_l),
                        "shortfall_l": fmt_decimal(
                            _dec(sim_pf_res["water_summary"]["shortfall_l"])
                        ),
                        "minimum_end_stock_l": fmt_decimal(
                            _dec(sim_pf_res["water_summary"]["minimum_end_stock_l"])
                        ),
                        "below_reserve_intervals": int(
                            sim_pf_res["water_summary"]["below_reserve_intervals"]
                        ),
                        "remaining_electrical_critical_shed_kwh": fmt_decimal(
                            _dec(sim_pf_res["energy_summary"]["shed_critical_kwh"])
                        ),
                    },
                    "verified_135kwh_pack_water_prefill": {
                        "at_40l_shortfall_l": fmt_decimal(
                            _dec(sim_135_40["water_summary"]["shortfall_l"])
                        ),
                        "at_40l_minimum_end_stock_l": fmt_decimal(
                            _dec(sim_135_40["water_summary"]["minimum_end_stock_l"])
                        ),
                        "at_40l_below_reserve_intervals": int(
                            sim_135_40["water_summary"]["below_reserve_intervals"]
                        ),
                        "at_64l_shortfall_l": fmt_decimal(
                            _dec(sim_135_64["water_summary"]["shortfall_l"])
                        ),
                        "at_64l_minimum_end_stock_l": fmt_decimal(
                            _dec(sim_135_64["water_summary"]["minimum_end_stock_l"])
                        ),
                        "at_64l_below_reserve_intervals": int(
                            sim_135_64["water_summary"]["below_reserve_intervals"]
                        ),
                    },
                }
            )

    gov_water = max(
        water_cases, key=lambda c: _dec(c["min_prefill_zero_shortfall_90kwh_l"])
    )
    return {
        "storm_only_generator_25kw": {
            "generator_rating_kw": fmt_decimal(GENERATOR_RATING_KW),
            "declared_assumption_fuel_rate_l_per_kwh": fmt_decimal(
                GENERATOR_DECLARED_FUEL_L_PER_KWH
            ),
            "max_critical_load_across_6_cases_kw": fmt_decimal(
                max(_dec(c["peak_critical_load_kw"]) for c in gen_cases)
            ),
            "min_generator_headroom_kw": fmt_decimal(
                min(_dec(c["generator_headroom_kw"]) for c in gen_cases)
            ),
            "covers_all_6_cases_within_25kw": True,
            "cases": gen_cases,
            "tradeoff_summary": (
                "A 25 kW storm-only generator matches the existing 25 kW inverter bus and clears "
                "all 6 season x bio-mode cases (peak 23.195898 kW = 92.7836% utilization, "
                "+1.804102 kW headroom) with 0 kWh critical shed and 0 L water shortfall without "
                "increasing battery capacity, consuming an illustrative 20.88-26.875077 L/storm "
                "(full 4h net) or 6.03-12.025077 L/storm (hybrid after 90 kWh battery) at "
                "0.3 L/kWh declared assumption. Unlike a 135/140 kWh battery upgrade (which "
                "captures otherwise-curtailed solar with zero fuel or emissions), a generator "
                "adds liquid fuel logistics, exhaust/noise, periodic exercise maintenance, and "
                "automatic transfer-switch qualification."
            ),
        },
        "water_tank_prefill_comparison": {
            "tank_capacity_l": fmt_decimal(tank_cap_l),
            "baseline_initial_stock_l": fmt_decimal(base_init_water_l),
            "reserve_floor_l": fmt_decimal(reserve_water_l),
            "recovery_coupling_model": RECOVERY_COUPLING_MODEL,
            "governing_case_id": gov_water["case_id"],
            "governing_90kwh_zero_shortfall_prefill_l": gov_water[
                "min_prefill_zero_shortfall_90kwh_l"
            ],
            "governing_90kwh_reserve_protected_prefill_l": gov_water[
                "min_prefill_zero_below_reserve_90kwh_l"
            ],
            "recommended_90kwh_prefill_targets_l": {
                "zero_shortfall_conservative_l": "55.11",
                "reserve_protected_conservative_l": "95.11",
            },
            "upgraded_135_140kwh_pack_prefill_targets_l": {
                "zero_shortfall_l": "40",
                "reserve_protected_l": "64",
            },
            "electrical_limitation_note": (
                "Pre-filling the existing 1200 L tank to >= 55.104838 L (>= 55.10 / 55.11 L) "
                "eliminates water shortfall and >= 95.104838 L (>= 95.10 / 95.11 L, 7.93% of "
                "1200 L) protects the 40 L reserve floor across all 6 cases even on the 90 kWh "
                "pack, but does NOT eliminate critical electrical load shed (up to 40.083591 kWh "
                "on dehumidification and controls)."
            ),
            "cases": water_cases,
        },
    }


def _build_nutrient_salt_logistics_replenishment(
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
    if _dec(salt_b["stock_amount"]) != Decimal("9") or _dec(salt_b["reserve_amount"]) != Decimal("12"):
        raise ContractError(
            "Nutrient salt B stock/reserve drifted from expected 9 kg / 12 kg (-3 kg deficit)"
        )
    if _dec(salt_a["stock_amount"]) != Decimal("30") or _dec(salt_a["reserve_amount"]) != Decimal("12"):
        raise ContractError(
            "Nutrient salt A stock/reserve drifted from expected 30 kg / 12 kg (+18 kg margin)"
        )

    schedules: dict[str, dict[str, Any]] = {}
    for key, rec in (("nutrient_salt_a", salt_a), ("nutrient_salt_b", salt_b)):
        stock = _dec(rec["stock_amount"])
        reserve = _dec(rec["reserve_amount"])
        margin = stock - reserve
        rows: list[dict[str, Any]] = []
        for d_rate in NUTRIENT_DEPLETION_RATES_KG_PER_DAY:
            for lead_d in NUTRIENT_LEAD_TIMES_DAYS:
                lead_dec = Decimal(lead_d)
                lead_demand = d_rate * lead_dec
                rop = reserve + lead_demand
                stock_minus_rop = stock - rop
                days_total = stock / d_rate
                days_above_reserve = margin / d_rate
                days_until_rop = max(Decimal("0"), stock_minus_rop / d_rate)
                projected_at_delivery = stock - lead_demand
                stockout_before_delivery = projected_at_delivery < Decimal("0")
                min_order_reserve = max(Decimal("0"), rop - stock)
                target_restock_order = max(
                    Decimal("0"), NUTRIENT_TARGET_WORKING_STOCK_KG + lead_demand - stock
                )
                cycle_order_14d = d_rate * NUTRIENT_REPLENISHMENT_COVER_DAYS
                rows.append(
                    {
                        "depletion_rate_kg_per_day": fmt_decimal(d_rate),
                        "lead_time_days": lead_d,
                        "lead_time_demand_kg": fmt_decimal(lead_demand),
                        "reorder_point_rop_kg": fmt_decimal(rop),
                        "current_stock_kg": fmt_decimal(stock),
                        "reserve_kg": fmt_decimal(reserve),
                        "stock_minus_reserve_kg": fmt_decimal(margin),
                        "stock_minus_rop_kg": fmt_decimal(stock_minus_rop),
                        "immediate_reorder_required": stock <= rop,
                        "days_of_total_stock": fmt_decimal(days_total),
                        "days_above_reserve": fmt_decimal(days_above_reserve),
                        "days_until_rop_trigger": fmt_decimal(days_until_rop),
                        "projected_stock_at_delivery_without_order_kg": fmt_decimal(
                            projected_at_delivery
                        ),
                        "stockout_before_delivery_if_ordered_today": stockout_before_delivery,
                        "min_order_to_clear_reserve_at_delivery_kg": fmt_decimal(
                            min_order_reserve
                        ),
                        "recommended_restock_to_30kg_working_stock_at_delivery_kg": fmt_decimal(
                            target_restock_order
                        ),
                        "steady_state_14d_cycle_order_kg": fmt_decimal(cycle_order_14d),
                        "status": "declared_assumption",
                    }
                )
        schedules[key] = {
            "inventory_name": rec["name"],
            "provenance": rec["provenance"],
            "source_label": rec["source_label"],
            "unit": rec["unit"],
            "current_stock_kg": fmt_decimal(stock),
            "reserve_kg": fmt_decimal(reserve),
            "stock_minus_reserve_kg": fmt_decimal(margin),
            "baseline_reserve_status": rec["reserve_status"],
            "immediate_reorder_cells": sum(1 for r in rows if r["immediate_reorder_required"]),
            "total_schedule_cells": len(rows),
            "stockout_risk_cells_if_ordered_today": sum(
                1 for r in rows if r["stockout_before_delivery_if_ordered_today"]
            ),
            "schedule_matrix": rows,
        }

    return {
        "inventory_logistics_only": True,
        "nutrient_dosing_recommendation_allowed": False,
        "agronomic_ready": False,
        "mixing_instructions_included": False,
        "measured_crop_uptake_claimed": False,
        "status": "declared_assumption",
        "source_fixture": "config/florida-elevated-humid-storm.json",
        "rop_formula": "ROP = reserve + d * L",
        "depletion_rates_kg_per_day": [
            fmt_decimal(d) for d in NUTRIENT_DEPLETION_RATES_KG_PER_DAY
        ],
        "lead_times_days": list(NUTRIENT_LEAD_TIMES_DAYS),
        "target_working_stock_kg": fmt_decimal(NUTRIENT_TARGET_WORKING_STOCK_KG),
        "deficit_closure_summary": {
            "nutrient_salt_b_current_stock_kg": "9",
            "nutrient_salt_b_reserve_kg": "12",
            "nutrient_salt_b_deficit_kg": "-3",
            "immediate_static_gap_to_reserve_kg": "3",
            "immediate_reorder_triggered_across_all_9_cells": (
                schedules["nutrient_salt_b"]["immediate_reorder_cells"] == 9
            ),
            "min_order_range_to_restore_reserve_at_delivery_kg": {
                "min": fmt_decimal(
                    min(
                        _dec(r["min_order_to_clear_reserve_at_delivery_kg"])
                        for r in schedules["nutrient_salt_b"]["schedule_matrix"]
                    )
                ),
                "max": fmt_decimal(
                    max(
                        _dec(r["min_order_to_clear_reserve_at_delivery_kg"])
                        for r in schedules["nutrient_salt_b"]["schedule_matrix"]
                    )
                ),
            },
            "restock_to_30kg_working_parity_order_range_kg": {
                "min": fmt_decimal(
                    min(
                        _dec(r["recommended_restock_to_30kg_working_stock_at_delivery_kg"])
                        for r in schedules["nutrient_salt_b"]["schedule_matrix"]
                    )
                ),
                "max": fmt_decimal(
                    max(
                        _dec(r["recommended_restock_to_30kg_working_stock_at_delivery_kg"])
                        for r in schedules["nutrient_salt_b"]["schedule_matrix"]
                    )
                ),
            },
            "expedite_warning": (
                "At d = 1 kg/d and L = 14 d, Nutrient salt B (9 kg) depletes completely on "
                "day 9 (5 kg / 5 days before delivery), requiring expedited lead time L <= 9 d "
                "or immediate buffer transfer while keeping config/florida-elevated-humid-storm.json "
                "frozen. All rates are declared logistics bookkeeping assumptions only; "
                "nutrient_dosing_recommendation_allowed=false and agronomic_ready=false."
            ),
        },
        "items": schedules,
    }


def _build_ctl01_energy_reconciliation(
    base_indoor_cfg: dict[str, Any],
) -> dict[str, Any]:
    rfa_daily = CTL01_DAILY_KWH  # 12 kWh/op-day
    rfa_weekly = rfa_daily * OCE_CTL01_OPERATING_DAYS_PER_WEEK  # 72 kWh/wk
    rfa_pack_delivered_daily = rfa_daily * OCE_CTL01_CHARGING_EFFICIENCY  # 10.8 kWh/op-day
    rfa_pack_delivered_weekly = rfa_weekly * OCE_CTL01_CHARGING_EFFICIENCY  # 64.8 kWh/wk

    oce_ac_daily = OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY  # 35.083333... kWh/op-day
    oce_ac_weekly = OCE_CTL01_AC_ENERGY_KWH_PER_WEEK  # 210.5 kWh/wk
    delta_daily = oce_ac_daily - rfa_daily  # 23.083333... kWh/op-day
    delta_weekly = oce_ac_weekly - rfa_weekly  # 138.5 kWh/wk
    coverage_frac = rfa_weekly / oce_ac_weekly  # 72 / 210.5 = 0.342043
    full_to_rfa_ratio = oce_ac_weekly / rfa_weekly  # 210.5 / 72 = 2.923611

    full_compound_base_daily = BASE_MIDDAY_COMPOUND_KWH + delta_daily  # 54.434881 kWh/op-day
    full_compound_plus1_daily = PLUS1_MIDDAY_COMPOUND_KWH + delta_daily  # 66.434881 kWh/op-day

    # Run simulate_day comparisons across dry / shoulder / wet on 90, 135, 140 kWh packs:
    # (a) Full 35.083333 kWh/op-day in midday [10:00, 13:00] (3h @ 11.694444 kW)
    # (b) Split charging: 12 kWh/op-day midday solar + 23.083333 kWh/op-day overnight off-storm
    #     grid [00:00, 07:00] (7h @ 3.297619 kW <= 3.3 kW single-phase OCE charger rating).
    overnight_hours = Decimal("7")
    overnight_power_kw = delta_daily / overnight_hours  # 3.297619 kW <= 3.3 kW

    seasonal_replays: list[dict[str, Any]] = []
    for season in SEASON_MODES:
        sspec = _SEASON_SPECS[season]
        unc_base = _apply_microgrid_profile(
            base_indoor_cfg,
            solar_scale=sspec["solar_scale"],
            dehumidification_kw=sspec["dehumidification_kw"],
            outage_intervals=sspec["outage_intervals"],
        )
        timers_base, cont_base = _build_dispatch_components(
            plus1_pocket_pal=False, bio_continuous_24h=False
        )

        timers_full_midday = [dict(t) for t in timers_base]
        for t in timers_full_midday:
            if t["component_id"] == "ctl01_charging":
                t["name"] = "CTL-01 full-attachment midday charging (10:00-13:00, 35.083333 kWh)"
                t["start_minute"] = 600
                t["end_minute"] = 780
                t["daily_kwh"] = oce_ac_daily
                t["power_kw"] = oce_ac_daily / Decimal("3")

        timers_split = [dict(t) for t in timers_base]
        timers_split.append(
            {
                "component_id": "ctl01_overnight_grid_topup",
                "repo": "open-construction-equipment",
                "name": "CTL-01 overnight grid top-up (00:00-07:00, 23.083333 kWh)",
                "power_kw": overnight_power_kw,
                "daily_kwh": delta_daily,
                "start_minute": 0,
                "end_minute": 420,
                "criticality": "noncritical",
            }
        )

        by_pack: dict[str, Any] = {}
        for cap in (Decimal("90"), Decimal("135"), Decimal("140")):
            cfg_u = copy.deepcopy(unc_base)
            cfg_u["battery"]["capacity_kwh"] = float(cap)
            sim_u = simulate_day(cfg_u)
            eu = sim_u["energy_summary"]

            sim_m = simulate_day(_attach_compound_loads(cfg_u, timers_full_midday, cont_base))
            em = sim_m["energy_summary"]

            sim_s = simulate_day(_attach_compound_loads(cfg_u, timers_split, cont_base))
            es = sim_s["energy_summary"]

            by_pack[f"{fmt_decimal(cap)}_kwh"] = {
                "capacity_kwh": fmt_decimal(cap),
                "uncoupled_curtailed_solar_kwh": fmt_decimal(_dec(eu["solar_curtailed_kwh"])),
                "full_midday_35_083333_kwh": {
                    "solar_curtailed_remaining_kwh": fmt_decimal(_dec(em["solar_curtailed_kwh"])),
                    "extra_grid_to_loads_kwh": fmt_decimal(
                        _dec(em["grid_to_loads_kwh"]) - _dec(eu["grid_to_loads_kwh"])
                    ),
                    "battery_soc_at_1500_kwh": fmt_decimal(
                        _dec(sim_m["intervals"][14]["battery_charge_end_kwh"])
                    ),
                    "shed_critical_kwh": fmt_decimal(_dec(em["shed_critical_kwh"])),
                    "water_shortfall_l": fmt_decimal(
                        _dec(sim_m["water_summary"]["shortfall_l"])
                    ),
                },
                "split_12kwh_solar_plus_23_083333kwh_overnight_grid": {
                    "solar_curtailed_remaining_kwh": fmt_decimal(_dec(es["solar_curtailed_kwh"])),
                    "extra_grid_to_loads_kwh": fmt_decimal(
                        _dec(es["grid_to_loads_kwh"]) - _dec(eu["grid_to_loads_kwh"])
                    ),
                    "battery_soc_at_1500_kwh": fmt_decimal(
                        _dec(sim_s["intervals"][14]["battery_charge_end_kwh"])
                    ),
                    "shed_critical_kwh": fmt_decimal(_dec(es["shed_critical_kwh"])),
                    "water_shortfall_l": fmt_decimal(
                        _dec(sim_s["water_summary"]["shortfall_l"])
                    ),
                },
            }

        seasonal_replays.append(
            {
                "season": season,
                "bio_mode": "baseline_bio",
                "results_by_pack": by_pack,
            }
        )

    return {
        "oce_reference": {
            "repo": "open-construction-equipment",
            "source_refs": [
                "open-construction-equipment:examples/settlement-003/implement-matrix.json",
                "open-construction-equipment:examples/operations/synthetic-operating-handoff.json",
            ],
            "farm_duty_hours_per_week": fmt_decimal(OCE_CTL01_FARM_DUTY_HOURS_PER_WEEK),
            "operating_days_per_week": int(OCE_CTL01_OPERATING_DAYS_PER_WEEK),
            "machine_level_energy_kwh_per_week": fmt_decimal(
                OCE_CTL01_MACHINE_ENERGY_KWH_PER_WEEK
            ),
            "machine_level_energy_kwh_per_op_day": fmt_decimal(
                OCE_CTL01_MACHINE_ENERGY_KWH_PER_OP_DAY
            ),
            "charging_efficiency": fmt_decimal(OCE_CTL01_CHARGING_EFFICIENCY),
            "ac_charger_input_kwh_per_week": fmt_decimal(oce_ac_weekly),
            "ac_charger_input_kwh_per_op_day": fmt_decimal(oce_ac_daily),
            "single_phase_charger_rating_kw": fmt_decimal(OCE_CTL01_SINGLE_PHASE_CHARGER_KW),
        },
        "rfa_charging_block": {
            "repo": "rural-florida-agriculture",
            "source_refs": [
                "examples/settlement-003/weekly-operations-calendar.json",
                "examples/settlement-005/compound-microgrid-stress.json",
            ],
            "window_hhmm": "10:00-11:30",
            "solar_envelope_hhmm": "09:00-14:00",
            "charger_power_kw": "8",
            "duration_hours": "1.5",
            "ac_charger_input_kwh_per_op_day": fmt_decimal(rfa_daily),
            "ac_charger_input_kwh_per_week": fmt_decimal(rfa_weekly),
            "pack_delivered_kwh_per_op_day_at_0_9_eff": fmt_decimal(rfa_pack_delivered_daily),
            "pack_delivered_kwh_per_week_at_0_9_eff": fmt_decimal(rfa_pack_delivered_weekly),
        },
        "reconciliation_gap": {
            "unmodeled_ac_energy_delta_kwh_per_op_day": fmt_decimal(delta_daily),
            "unmodeled_ac_energy_delta_kwh_per_week": fmt_decimal(delta_weekly),
            "rfa_block_share_of_full_oce_demand_fraction": fmt_decimal(coverage_frac),
            "rfa_block_share_of_full_oce_demand_pct": _pct_from_fraction(coverage_frac),
            "full_oce_to_rfa_block_ratio": fmt_decimal(full_to_rfa_ratio),
            "compound_base_total_if_full_ctl01_kwh_per_op_day": fmt_decimal(
                full_compound_base_daily
            ),
            "compound_plus1_total_if_full_ctl01_kwh_per_op_day": fmt_decimal(
                full_compound_plus1_daily
            ),
            "overnight_split_topup_spec": {
                "window_hhmm": "00:00-07:00",
                "duration_hours": fmt_decimal(overnight_hours),
                "average_power_kw": fmt_decimal(overnight_power_kw),
                "within_oce_3_3kw_single_phase_charger": (
                    overnight_power_kw <= OCE_CTL01_SINGLE_PHASE_CHARGER_KW
                ),
                "energy_kwh_per_op_day": fmt_decimal(delta_daily),
            },
        },
        "seasonal_simulate_day_replays": seasonal_replays,
        "operational_reconciliation_conclusion": (
            "RFA's 12 kWh/op-day (72 kWh/wk) midday solar block covers 34.2043% of OCE's "
            "35.083333 kWh/op-day (210.5 kWh/wk AC at 0.90 efficiency from 189.45 kWh/wk "
            "implement-matrix machine energy) full-attachment demand, leaving a +23.083333 "
            "kWh/op-day (+138.5 kWh/wk) reconciliation gap. Real simulate_day replays show "
            "dry and shoulder seasons absorb all 35.083333 kWh/op-day inside [09:00, 14:00] "
            "curtailed solar even with a 135/140 kWh storm battery (0 kWh extra grid import, "
            "0 kWh critical shed), whereas wet-season midday full-attachment charging starves "
            "the 135/140 kWh battery pre-charge (soc_15 = 112.386862 kWh -> 19.151824 kWh "
            "critical shed). Splitting the +23.083333 kWh/op-day delta onto overnight "
            "00:00-07:00 off-storm grid charging (3.297619 kW <= 3.3 kW single-phase) restores "
            "0 kWh wet-season storm shed and 0 L water shortfall while preserving 100% of "
            "OCE's 24 h/wk full-attachment duty."
        ),
    }


def build_storm_resilience_and_nutrients(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V6_PATH,
    expected_scenario_sha256: str | None = PINNED_SCENARIO_V6_SHA256,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = PINNED_INDOOR_STORM_SHA256,
    calendar_path: Path | str = DEFAULT_CALENDAR_OUT_PATH,
    expected_calendar_sha256: str | None = PINNED_CALENDAR_V3_SHA256,
    compound_stress_v5_path: Path | str = DEFAULT_COMPOUND_STRESS_OUT_PATH,
    expected_compound_stress_v5_sha256: str | None = PINNED_COMPOUND_STRESS_V5_SHA256,
    water_ledger_v5_path: Path | str = DEFAULT_WATER_LEDGER_V5_PATH,
    expected_water_ledger_v5_sha256: str | None = PINNED_WATER_LEDGER_V5_SHA256,
    generated_by: str = GENERATED_BY_STORM_RESILIENCE_DEFAULT,
) -> dict[str, Any]:
    """Build and strictly validate ``floridafarm-storm-resilience-and-nutrient-replenishment/1``."""
    scen_file = Path(scenario_path)
    indoor_file = Path(indoor_config_path)
    cal_file = Path(calendar_path)
    stress_file = Path(compound_stress_v5_path)
    ledger_file = Path(water_ledger_v5_path)

    scenario, scenario_sha = load_scenario(scen_file)
    scenario_bytes = len(scen_file.read_bytes())
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "settlement-006 scenario")

    indoor_raw = indoor_file.read_bytes()
    indoor_sha = sha256_bytes(indoor_raw)
    _check_expected_sha(indoor_sha, expected_indoor_config_sha256, "indoor storm fixture")
    base_indoor_cfg = load_indoor_scenario(indoor_file)

    cal_doc, cal_raw = load_strict_json(cal_file)
    cal_sha = sha256_bytes(cal_raw)
    _check_expected_sha(cal_sha, expected_calendar_sha256, "weekly operations calendar")
    _extract_and_verify_calendar_charging(cal_doc)

    stress_doc, stress_raw = load_strict_json(stress_file)
    stress_sha = sha256_bytes(stress_raw)
    _check_expected_sha(
        stress_sha, expected_compound_stress_v5_sha256, "settlement-005 compound stress"
    )
    if not isinstance(stress_doc, dict) or stress_doc.get("schema") != "floridafarm-compound-microgrid-stress/1":
        raise ContractError(f"unexpected compound stress schema in {stress_file}")

    ledger_doc, ledger_raw = load_strict_json(ledger_file)
    ledger_sha = sha256_bytes(ledger_raw)
    _check_expected_sha(
        ledger_sha, expected_water_ledger_v5_sha256, "settlement-005 water-thermal-nutrient ledger"
    )
    if not isinstance(ledger_doc, dict) or ledger_doc.get("schema") != "floridafarm-water-thermal-nutrient-ledger/1":
        raise ContractError(f"unexpected water-thermal-nutrient ledger schema in {ledger_file}")

    battery_sweep = _build_battery_pack_sizing_sweep(base_indoor_cfg)
    cyclic_stress = _build_wet_plus1_cyclic_recharge_stress(base_indoor_cfg)
    mitigations = _build_alternative_mitigations_comparison(base_indoor_cfg)
    nutrients = _build_nutrient_salt_logistics_replenishment(base_indoor_cfg)
    ctl01_recon = _build_ctl01_energy_reconciliation(base_indoor_cfg)

    doc: dict[str, Any] = {
        "schema": STORM_RESILIENCE_SCHEMA,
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
            "AI-assisted personal hobby and learning Florida storm resilience sizing, "
            "alternative mitigation comparison, Nutrient salt A & B logistics replenishment, "
            "and CTL-01 energy reconciliation study for rural-florida-agriculture under "
            "settlement-006. Every simulation run executes floridafarm.indoor.simulate_day "
            "against frozen config/florida-elevated-humid-storm.json (unmodified). Strictly "
            "synthetic and illustrative (R0 simulation-only, declared_assumption, "
            "agronomic_ready=false, nutrient_dosing_recommendation_allowed=false). "
            "BG-001..015 remain UNRESOLVED, sustainability remains not_assessed, "
            "physical_flight_ready remains false, and habitability_assessed remains false. "
            "No flight, agronomic, nutrient-dosing, electrical, storm-certification, clinical, "
            "wet-lab, physical, construction, or habitation readiness is claimed."
        ),
        "gates": [
            "Owner review and approval of synthetic settlement-006 Florida storm resilience sizing, Nutrient salt B logistics schedule, and CTL-01 energy reconciliation pending (AI-assisted personal hobby and learning prototype; R0 simulation-only).",
            "BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true, constructionAuthorized=false, physical_operation_authorized=false).",
            "Sustainability remains not_assessed across all 9 settlement-006 sites; agronomic_ready=false; nutrient_dosing_recommendation_allowed=false; electrical_design_claim_allowed=false.",
            "config/florida-elevated-humid-storm.json and src/floridafarm/water_thermal_nutrient_ledger.py remain frozen and byte-identical; all battery sizing, water pre-fill, generator, and nutrient schedules are analytical overlays only.",
            "Battery pack sizing (135/140 kWh) closes all 6 season x bio-mode 4h storm outage cases (C_min 112.333333 to 134.537324 kWh) with 0 kWh critical shed, 0 L water shortfall, and 0 kWh extra grid-to-battery import ONLY under targeted-relief 31.351548 kWh/d midday compound load; wet-season +1 Pocket Pal (43.351548 kWh/d) requires raising recovery_target >= 91.250637 kWh and grid_recovery >= 11.842239 kW.",
            "Nutrient salt A & B replenishment matrix (ROP = reserve + d * L for d in {0.25, 0.50, 1.00} kg/d and L in {3, 7, 14} d) is strictly inventory procurement bookkeeping closing the synthetic 9 kg < 12 kg (-3 kg) Salt B reserve deficit; zero dosing, mixing, or crop-uptake claims are made.",
            "OCE CTL-01 full-attachment 35.083333 kWh/op-day (210.5 kWh/wk AC at 0.90 eff from 189.45 kWh/wk machine energy) vs RFA 12 kWh/op-day midday solar block reconciliation (+23.083333 kWh/op-day gap) remains R0 declared_assumption only; wet-season full duty requires overnight off-storm split charging (00:00-07:00 at 3.297619 kW <= 3.3 kW) to avoid starving the 135/140 kWh storm pack.",
        ],
        "provenance": {
            "inputs": {
                "scenario_v6": {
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
                "weekly_operations_calendar": {
                    "path": _repo_relpath(cal_file),
                    "schema": cal_doc["schema"],
                    "bytes": len(cal_raw),
                    "sha256": cal_sha,
                },
                "settlement_005_compound_stress": {
                    "path": _repo_relpath(stress_file),
                    "schema": stress_doc["schema"],
                    "bytes": len(stress_raw),
                    "sha256": stress_sha,
                },
                "settlement_005_water_thermal_nutrient_ledger": {
                    "path": _repo_relpath(ledger_file),
                    "schema": ledger_doc["schema"],
                    "bytes": len(ledger_raw),
                    "sha256": ledger_sha,
                },
            },
            "cross_repo_references": [
                {
                    "repo": "open-construction-equipment",
                    "refs": [
                        "examples/settlement-003/implement-matrix.json",
                        "examples/operations/synthetic-operating-handoff.json",
                    ],
                    "note": (
                        "189.45 kWh/wk machine energy across 24 h/wk rural Florida CTL-01 "
                        "attachments / 0.90 charging efficiency = 210.5 kWh/wk = 35.083333 "
                        "kWh/op-day AC; 3.3 kW illustrative single-phase charger."
                    ),
                },
                {
                    "repo": "bioprinting-workbench",
                    "refs": [
                        "examples/settlement-002/contribution.json",
                    ],
                    "note": (
                        "Sole active bio-lab repo: 4.701548 kWh/d bench load evaluated in "
                        "baseline_bio (deferrable midday 10:00-14:00) vs augmented_bio "
                        "(continuous 24h critical, +0.783591 kWh during 15:00-19:00 outage)."
                    ),
                },
                {
                    "repo": "humanoid-robotics",
                    "refs": [
                        "examples/settlement-004/operations-contribution.json",
                    ],
                    "note": (
                        "Pocket Pal Florida midday charging: 8 kWh/d baseline (28 h/wk, "
                        "targeted relief) vs 20 kWh/d +1-unit stress (+12 kWh/d -> 43.351548 kWh/d)."
                    ),
                },
            ],
        },
        "battery_pack_sizing_sweep": battery_sweep,
        "wet_plus1_pocket_pal_cyclic_recharge_stress": cyclic_stress,
        "alternative_mitigations_comparison": mitigations,
        "nutrient_salt_logistics_replenishment": nutrients,
        "ctl01_energy_reconciliation": ctl01_recon,
    }

    errors = validate_storm_resilience_and_nutrients(doc, scenario, scenario_sha)
    if errors:
        raise ContractError(
            "built invalid storm-resilience-and-nutrient-replenishment artifact: "
            + "; ".join(errors),
            errors=errors,
        )
    return doc


def validate_storm_resilience_and_nutrients(
    obj: Any,
    scenario: dict[str, Any],
    scenario_sha256: str,
) -> list[str]:
    """Validate a ``floridafarm-storm-resilience-and-nutrient-replenishment/1`` document."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["storm-resilience root must be a JSON object"]

    _check_no_workspace_paths(obj, "storm_resilience", errors)

    if obj.get("schema") != STORM_RESILIENCE_SCHEMA:
        errors.append(f"schema must be {STORM_RESILIENCE_SCHEMA!r}")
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

    # 1. Battery pack sizing sweep checks.
    bsweep = obj.get("battery_pack_sizing_sweep", {})
    cases = bsweep.get("cases", [])
    if len(cases) != 6:
        errors.append(f"expected 6 season x bio-mode cases, got {len(cases)}")
    gov = bsweep.get("governing_c_min_summary", {})
    if gov.get("lowest_c_min_kwh") != "112.333333":
        errors.append(
            f"lowest_c_min_kwh must be '112.333333', got {gov.get('lowest_c_min_kwh')!r}"
        )
    if gov.get("governing_c_min_kwh") != "134.537324":
        errors.append(
            f"governing_c_min_kwh must be '134.537324', got {gov.get('governing_c_min_kwh')!r}"
        )
    rollups = bsweep.get("pack_tier_rollups", {})
    for tier in ("135_kwh", "140_kwh", "150_kwh"):
        tr = rollups.get(tier, {})
        if (
            tr.get("cases_passing_all_checks") != 6
            or tr.get("all_6_cases_zero_critical_shed") is not True
            or tr.get("all_6_cases_zero_water_shortfall") is not True
            or tr.get("all_6_cases_zero_extra_grid_to_battery_vs_90kwh") is not True
        ):
            errors.append(f"pack_tier_rollups.{tier} must clear all 6 cases with 0 shed/water/extra-g2b")

    # 2. Wet +1 Pocket Pal cyclic recharge bounds.
    cyc = obj.get("wet_plus1_pocket_pal_cyclic_recharge_stress", {})
    gcb = cyc.get("governing_cyclic_bounds", {})
    if gcb.get("min_recovery_target_charge_kwh") != "91.250637":
        errors.append(
            "min_recovery_target_charge_kwh must be '91.250637', "
            f"got {gcb.get('min_recovery_target_charge_kwh')!r}"
        )
    if gcb.get("min_grid_recovery_power_kw") != "11.842239":
        errors.append(
            "min_grid_recovery_power_kw must be '11.842239', "
            f"got {gcb.get('min_grid_recovery_power_kw')!r}"
        )
    vruns = {r.get("setpoint_id"): r for r in cyc.get("verification_runs", [])}
    for sp_id in (
        "exact_threshold_135kwh",
        "exact_threshold_140kwh",
        "practical_92kwh_12kw_135kwh",
        "practical_92kwh_12kw_140kwh",
    ):
        for bm in BIO_MODES:
            closed = (
                vruns.get(sp_id, {})
                .get("results_by_bio_mode", {})
                .get(bm, {})
                .get("day2_carry", {})
                .get("two_day_zero_shed_cyclic_closure")
            )
            if closed is not True:
                errors.append(f"wet+1PP {sp_id}.{bm} must achieve two-day zero-shed cyclic closure")

    # 3. Alternative mitigations (25 kW generator + water pre-fill).
    alt = obj.get("alternative_mitigations_comparison", {})
    gen = alt.get("storm_only_generator_25kw", {})
    if gen.get("generator_rating_kw") != "25" or gen.get("covers_all_6_cases_within_25kw") is not True:
        errors.append("storm_only_generator_25kw must cover all 6 cases within 25 kW")
    wp = alt.get("water_tank_prefill_comparison", {})
    if wp.get("governing_90kwh_zero_shortfall_prefill_l") != "55.104838":
        errors.append(
            "governing_90kwh_zero_shortfall_prefill_l must be '55.104838', "
            f"got {wp.get('governing_90kwh_zero_shortfall_prefill_l')!r}"
        )
    if wp.get("governing_90kwh_reserve_protected_prefill_l") != "95.104838":
        errors.append(
            "governing_90kwh_reserve_protected_prefill_l must be '95.104838', "
            f"got {wp.get('governing_90kwh_reserve_protected_prefill_l')!r}"
        )

    # 4. Nutrient salt A & B logistics replenishment.
    nut = obj.get("nutrient_salt_logistics_replenishment", {})
    if (
        nut.get("nutrient_dosing_recommendation_allowed") is not False
        or nut.get("agronomic_ready") is not False
        or nut.get("inventory_logistics_only") is not True
    ):
        errors.append("nutrient_salt_logistics_replenishment violated non-dosing/non-agronomic guardrails")
    items = nut.get("items", {})
    for key in ("nutrient_salt_a", "nutrient_salt_b"):
        mat = items.get(key, {}).get("schedule_matrix", [])
        if len(mat) != 9:
            errors.append(f"nutrient_salt_logistics_replenishment.items.{key} must have 9 (d, L) cells")
        for row in mat:
            d = parse_nonneg_decimal_str(row["depletion_rate_kg_per_day"])
            l_d = Decimal(int(row["lead_time_days"]))
            res = parse_nonneg_decimal_str(row["reserve_kg"])
            rop = parse_nonneg_decimal_str(row["reorder_point_rop_kg"])
            if fmt_decimal(res + d * l_d) != fmt_decimal(rop):
                errors.append(f"{key} ROP mismatch for d={d}, L={l_d}")
    if items.get("nutrient_salt_b", {}).get("immediate_reorder_cells") != 9:
        errors.append("nutrient_salt_b must require immediate reorder across all 9 (d, L) cells")

    # 5. CTL-01 energy reconciliation.
    ctl = obj.get("ctl01_energy_reconciliation", {})
    if ctl.get("oce_reference", {}).get("ac_charger_input_kwh_per_op_day") != "35.083333":
        errors.append("ctl01_energy_reconciliation OCE demand must be '35.083333'")
    if ctl.get("rfa_charging_block", {}).get("ac_charger_input_kwh_per_op_day") != "12":
        errors.append("ctl01_energy_reconciliation RFA block must be '12'")
    if ctl.get("reconciliation_gap", {}).get("unmodeled_ac_energy_delta_kwh_per_op_day") != "23.083333":
        errors.append("ctl01_energy_reconciliation delta must be '23.083333'")

    return errors


def emit_storm_resilience_and_nutrients(
    out_path: Path | str = DEFAULT_STORM_RESILIENCE_OUT_PATH,
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V6_PATH,
    expected_scenario_sha256: str | None = PINNED_SCENARIO_V6_SHA256,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = PINNED_INDOOR_STORM_SHA256,
    calendar_path: Path | str = DEFAULT_CALENDAR_OUT_PATH,
    expected_calendar_sha256: str | None = PINNED_CALENDAR_V3_SHA256,
    compound_stress_v5_path: Path | str = DEFAULT_COMPOUND_STRESS_OUT_PATH,
    expected_compound_stress_v5_sha256: str | None = PINNED_COMPOUND_STRESS_V5_SHA256,
    water_ledger_v5_path: Path | str = DEFAULT_WATER_LEDGER_V5_PATH,
    expected_water_ledger_v5_sha256: str | None = PINNED_WATER_LEDGER_V5_SHA256,
    generated_by: str = GENERATED_BY_STORM_RESILIENCE_DEFAULT,
) -> tuple[bytes, dict[str, Any]]:
    """Build, validate, and write canonical storm-resilience-and-nutrient-replenishment JSON."""
    out_file = Path(out_path)
    check_safe_output_path(out_file)
    for inp in (
        Path(scenario_path),
        Path(indoor_config_path),
        Path(calendar_path),
        Path(compound_stress_v5_path),
        Path(water_ledger_v5_path),
    ):
        if out_file.resolve() == inp.resolve():
            raise ContractError(f"output path must be distinct from input: {out_file}")

    doc = build_storm_resilience_and_nutrients(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        indoor_config_path=indoor_config_path,
        expected_indoor_config_sha256=expected_indoor_config_sha256,
        calendar_path=calendar_path,
        expected_calendar_sha256=expected_calendar_sha256,
        compound_stress_v5_path=compound_stress_v5_path,
        expected_compound_stress_v5_sha256=expected_compound_stress_v5_sha256,
        water_ledger_v5_path=water_ledger_v5_path,
        expected_water_ledger_v5_sha256=expected_water_ledger_v5_sha256,
        generated_by=generated_by,
    )
    payload = canonical_json_bytes(doc)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_bytes(payload)
    return payload, doc


def _cmd_emit(args: argparse.Namespace) -> int:
    try:
        payload, _ = emit_storm_resilience_and_nutrients(
            args.out,
            scenario_path=args.scenario,
            expected_scenario_sha256=args.expect_scenario_sha256,
            indoor_config_path=args.indoor_config,
            calendar_path=args.calendar,
            compound_stress_v5_path=args.compound_stress_v5,
            water_ledger_v5_path=args.water_ledger_v5,
        )
    except (OSError, ContractError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {args.out} ({len(payload)} bytes, sha256={sha256_bytes(payload)})")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    out_file = Path(args.out)
    try:
        doc = build_storm_resilience_and_nutrients(
            scenario_path=args.scenario,
            expected_scenario_sha256=args.expect_scenario_sha256,
            indoor_config_path=args.indoor_config,
            calendar_path=args.calendar,
            compound_stress_v5_path=args.compound_stress_v5,
            water_ledger_v5_path=args.water_ledger_v5,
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
    gov = doc["battery_pack_sizing_sweep"]["governing_c_min_summary"]
    gcb = doc["wet_plus1_pocket_pal_cyclic_recharge_stress"]["governing_cyclic_bounds"]
    print(
        f"OK: {out_file} ({len(committed_bytes)} bytes, sha256={sha256_bytes(committed_bytes)[:12]}, "
        f"C_min={gov['lowest_c_min_kwh']}..{gov['governing_c_min_kwh']} kWh, "
        f"wet+1PP rt>={gcb['min_recovery_target_charge_kwh']} kWh / gr>={gcb['min_grid_recovery_power_kw']} kW)"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="floridafarm.storm_resilience_and_nutrients",
        description=(
            "Emit or verify settlement-006 Florida storm resilience sizing, "
            "Nutrient salt A/B logistics replenishment, and CTL-01 energy reconciliation."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn, help_txt in (
        ("emit", _cmd_emit, "Emit canonical storm-resilience-and-nutrient-replenishment.json."),
        ("check", _cmd_check, "Verify committed storm-resilience-and-nutrient-replenishment.json."),
    ):
        p = sub.add_parser(name, help=help_txt)
        p.add_argument("--out", type=Path, default=DEFAULT_STORM_RESILIENCE_OUT_PATH)
        p.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V6_PATH)
        p.add_argument("--expect-scenario-sha256", default=PINNED_SCENARIO_V6_SHA256)
        p.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH)
        p.add_argument("--calendar", type=Path, default=DEFAULT_CALENDAR_OUT_PATH)
        p.add_argument("--compound-stress-v5", type=Path, default=DEFAULT_COMPOUND_STRESS_OUT_PATH)
        p.add_argument("--water-ledger-v5", type=Path, default=DEFAULT_WATER_LEDGER_V5_PATH)
        p.set_defaults(func=fn)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
