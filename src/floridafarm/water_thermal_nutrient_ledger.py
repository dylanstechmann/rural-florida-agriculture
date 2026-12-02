"""Synthetic settlement-005 three-regime water, thermal & nutrient ledger emitter.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-005`` Phase 4.3.

Consumes the frozen Phase 3 hub allocation CSVs vendored byte-exact from
``habitat-resource-sandbox`` (commit ``77cce813`` /
``77cce813e8e77cc1556fadc1c169bbdbab8464cf``) so emission and tests run 100%
offline inside ``rural-florida-agriculture``:

- ``examples/settlement-005/allocation/counterfactual-task-assignments.csv``
- ``examples/settlement-005/allocation/energy-thermal-overlay.csv``

together with frozen local fixtures:

- ``examples/settlement-005/scenario.json``
- ``examples/settlement-005/operations-contribution.json``
- ``examples/settlement-005/compound-microgrid-stress.json``
- ``config/florida-elevated-humid-storm.json``
- ``examples/settlement-003/farm-operations-tasks.json``
- ``examples/settlement-002/contribution.json``

to emit the deterministic, canonical JSON ledger
``examples/settlement-005/water-thermal-nutrient-ledger.json``
(schema ``floridafarm-water-thermal-nutrient-ledger/1``):

1. **Three-regime water, thermal & nutrient coupling:**
   - **Terrestrial open-air (``earth-surface-rural-florida``):** grounds
     Florida's water tank (``1200 L`` capacity, ``40 L`` reserve, ``24 L/h``
     withdrawal, ``18 L/h`` pump-skid recovery, ``6 L/h`` nominal makeup),
     power-coupled storm water shortfalls (``7.85 L`` baseline /
     ``14.756522 L`` wet / ``3.556757 L`` dry-4h; plus continuous-24h bio-lab
     dilution penalties), and nutrient inventory metadata (``Nutrient salt A``
     ``30 kg`` vs ``12 kg`` reserve OK; ``Nutrient salt B`` ``9 kg < 12 kg``
     reserve **DEFICIT ALERT**) directly from
     ``config/florida-elevated-humid-storm.json`` and
     ``examples/settlement-005/compound-microgrid-stress.json``.
   - **6 enclosed CEA habitats** (``earth-subsurface``, ``moon-subsurface``,
     ``mars-subsurface``, ``earth-underwater``, ``orbital-station``,
     ``sky-island``): couples farm water makeup (``41.9625``–``167.85 L/d``),
     LED/CEA electrical load (``196.4``–``811.933333 kWh/d``), and reference
     kcal/d (``2854.323288``–``12263.293151``) from ``settlement-002`` directly
     to the 14-repo adjusted electrical and Pocket Pal charging budgets in
     ``energy-thermal-overlay.csv``.
   - **``deep-space-ship`` capillary hydroponics
     (``comparative_transit_ledger``):** couples Ledgers 1, 2, and 4 verbatim
     against ``habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json``
     (unmodified) and reconciles every 14-repo vs 20-repo sensitivity delta
     against ``energy-thermal-overlay.csv``:
     - **Ledger 1** = ``deep_space_radiator_sink`` (Stefan-Boltzmann ``50 m^2``
       radiator: ``15.360326 kW`` primary / ``18.367228 kW`` augmented with
       Ledger 4 -> ``53.926833 m^2`` at ``50 K``, ``69.630994 m^2`` at
       ``200 K``, ``101.483921 m^2`` at ``240 K``)
     - **Ledger 2** = ``zero_local_isru_collection`` (``0`` local ISRU; 14-repo
       75% H2O reserve ``258.116556 d`` vs 20-repo ``257.397911 d``, still
       O2-limited at ``238.095238 d``)
     - **Ledger 4** = ``microgravity_fluid_and_ventilation_separation``
       (``41.9625 L/d`` crop makeup = ``22.5650%`` of 14-repo ``185.9625 L/d``
       vs ``22.5022%`` of 20-repo ``186.4817 L/d``, ``839.25 L/d``
       recirculation, ``0.12111 kW`` capillary delivery/degasser +
       ``1.179812 kW`` 14-repo rotary two-phase separator + ``1.70598 kW``
       8 ACH ventilation = ``3.006903 kW`` vs 20-repo ``3.009499 kW``)
     - Note: Ledger 3 is ``tanked_propellant_and_consumable_resupply_mass`` and
       Ledger 5 is ``radiation_shielding_and_dose_budget`` (never confused with
       Ledger 2).
2. **Exact per-task farm automation absorption across all 4 counterfactual
   scenarios** directly from ``counterfactual-task-assignments.csv`` (no
   pigeonhole guesswork): extracts all 23 ``rural-florida-agriculture:*``
   ``(site_id, task_id)`` units across all 4 scenarios (``92`` farm rows out of
   ``1080`` total rows), proving ``116 h/wk`` demand, ``25 / 91 h/wk`` baseline
   automated/crew, exact ``11.319993 h/wk`` ``same_fleet`` overflow
   (``moon-subsurface`` ``5.794997`` + ``mars-subsurface`` ``2.524996`` +
   ``orbital-station`` ``3``), and **exact ``100%`` (``91/91 h/wk``) farm crew
   absorption under BOTH ``post_cap_inc_targeted_fleet_relief`` and
   ``post_cap_inc_full_fleet_relief``**.

All quantities, task hours, water/nutrient records, microgrid stress metrics,
Ledgers 1/2/4 physics calculations, and counterfactual ``CAP-INC`` replays are
strictly synthetic and illustrative (``R0`` simulation-only,
``declared_assumption``, ``agronomic_ready: false``,
``physical_flight_ready: false``, ``habitability_assessed: false``,
``sustainability: not_assessed``, ``BG-001..015 UNRESOLVED``).
"""

from __future__ import annotations

import csv
from decimal import Decimal, InvalidOperation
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
from .indoor import RECOVERY_COUPLING_MODEL, load_indoor_scenario, simulate_day
from .operations_calendar import (
    PINNED_FARM_TASKS_BYTES,
    PINNED_FARM_TASKS_SHA256,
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
    DEEP_SPACE_SITE_ID,
    DEFAULT_COMPOUND_STRESS_OUT_PATH,
    DEFAULT_OPERATIONS_V5_OUT_PATH,
    DEFAULT_SCENARIO_V5_PATH,
    PINNED_SCENARIO_V5_BYTES,
    PINNED_SCENARIO_V5_ID,
    PINNED_SCENARIO_V5_SHA256,
    _apply_microgrid_profile,
)
from .settlement_005_contract import (
    ContractError,
    RETIRED_REPOS,
    canonical_json_bytes,
    fmt_decimal,
    load_scenario,
    load_strict_json,
    parse_nonneg_decimal_str,
    sha256_bytes,
)

WATER_THERMAL_NUTRIENT_SCHEMA = "floridafarm-water-thermal-nutrient-ledger/1"

PINNED_HUB_REPO = "habitat-resource-sandbox"
PINNED_HUB_COMMIT_V5 = "77cce813"
PINNED_HUB_COMMIT_V5_FULL = "77cce813e8e77cc1556fadc1c169bbdbab8464cf"

PINNED_COUNTERFACTUAL_TASKS_V5_BYTES = 300163
PINNED_COUNTERFACTUAL_TASKS_V5_SHA256 = (
    "99fa4e219ee1f55dc247cfd14bce75d4d26db9f8589adf05a33bd4f29666e1f1"
)
PINNED_ENERGY_THERMAL_OVERLAY_V5_BYTES = 4311
PINNED_ENERGY_THERMAL_OVERLAY_V5_SHA256 = (
    "ddea3d440b0652ba734f93030590a1f3311d415f5f1f3940abb4d1ea7c190df3"
)

# Read-only upstream references (not required on disk for offline execution).
PINNED_HUB_ALLOCATION_V5_BYTES = 1468270
PINNED_HUB_ALLOCATION_V5_SHA256 = (
    "9fb0aadcd290c60f155ef4da096dcb9b797b63fb6bf743c3ead6e6d26f18d178"
)
PINNED_DEEP_SPACE_LEDGERS_V2_BYTES = 49884
PINNED_DEEP_SPACE_LEDGERS_V2_SHA256 = (
    "a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9"
)

# Frozen local inputs.
PINNED_OPERATIONS_V5_BYTES = 16976
PINNED_OPERATIONS_V5_SHA256 = (
    "032c50116d76e069f15b0a974bb35e1a61264dfd68e00207175c9df17e409e35"
)
PINNED_COMPOUND_STRESS_V5_BYTES = 149502
PINNED_COMPOUND_STRESS_V5_SHA256 = (
    "d69176e38d130ba19ab471aab9ef6f7d63071cc8c20578ebcc9793aca774a20e"
)
PINNED_SETTLEMENT_V2_CONTRIBUTION_BYTES = 48515
PINNED_SETTLEMENT_V2_CONTRIBUTION_SHA256 = (
    "7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08"
)

DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH = (
    REPO_ROOT
    / "examples"
    / "settlement-005"
    / "allocation"
    / "counterfactual-task-assignments.csv"
)
DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH = (
    REPO_ROOT
    / "examples"
    / "settlement-005"
    / "allocation"
    / "energy-thermal-overlay.csv"
)
DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH = (
    REPO_ROOT / "examples" / "settlement-002" / "contribution.json"
)
DEFAULT_WATER_THERMAL_NUTRIENT_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-005" / "water-thermal-nutrient-ledger.json"
)

GENERATED_BY_WATER_THERMAL_LEDGER_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-water-thermal-nutrient-ledger "
    "--out examples/settlement-005/water-thermal-nutrient-ledger.json"
)

# Canonical 5-ledger numbering verbatim from
# habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json.
CANONICAL_DEEP_SPACE_LEDGER_INDEX: dict[str, str] = {
    "ledger_1": "deep_space_radiator_sink",
    "ledger_2": "zero_local_isru_collection",
    "ledger_3": "tanked_propellant_and_consumable_resupply_mass",
    "ledger_4": "microgravity_fluid_and_ventilation_separation",
    "ledger_5": "radiation_shielding_and_dose_budget",
}

REGIME_FLORIDA_OPEN_AIR = "terrestrial_open_air_rural_florida"
REGIME_ENCLOSED_CEA = "terrestrial_planetary_enclosed_cea"
REGIME_DEEP_SPACE_CAPILLARY = "deep_space_capillary_microgravity_cea"
REGIME_UNCREWED_NONE = "uncrewed_no_farm_module"

AGRICULTURAL_REGIME_IDS: tuple[str, ...] = (
    REGIME_FLORIDA_OPEN_AIR,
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
    FLORIDA_SITE_ID: REGIME_FLORIDA_OPEN_AIR,
    "earth-subsurface": REGIME_ENCLOSED_CEA,
    "moon-subsurface": REGIME_ENCLOSED_CEA,
    "mars-subsurface": REGIME_ENCLOSED_CEA,
    "earth-underwater": REGIME_ENCLOSED_CEA,
    "orbital-station": REGIME_ENCLOSED_CEA,
    "sky-island": REGIME_ENCLOSED_CEA,
    DEEP_SPACE_SITE_ID: REGIME_DEEP_SPACE_CAPILLARY,
    UNCREWED_SITE_ID: REGIME_UNCREWED_NONE,
}

ENCLOSED_CEA_SCALE_TIERS: dict[str, dict[str, Any]] = {
    "earth-subsurface": {"tier_id": "full_4_zones_1.0x", "scale_factor": "1", "zones": 4},
    "moon-subsurface": {"tier_id": "full_4_zones_1.0x", "scale_factor": "1", "zones": 4},
    "mars-subsurface": {"tier_id": "full_4_zones_1.0x", "scale_factor": "1", "zones": 4},
    "earth-underwater": {"tier_id": "compact_2_zones_0.5x", "scale_factor": "0.5", "zones": 2},
    "orbital-station": {"tier_id": "compact_1_zone_0.25x", "scale_factor": "0.25", "zones": 1},
    "sky-island": {"tier_id": "compact_1_zone_0.25x", "scale_factor": "0.25", "zones": 1},
}

COUNTERFACTUAL_SCENARIO_ORDER: tuple[str, ...] = (
    "baseline_r0",
    "post_cap_inc_same_fleet",
    "post_cap_inc_targeted_fleet_relief",
    "post_cap_inc_full_fleet_relief",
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

# Capability prefix -> performer_class mapping for deterministic CSV capability attribution.
_CAP_REPO_TO_CLASS: dict[str, str] = {
    "habitat-resource-sandbox": "crew",
    "humanoid-robotics": "humanoid",
    "follow-me-drone-agent": "drone",
    "open-construction-equipment": "construction_equipment",
}

# Frozen deep-space-ship-ledgers-v2.json physical parameters (CODATA 2018/2022 + declared assumptions).
DS_SIGMA_STR = "5.670374419e-8"
DS_SIGMA = Decimal(DS_SIGMA_STR)
DS_EMISSIVITY = Decimal("0.85")
DS_RADIATOR_TEMP_K = Decimal("290")
DS_NOMINAL_RADIATOR_AREA_M2 = Decimal("50")
DS_RESIDENTS = 24
DS_CREW_HEAT_KW_PER_PERSON = Decimal("0.1")
DS_CREW_METABOLIC_HEAT_KW = Decimal("2.4")

DS_ORBITAL_ELEC_V2_KWH_D = Decimal("318.036569")
DS_PRUNED_RETIRED_ELEC_KWH_D = Decimal("6.98875")
DS_ORBITAL_ELEC_14_REPO_KWH_D = DS_ORBITAL_ELEC_V2_KWH_D - DS_PRUNED_RETIRED_ELEC_KWH_D  # 311.047819
DS_COMPACT_CEA_FARM_ELEC_KWH_D = Decimal("196.4")

DS_HABITAT_WATER_L_D = Decimal("144")
DS_CROP_WATER_MAKEUP_L_D = Decimal("41.9625")
DS_BIOLAB_WATER_V2_L_D = Decimal("0.5192")  # pruned organoid-oxygen-lab
DS_WATER_V2_L_D = DS_HABITAT_WATER_L_D + DS_CROP_WATER_MAKEUP_L_D + DS_BIOLAB_WATER_V2_L_D  # 186.4817
DS_WATER_14_REPO_L_D = DS_HABITAT_WATER_L_D + DS_CROP_WATER_MAKEUP_L_D  # 185.9625

DS_RECIRC_MULTIPLIER = Decimal("20")
DS_RECIRC_FLOW_L_D = DS_CROP_WATER_MAKEUP_L_D * DS_RECIRC_MULTIPLIER  # 839.25
DS_RECIRC_FLOW_L_H = DS_RECIRC_FLOW_L_D / Decimal("24")  # 34.96875
DS_LOOP_DELTA_P_PA = Decimal("40000")
DS_HYDRO_PUMP_EFF = Decimal("0.35")
DS_CONTROL_DEGASSER_W = Decimal("120")
DS_MATRIC_SUCTION_MIN_KPA = Decimal("0.5")
DS_MATRIC_SUCTION_NOMINAL_KPA = Decimal("1.5")
DS_MATRIC_SUCTION_MAX_KPA = Decimal("3")
DS_BUBBLE_POINT_KPA = Decimal("15")

DS_SLURPER_BASE_KW = Decimal("0.25")
DS_DISTILL_KWH_PER_L = Decimal("0.12")
DS_VENTILATION_8_ACH_KW = Decimal("1.70598")
DS_VENTILATION_8_ACH_KWH_D = Decimal("40.94352")

DS_TANKED_WATER_L = Decimal("12000")
DS_TANKED_O2_KG = Decimal("2400")
DS_CREW_O2_KG_D = Decimal("20.16")
DS_O2_NOMINAL_RECOVERY_FRAC = Decimal("0.5")

_DS_SINK_CASES: tuple[tuple[str, Decimal, str], ...] = (
    (
        "deep_space_cruise_nominal",
        Decimal("50"),
        "Primary declared deep-space cruise effective sink accounting for finite structural view factor and hull backloading.",
    ),
    (
        "sunlit_near_planet_conservative",
        Decimal("200"),
        "Sunlit near-planet conservative thermal-environment sink (albedo + planetary IR exposure).",
    ),
    (
        "warm_planetary_high_beta_stress",
        Decimal("240"),
        "Near-planet / high-beta thermal-environment stress case illustrating T^4 rejection-flux compression.",
    ),
)

_DS_WATER_RECOVERY_CASES: tuple[tuple[str, Decimal], ...] = (
    ("zero_recovery_conservative", Decimal("0")),
    ("orbital_fixture_40pct_recovery", Decimal("0.4")),
    ("subsurface_fixture_75pct_recovery", Decimal("0.75")),
    ("high_closure_90pct_sensitivity", Decimal("0.9")),
)

_REQUIRED_COUNTERFACTUAL_TASK_COLUMNS: tuple[str, ...] = (
    "scenario_name",
    "site_id",
    "task_id",
    "repo",
    "zone_id",
    "safety_class",
    "required_skills",
    "demand_hours",
    "automated_hours",
    "crew_hours",
    "unallocated_hours",
    "crew_hours_freed_vs_baseline",
    "assigned_performer_classes",
    "assigned_capabilities",
    "performer_class_shifted_vs_baseline",
    "counterfactual_simulation_only",
    "readiness",
    "physical_operation_authorized",
    "sterile_fluid_path",
)

_REQUIRED_ENERGY_OVERLAY_COLUMNS: tuple[str, ...] = (
    "site_id",
    "tier",
    "settlement_002_elec_supply_kwh_d",
    "settlement_002_elec_demand_kwh_d",
    "settlement_002_elec_net_kwh_d",
    "pruned_retired_elec_demand_kwh_d",
    "adjusted_14_repo_elec_demand_kwh_d",
    "adjusted_14_repo_elec_net_kwh_d",
    "oce_workshop_ref_kwh_d",
    "florida_solar_baseline_kwh_d",
    "florida_solar_wet_kwh_d",
    "florida_solar_dry_kwh_d",
    "florida_curtailed_baseline_kwh_d",
    "florida_curtailed_wet_kwh_d",
    "florida_curtailed_dry_kwh_d",
    "florida_compound_midday_base_kwh_d",
    "florida_compound_midday_plus1_kwh_d",
    "pocket_pal_cap_kwh_wk_baseline",
    "pocket_pal_cap_kwh_wk_same_fleet",
    "pocket_pal_cap_kwh_wk_targeted",
    "pocket_pal_cap_kwh_wk_full",
    "pocket_pal_alloc_kwh_wk_baseline",
    "pocket_pal_alloc_kwh_wk_same_fleet",
    "pocket_pal_alloc_kwh_wk_targeted",
    "pocket_pal_alloc_kwh_wk_full",
    "pocket_pal_targeted_vs_full_cap_savings_kwh_wk",
    "pocket_pal_targeted_vs_full_alloc_savings_kwh_wk",
    "deep_space_primary_heat_kw_v2",
    "deep_space_primary_heat_kw_14_repo",
    "deep_space_aug_heat_kw_v2",
    "deep_space_aug_heat_kw_14_repo",
    "deep_space_water_l_d_v2",
    "deep_space_water_l_d_14_repo",
    "deep_space_margin_50k_primary_kw_14_repo",
    "deep_space_margin_50k_aug_kw_14_repo",
    "deep_space_margin_200k_primary_kw_14_repo",
    "deep_space_margin_200k_aug_kw_14_repo",
    "deep_space_margin_240k_primary_kw_14_repo",
    "deep_space_margin_240k_aug_kw_14_repo",
    "overlay_note",
)


def _check_expected_sha(actual: str, expected: str | None, label: str) -> None:
    if expected is None:
        return
    if actual != expected.lower():
        raise ContractError(
            f"{label} SHA-256 mismatch: expected {expected.lower()}, got {actual}"
        )


def _dec(value: int | float | str | Decimal) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _parse_nonneg_dec(raw: Any, label: str) -> Decimal:
    try:
        return parse_nonneg_decimal_str(raw.strip() if isinstance(raw, str) else raw)
    except ValueError as exc:
        raise ContractError(f"{label}: {exc}") from exc


def _parse_signed_dec(raw: str, label: str) -> Decimal:
    text = raw.strip()
    if not text:
        raise ContractError(f"{label}: empty decimal string")
    try:
        dec = Decimal(text)
    except InvalidOperation as exc:
        raise ContractError(f"{label}: invalid signed decimal {raw!r}") from exc
    if not dec.is_finite():
        raise ContractError(f"{label}: non-finite decimal {raw!r}")
    return dec


def _parse_bool_str(raw: str, label: str) -> bool:
    text = raw.strip().lower()
    if text == "true":
        return True
    if text == "false":
        return False
    raise ContractError(f"{label} must be 'true' or 'false', got {raw!r}")


def _split_semicolon(raw: str) -> list[str]:
    text = raw.strip()
    if not text:
        return []
    return [part.strip() for part in text.split(";") if part.strip()]


def _pct_from_fraction(fraction: Decimal) -> str:
    """Format a 6-dp ratio as an exact matching percentage string."""
    return fmt_decimal(Decimal(fmt_decimal(fraction)) * Decimal("100"))


def _ratio_str(numerator: Decimal, denominator: Decimal) -> tuple[str, str]:
    if denominator == Decimal("0"):
        return "0", "0"
    frac = numerator / denominator
    return fmt_decimal(frac), _pct_from_fraction(frac)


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
        raise ContractError(f"{label}: CSV file has no header row")
    missing = [col for col in required_columns if col not in reader.fieldnames]
    if missing:
        raise ContractError(
            f"{label}: missing required CSV columns: {', '.join(missing)}"
        )
    rows: list[dict[str, str]] = []
    for idx, row in enumerate(reader, start=2):
        if None in row:
            raise ContractError(f"{label} line {idx}: unexpected extra CSV columns")
        if any(row.get(col) is None for col in required_columns):
            raise ContractError(f"{label} line {idx}: truncated CSV row")
        rows.append(dict(row))
    if not rows:
        raise ContractError(f"{label}: CSV file has no data rows")
    return rows, raw, digest


def _load_json_with_pin(
    path: Path, label: str, expected_sha256: str | None = None
) -> tuple[dict[str, Any], bytes, str]:
    doc, raw = load_strict_json(path)
    digest = sha256_bytes(raw)
    _check_expected_sha(digest, expected_sha256, label)
    if not isinstance(doc, dict):
        raise ContractError(f"{label}: top-level JSON must be an object")
    return doc, raw, digest


def _parse_assigned_capabilities(
    raw: str, row_label: str
) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for token in _split_semicolon(raw):
        if "=" not in token:
            raise ContractError(
                f"{row_label}: malformed assigned_capabilities entry {token!r}"
            )
        cap_id, hours_raw = token.split("=", 1)
        cap_id = cap_id.strip()
        hours = _parse_nonneg_dec(
            hours_raw, f"{row_label}.assigned_capabilities[{cap_id}]"
        )
        repo_prefix = cap_id.split(":", 1)[0]
        perf_class = _CAP_REPO_TO_CLASS.get(repo_prefix)
        if perf_class is None:
            if "fabrication" in cap_id or "fab-bay" in cap_id:
                perf_class = "fabrication_bay"
            elif "software" in cap_id:
                perf_class = "software_agent"
            else:
                raise ContractError(
                    f"{row_label}: cannot map capability {cap_id!r} to performer_class"
                )
        entries.append(
            {
                "capability_id": cap_id,
                "performer_class": perf_class,
                "hours_per_week": fmt_decimal(hours),
            }
        )
    return entries


def _extract_settlement_002_cea_profiles(
    contrib_v2: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    if contrib_v2.get("schema") != "settlement-contribution/2":
        raise ContractError(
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
                _dec(elec["value"]) if elec.get("value") is not None else Decimal("0")
            ),
            "electricity_status": elec.get("status"),
            "water_makeup_l_per_day": (
                _dec(water["value"]) if water.get("value") is not None else Decimal("0")
            ),
            "water_status": water.get("status"),
            "floor_area_m2": (
                _dec(area["value"]) if area.get("value") is not None else Decimal("0")
            ),
            "reference_food_kcal_per_day": (
                _dec(food["value"]) if food.get("value") is not None else Decimal("0")
            ),
            "food_status": food.get("status"),
            "source_ref": "examples/settlement-002/contribution.json",
        }
    return out


def _extract_pocket_pal_overlay(row: dict[str, str], sid: str) -> dict[str, Any]:
    return {
        "capacity_kwh_per_week": {
            "baseline_r0": fmt_decimal(
                _parse_nonneg_dec(
                    row["pocket_pal_cap_kwh_wk_baseline"],
                    f"overlay[{sid}].pocket_pal_cap_kwh_wk_baseline",
                )
            ),
            "post_cap_inc_same_fleet": fmt_decimal(
                _parse_nonneg_dec(
                    row["pocket_pal_cap_kwh_wk_same_fleet"],
                    f"overlay[{sid}].pocket_pal_cap_kwh_wk_same_fleet",
                )
            ),
            "post_cap_inc_targeted_fleet_relief": fmt_decimal(
                _parse_nonneg_dec(
                    row["pocket_pal_cap_kwh_wk_targeted"],
                    f"overlay[{sid}].pocket_pal_cap_kwh_wk_targeted",
                )
            ),
            "post_cap_inc_full_fleet_relief": fmt_decimal(
                _parse_nonneg_dec(
                    row["pocket_pal_cap_kwh_wk_full"],
                    f"overlay[{sid}].pocket_pal_cap_kwh_wk_full",
                )
            ),
        },
        "allocated_kwh_per_week": {
            "baseline_r0": fmt_decimal(
                _parse_nonneg_dec(
                    row["pocket_pal_alloc_kwh_wk_baseline"],
                    f"overlay[{sid}].pocket_pal_alloc_kwh_wk_baseline",
                )
            ),
            "post_cap_inc_same_fleet": fmt_decimal(
                _parse_nonneg_dec(
                    row["pocket_pal_alloc_kwh_wk_same_fleet"],
                    f"overlay[{sid}].pocket_pal_alloc_kwh_wk_same_fleet",
                )
            ),
            "post_cap_inc_targeted_fleet_relief": fmt_decimal(
                _parse_nonneg_dec(
                    row["pocket_pal_alloc_kwh_wk_targeted"],
                    f"overlay[{sid}].pocket_pal_alloc_kwh_wk_targeted",
                )
            ),
            "post_cap_inc_full_fleet_relief": fmt_decimal(
                _parse_nonneg_dec(
                    row["pocket_pal_alloc_kwh_wk_full"],
                    f"overlay[{sid}].pocket_pal_alloc_kwh_wk_full",
                )
            ),
        },
        "targeted_vs_full_capacity_savings_kwh_per_week": fmt_decimal(
            _parse_nonneg_dec(
                row["pocket_pal_targeted_vs_full_cap_savings_kwh_wk"],
                f"overlay[{sid}].pocket_pal_targeted_vs_full_cap_savings_kwh_wk",
            )
        ),
        "targeted_vs_full_allocated_savings_kwh_per_week": fmt_decimal(
            _parse_nonneg_dec(
                row["pocket_pal_targeted_vs_full_alloc_savings_kwh_wk"],
                f"overlay[{sid}].pocket_pal_targeted_vs_full_alloc_savings_kwh_wk",
            )
        ),
    }


def _build_florida_regime(
    *,
    base_indoor_cfg: dict[str, Any],
    stress_doc: dict[str, Any],
    farm_tasks_doc: dict[str, Any],
    fl_overlay_row: dict[str, str],
) -> dict[str, Any]:
    """Build Regime 1 (earth-surface-rural-florida) water, thermal & nutrient ledger."""
    water_cfg = base_indoor_cfg["water"]
    tank_capacity_l = _dec(water_cfg["capacity_l"])
    initial_stock_l = _dec(water_cfg["initial_stock_l"])
    reserve_l = _dec(water_cfg["reserve_l"])
    withdrawal_l_h = _dec(water_cfg["withdrawal_l_per_hour"])
    recovery_series = [_dec(v) for v in water_cfg["recovery_l_per_hour_by_interval"]]
    makeup_series = [_dec(v) for v in water_cfg["makeup_l_per_hour_by_interval"]]

    if tank_capacity_l != Decimal("1200") or reserve_l != Decimal("40"):
        raise ContractError(
            "config/florida-elevated-humid-storm.json water tank/reserve drifted from 1200 L / 40 L"
        )
    if withdrawal_l_h != Decimal("24") or set(recovery_series) != {Decimal("18")}:
        raise ContractError(
            "config/florida-elevated-humid-storm.json withdrawal/recovery drifted from 24 / 18 L/h"
        )
    if makeup_series[0] != Decimal("6") or makeup_series[15] != Decimal("0") or makeup_series[19] != Decimal("12"):
        raise ContractError(
            "config/florida-elevated-humid-storm.json makeup profile drifted from 6 / 0 / 12 L/h"
        )

    pump_skid_kw = Decimal("0")
    for load in base_indoor_cfg["continuous_loads"]:
        if f"continuous: {load['name']}" == water_cfg["recovery_power_load"]:
            pump_skid_kw = _dec(load["power_kw"])
    if pump_skid_kw <= 0:
        raise ContractError("unable to locate pump skid continuous load in indoor fixture")

    # Replay unmodified and seasonal/outage profiles directly through simulate_day,
    # cross-checking against compound-microgrid-stress.json.
    sim_profiles: dict[str, dict[str, Any]] = {}
    profile_specs = (
        ("baseline", Decimal("1"), Decimal("15"), (15, 16, 17, 18)),
        ("wet_season", Decimal("0.8"), Decimal("18"), (15, 16, 17, 18)),
        ("dry_season_nominal", Decimal("1.1"), Decimal("13.5"), ()),
        ("dry_2h_contingency_1500_1700", Decimal("1.1"), Decimal("13.5"), (15, 16)),
        ("dry_4h_storm_1500_1900", Decimal("1.1"), Decimal("13.5"), (15, 16, 17, 18)),
    )
    baseline_sim_res: dict[str, Any] | None = None
    for pid, solar_scale, dehum_kw, outage_ivs in profile_specs:
        cfg_p = _apply_microgrid_profile(
            base_indoor_cfg,
            solar_scale=solar_scale,
            dehumidification_kw=dehum_kw,
            outage_intervals=outage_ivs,
        )
        sim_p = simulate_day(cfg_p)
        if pid == "baseline":
            baseline_sim_res = sim_p
        ws = sim_p["water_summary"]
        es = sim_p["energy_summary"]
        sched_rec = sum(recovery_series, Decimal("0"))
        actual_rec = _dec(ws["recovered_l"])
        sim_profiles[pid] = {
            "profile_id": pid,
            "solar_scale": fmt_decimal(solar_scale),
            "dehumidification_kw": fmt_decimal(dehum_kw),
            "outage_hours": len(outage_ivs),
            "requested_withdrawal_l": fmt_decimal(_dec(ws["requested_withdrawal_l"])),
            "served_withdrawal_l": fmt_decimal(_dec(ws["served_withdrawal_l"])),
            "scheduled_recovery_l": fmt_decimal(sched_rec),
            "delivered_recovery_l": fmt_decimal(actual_rec),
            "power_coupled_recovery_loss_l": fmt_decimal(sched_rec - actual_rec),
            "scheduled_makeup_l": fmt_decimal(_dec(ws["makeup_l"])),
            "power_coupled_water_shortfall_l": fmt_decimal(_dec(ws["shortfall_l"])),
            "initial_stock_l": fmt_decimal(_dec(ws["initial_stock_l"])),
            "minimum_end_stock_l": fmt_decimal(_dec(ws["minimum_end_stock_l"])),
            "final_stock_l": fmt_decimal(_dec(ws["final_stock_l"])),
            "final_stock_minus_reserve_l": fmt_decimal(_dec(ws["final_stock_minus_reserve_l"])),
            "below_reserve_intervals": int(ws["below_reserve_intervals"]),
            "uncoupled_critical_load_shed_kwh": fmt_decimal(_dec(es["shed_critical_kwh"])),
            "solar_available_kwh": fmt_decimal(_dec(es["solar_available_kwh"])),
            "curtailed_solar_kwh": fmt_decimal(_dec(es["solar_curtailed_kwh"])),
        }

    assert baseline_sim_res is not None

    # Cross-check Florida compound microgrid stress water shortfalls and bio-lab dilution penalties.
    scens = stress_doc["scenarios"]
    base_mid = scens["base_midday_deferrable"]["profiles"]
    plus1_mid = scens["plus1_pocket_pal_midday_deferrable"]["profiles"]
    base_bio = scens["base_bio_continuous_24h"]["profiles"]
    plus1_bio = scens["plus1_pocket_pal_bio_continuous_24h"]["profiles"]

    dry_mid_os = {c["case_id"]: c for c in base_mid["dry_season"]["outage_sensitivity"]}
    dry_bio_os = {c["case_id"]: c for c in base_bio["dry_season"]["outage_sensitivity"]}

    # Strict equality checks between fresh simulate_day replay and frozen compound-microgrid-stress.json.
    for pid, stress_val in (
        ("baseline", base_mid["baseline"]["battery_and_outage_impact"]["uncoupled_water_power_coupled_shortfall_l"]),
        ("wet_season", base_mid["wet_season"]["battery_and_outage_impact"]["uncoupled_water_power_coupled_shortfall_l"]),
        ("dry_season_nominal", base_mid["dry_season"]["battery_and_outage_impact"]["uncoupled_water_power_coupled_shortfall_l"]),
        ("dry_2h_contingency_1500_1700", dry_mid_os["dry_2h_contingency_1500_1700"]["uncoupled_water_power_coupled_shortfall_l"]),
        ("dry_4h_storm_1500_1900", dry_mid_os["dry_4h_storm_1500_1900"]["uncoupled_water_power_coupled_shortfall_l"]),
    ):
        if sim_profiles[pid]["power_coupled_water_shortfall_l"] != stress_val:
            raise ContractError(
                f"Florida {pid} water shortfall replay ({sim_profiles[pid]['power_coupled_water_shortfall_l']}) "
                f"!= compound-microgrid-stress.json ({stress_val})"
            )

    # Cross-check Florida overlay CSV values against compound-microgrid-stress.json & replay.
    for col, expected_val in (
        ("florida_solar_baseline_kwh_d", sim_profiles["baseline"]["solar_available_kwh"]),
        ("florida_solar_wet_kwh_d", sim_profiles["wet_season"]["solar_available_kwh"]),
        ("florida_solar_dry_kwh_d", sim_profiles["dry_season_nominal"]["solar_available_kwh"]),
        ("florida_curtailed_baseline_kwh_d", sim_profiles["baseline"]["curtailed_solar_kwh"]),
        ("florida_curtailed_wet_kwh_d", sim_profiles["wet_season"]["curtailed_solar_kwh"]),
        ("florida_curtailed_dry_kwh_d", sim_profiles["dry_season_nominal"]["curtailed_solar_kwh"]),
        (
            "florida_compound_midday_base_kwh_d",
            stress_doc["campus_load_catalog"]["compound_totals"]["base_midday_reserved_kwh_per_day"],
        ),
        (
            "florida_compound_midday_plus1_kwh_d",
            stress_doc["campus_load_catalog"]["compound_totals"]["plus1_midday_reserved_kwh_per_day"],
        ),
    ):
        actual_csv = fmt_decimal(_parse_nonneg_dec(fl_overlay_row[col], f"overlay[florida].{col}"))
        if actual_csv != expected_val:
            raise ContractError(
                f"energy-thermal-overlay.csv Florida column {col} ({actual_csv}) != expected ({expected_val})"
            )

    # Attach bio-lab continuous-24h storm water dilution penalties to the 3 4-hour storm profiles.
    storm_water_comparison = {
        "baseline_4h_storm": {
            "uncoupled_and_midday_deferrable_shortfall_l": sim_profiles["baseline"]["power_coupled_water_shortfall_l"],
            "bio_continuous_24h_shortfall_l": base_bio["baseline"]["battery_and_outage_impact"]["coupled_water_power_coupled_shortfall_l"],
            "bio_continuous_24h_incremental_shortfall_l": base_bio["baseline"]["battery_and_outage_impact"]["incremental_water_shortfall_l"],
            "midday_deferrable_incremental_shortfall_l": base_mid["baseline"]["battery_and_outage_impact"]["incremental_water_shortfall_l"],
            "plus1_midday_deferrable_incremental_shortfall_l": plus1_mid["baseline"]["battery_and_outage_impact"]["incremental_water_shortfall_l"],
            "plus1_bio_continuous_24h_shortfall_l": plus1_bio["baseline"]["battery_and_outage_impact"]["coupled_water_power_coupled_shortfall_l"],
        },
        "wet_season_4h_storm": {
            "uncoupled_and_midday_deferrable_shortfall_l": sim_profiles["wet_season"]["power_coupled_water_shortfall_l"],
            "bio_continuous_24h_shortfall_l": base_bio["wet_season"]["battery_and_outage_impact"]["coupled_water_power_coupled_shortfall_l"],
            "bio_continuous_24h_incremental_shortfall_l": base_bio["wet_season"]["battery_and_outage_impact"]["incremental_water_shortfall_l"],
            "midday_deferrable_incremental_shortfall_l": base_mid["wet_season"]["battery_and_outage_impact"]["incremental_water_shortfall_l"],
            "plus1_midday_deferrable_incremental_shortfall_l": plus1_mid["wet_season"]["battery_and_outage_impact"]["incremental_water_shortfall_l"],
            "plus1_bio_continuous_24h_shortfall_l": plus1_bio["wet_season"]["battery_and_outage_impact"]["coupled_water_power_coupled_shortfall_l"],
        },
        "dry_4h_storm_1500_1900": {
            "uncoupled_and_midday_deferrable_shortfall_l": sim_profiles["dry_4h_storm_1500_1900"]["power_coupled_water_shortfall_l"],
            "bio_continuous_24h_shortfall_l": dry_bio_os["dry_4h_storm_1500_1900"]["coupled_water_power_coupled_shortfall_l"],
            "bio_continuous_24h_incremental_shortfall_l": dry_bio_os["dry_4h_storm_1500_1900"]["incremental_water_shortfall_l"],
            "midday_deferrable_incremental_shortfall_l": dry_mid_os["dry_4h_storm_1500_1900"]["incremental_water_shortfall_l"],
            "plus1_midday_deferrable_incremental_shortfall_l": {
                c["case_id"]: c for c in plus1_mid["dry_season"]["outage_sensitivity"]
            }["dry_4h_storm_1500_1900"]["incremental_water_shortfall_l"],
            "plus1_bio_continuous_24h_shortfall_l": {
                c["case_id"]: c for c in plus1_bio["dry_season"]["outage_sensitivity"]
            }["dry_4h_storm_1500_1900"]["coupled_water_power_coupled_shortfall_l"],
        },
    }

    # Nutrient / chemical inventory audit directly from simulate_day output.
    nutrient_records: list[dict[str, Any]] = []
    deficit_alert_names: list[str] = []
    for item in baseline_sim_res["chemical_inventory"]:
        stock = _dec(item["stock_amount"])
        reserve = _dec(item["reserve_amount"])
        delta = _dec(item["stock_minus_reserve"])
        is_deficit = item["reserve_status"] == "BELOW_RESERVE"
        if is_deficit:
            deficit_alert_names.append(item["name"])
        nutrient_records.append(
            {
                "name": item["name"],
                "unit": item["unit"],
                "stock_amount": fmt_decimal(stock),
                "reserve_amount": fmt_decimal(reserve),
                "stock_minus_reserve": fmt_decimal(delta),
                "deficit_to_reserve": fmt_decimal(-delta) if delta < 0 else "0",
                "reserve_status": item["reserve_status"],
                "deficit_alert": is_deficit,
                "provenance": item["provenance"],
                "source_label": item["source_label"],
            }
        )
    if len(nutrient_records) != 2 or len(deficit_alert_names) != 1:
        raise ContractError(
            "expected exactly 2 Florida nutrient inventory items with 1 BELOW_RESERVE deficit alert (Nutrient salt B)"
        )

    # Seasonal parcel hours from frozen farm-operations-tasks.json.
    fl_seasonal = farm_tasks_doc.get("summary", {})
    fl_base_hrs = _dec(fl_seasonal["baseline_hours_per_week_total"])
    fl_wet_hrs = _dec(fl_seasonal["wet_season_hours_per_week_total"])
    fl_dry_hrs = _dec(fl_seasonal["dry_season_hours_per_week_total"])
    seasonal_parcel_hours = {
        "baseline_hours_per_week": fmt_decimal(fl_base_hrs),
        "wet_season_hours_per_week": fmt_decimal(fl_wet_hrs),
        "dry_season_hours_per_week": fmt_decimal(fl_dry_hrs),
        "wet_season_months": int(WET_SEASON_MONTH_COUNT),
        "dry_season_months": int(DRY_SEASON_MONTH_COUNT),
        "annual_weighted_conservation_matches_baseline": (
            fmt_decimal(
                (
                    WET_SEASON_MONTH_COUNT * fl_wet_hrs
                    + DRY_SEASON_MONTH_COUNT * fl_dry_hrs
                )
                / TOTAL_MONTH_COUNT
            )
            == fmt_decimal(fl_base_hrs)
        ),
        "source_ref": "examples/settlement-003/farm-operations-tasks.json",
    }

    return {
        "regime_id": REGIME_FLORIDA_OPEN_AIR,
        "label": "Terrestrial open-air subtropical parcel & elevated grow-hall campus (earth-surface-rural-florida)",
        "site_ids": [FLORIDA_SITE_ID],
        "tier": "terrestrial_field_site",
        "water_model": {
            "source_fixture": "config/florida-elevated-humid-storm.json",
            "coupling_model": RECOVERY_COUPLING_MODEL,
            "recovery_power_load": water_cfg["recovery_power_load"],
            "recovery_power_load_kw": fmt_decimal(pump_skid_kw),
            "tank_capacity_l": fmt_decimal(tank_capacity_l),
            "initial_stock_l": fmt_decimal(initial_stock_l),
            "reserve_l": fmt_decimal(reserve_l),
            "withdrawal_l_per_hour": fmt_decimal(withdrawal_l_h),
            "daily_requested_withdrawal_l": fmt_decimal(withdrawal_l_h * Decimal("24")),
            "pump_skid_recovery_l_per_hour": fmt_decimal(recovery_series[0]),
            "daily_scheduled_recovery_l": fmt_decimal(sum(recovery_series, Decimal("0"))),
            "nominal_makeup_l_per_hour": fmt_decimal(makeup_series[0]),
            "storm_outage_makeup_l_per_hour": fmt_decimal(makeup_series[15]),
            "post_storm_recovery_makeup_l_per_hour": fmt_decimal(makeup_series[19]),
            "daily_scheduled_makeup_l": fmt_decimal(sum(makeup_series, Decimal("0"))),
            "seasonal_and_outage_water_profiles": sim_profiles,
            "compound_microgrid_storm_water_comparison": storm_water_comparison,
            "status": "declared_assumption",
        },
        "thermal_and_microgrid_coupling": {
            "source_ref": "examples/settlement-005/compound-microgrid-stress.json",
            "compound_microgrid_stress_sha256": PINNED_COMPOUND_STRESS_V5_SHA256,
            "thermal_control_mode": "elevated_humid_dehumidification_and_convective_cooling",
            "dehumidification_kw_by_season": {
                "baseline": "15",
                "wet_season": "18",
                "dry_season": "13.5",
            },
            "solar_available_kwh_per_day": {
                "baseline": sim_profiles["baseline"]["solar_available_kwh"],
                "wet_season": sim_profiles["wet_season"]["solar_available_kwh"],
                "dry_season": sim_profiles["dry_season_nominal"]["solar_available_kwh"],
            },
            "curtailed_solar_kwh_per_day": {
                "baseline": sim_profiles["baseline"]["curtailed_solar_kwh"],
                "wet_season": sim_profiles["wet_season"]["curtailed_solar_kwh"],
                "dry_season": sim_profiles["dry_season_nominal"]["curtailed_solar_kwh"],
            },
            "compound_midday_base_kwh_per_day": stress_doc["campus_load_catalog"]["compound_totals"]["base_midday_reserved_kwh_per_day"],
            "compound_midday_plus1_pocket_pal_kwh_per_day": stress_doc["campus_load_catalog"]["compound_totals"]["plus1_midday_reserved_kwh_per_day"],
            "wet_season_curtailed_share_base_pct": base_mid["wet_season"]["daily_coupling"]["compound_share_of_curtailed_solar_pct"],
            "wet_season_curtailed_headroom_base_kwh_per_day": base_mid["wet_season"]["daily_coupling"]["curtailed_solar_headroom_kwh"],
            "wet_season_curtailed_share_plus1_pct": plus1_mid["wet_season"]["daily_coupling"]["compound_share_of_curtailed_solar_pct"],
            "wet_season_curtailed_headroom_plus1_kwh_per_day": plus1_mid["wet_season"]["daily_coupling"]["curtailed_solar_headroom_kwh"],
            "bioprinting_continuous_24h_4h_storm_critical_shed_penalty_kwh": stress_doc["campus_load_catalog"]["compound_totals"]["bioprinting_4h_storm_outage_kwh"],
            "oce_workshop_reference_kwh_per_day": fmt_decimal(
                _parse_nonneg_dec(fl_overlay_row["oce_workshop_ref_kwh_d"], "overlay[florida].oce_workshop_ref_kwh_d")
            ),
            "pocket_pal_charging": _extract_pocket_pal_overlay(fl_overlay_row, FLORIDA_SITE_ID),
            "targeted_relief_adds_zero_pocket_pal_units": True,
            "status": "declared_assumption",
        },
        "nutrient_inventory_audit": {
            "source_fixture": "config/florida-elevated-humid-storm.json",
            "metadata_only_no_dosing_recipe": True,
            "item_count": len(nutrient_records),
            "deficit_alert_count": len(deficit_alert_names),
            "deficit_alert_active": bool(deficit_alert_names),
            "deficit_alert_items": deficit_alert_names,
            "items": nutrient_records,
            "note": (
                "Synthetic stock-vs-reserve metadata only (no supplier assay, mixing, "
                "or crop dosing recommendation). Nutrient salt A (30 kg >= 12 kg reserve) "
                "is AT_OR_ABOVE_RESERVE (+18 kg margin); Nutrient salt B (9 kg < 12 kg "
                "reserve) triggers a BELOW_RESERVE DEFICIT ALERT (-3 kg shortfall)."
            ),
        },
        "seasonal_parcel_hours": seasonal_parcel_hours,
    }


def _build_enclosed_cea_regime(
    *,
    s2_cea_profiles: dict[str, dict[str, Any]],
    overlay_by_site: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Build Regime 2 (6 enclosed CEA habitats) coupled to settlement-002 & energy-thermal-overlay.csv."""
    sites_out: list[dict[str, Any]] = []
    water_vals: list[Decimal] = []
    elec_vals: list[Decimal] = []
    kcal_vals: list[Decimal] = []
    farm_share_vals: list[Decimal] = []

    for sid in ENCLOSED_CEA_SITES:
        prof = s2_cea_profiles[sid]
        ov = overlay_by_site[sid]
        tier_info = ENCLOSED_CEA_SCALE_TIERS[sid]

        farm_elec = prof["electricity_kwh_per_day"]
        farm_water = prof["water_makeup_l_per_day"]
        farm_area = prof["floor_area_m2"]
        farm_kcal = prof["reference_food_kcal_per_day"]
        farm_avg_kw = farm_elec / Decimal("24")

        s2_supply = _parse_nonneg_dec(ov["settlement_002_elec_supply_kwh_d"], f"overlay[{sid}].supply")
        s2_demand = _parse_nonneg_dec(ov["settlement_002_elec_demand_kwh_d"], f"overlay[{sid}].demand")
        s2_net = _parse_signed_dec(ov["settlement_002_elec_net_kwh_d"], f"overlay[{sid}].net")
        pruned_elec = _parse_nonneg_dec(ov["pruned_retired_elec_demand_kwh_d"], f"overlay[{sid}].pruned")
        adj_demand = _parse_nonneg_dec(ov["adjusted_14_repo_elec_demand_kwh_d"], f"overlay[{sid}].adj_demand")
        adj_net = _parse_signed_dec(ov["adjusted_14_repo_elec_net_kwh_d"], f"overlay[{sid}].adj_net")
        oce_ref = _parse_nonneg_dec(ov["oce_workshop_ref_kwh_d"], f"overlay[{sid}].oce_ref")

        if fmt_decimal(s2_demand - pruned_elec) != fmt_decimal(adj_demand):
            raise ContractError(
                f"overlay[{sid}] adjusted_14_repo_elec_demand != settlement_002_elec_demand - pruned_retired"
            )
        if fmt_decimal(s2_supply - adj_demand) != fmt_decimal(adj_net):
            raise ContractError(
                f"overlay[{sid}] adjusted_14_repo_elec_net != supply - adjusted_demand"
            )

        farm_share_frac_str, farm_share_pct_str = _ratio_str(farm_elec, adj_demand)
        kcal_per_kwh = farm_kcal / farm_elec
        kcal_per_l = farm_kcal / farm_water

        water_vals.append(farm_water)
        elec_vals.append(farm_elec)
        kcal_vals.append(farm_kcal)
        farm_share_vals.append(farm_elec / adj_demand)

        sites_out.append(
            {
                "site_id": sid,
                "tier": ov["tier"].strip(),
                "cea_scale_tier": tier_info["tier_id"],
                "cea_scale_factor": tier_info["scale_factor"],
                "cea_zone_count": tier_info["zones"],
                "applicability": prof["applicability"],
                "water_makeup_l_per_day": fmt_decimal(farm_water),
                "farm_led_and_cea_electricity_kwh_per_day": fmt_decimal(farm_elec),
                "farm_continuous_thermal_equiv_kw": fmt_decimal(farm_avg_kw),
                "floor_area_m2": fmt_decimal(farm_area),
                "reference_food_kcal_per_day": fmt_decimal(farm_kcal),
                "synthetic_kcal_per_kwh": fmt_decimal(kcal_per_kwh),
                "synthetic_kcal_per_l_makeup": fmt_decimal(kcal_per_l),
                "energy_thermal_overlay": {
                    "settlement_002_elec_supply_kwh_per_day": fmt_decimal(s2_supply),
                    "settlement_002_elec_demand_kwh_per_day": fmt_decimal(s2_demand),
                    "settlement_002_elec_net_kwh_per_day": fmt_decimal(s2_net),
                    "pruned_retired_elec_demand_kwh_per_day": fmt_decimal(pruned_elec),
                    "adjusted_14_repo_elec_demand_kwh_per_day": fmt_decimal(adj_demand),
                    "adjusted_14_repo_elec_net_kwh_per_day": fmt_decimal(adj_net),
                    "farm_share_of_adjusted_14_repo_elec_demand_fraction": farm_share_frac_str,
                    "farm_share_of_adjusted_14_repo_elec_demand_pct": farm_share_pct_str,
                    "oce_workshop_ref_kwh_per_day": fmt_decimal(oce_ref),
                    "pocket_pal_charging": _extract_pocket_pal_overlay(ov, sid),
                    "overlay_note": ov["overlay_note"].strip(),
                },
                "nutrient_loop_status": "not_assessed",
                "source_refs": [
                    "examples/settlement-002/contribution.json",
                    "examples/settlement-005/allocation/energy-thermal-overlay.csv",
                ],
            }
        )

    return {
        "regime_id": REGIME_ENCLOSED_CEA,
        "label": "Six enclosed controlled-environment agriculture (CEA) habitats across 3 scale tiers",
        "site_ids": list(ENCLOSED_CEA_SITES),
        "site_count": len(ENCLOSED_CEA_SITES),
        "range_summary": {
            "water_makeup_min_l_per_day": fmt_decimal(min(water_vals)),
            "water_makeup_max_l_per_day": fmt_decimal(max(water_vals)),
            "farm_led_electricity_min_kwh_per_day": fmt_decimal(min(elec_vals)),
            "farm_led_electricity_max_kwh_per_day": fmt_decimal(max(elec_vals)),
            "farm_continuous_thermal_equiv_min_kw": fmt_decimal(min(elec_vals) / Decimal("24")),
            "farm_continuous_thermal_equiv_max_kw": fmt_decimal(max(elec_vals) / Decimal("24")),
            "reference_food_min_kcal_per_day": fmt_decimal(min(kcal_vals)),
            "reference_food_max_kcal_per_day": fmt_decimal(max(kcal_vals)),
            "farm_share_of_adjusted_14_repo_elec_demand_min_pct": _pct_from_fraction(min(farm_share_vals)),
            "farm_share_of_adjusted_14_repo_elec_demand_max_pct": _pct_from_fraction(max(farm_share_vals)),
            "incompatible_site_envelopes_note": (
                "Per-site electrical, water, thermal, and food figures belong to independent "
                "habitat envelopes and are never combined into a single shared physical bus."
            ),
        },
        "nutrient_coupling_note": (
            "All 6 enclosed CEA habitats require closed-loop hydroponic nutrient-salt supply, "
            "EC/pH monitoring, and biofilm/purge control; per-site chemical salt mass balances "
            "remain not_assessed (no dosing recipes claimed; Florida FL-INV-B-002 illustrates "
            "reserve-threshold alerting structure only)."
        ),
        "sites": sites_out,
    }


def _build_deep_space_regime(
    *,
    ds_overlay_row: dict[str, str],
) -> dict[str, Any]:
    """Build Regime 3 (deep-space-ship capillary hydroponics, Ledgers 1, 2, 4) with 14-repo delta."""
    # 1. Exact first-principles Ledger 4 calculations.
    q_recirc_m3_s = DS_RECIRC_FLOW_L_D / Decimal("1000") / Decimal("86400")
    hyd_pump_w = (q_recirc_m3_s * DS_LOOP_DELTA_P_PA) / DS_HYDRO_PUMP_EFF
    hydro_delivery_kw = (hyd_pump_w + DS_CONTROL_DEGASSER_W) / Decimal("1000")
    hydro_delivery_kwh_d = hydro_delivery_kw * Decimal("24")

    sep_var_v2_kwh_d = DS_WATER_V2_L_D * DS_DISTILL_KWH_PER_L
    sep_total_v2_kwh_d = DS_SLURPER_BASE_KW * Decimal("24") + sep_var_v2_kwh_d
    sep_total_v2_kw = sep_total_v2_kwh_d / Decimal("24")

    sep_var_14_kwh_d = DS_WATER_14_REPO_L_D * DS_DISTILL_KWH_PER_L
    sep_total_14_kwh_d = DS_SLURPER_BASE_KW * Decimal("24") + sep_var_14_kwh_d
    sep_total_14_kw = sep_total_14_kwh_d / Decimal("24")

    crop_distill_kwh_d = DS_CROP_WATER_MAKEUP_L_D * DS_DISTILL_KWH_PER_L
    crop_distill_kw = crop_distill_kwh_d / Decimal("24")

    l4_total_v2_kw = hydro_delivery_kw + sep_total_v2_kw + DS_VENTILATION_8_ACH_KW
    l4_total_v2_kwh_d = l4_total_v2_kw * Decimal("24")
    l4_total_14_kw = hydro_delivery_kw + sep_total_14_kw + DS_VENTILATION_8_ACH_KW
    l4_total_14_kwh_d = l4_total_14_kw * Decimal("24")

    l4_delta_kw = l4_total_14_kw - l4_total_v2_kw
    l4_delta_kwh_d = l4_total_14_kwh_d - l4_total_v2_kwh_d

    crop_share_14_frac = DS_CROP_WATER_MAKEUP_L_D / DS_WATER_14_REPO_L_D
    crop_share_20_frac = DS_CROP_WATER_MAKEUP_L_D / DS_WATER_V2_L_D

    # 2. Exact first-principles Ledger 1 Stefan-Boltzmann radiator calculations.
    elec_kw_v2 = DS_ORBITAL_ELEC_V2_KWH_D / Decimal("24")
    elec_kw_14 = DS_ORBITAL_ELEC_14_REPO_KWH_D / Decimal("24")
    primary_heat_v2_kw = elec_kw_v2 + DS_CREW_METABOLIC_HEAT_KW
    primary_heat_14_kw = elec_kw_14 + DS_CREW_METABOLIC_HEAT_KW
    aug_heat_v2_kw = primary_heat_v2_kw + l4_total_v2_kw
    aug_heat_14_kw = primary_heat_14_kw + l4_total_14_kw

    # Strict cross-check against vendored energy-thermal-overlay.csv.
    for col, computed in (
        ("deep_space_primary_heat_kw_v2", primary_heat_v2_kw),
        ("deep_space_primary_heat_kw_14_repo", primary_heat_14_kw),
        ("deep_space_aug_heat_kw_v2", aug_heat_v2_kw),
        ("deep_space_aug_heat_kw_14_repo", aug_heat_14_kw),
        ("deep_space_water_l_d_v2", DS_WATER_V2_L_D),
        ("deep_space_water_l_d_14_repo", DS_WATER_14_REPO_L_D),
    ):
        csv_val = fmt_decimal(_parse_nonneg_dec(ds_overlay_row[col], f"overlay[deep-space-ship].{col}"))
        if csv_val != fmt_decimal(computed):
            raise ContractError(
                f"deep-space-ship {col} mismatch: computed {fmt_decimal(computed)} vs CSV {csv_val}"
            )

    sink_margin_cols = {
        Decimal("50"): (
            "deep_space_margin_50k_primary_kw_14_repo",
            "deep_space_margin_50k_aug_kw_14_repo",
        ),
        Decimal("200"): (
            "deep_space_margin_200k_primary_kw_14_repo",
            "deep_space_margin_200k_aug_kw_14_repo",
        ),
        Decimal("240"): (
            "deep_space_margin_240k_primary_kw_14_repo",
            "deep_space_margin_240k_aug_kw_14_repo",
        ),
    }

    radiator_cases: list[dict[str, Any]] = []
    for case_id, t_sink, note in _DS_SINK_CASES:
        flux_w_m2 = DS_EMISSIVITY * DS_SIGMA * (DS_RADIATOR_TEMP_K**4 - t_sink**4)
        q_rej_50m2_kw = flux_w_m2 * DS_NOMINAL_RADIATOR_AREA_M2 / Decimal("1000")

        prim_a_v2 = (primary_heat_v2_kw * Decimal("1000")) / flux_w_m2
        prim_a_14 = (primary_heat_14_kw * Decimal("1000")) / flux_w_m2
        prim_m_v2 = q_rej_50m2_kw - primary_heat_v2_kw
        prim_m_14 = q_rej_50m2_kw - primary_heat_14_kw

        aug_a_v2 = (aug_heat_v2_kw * Decimal("1000")) / flux_w_m2
        aug_a_14 = (aug_heat_14_kw * Decimal("1000")) / flux_w_m2
        aug_m_v2 = q_rej_50m2_kw - aug_heat_v2_kw
        aug_m_14 = q_rej_50m2_kw - aug_heat_14_kw

        p_col, a_col = sink_margin_cols[t_sink]
        csv_p_margin = fmt_decimal(_parse_signed_dec(ds_overlay_row[p_col], f"overlay[deep-space-ship].{p_col}"))
        csv_a_margin = fmt_decimal(_parse_signed_dec(ds_overlay_row[a_col], f"overlay[deep-space-ship].{a_col}"))
        if csv_p_margin != fmt_decimal(prim_m_14):
            raise ContractError(
                f"deep-space-ship {p_col} mismatch: computed {fmt_decimal(prim_m_14)} vs CSV {csv_p_margin}"
            )
        if csv_a_margin != fmt_decimal(aug_m_14):
            raise ContractError(
                f"deep-space-ship {a_col} mismatch: computed {fmt_decimal(aug_m_14)} vs CSV {csv_a_margin}"
            )

        radiator_cases.append(
            {
                "case_id": case_id,
                "sink_temperature_k": fmt_decimal(t_sink),
                "net_radiative_flux_w_per_m2": fmt_decimal(flux_w_m2),
                "nominal_50m2_rejected_kw": fmt_decimal(q_rej_50m2_kw),
                "primary_without_l4": {
                    "frozen_v2_20_repo_required_area_m2": fmt_decimal(prim_a_v2),
                    "active_14_repo_required_area_m2": fmt_decimal(prim_a_14),
                    "delta_required_area_m2": fmt_decimal(prim_a_14 - prim_a_v2),
                    "frozen_v2_20_repo_nominal_margin_kw": fmt_decimal(prim_m_v2),
                    "active_14_repo_nominal_margin_kw": fmt_decimal(prim_m_14),
                    "delta_nominal_margin_kw": fmt_decimal(prim_m_14 - prim_m_v2),
                    "active_14_repo_sufficient_at_50m2": prim_m_14 >= 0,
                },
                "augmented_with_l4_overhead": {
                    "frozen_v2_20_repo_required_area_m2": fmt_decimal(aug_a_v2),
                    "active_14_repo_required_area_m2": fmt_decimal(aug_a_14),
                    "delta_required_area_m2": fmt_decimal(aug_a_14 - aug_a_v2),
                    "frozen_v2_20_repo_nominal_margin_kw": fmt_decimal(aug_m_v2),
                    "active_14_repo_nominal_margin_kw": fmt_decimal(aug_m_14),
                    "delta_nominal_margin_kw": fmt_decimal(aug_m_14 - aug_m_v2),
                    "active_14_repo_sufficient_at_50m2": aug_m_14 >= 0,
                },
                "note": note,
            }
        )

    # 3. Exact Ledger 2 (zero_local_isru_collection) reserve sensitivity.
    water_reserve_cases: list[dict[str, Any]] = []
    nominal_75pct_14_days = Decimal("0")
    nominal_75pct_20_days = Decimal("0")
    for case_id, rec_frac in _DS_WATER_RECOVERY_CASES:
        dd_v2 = DS_WATER_V2_L_D * (Decimal("1") - rec_frac)
        dd_14 = DS_WATER_14_REPO_L_D * (Decimal("1") - rec_frac)
        days_v2 = DS_TANKED_WATER_L / dd_v2
        days_14 = DS_TANKED_WATER_L / dd_14
        if rec_frac == Decimal("0.75"):
            nominal_75pct_14_days = days_14
            nominal_75pct_20_days = days_v2
        water_reserve_cases.append(
            {
                "case_id": case_id,
                "recovery_fraction": fmt_decimal(rec_frac),
                "frozen_v2_20_repo_net_drawdown_l_per_day": fmt_decimal(dd_v2),
                "active_14_repo_net_drawdown_l_per_day": fmt_decimal(dd_14),
                "frozen_v2_20_repo_reserve_days": fmt_decimal(days_v2),
                "active_14_repo_reserve_days": fmt_decimal(days_14),
                "delta_reserve_days": fmt_decimal(days_14 - days_v2),
            }
        )

    o2_50pct_drawdown = DS_CREW_O2_KG_D * (Decimal("1") - DS_O2_NOMINAL_RECOVERY_FRAC)
    o2_50pct_reserve_days = DS_TANKED_O2_KG / o2_50pct_drawdown

    farm_cea_kw = DS_COMPACT_CEA_FARM_ELEC_KWH_D / Decimal("24")
    total_crop_thermal_kw = farm_cea_kw + hydro_delivery_kw + crop_distill_kw
    farm_share_prim_frac, farm_share_prim_pct = _ratio_str(farm_cea_kw, primary_heat_14_kw)
    crop_share_aug_frac, crop_share_aug_pct = _ratio_str(total_crop_thermal_kw, aug_heat_14_kw)

    return {
        "regime_id": REGIME_DEEP_SPACE_CAPILLARY,
        "label": "Deep-space transit microgravity porous-tube capillary hydroponics (deep-space-ship)",
        "site_ids": [DEEP_SPACE_SITE_ID],
        "tier": "comparative_transit_ledger",
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "frozen_ledgers_source": {
            "repo": PINNED_HUB_REPO,
            "path": "examples/settlement-004/deep-space-ship-ledgers-v2.json",
            "bytes": PINNED_DEEP_SPACE_LEDGERS_V2_BYTES,
            "sha256": PINNED_DEEP_SPACE_LEDGERS_V2_SHA256,
            "modified": False,
            "canonical_ledger_index": dict(CANONICAL_DEEP_SPACE_LEDGER_INDEX),
            "coupled_ledgers": [
                "ledger_1:deep_space_radiator_sink",
                "ledger_2:zero_local_isru_collection",
                "ledger_4:microgravity_fluid_and_ventilation_separation",
            ],
            "non_coupled_reference_ledgers": [
                "ledger_3:tanked_propellant_and_consumable_resupply_mass",
                "ledger_5:radiation_shielding_and_dose_budget",
            ],
        },
        "ledger_1_deep_space_radiator_sink": {
            "ledger_number": 1,
            "ledger_id": CANONICAL_DEEP_SPACE_LEDGER_INDEX["ledger_1"],
            "category": "thermal",
            "formula": "Q = emissivity * sigma * A * (T_r^4 - T_sink^4); A_req = Q_load / (emissivity * sigma * (T_r^4 - T_sink^4))",
            "stefan_boltzmann_sigma_exact_str": DS_SIGMA_STR,
            "emissivity": fmt_decimal(DS_EMISSIVITY),
            "radiator_temperature_k": fmt_decimal(DS_RADIATOR_TEMP_K),
            "nominal_radiator_area_m2": fmt_decimal(DS_NOMINAL_RADIATOR_AREA_M2),
            "residents": DS_RESIDENTS,
            "crew_metabolic_heat_kw": fmt_decimal(DS_CREW_METABOLIC_HEAT_KW),
            "electrical_reference_kwh_per_day": {
                "frozen_v2_20_repo": fmt_decimal(DS_ORBITAL_ELEC_V2_KWH_D),
                "pruned_retired_demand": fmt_decimal(DS_PRUNED_RETIRED_ELEC_KWH_D),
                "pruned_retired_repos": ["organoid-oxygen-lab", "organoid-phenotyping"],
                "active_14_repo": fmt_decimal(DS_ORBITAL_ELEC_14_REPO_KWH_D),
                "delta": fmt_decimal(-DS_PRUNED_RETIRED_ELEC_KWH_D),
            },
            "heat_loads_kw": {
                "primary_without_l4_frozen_v2_20_repo": fmt_decimal(primary_heat_v2_kw),
                "primary_without_l4_active_14_repo": fmt_decimal(primary_heat_14_kw),
                "primary_delta_14_vs_20_repo": fmt_decimal(primary_heat_14_kw - primary_heat_v2_kw),
                "augmented_with_l4_frozen_v2_20_repo": fmt_decimal(aug_heat_v2_kw),
                "augmented_with_l4_active_14_repo": fmt_decimal(aug_heat_14_kw),
                "augmented_delta_14_vs_20_repo": fmt_decimal(aug_heat_14_kw - aug_heat_v2_kw),
            },
            "crop_thermal_attribution_14_repo": {
                "compact_cea_farm_electrical_kwh_per_day": fmt_decimal(DS_COMPACT_CEA_FARM_ELEC_KWH_D),
                "compact_cea_farm_thermal_equiv_kw": fmt_decimal(farm_cea_kw),
                "ledger_4_hydroponic_delivery_kw": fmt_decimal(hydro_delivery_kw),
                "ledger_4_crop_variable_distillation_kw": fmt_decimal(crop_distill_kw),
                "total_crop_attributable_thermal_kw": fmt_decimal(total_crop_thermal_kw),
                "farm_share_of_primary_heat_fraction": farm_share_prim_frac,
                "farm_share_of_primary_heat_pct": farm_share_prim_pct,
                "total_crop_share_of_augmented_heat_fraction": crop_share_aug_frac,
                "total_crop_share_of_augmented_heat_pct": crop_share_aug_pct,
            },
            "sink_temperature_sensitivity": radiator_cases,
            "pocket_pal_targeted_vs_full_thermal_overlay": {
                **_extract_pocket_pal_overlay(ds_overlay_row, DEEP_SPACE_SITE_ID),
                "targeted_relief_adds_zero_pocket_pal_units": True,
                "targeted_relief_extra_transit_thermal_load_w": "0",
            },
            "status": "declared_assumption",
        },
        "ledger_2_zero_local_isru_collection": {
            "ledger_number": 2,
            "ledger_id": CANONICAL_DEEP_SPACE_LEDGER_INDEX["ledger_2"],
            "category": "resource_supply",
            "zero_local_isru": True,
            "local_water_l_per_hour": "0",
            "local_o2_kg_per_hour": "0",
            "local_regolith_kg_per_hour": "0",
            "declared_tanked_water_reserve_l": fmt_decimal(DS_TANKED_WATER_L),
            "declared_tanked_o2_reserve_kg": fmt_decimal(DS_TANKED_O2_KG),
            "crew_o2_demand_kg_per_day": fmt_decimal(DS_CREW_O2_KG_D),
            "water_throughput_l_per_day": {
                "habitat_condensate_and_wastewater": fmt_decimal(DS_HABITAT_WATER_L_D),
                "crop_hydroponic_makeup": fmt_decimal(DS_CROP_WATER_MAKEUP_L_D),
                "frozen_v2_20_repo_biolab_aqueous_return": fmt_decimal(DS_BIOLAB_WATER_V2_L_D),
                "active_14_repo_biolab_aqueous_return": "0",
                "pruned_retired_water_repos": ["organoid-oxygen-lab"],
                "frozen_v2_20_repo_total": fmt_decimal(DS_WATER_V2_L_D),
                "active_14_repo_total": fmt_decimal(DS_WATER_14_REPO_L_D),
                "delta_14_vs_20_repo": fmt_decimal(DS_WATER_14_REPO_L_D - DS_WATER_V2_L_D),
                "crop_share_14_repo_fraction": fmt_decimal(crop_share_14_frac),
                "crop_share_14_repo_pct": fmt_decimal(crop_share_14_frac * Decimal("100")),
                "crop_share_14_repo_pct_4dp_display": f"{(crop_share_14_frac * Decimal('100')):.4f}%",
                "crop_share_20_repo_fraction": fmt_decimal(crop_share_20_frac),
                "crop_share_20_repo_pct": fmt_decimal(crop_share_20_frac * Decimal("100")),
                "crop_share_20_repo_pct_4dp_display": f"{(crop_share_20_frac * Decimal('100')):.4f}%",
            },
            "water_reserve_sensitivity": water_reserve_cases,
            "nominal_partial_closure_summary": {
                "water_recovery_fraction": "0.75",
                "o2_recovery_fraction": fmt_decimal(DS_O2_NOMINAL_RECOVERY_FRAC),
                "o2_net_drawdown_kg_per_day": fmt_decimal(o2_50pct_drawdown),
                "o2_reserve_days": fmt_decimal(o2_50pct_reserve_days),
                "water_reserve_days_20_repo": fmt_decimal(nominal_75pct_20_days),
                "water_reserve_days_14_repo": fmt_decimal(nominal_75pct_14_days),
                "water_reserve_delta_days": fmt_decimal(nominal_75pct_14_days - nominal_75pct_20_days),
                "limiting_consumable": "oxygen",
                "transit_endurance_bound_days": fmt_decimal(o2_50pct_reserve_days),
                "note": (
                    "At nominal 75% H2O / 50% O2 partial closure under Ledger 2 "
                    "(zero_local_isru_collection), 14-repo tanked water reserve rises from "
                    "257.397911 to 258.116556 days (+0.718645 d), while transit endurance "
                    "remains O2-limited at 238.095238 days."
                ),
            },
            "status": "declared_assumption",
        },
        "ledger_4_microgravity_fluid_and_ventilation_separation": {
            "ledger_number": 4,
            "ledger_id": CANONICAL_DEEP_SPACE_LEDGER_INDEX["ledger_4"],
            "category": "eclss_fluid_mechanics",
            "natural_convection_buoyancy_g": "0",
            "capillary_hydroponics": {
                "delivery_mechanism": "porous_tube_capillary_negative_matric_pressure",
                "net_crop_water_makeup_l_per_day": fmt_decimal(DS_CROP_WATER_MAKEUP_L_D),
                "recirculation_multiplier": fmt_decimal(DS_RECIRC_MULTIPLIER),
                "recirculation_flow_l_per_day": fmt_decimal(DS_RECIRC_FLOW_L_D),
                "recirculation_flow_l_per_hour": fmt_decimal(DS_RECIRC_FLOW_L_H),
                "matric_suction_min_kpa": fmt_decimal(DS_MATRIC_SUCTION_MIN_KPA),
                "matric_suction_nominal_kpa": fmt_decimal(DS_MATRIC_SUCTION_NOMINAL_KPA),
                "matric_suction_max_kpa": fmt_decimal(DS_MATRIC_SUCTION_MAX_KPA),
                "porous_tube_bubble_point_kpa": fmt_decimal(DS_BUBBLE_POINT_KPA),
                "hydraulic_pumping_power_w": fmt_decimal(hyd_pump_w),
                "control_and_membrane_degasser_power_w": fmt_decimal(DS_CONTROL_DEGASSER_W),
                "hydroponic_delivery_power_kw": fmt_decimal(hydro_delivery_kw),
                "hydroponic_delivery_power_kw_display": f"{hydro_delivery_kw:.6f} kW",
                "hydroponic_delivery_energy_kwh_per_day": fmt_decimal(hydro_delivery_kwh_d),
            },
            "rotary_two_phase_separator": {
                "slurper_continuous_base_kw": fmt_decimal(DS_SLURPER_BASE_KW),
                "centrifugal_distillation_specific_kwh_per_l": fmt_decimal(DS_DISTILL_KWH_PER_L),
                "frozen_v2_20_repo_throughput_l_per_day": fmt_decimal(DS_WATER_V2_L_D),
                "frozen_v2_20_repo_energy_kwh_per_day": fmt_decimal(sep_total_v2_kwh_d),
                "frozen_v2_20_repo_power_kw": fmt_decimal(sep_total_v2_kw),
                "active_14_repo_throughput_l_per_day": fmt_decimal(DS_WATER_14_REPO_L_D),
                "active_14_repo_energy_kwh_per_day": fmt_decimal(sep_total_14_kwh_d),
                "active_14_repo_power_kw": fmt_decimal(sep_total_14_kw),
                "delta_14_vs_20_repo_energy_kwh_per_day": fmt_decimal(sep_total_14_kwh_d - sep_total_v2_kwh_d),
                "delta_14_vs_20_repo_power_kw": fmt_decimal(sep_total_14_kw - sep_total_v2_kw),
                "crop_variable_distillation_energy_kwh_per_day": fmt_decimal(crop_distill_kwh_d),
                "crop_variable_distillation_power_kw": fmt_decimal(crop_distill_kw),
            },
            "forced_cabin_ventilation": {
                "nominal_ach": "8",
                "power_kw": fmt_decimal(DS_VENTILATION_8_ACH_KW),
                "energy_kwh_per_day": fmt_decimal(DS_VENTILATION_8_ACH_KWH_D),
            },
            "combined_ledger_4_overhead": {
                "frozen_v2_20_repo_kw": fmt_decimal(l4_total_v2_kw),
                "frozen_v2_20_repo_kwh_per_day": fmt_decimal(l4_total_v2_kwh_d),
                "active_14_repo_kw": fmt_decimal(l4_total_14_kw),
                "active_14_repo_kwh_per_day": fmt_decimal(l4_total_14_kwh_d),
                "delta_14_vs_20_repo_kw": fmt_decimal(l4_delta_kw),
                "delta_14_vs_20_repo_kwh_per_day": fmt_decimal(l4_delta_kwh_d),
            },
            "status": "declared_assumption",
        },
        "nutrient_supply_note": (
            "Under Ledger 2 (zero_local_isru_collection) and Ledger 3 "
            "(tanked_propellant_and_consumable_resupply_mass), all hydroponic "
            "mineral nutrient salts must be launched and resupplied from Earth; "
            "per-salt flight mass and biofilm-fouling mitigation remain not_assessed "
            "(nutrient_dosing_recommendation_allowed=false)."
        ),
    }


def _extract_exact_farm_automation_absorption(
    *,
    cf_rows: list[dict[str, str]],
    scenario_site_order: list[str],
    ops_doc: dict[str, Any],
    overlay_by_site: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Extract exact per-task farm automation absorption across all 4 counterfactual scenarios."""
    expected_farm_units: dict[tuple[str, str], dict[str, Any]] = {}
    for task_def in ops_doc.get("tasks", []):
        for sid in task_def["site_ids"]:
            expected_farm_units[(sid, task_def["task_id"])] = task_def

    rows_by_scenario: dict[str, list[dict[str, str]]] = {sc: [] for sc in COUNTERFACTUAL_SCENARIO_ORDER}
    for idx, row in enumerate(cf_rows, start=2):
        sc = row["scenario_name"].strip()
        if sc not in rows_by_scenario:
            raise ContractError(
                f"counterfactual-task-assignments.csv line {idx}: unknown scenario_name {sc!r}"
            )
        rows_by_scenario[sc].append(row)

    scenario_row_counts = {sc: len(rows) for sc, rows in rows_by_scenario.items()}
    if len(set(scenario_row_counts.values())) != 1 or scenario_row_counts["baseline_r0"] == 0:
        raise ContractError(
            f"counterfactual-task-assignments.csv unequal scenario row counts: {scenario_row_counts}"
        )

    # Parse every row to verify conservation and extract every rural-florida-agriculture:* row.
    portfolio_scenarios: dict[str, Any] = {}
    farm_task_matrix: dict[tuple[str, str], dict[str, Any]] = {}
    site_scenario_stats: dict[str, dict[str, dict[str, Decimal | int]]] = {
        sid: {} for sid in scenario_site_order
    }
    regime_scenario_stats: dict[str, dict[str, dict[str, Decimal | int]]] = {
        rid: {} for rid in AGRICULTURAL_REGIME_IDS
    }
    same_fleet_overflow_tasks: list[dict[str, Any]] = []
    total_farm_rows_extracted = 0

    for sc in COUNTERFACTUAL_SCENARIO_ORDER:
        sc_rows = rows_by_scenario[sc]
        seen_keys: set[tuple[str, str]] = set()

        site_tot_dem = {sid: Decimal("0") for sid in scenario_site_order}
        site_tot_auto = {sid: Decimal("0") for sid in scenario_site_order}
        site_tot_crew = {sid: Decimal("0") for sid in scenario_site_order}
        site_tot_unalloc = {sid: Decimal("0") for sid in scenario_site_order}

        site_farm_cnt = {sid: 0 for sid in scenario_site_order}
        site_farm_dem = {sid: Decimal("0") for sid in scenario_site_order}
        site_farm_auto = {sid: Decimal("0") for sid in scenario_site_order}
        site_farm_crew = {sid: Decimal("0") for sid in scenario_site_order}
        site_farm_unalloc = {sid: Decimal("0") for sid in scenario_site_order}
        site_farm_freed = {sid: Decimal("0") for sid in scenario_site_order}

        farm_perf_hours = {pc: Decimal("0") for pc in PERFORMER_CLASSES}
        farm_safety_hours = {scls: {"demand": Decimal("0"), "auto": Decimal("0"), "crew": Decimal("0")} for scls in SAFETY_CLASSES}

        farm_units_seen: set[tuple[str, str]] = set()

        for row in sc_rows:
            sid = row["site_id"].strip()
            tid = row["task_id"].strip()
            repo = row["repo"].strip()
            zone = row["zone_id"].strip()
            if sid not in SITE_TO_REGIME:
                raise ContractError(f"counterfactual[{sc}]: unknown site_id {sid!r}")
            key = (sid, tid)
            if key in seen_keys:
                raise ContractError(f"counterfactual[{sc}]: duplicate (site_id, task_id) {key!r}")
            seen_keys.add(key)

            label = f"counterfactual[{sc},{sid},{tid}]"
            dem = _parse_nonneg_dec(row["demand_hours"], f"{label}.demand_hours")
            auto = _parse_nonneg_dec(row["automated_hours"], f"{label}.automated_hours")
            crew = _parse_nonneg_dec(row["crew_hours"], f"{label}.crew_hours")
            unalloc = _parse_nonneg_dec(row["unallocated_hours"], f"{label}.unallocated_hours")
            freed = _parse_signed_dec(row["crew_hours_freed_vs_baseline"], f"{label}.crew_hours_freed_vs_baseline")
            if auto + crew + unalloc != dem:
                raise ContractError(f"{label}: demand conservation violated ({auto}+{crew}+{unalloc} != {dem})")

            # Verify simulation-only non-readiness boundary flags on every CSV row.
            if not _parse_bool_str(row["counterfactual_simulation_only"], f"{label}.counterfactual_simulation_only"):
                raise ContractError(f"{label}: counterfactual_simulation_only must be true")
            if row["readiness"].strip() != "R0":
                raise ContractError(f"{label}: readiness must be R0, got {row['readiness']!r}")
            if _parse_bool_str(row["physical_operation_authorized"], f"{label}.physical_operation_authorized"):
                raise ContractError(f"{label}: physical_operation_authorized must be false")
            if _parse_bool_str(row["sterile_fluid_path"], f"{label}.sterile_fluid_path"):
                raise ContractError(f"{label}: sterile_fluid_path must be false")

            site_tot_dem[sid] += dem
            site_tot_auto[sid] += auto
            site_tot_crew[sid] += crew
            site_tot_unalloc[sid] += unalloc

            is_farm_repo = repo == REPO_NAME
            is_farm_zone = zone == ZONE_ID
            if is_farm_repo != is_farm_zone:
                raise ContractError(
                    f"{label}: repo/zone mismatch (repo={repo!r}, zone_id={zone!r})"
                )
            if not is_farm_repo:
                continue

            total_farm_rows_extracted += 1
            farm_units_seen.add(key)

            scls = row["safety_class"].strip()
            if scls not in SAFETY_CLASSES:
                raise ContractError(f"{label}: invalid safety_class {scls!r}")
            req_skills = _split_semicolon(row["required_skills"])
            perf_classes = _split_semicolon(row["assigned_performer_classes"])
            assigned_caps = _parse_assigned_capabilities(row["assigned_capabilities"], label)
            cap_sum = sum((Decimal(c["hours_per_week"]) for c in assigned_caps), Decimal("0"))
            if cap_sum != dem:
                raise ContractError(
                    f"{label}: assigned_capabilities hours ({cap_sum}) != demand_hours ({dem})"
                )
            for c in assigned_caps:
                farm_perf_hours[c["performer_class"]] += Decimal(c["hours_per_week"])

            site_farm_cnt[sid] += 1
            site_farm_dem[sid] += dem
            site_farm_auto[sid] += auto
            site_farm_crew[sid] += crew
            site_farm_unalloc[sid] += unalloc
            site_farm_freed[sid] += freed

            farm_safety_hours[scls]["demand"] += dem
            farm_safety_hours[scls]["auto"] += auto
            farm_safety_hours[scls]["crew"] += crew

            shifted = _parse_bool_str(
                row["performer_class_shifted_vs_baseline"],
                f"{label}.performer_class_shifted_vs_baseline",
            )

            if key not in farm_task_matrix:
                farm_task_matrix[key] = {
                    "site_id": sid,
                    "regime_id": SITE_TO_REGIME[sid],
                    "task_id": tid,
                    "repo": repo,
                    "zone_id": zone,
                    "safety_class": scls,
                    "required_skills": req_skills,
                    "demand_hours_per_week": fmt_decimal(dem),
                    "scenarios": {},
                }
            farm_task_matrix[key]["scenarios"][sc] = {
                "automated_hours": fmt_decimal(auto),
                "crew_hours": fmt_decimal(crew),
                "unallocated_hours": fmt_decimal(unalloc),
                "crew_hours_freed_vs_baseline": fmt_decimal(freed),
                "assigned_performer_classes": perf_classes,
                "assigned_capabilities": assigned_caps,
                "performer_class_shifted_vs_baseline": shifted,
            }

            if sc == "post_cap_inc_same_fleet" and crew > 0:
                same_fleet_overflow_tasks.append(
                    {
                        "site_id": sid,
                        "regime_id": SITE_TO_REGIME[sid],
                        "task_id": tid,
                        "safety_class": scls,
                        "required_skills": req_skills,
                        "demand_hours": fmt_decimal(dem),
                        "automated_hours": fmt_decimal(auto),
                        "crew_overflow_hours": fmt_decimal(crew),
                        "crew_hours_freed_vs_baseline": fmt_decimal(freed),
                        "assigned_performer_classes": perf_classes,
                        "assigned_capabilities": assigned_caps,
                    }
                )

        if farm_units_seen != set(expected_farm_units.keys()):
            raise ContractError(
                f"counterfactual[{sc}]: farm (site_id, task_id) set does not match operations-contribution.json"
            )
        for key in farm_units_seen:
            tdef = expected_farm_units[key]
            if farm_task_matrix[key]["demand_hours_per_week"] != tdef["hours_per_week"]:
                raise ContractError(
                    f"counterfactual[{sc}] {key}: demand_hours drifted from operations-contribution.json"
                )

        port_all_dem = sum(site_tot_dem.values(), Decimal("0"))
        port_all_auto = sum(site_tot_auto.values(), Decimal("0"))
        port_all_crew = sum(site_tot_crew.values(), Decimal("0"))
        port_all_unalloc = sum(site_tot_unalloc.values(), Decimal("0"))

        port_farm_dem = sum(site_farm_dem.values(), Decimal("0"))
        port_farm_auto = sum(site_farm_auto.values(), Decimal("0"))
        port_farm_crew = sum(site_farm_crew.values(), Decimal("0"))
        port_farm_unalloc = sum(site_farm_unalloc.values(), Decimal("0"))
        port_farm_freed = sum(site_farm_freed.values(), Decimal("0"))

        baseline_farm_crew = (
            port_farm_crew
            if sc == "baseline_r0"
            else Decimal(portfolio_scenarios["baseline_r0"]["farm_crew_hours_per_week"])
        )
        if sc != "baseline_r0" and (baseline_farm_crew - port_farm_crew) != port_farm_freed:
            raise ContractError(
                f"counterfactual[{sc}]: farm crew freed ({port_farm_freed}) != baseline - crew ({baseline_farm_crew - port_farm_crew})"
            )

        farm_auto_frac, farm_auto_pct = _ratio_str(port_farm_auto, port_farm_dem)
        farm_crew_abs_frac, farm_crew_abs_pct = _ratio_str(port_farm_freed, baseline_farm_crew)
        farm_share_dem_frac, farm_share_dem_pct = _ratio_str(port_farm_dem, port_all_dem)
        farm_share_crew_frac, farm_share_crew_pct = _ratio_str(port_farm_crew, port_all_crew)

        portfolio_scenarios[sc] = {
            "scenario_name": sc,
            "portfolio_total_demand_hours_per_week": fmt_decimal(port_all_dem),
            "portfolio_automated_hours_per_week": fmt_decimal(port_all_auto),
            "portfolio_crew_hours_per_week": fmt_decimal(port_all_crew),
            "portfolio_unallocated_hours_per_week": fmt_decimal(port_all_unalloc),
            "farm_task_unit_count": len(farm_units_seen),
            "farm_demand_hours_per_week": fmt_decimal(port_farm_dem),
            "farm_automated_hours_per_week": fmt_decimal(port_farm_auto),
            "farm_crew_hours_per_week": fmt_decimal(port_farm_crew),
            "farm_unallocated_hours_per_week": fmt_decimal(port_farm_unalloc),
            "farm_crew_hours_freed_vs_baseline": fmt_decimal(port_farm_freed),
            "farm_automation_fraction": farm_auto_frac,
            "farm_automation_pct": farm_auto_pct,
            "farm_crew_absorption_fraction": farm_crew_abs_frac,
            "farm_crew_absorption_pct": farm_crew_abs_pct,
            "farm_share_of_portfolio_demand_fraction": farm_share_dem_frac,
            "farm_share_of_portfolio_demand_pct": farm_share_dem_pct,
            "farm_share_of_portfolio_crew_fraction": farm_share_crew_frac,
            "farm_share_of_portfolio_crew_pct": farm_share_crew_pct,
            "farm_hours_by_performer_class": {
                pc: fmt_decimal(farm_perf_hours[pc]) for pc in PERFORMER_CLASSES
            },
            "farm_hours_by_safety_class": {
                scls: {
                    "demand_hours": fmt_decimal(farm_safety_hours[scls]["demand"]),
                    "automated_hours": fmt_decimal(farm_safety_hours[scls]["auto"]),
                    "crew_hours": fmt_decimal(farm_safety_hours[scls]["crew"]),
                }
                for scls in SAFETY_CLASSES
            },
        }

        for sid in scenario_site_order:
            site_scenario_stats[sid][sc] = {
                "site_demand": site_tot_dem[sid],
                "site_auto": site_tot_auto[sid],
                "site_crew": site_tot_crew[sid],
                "farm_count": site_farm_cnt[sid],
                "farm_demand": site_farm_dem[sid],
                "farm_auto": site_farm_auto[sid],
                "farm_crew": site_farm_crew[sid],
                "farm_unalloc": site_farm_unalloc[sid],
                "farm_freed": site_farm_freed[sid],
            }

        for rid in AGRICULTURAL_REGIME_IDS:
            r_sites = [sid for sid in scenario_site_order if SITE_TO_REGIME[sid] == rid]
            regime_scenario_stats[rid][sc] = {
                "farm_count": sum(site_farm_cnt[sid] for sid in r_sites),
                "farm_demand": sum((site_farm_dem[sid] for sid in r_sites), Decimal("0")),
                "farm_auto": sum((site_farm_auto[sid] for sid in r_sites), Decimal("0")),
                "farm_crew": sum((site_farm_crew[sid] for sid in r_sites), Decimal("0")),
                "farm_unalloc": sum((site_farm_unalloc[sid] for sid in r_sites), Decimal("0")),
                "farm_freed": sum((site_farm_freed[sid] for sid in r_sites), Decimal("0")),
            }

    # Build deterministic by_site (all 9 sites in canonical scenario order).
    by_site_out: list[dict[str, Any]] = []
    for sid in scenario_site_order:
        base_s = site_scenario_stats[sid]["baseline_r0"]
        base_f_crew = Decimal(base_s["farm_crew"])
        sc_block: dict[str, Any] = {}
        for sc in COUNTERFACTUAL_SCENARIO_ORDER:
            st = site_scenario_stats[sid][sc]
            f_dem = Decimal(st["farm_demand"])
            f_auto = Decimal(st["farm_auto"])
            f_crew = Decimal(st["farm_crew"])
            f_freed = Decimal(st["farm_freed"])
            auto_frac, auto_pct = _ratio_str(f_auto, f_dem)
            abs_frac, abs_pct = _ratio_str(f_freed, base_f_crew)
            sc_block[sc] = {
                "site_total_demand_hours": fmt_decimal(Decimal(st["site_demand"])),
                "site_automated_hours": fmt_decimal(Decimal(st["site_auto"])),
                "site_crew_hours": fmt_decimal(Decimal(st["site_crew"])),
                "farm_demand_hours": fmt_decimal(f_dem),
                "farm_automated_hours": fmt_decimal(f_auto),
                "farm_crew_hours": fmt_decimal(f_crew),
                "farm_unallocated_hours": fmt_decimal(Decimal(st["farm_unalloc"])),
                "farm_crew_hours_freed_vs_baseline": fmt_decimal(f_freed),
                "farm_automation_fraction": auto_frac,
                "farm_automation_pct": auto_pct,
                "farm_crew_absorption_fraction": abs_frac,
                "farm_crew_absorption_pct": abs_pct,
            }
        by_site_out.append(
            {
                "site_id": sid,
                "regime_id": SITE_TO_REGIME[sid],
                "farm_task_unit_count": int(base_s["farm_count"]),
                "farm_demand_hours_per_week": fmt_decimal(Decimal(base_s["farm_demand"])),
                "scenarios": sc_block,
            }
        )

    # Build deterministic by_regime across the 3 agricultural regimes.
    by_regime_out: dict[str, Any] = {}
    for rid in AGRICULTURAL_REGIME_IDS:
        r_sites = [sid for sid in scenario_site_order if SITE_TO_REGIME[sid] == rid]
        base_r = regime_scenario_stats[rid]["baseline_r0"]
        base_r_crew = Decimal(base_r["farm_crew"])
        r_sc_block: dict[str, Any] = {}
        for sc in COUNTERFACTUAL_SCENARIO_ORDER:
            st = regime_scenario_stats[rid][sc]
            f_dem = Decimal(st["farm_demand"])
            f_auto = Decimal(st["farm_auto"])
            f_crew = Decimal(st["farm_crew"])
            f_freed = Decimal(st["farm_freed"])
            auto_frac, auto_pct = _ratio_str(f_auto, f_dem)
            abs_frac, abs_pct = _ratio_str(f_freed, base_r_crew)
            r_sc_block[sc] = {
                "farm_demand_hours": fmt_decimal(f_dem),
                "farm_automated_hours": fmt_decimal(f_auto),
                "farm_crew_hours": fmt_decimal(f_crew),
                "farm_unallocated_hours": fmt_decimal(Decimal(st["farm_unalloc"])),
                "farm_crew_hours_freed_vs_baseline": fmt_decimal(f_freed),
                "farm_automation_fraction": auto_frac,
                "farm_automation_pct": auto_pct,
                "farm_crew_absorption_fraction": abs_frac,
                "farm_crew_absorption_pct": abs_pct,
            }
        by_regime_out[rid] = {
            "regime_id": rid,
            "site_ids": r_sites,
            "farm_task_unit_count": int(base_r["farm_count"]),
            "farm_demand_hours_per_week": fmt_decimal(Decimal(base_r["farm_demand"])),
            "scenarios": r_sc_block,
        }

    # Exact same_fleet farm overflow summary.
    same_fleet_overflow_tasks.sort(key=lambda r: (scenario_site_order.index(r["site_id"]), r["task_id"]))
    overflow_by_site: dict[str, str] = {}
    overflow_total = Decimal("0")
    for item in same_fleet_overflow_tasks:
        sid = item["site_id"]
        ov_hrs = Decimal(item["crew_overflow_hours"])
        overflow_total += ov_hrs
        overflow_by_site[sid] = fmt_decimal(Decimal(overflow_by_site.get(sid, "0")) + ov_hrs)

    # Sort all 23 per-task trajectories deterministically by canonical site order, then task_id.
    site_rank = {sid: idx for idx, sid in enumerate(scenario_site_order)}
    per_task_trajectories = sorted(
        farm_task_matrix.values(),
        key=lambda r: (site_rank[r["site_id"]], r["task_id"]),
    )

    targ_sc = portfolio_scenarios["post_cap_inc_targeted_fleet_relief"]
    full_sc = portfolio_scenarios["post_cap_inc_full_fleet_relief"]
    port_ov = overlay_by_site["PORTFOLIO_TOTAL"]
    fl_ov = overlay_by_site[FLORIDA_SITE_ID]
    ds_ov = overlay_by_site[DEEP_SPACE_SITE_ID]

    targeted_vs_full_proof = {
        "targeted_farm_automated_hours_per_week": targ_sc["farm_automated_hours_per_week"],
        "targeted_farm_crew_hours_per_week": targ_sc["farm_crew_hours_per_week"],
        "targeted_farm_crew_freed_hours_per_week": targ_sc["farm_crew_hours_freed_vs_baseline"],
        "targeted_farm_crew_absorption_pct": targ_sc["farm_crew_absorption_pct"],
        "full_farm_automated_hours_per_week": full_sc["farm_automated_hours_per_week"],
        "full_farm_crew_hours_per_week": full_sc["farm_crew_hours_per_week"],
        "full_farm_crew_freed_hours_per_week": full_sc["farm_crew_hours_freed_vs_baseline"],
        "full_farm_crew_absorption_pct": full_sc["farm_crew_absorption_pct"],
        "both_achieve_100_pct_farm_absorption": (
            targ_sc["farm_crew_hours_per_week"] == "0"
            and full_sc["farm_crew_hours_per_week"] == "0"
            and targ_sc["farm_crew_absorption_pct"] == "100"
            and full_sc["farm_crew_absorption_pct"] == "100"
        ),
        "additional_farm_crew_freed_by_full_vs_targeted_hours": fmt_decimal(
            Decimal(full_sc["farm_crew_hours_freed_vs_baseline"])
            - Decimal(targ_sc["farm_crew_hours_freed_vs_baseline"])
        ),
        "targeted_relief_sites": sorted(overflow_by_site.keys(), key=lambda s: site_rank[s]),
        "portfolio_pocket_pal_capacity_savings_kwh_per_week": fmt_decimal(
            _parse_nonneg_dec(
                port_ov["pocket_pal_targeted_vs_full_cap_savings_kwh_wk"],
                "overlay[PORTFOLIO_TOTAL].cap_savings",
            )
        ),
        "portfolio_pocket_pal_allocated_savings_kwh_per_week": fmt_decimal(
            _parse_nonneg_dec(
                port_ov["pocket_pal_targeted_vs_full_alloc_savings_kwh_wk"],
                "overlay[PORTFOLIO_TOTAL].alloc_savings",
            )
        ),
        "florida_targeted_pocket_pal_capacity_savings_kwh_per_week": fmt_decimal(
            _parse_nonneg_dec(
                fl_ov["pocket_pal_targeted_vs_full_cap_savings_kwh_wk"],
                "overlay[florida].cap_savings",
            )
        ),
        "florida_targeted_pocket_pal_allocated_savings_kwh_per_week": fmt_decimal(
            _parse_nonneg_dec(
                fl_ov["pocket_pal_targeted_vs_full_alloc_savings_kwh_wk"],
                "overlay[florida].alloc_savings",
            )
        ),
        "deep_space_targeted_pocket_pal_capacity_savings_kwh_per_week": fmt_decimal(
            _parse_nonneg_dec(
                ds_ov["pocket_pal_targeted_vs_full_cap_savings_kwh_wk"],
                "overlay[deep-space-ship].cap_savings",
            )
        ),
        "deep_space_targeted_pocket_pal_allocated_savings_kwh_per_week": fmt_decimal(
            _parse_nonneg_dec(
                ds_ov["pocket_pal_targeted_vs_full_alloc_savings_kwh_wk"],
                "overlay[deep-space-ship].alloc_savings",
            )
        ),
    }

    return {
        "extraction_method": "exact_per_task_csv_aggregation_no_pigeonhole_bounds",
        "source_csv": "examples/settlement-005/allocation/counterfactual-task-assignments.csv",
        "total_csv_rows_parsed": len(cf_rows),
        "scenario_row_count_per_scenario": scenario_row_counts["baseline_r0"],
        "farm_task_unit_count_per_scenario": len(expected_farm_units),
        "farm_csv_rows_extracted_total": total_farm_rows_extracted,
        "scenario_order": list(COUNTERFACTUAL_SCENARIO_ORDER),
        "portfolio_scenarios": portfolio_scenarios,
        "same_fleet_exact_farm_overflow": {
            "total_overflow_hours_per_week": fmt_decimal(overflow_total),
            "overflow_site_count": len(overflow_by_site),
            "overflow_task_count": len(same_fleet_overflow_tasks),
            "overflow_by_site": overflow_by_site,
            "overflow_tasks": same_fleet_overflow_tasks,
            "all_irrigation_tasks_absorbed_in_same_fleet": all(
                "irrigation_maintenance" not in t["required_skills"]
                for t in same_fleet_overflow_tasks
            ),
        },
        "targeted_vs_full_fleet_relief_farm_proof": targeted_vs_full_proof,
        "by_regime": by_regime_out,
        "by_site": by_site_out,
        "per_task_trajectories": per_task_trajectories,
    }


def build_water_thermal_nutrient_ledger(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V5_PATH,
    expected_scenario_sha256: str | None = None,
    counterfactual_tasks_path: Path | str = DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH,
    expected_counterfactual_tasks_sha256: str | None = None,
    energy_thermal_overlay_path: Path | str = DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH,
    expected_energy_thermal_overlay_sha256: str | None = None,
    compound_stress_path: Path | str = DEFAULT_COMPOUND_STRESS_OUT_PATH,
    expected_compound_stress_sha256: str | None = None,
    operations_contribution_path: Path | str = DEFAULT_OPERATIONS_V5_OUT_PATH,
    expected_operations_contribution_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    settlement_v2_contribution_path: Path | str = DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
    expected_settlement_v2_contribution_sha256: str | None = None,
    generated_by: str = GENERATED_BY_WATER_THERMAL_LEDGER_DEFAULT,
) -> dict[str, Any]:
    """Build and self-validate the canonical settlement-005 water, thermal & nutrient ledger."""
    scen_path = Path(scenario_path)
    cf_path = Path(counterfactual_tasks_path)
    ov_path = Path(energy_thermal_overlay_path)
    stress_path = Path(compound_stress_path)
    ops_path = Path(operations_contribution_path)
    indoor_path = Path(indoor_config_path)
    ft_path = Path(farm_tasks_path)
    s2_path = Path(settlement_v2_contribution_path)

    scenario, scenario_sha = load_scenario(scen_path)
    scen_raw = scen_path.read_bytes()
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "scenario.json")
    if scenario.get("scenario_id") != PINNED_SCENARIO_V5_ID:
        raise ContractError(
            f"expected scenario_id {PINNED_SCENARIO_V5_ID!r}, got {scenario.get('scenario_id')!r}"
        )

    scenario_sites: list[dict[str, Any]] = list(scenario["sites"])
    scenario_site_order = [s["site_id"] for s in scenario_sites]
    if set(scenario_site_order) != set(SITE_TO_REGIME.keys()):
        raise ContractError(
            "scenario.json site set does not match expected 9 settlement-005 sites"
        )

    cf_rows, cf_raw, cf_sha = _load_csv_rows(
        cf_path,
        _REQUIRED_COUNTERFACTUAL_TASK_COLUMNS,
        "counterfactual-task-assignments.csv",
        expected_counterfactual_tasks_sha256,
    )
    ov_rows, ov_raw, ov_sha = _load_csv_rows(
        ov_path,
        _REQUIRED_ENERGY_OVERLAY_COLUMNS,
        "energy-thermal-overlay.csv",
        expected_energy_thermal_overlay_sha256,
    )

    stress_doc, stress_raw, stress_sha = _load_json_with_pin(
        stress_path, "compound-microgrid-stress.json", expected_compound_stress_sha256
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

    indoor_raw = indoor_path.read_bytes()
    indoor_sha = sha256_bytes(indoor_raw)
    _check_expected_sha(
        indoor_sha, expected_indoor_config_sha256, "florida-elevated-humid-storm.json"
    )
    base_indoor_cfg = load_indoor_scenario(indoor_path)

    # Validate local contract linkages.
    if stress_doc.get("schema") != "floridafarm-compound-microgrid-stress/1":
        raise ContractError("unexpected compound-microgrid-stress.json schema")
    if stress_doc.get("scenario_sha256") != scenario_sha:
        raise ContractError("compound-microgrid-stress.json scenario_sha256 mismatch")
    if ops_doc.get("schema") != "operations-contribution/3":
        raise ContractError("unexpected operations-contribution.json schema")
    if ops_doc.get("scenario_sha256") != scenario_sha:
        raise ContractError("operations-contribution.json scenario_sha256 mismatch")
    if farm_tasks_doc.get("schema") != "synthetic-farm-operations-tasks/1":
        raise ContractError("unexpected farm-operations-tasks.json schema")

    # Index energy-thermal-overlay.csv by site_id (9 sites + PORTFOLIO_TOTAL).
    overlay_by_site: dict[str, dict[str, str]] = {}
    for row in ov_rows:
        sid = row["site_id"].strip()
        if sid in overlay_by_site:
            raise ContractError(f"duplicate site_id in energy-thermal-overlay.csv: {sid!r}")
        overlay_by_site[sid] = row
    expected_ov_keys = set(scenario_site_order) | {"PORTFOLIO_TOTAL"}
    if set(overlay_by_site.keys()) != expected_ov_keys:
        raise ContractError(
            "energy-thermal-overlay.csv must cover all 9 sites plus PORTFOLIO_TOTAL"
        )

    s2_cea_profiles = _extract_settlement_002_cea_profiles(s2_doc)

    # Build the 3 agricultural regimes (+ uncrewed satellite-platform reference).
    florida_regime = _build_florida_regime(
        base_indoor_cfg=base_indoor_cfg,
        stress_doc=stress_doc,
        farm_tasks_doc=farm_tasks_doc,
        fl_overlay_row=overlay_by_site[FLORIDA_SITE_ID],
    )
    enclosed_cea_regime = _build_enclosed_cea_regime(
        s2_cea_profiles=s2_cea_profiles,
        overlay_by_site=overlay_by_site,
    )
    deep_space_regime = _build_deep_space_regime(
        ds_overlay_row=overlay_by_site[DEEP_SPACE_SITE_ID],
    )

    sat_ov = overlay_by_site[UNCREWED_SITE_ID]
    uncrewed_ref = {
        "site_id": UNCREWED_SITE_ID,
        "regime_id": REGIME_UNCREWED_NONE,
        "tier": sat_ov["tier"].strip(),
        "farm_task_unit_count": 0,
        "farm_demand_hours_per_week": "0",
        "water_makeup_l_per_day": "0",
        "farm_electricity_kwh_per_day": "0",
        "reference_food_kcal_per_day": "0",
        "site_adjusted_14_repo_elec_demand_kwh_per_day": fmt_decimal(
            _parse_nonneg_dec(sat_ov["adjusted_14_repo_elec_demand_kwh_d"], "overlay[sat].adj_demand")
        ),
        "pruned_retired_elec_demand_kwh_per_day": fmt_decimal(
            _parse_nonneg_dec(sat_ov["pruned_retired_elec_demand_kwh_d"], "overlay[sat].pruned")
        ),
        "note": "Uncrewed platform hosts no agricultural module; carried explicitly so all 9 sites reconcile identically.",
    }

    # Extract exact per-task farm automation absorption across all 4 counterfactual scenarios.
    farm_absorption = _extract_exact_farm_automation_absorption(
        cf_rows=cf_rows,
        scenario_site_order=scenario_site_order,
        ops_doc=ops_doc,
        overlay_by_site=overlay_by_site,
    )

    l1_50k = deep_space_regime["ledger_1_deep_space_radiator_sink"]["sink_temperature_sensitivity"][0]
    l1_200k = deep_space_regime["ledger_1_deep_space_radiator_sink"]["sink_temperature_sensitivity"][1]
    l2_nom = deep_space_regime["ledger_2_zero_local_isru_collection"]["nominal_partial_closure_summary"]
    l4_comb = deep_space_regime["ledger_4_microgravity_fluid_and_ventilation_separation"]["combined_ledger_4_overhead"]

    cross_regime_summary = {
        "terrestrial_open_air_rural_florida": {
            "water_coupling_headline": (
                "1200 L tank / 40 L reserve / 24 L/h withdrawal / 18 L/h pump-skid recovery / "
                "6 L/h nominal makeup; power-coupled 4h storm shortfalls = 7.85 L (baseline), "
                "14.756522 L (wet), 3.556757 L (dry-4h), with +0 L delta under midday deferrable "
                "dispatch vs +0.467049 / +0.348316 / +0.549507 L under continuous 24h bio-lab."
            ),
            "nutrient_alert_headline": (
                "Nutrient salt A OK (30 kg >= 12 kg reserve, +18 kg margin); "
                "Nutrient salt B DEFICIT ALERT (9 kg < 12 kg reserve, -3 kg shortfall; metadata-only)."
            ),
            "farm_automation_headline": (
                "39 h/wk baseline (25 auto / 14 crew = 64.1026% auto); 100% absorbed (39/39 auto, "
                "0 crew) in same_fleet, targeted_fleet_relief, and full_fleet_relief with 0 extra Pocket Pal units needed."
            ),
        },
        "terrestrial_planetary_enclosed_cea": {
            "water_and_energy_headline": (
                "6 enclosed habitats: 41.9625-167.85 L/d net crop makeup, 196.4-811.933333 kWh/d "
                "farm LED/CEA electrical load (63.1414%-83.1556% of site adjusted 14-repo electrical "
                "demand), 2854.323288-12263.293151 kcal/d synthetic food reference."
            ),
            "farm_automation_headline": (
                "72 h/wk baseline (0 auto / 72 crew = 0% auto); 60.680007 h/wk auto / 11.319993 h/wk "
                "exact crew overflow in same_fleet (moon-subsurface 5.794997 + mars-subsurface 2.524996 + "
                "orbital-station 3); 100% absorbed (72/72 auto, 0 crew) in BOTH targeted_fleet_relief and full_fleet_relief."
            ),
        },
        "deep_space_capillary_microgravity_cea": {
            "ledger_1_radiator_headline": (
                f"Ledger 1 (deep_space_radiator_sink) 14-repo primary 15.360326 kW / augmented with "
                f"Ledger 4 18.367228 kW vs 50 m^2 radiator -> {l1_50k['augmented_with_l4_overhead']['active_14_repo_required_area_m2']} m^2 "
                f"at 50 K (margin {l1_50k['augmented_with_l4_overhead']['active_14_repo_nominal_margin_kw']} kW) and "
                f"{l1_200k['augmented_with_l4_overhead']['active_14_repo_required_area_m2']} m^2 at 200 K "
                f"(margin {l1_200k['augmented_with_l4_overhead']['active_14_repo_nominal_margin_kw']} kW)."
            ),
            "ledger_2_zero_isru_headline": (
                f"Ledger 2 (zero_local_isru_collection) zero local ISRU; 41.9625 L/d crop makeup = "
                f"22.5650% of 14-repo 185.9625 L/d (vs 22.5022% of 20-repo 186.4817 L/d); 75% H2O "
                f"reserve = {l2_nom['water_reserve_days_14_repo']} d (vs {l2_nom['water_reserve_days_20_repo']} d), "
                f"still O2-limited at {l2_nom['o2_reserve_days']} d."
            ),
            "ledger_4_microgravity_headline": (
                f"Ledger 4 (microgravity_fluid_and_ventilation_separation): 839.25 L/d capillary "
                f"recirculation, 0.12111 kW capillary delivery/degasser + 1.179812 kW 14-repo rotary "
                f"separator + 1.70598 kW 8 ACH ventilation = {l4_comb['active_14_repo_kw']} kW "
                f"(vs 20-repo {l4_comb['frozen_v2_20_repo_kw']} kW, delta {l4_comb['delta_14_vs_20_repo_kw']} kW)."
            ),
            "farm_automation_headline": (
                "5 h/wk baseline (0 auto / 5 crew); 100% absorbed (5/5 auto, 0 crew) in same_fleet, "
                "targeted_fleet_relief, and full_fleet_relief with 0 extra Pocket Pal units (0 W extra transit heat)."
            ),
        },
        "portfolio_farm_absorption_headline": (
            "Exact per-task CSV proof (no pigeonhole bounds): 116 h/wk farm demand across 23 units "
            "(25 auto / 91 crew at baseline_r0) -> 104.680007 auto / 11.319993 crew overflow in "
            "post_cap_inc_same_fleet -> 116/116 auto (91/91 = 100% farm crew absorbed) in BOTH "
            "post_cap_inc_targeted_fleet_relief and post_cap_inc_full_fleet_relief, while targeted "
            "relief saves 378 kWh/wk Pocket Pal capacity and 96 kWh/wk allocated charging."
        ),
    }

    doc: dict[str, Any] = {
        "schema": WATER_THERMAL_NUTRIENT_SCHEMA,
        "scenario_id": PINNED_SCENARIO_V5_ID,
        "scenario_sha256": scenario_sha,
        "horizon": "week",
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "generated_by": generated_by,
        "disclaimer": (
            "AI-assisted personal hobby and learning Phase 4.3 three-regime water, thermal, "
            "nutrient, and exact per-task farm automation absorption ledger for settlement-005 "
            "(rural-florida-agriculture, farm zone, 14 active repositories across 10 zones). "
            "Couples Florida elevated humid-storm water/nutrient fixtures, 6 enclosed CEA habitats "
            "(settlement-002 utilities + Phase 3 energy-thermal-overlay.csv), and comparative "
            "deep-space-ship capillary hydroponics (Ledgers 1, 2, and 4 verbatim from frozen "
            "deep-space-ship-ledgers-v2.json with 14-repo sensitivity deltas), alongside exact "
            "per-task farm automation absorption extracted directly from counterfactual-task-assignments.csv "
            "across all 4 scenarios. Strictly synthetic and illustrative (R0 simulation-only, "
            "declared_assumption, agronomic_ready=false, physical_flight_ready=false, "
            "habitability_assessed=false, nutrient_dosing_recommendation_allowed=false). "
            "BG-001..015 remain UNRESOLVED and sustainability remains not_assessed. No flight, "
            "agronomic, electrical, nutrient-dosing, food-security, food-safety, storm-certification, "
            "clinical, wet-lab, physical, construction, or habitation readiness is claimed."
        ),
        "synthetic": True,
        "simulation_only": True,
        "readiness": "R0",
        "agronomic_ready": False,
        "agronomic_claim_allowed": False,
        "electrical_design_claim_allowed": False,
        "nutrient_dosing_recommendation_allowed": False,
        "physical_flight_ready": False,
        "habitability_assessed": False,
        "physical_operation_authorized": False,
        "sterile_fluid_path": False,
        "sustainability": "not_assessed",
        "gates_status": "BG-001..015 UNRESOLVED",
        "boundary_flags": {
            "agronomic_ready": False,
            "counterfactual_simulation_only": True,
            "gates_status": "BG-001..015 UNRESOLVED",
            "habitability_assessed": False,
            "nutrient_dosing_recommendation_allowed": False,
            "physical_flight_ready": False,
            "physical_operation_authorized": False,
            "readiness": "R0",
            "simulation_only": True,
            "sterile_fluid_path": False,
            "sustainability": "not_assessed",
        },
        "provenance": {
            "hub_repo": PINNED_HUB_REPO,
            "hub_commit": PINNED_HUB_COMMIT_V5,
            "hub_commit_full": PINNED_HUB_COMMIT_V5_FULL,
            "active_contributing_repo_count": len(scenario["contributing_repos"]),
            "retired_settlement_004_repo_count": len(scenario["retired_repos"]),
            "retired_settlement_004_repos": list(RETIRED_REPOS),
            "offline_vendored_inputs_only": True,
            "inputs": {
                "scenario": {
                    "path": "examples/settlement-005/scenario.json",
                    "schema": scenario["schema"],
                    "bytes": len(scen_raw),
                    "sha256": scenario_sha,
                },
                "counterfactual_task_assignments_csv": {
                    "path": "examples/settlement-005/allocation/counterfactual-task-assignments.csv",
                    "vendored_from_repo": PINNED_HUB_REPO,
                    "vendored_from_commit": PINNED_HUB_COMMIT_V5_FULL,
                    "bytes": len(cf_raw),
                    "sha256": cf_sha,
                },
                "energy_thermal_overlay_csv": {
                    "path": "examples/settlement-005/allocation/energy-thermal-overlay.csv",
                    "vendored_from_repo": PINNED_HUB_REPO,
                    "vendored_from_commit": PINNED_HUB_COMMIT_V5_FULL,
                    "bytes": len(ov_raw),
                    "sha256": ov_sha,
                },
                "compound_microgrid_stress": {
                    "path": "examples/settlement-005/compound-microgrid-stress.json",
                    "schema": stress_doc["schema"],
                    "bytes": len(stress_raw),
                    "sha256": stress_sha,
                },
                "operations_contribution": {
                    "path": "examples/settlement-005/operations-contribution.json",
                    "schema": ops_doc["schema"],
                    "bytes": len(ops_raw),
                    "sha256": ops_sha,
                },
                "indoor_storm_fixture": {
                    "path": "config/florida-elevated-humid-storm.json",
                    "version": base_indoor_cfg["scenario"]["version"],
                    "bytes": len(indoor_raw),
                    "sha256": indoor_sha,
                },
                "farm_operations_tasks": {
                    "path": "examples/settlement-003/farm-operations-tasks.json",
                    "schema": farm_tasks_doc["schema"],
                    "bytes": len(ft_raw),
                    "sha256": ft_sha,
                },
                "settlement_002_contribution": {
                    "path": "examples/settlement-002/contribution.json",
                    "schema": s2_doc["schema"],
                    "bytes": len(s2_raw),
                    "sha256": s2_sha,
                },
            },
            "frozen_upstream_references": {
                "allocation_json": {
                    "repo": PINNED_HUB_REPO,
                    "path": "examples/settlement-005/allocation/allocation.json",
                    "bytes": PINNED_HUB_ALLOCATION_V5_BYTES,
                    "sha256": PINNED_HUB_ALLOCATION_V5_SHA256,
                    "hub_commit": PINNED_HUB_COMMIT_V5_FULL,
                    "vendored_locally": False,
                    "note": (
                        "Read-only Phase 3 hub artifact; all required per-task counterfactual rows "
                        "and energy/thermal/deep-space overlay fields are vendored locally in "
                        "counterfactual-task-assignments.csv and energy-thermal-overlay.csv."
                    ),
                },
                "deep_space_ship_ledgers_v2": {
                    "repo": PINNED_HUB_REPO,
                    "path": "examples/settlement-004/deep-space-ship-ledgers-v2.json",
                    "bytes": PINNED_DEEP_SPACE_LEDGERS_V2_BYTES,
                    "sha256": PINNED_DEEP_SPACE_LEDGERS_V2_SHA256,
                    "modified": False,
                    "canonical_ledger_index": dict(CANONICAL_DEEP_SPACE_LEDGER_INDEX),
                },
            },
        },
        "regimes": {
            REGIME_FLORIDA_OPEN_AIR: florida_regime,
            REGIME_ENCLOSED_CEA: enclosed_cea_regime,
            REGIME_DEEP_SPACE_CAPILLARY: deep_space_regime,
            "uncrewed_reference_site": uncrewed_ref,
        },
        "farm_automation_absorption": farm_absorption,
        "cross_regime_water_thermal_nutrient_summary": cross_regime_summary,
        "gates": [
            "Owner review and approval of synthetic settlement-005 Phase 4.3 water, thermal, nutrient, and exact farm automation absorption ledger pending (AI-assisted personal hobby and learning prototype; R0 simulation-only).",
            "BG-001..015 remain UNRESOLVED (human authority required; constructionBlocked=true, nonHabitable=true, constructionAuthorized=false, physical_operation_authorized=false).",
            "Sustainability remains not_assessed across all 9 settlement-005 sites and farm fixtures; agronomic_ready=false.",
            "Florida nutrient inventory deficit alert (metadata-only): Nutrient salt B stock (9 kg) is below declared reserve (12 kg, -3 kg deficit, BELOW_RESERVE) in config/florida-elevated-humid-storm.json; no mixing, dosing, or agronomic recipe is recommended (nutrient_dosing_recommendation_allowed=false).",
            "Florida storm water-power coupling gap: during a 4h 15:00-19:00 convective storm outage, pump-skid critical power shed creates 7.85 L (baseline) / 14.756522 L (wet) / 3.556757 L (dry-4h) water shortfalls, worsening by +0.467049 / +0.348316 / +0.549507 L if bioprinting-workbench runs continuously 24h instead of midday deferrable [09:00, 14:00].",
            "deep-space-ship comparative_transit_ledger boundary: physical_flight_ready=false, habitability_assessed=false; frozen deep-space-ship-ledgers-v2.json remains unmodified; canonical ledger numbering strictly verified (Ledger 1=deep_space_radiator_sink, Ledger 2=zero_local_isru_collection, Ledger 3=tanked_propellant_and_consumable_resupply_mass, Ledger 4=microgravity_fluid_and_ventilation_separation, Ledger 5=radiation_shielding_and_dose_budget). Augmented +L4 14-repo heat load (18.367228 kW) still exceeds 50 m^2 radiator capacity at 50 K (53.926833 m^2 req, -1.337461 kW margin) and 200 K (69.630994 m^2 req, -5.178254 kW margin); nominal 75% H2O reserve (258.116556 d) remains O2-limited at 238.095238 d.",
            "Counterfactual CAP-INC farm absorption is strictly simulation-only (R0, physical_operation_authorized=false, sterile_fluid_path=false): exact per-task CSV extraction proves 11.319993 h/wk same_fleet overflow (moon-subsurface 5.794997 + mars-subsurface 2.524996 + orbital-station 3) and 100% (91/91 h/wk) farm crew absorption under BOTH post_cap_inc_targeted_fleet_relief and post_cap_inc_full_fleet_relief.",
        ],
    }

    errors = validate_water_thermal_nutrient_ledger(doc, scenario, scenario_sha)
    if errors:
        raise ContractError(
            "water-thermal-nutrient ledger self-validation failed: " + "; ".join(errors),
            errors=errors,
        )
    return doc


def validate_water_thermal_nutrient_ledger(
    doc: dict[str, Any],
    scenario: dict[str, Any],
    scenario_sha256: str,
) -> list[str]:
    """Validate structural, ledger-numbering, conservation, and non-readiness invariants."""
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["ledger root must be a JSON object"]

    if doc.get("schema") != WATER_THERMAL_NUTRIENT_SCHEMA:
        errors.append(f"schema must be {WATER_THERMAL_NUTRIENT_SCHEMA!r}")
    if doc.get("scenario_id") != scenario.get("scenario_id"):
        errors.append("scenario_id mismatch")
    if doc.get("scenario_sha256") != scenario_sha256:
        errors.append("scenario_sha256 mismatch")
    if doc.get("repo") != REPO_NAME or doc.get("zone_id") != ZONE_ID:
        errors.append("repo/zone_id mismatch")

    # Non-readiness & synthetic guardrails.
    for key, expected in (
        ("synthetic", True),
        ("simulation_only", True),
        ("readiness", "R0"),
        ("agronomic_ready", False),
        ("agronomic_claim_allowed", False),
        ("electrical_design_claim_allowed", False),
        ("nutrient_dosing_recommendation_allowed", False),
        ("physical_flight_ready", False),
        ("habitability_assessed", False),
        ("physical_operation_authorized", False),
        ("sterile_fluid_path", False),
        ("sustainability", "not_assessed"),
        ("gates_status", "BG-001..015 UNRESOLVED"),
    ):
        if doc.get(key) is not expected if isinstance(expected, bool) else doc.get(key) != expected:
            errors.append(f"top-level boundary flag {key!r} must be {expected!r}")

    bf = doc.get("boundary_flags", {})
    if bf.get("readiness") != "R0" or bf.get("physical_operation_authorized") is not False:
        errors.append("boundary_flags must preserve R0 and physical_operation_authorized=false")
    if bf.get("agronomic_ready") is not False or bf.get("physical_flight_ready") is not False:
        errors.append("boundary_flags must preserve agronomic_ready=false and physical_flight_ready=false")
    if bf.get("habitability_assessed") is not False or bf.get("sustainability") != "not_assessed":
        errors.append("boundary_flags must preserve habitability_assessed=false and sustainability=not_assessed")

    # Strict canonical deep-space ledger numbering verification (1..5).
    regimes = doc.get("regimes", {})
    ds = regimes.get(REGIME_DEEP_SPACE_CAPILLARY, {})
    ds_src = ds.get("frozen_ledgers_source", {})
    idx_map = ds_src.get("canonical_ledger_index")
    if idx_map != CANONICAL_DEEP_SPACE_LEDGER_INDEX:
        errors.append("deep-space canonical_ledger_index does not match verbatim 1..5 ledgers")

    l1 = ds.get("ledger_1_deep_space_radiator_sink", {})
    l2 = ds.get("ledger_2_zero_local_isru_collection", {})
    l4 = ds.get("ledger_4_microgravity_fluid_and_ventilation_separation", {})
    if l1.get("ledger_number") != 1 or l1.get("ledger_id") != "deep_space_radiator_sink":
        errors.append("Ledger 1 must be deep_space_radiator_sink")
    if l2.get("ledger_number") != 2 or l2.get("ledger_id") != "zero_local_isru_collection":
        errors.append("Ledger 2 must be zero_local_isru_collection")
    if l4.get("ledger_number") != 4 or l4.get("ledger_id") != "microgravity_fluid_and_ventilation_separation":
        errors.append("Ledger 4 must be microgravity_fluid_and_ventilation_separation")
    if l2.get("zero_local_isru") is not True or l2.get("local_water_l_per_hour") != "0":
        errors.append("Ledger 2 zero_local_isru invariant violated")
    if ds.get("physical_flight_ready") is not False or ds.get("habitability_assessed") is not False:
        errors.append("deep-space regime must preserve physical_flight_ready=false and habitability_assessed=false")

    # Florida nutrient deficit alert and water checks.
    fl = regimes.get(REGIME_FLORIDA_OPEN_AIR, {})
    fl_nut = fl.get("nutrient_inventory_audit", {})
    if fl_nut.get("deficit_alert_active") is not True or fl_nut.get("deficit_alert_count") != 1:
        errors.append("Florida nutrient_inventory_audit must flag Nutrient salt B BELOW_RESERVE deficit alert")
    if fl_nut.get("metadata_only_no_dosing_recipe") is not True:
        errors.append("Florida nutrient_inventory_audit must declare metadata_only_no_dosing_recipe=true")

    # 6 enclosed CEA sites check.
    cea = regimes.get(REGIME_ENCLOSED_CEA, {})
    if cea.get("site_count") != 6 or len(cea.get("sites", [])) != 6:
        errors.append("enclosed CEA regime must cover exactly 6 habitats")

    # Exact per-task farm automation absorption invariants.
    fa = doc.get("farm_automation_absorption", {})
    if fa.get("scenario_order") != list(COUNTERFACTUAL_SCENARIO_ORDER):
        errors.append("farm_automation_absorption.scenario_order mismatch")
    if fa.get("farm_task_unit_count_per_scenario") != 23 or len(fa.get("per_task_trajectories", [])) != 23:
        errors.append("farm_automation_absorption must contain exactly 23 farm task trajectories")
    if len(fa.get("by_site", [])) != 9:
        errors.append("farm_automation_absorption.by_site must cover all 9 sites")

    ps = fa.get("portfolio_scenarios", {})
    for sc in COUNTERFACTUAL_SCENARIO_ORDER:
        if sc not in ps:
            errors.append(f"missing portfolio scenario {sc!r}")
            continue
        row = ps[sc]
        dem = Decimal(row["farm_demand_hours_per_week"])
        auto = Decimal(row["farm_automated_hours_per_week"])
        crew = Decimal(row["farm_crew_hours_per_week"])
        unalloc = Decimal(row["farm_unallocated_hours_per_week"])
        if auto + crew + unalloc != dem:
            errors.append(f"portfolio_scenarios[{sc}] farm hours conservation violated")

    # Reconcile overflow tasks sum == same_fleet farm crew hours.
    ov = fa.get("same_fleet_exact_farm_overflow", {})
    if "post_cap_inc_same_fleet" in ps:
        sf_crew = ps["post_cap_inc_same_fleet"]["farm_crew_hours_per_week"]
        if ov.get("total_overflow_hours_per_week") != sf_crew:
            errors.append(
                f"same_fleet overflow total ({ov.get('total_overflow_hours_per_week')}) != same_fleet farm crew ({sf_crew})"
            )

    proof = fa.get("targeted_vs_full_fleet_relief_farm_proof", {})
    if proof.get("both_achieve_100_pct_farm_absorption") is not True:
        errors.append("targeted_vs_full_fleet_relief_farm_proof must confirm 100% absorption in both relief scenarios")

    return errors


def emit_water_thermal_nutrient_ledger(
    out_path: Path | str = DEFAULT_WATER_THERMAL_NUTRIENT_OUT_PATH,
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V5_PATH,
    expected_scenario_sha256: str | None = None,
    counterfactual_tasks_path: Path | str = DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH,
    expected_counterfactual_tasks_sha256: str | None = None,
    energy_thermal_overlay_path: Path | str = DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH,
    expected_energy_thermal_overlay_sha256: str | None = None,
    compound_stress_path: Path | str = DEFAULT_COMPOUND_STRESS_OUT_PATH,
    expected_compound_stress_sha256: str | None = None,
    operations_contribution_path: Path | str = DEFAULT_OPERATIONS_V5_OUT_PATH,
    expected_operations_contribution_sha256: str | None = None,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    expected_indoor_config_sha256: str | None = None,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = None,
    settlement_v2_contribution_path: Path | str = DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
    expected_settlement_v2_contribution_sha256: str | None = None,
    generated_by: str = GENERATED_BY_WATER_THERMAL_LEDGER_DEFAULT,
) -> tuple[bytes, dict[str, Any]]:
    """Build, validate, and write canonical water-thermal-nutrient-ledger JSON bytes."""
    out = Path(out_path)
    check_safe_output_path(out)

    inputs = [
        Path(scenario_path),
        Path(counterfactual_tasks_path),
        Path(energy_thermal_overlay_path),
        Path(compound_stress_path),
        Path(operations_contribution_path),
        Path(indoor_config_path),
        Path(farm_tasks_path),
        Path(settlement_v2_contribution_path),
    ]
    out_resolved = out.resolve()
    for inp in inputs:
        if inp.resolve() == out_resolved:
            raise ContractError(
                f"output path must be distinct from input path: {inp}"
            )

    doc = build_water_thermal_nutrient_ledger(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        counterfactual_tasks_path=counterfactual_tasks_path,
        expected_counterfactual_tasks_sha256=expected_counterfactual_tasks_sha256,
        energy_thermal_overlay_path=energy_thermal_overlay_path,
        expected_energy_thermal_overlay_sha256=expected_energy_thermal_overlay_sha256,
        compound_stress_path=compound_stress_path,
        expected_compound_stress_sha256=expected_compound_stress_sha256,
        operations_contribution_path=operations_contribution_path,
        expected_operations_contribution_sha256=expected_operations_contribution_sha256,
        indoor_config_path=indoor_config_path,
        expected_indoor_config_sha256=expected_indoor_config_sha256,
        farm_tasks_path=farm_tasks_path,
        expected_farm_tasks_sha256=expected_farm_tasks_sha256,
        settlement_v2_contribution_path=settlement_v2_contribution_path,
        expected_settlement_v2_contribution_sha256=expected_settlement_v2_contribution_sha256,
        generated_by=generated_by,
    )
    payload = canonical_json_bytes(doc)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(payload)
    return payload, doc
