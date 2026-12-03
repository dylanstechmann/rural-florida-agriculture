"""Synthetic settlement-007 operations-contribution/5 emitter and verifier for rural-florida-agriculture.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-007`` (14 active repositories across 10 zones,
6 retired ``settlement-004`` repositories pinned read-only in ``scenario.retired_repos``,
9 sites including comparative 5/5 ledger ``deep-space-ship``, primary allocation
tie-break policy ``prefer_non_humanoid_stationary_first`` with ``standard`` retained
for legacy comparison).

Preserves all 17 farm tasks (9 rural Florida parcel tasks, 6 scale-tiered CEA tasks
across the 6 crewed habitats, and 2 comparative ``deep-space-ship`` capillary/porous-tube
microgravity hydroponics tasks tied to Ledger 4), keeps ``capabilities: []`` and
``longevity_links: []`` with an explicit ``longevity_note``, restricts all 8 live
dependencies to active ``settlement-007`` ``contributing_repos``, and pins the
Phase-2 3-day consecutive storm sequence (carried SOC & water stock) and 30-day
closed-loop Nutrient salt A & B inventory logistics simulation in
``examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json``.

Strictly synthetic and illustrative (``R0`` simulation-only, ``declared_assumption``,
``inventory_logistics_only: true``, ``agronomic_ready: false``,
``nutrient_dosing_recommendation_allowed: false``). ``BG-001..015`` remain UNRESOLVED,
``sustainability`` remains ``not_assessed``, ``physical_flight_ready`` remains ``false``,
and ``habitability_assessed`` remains ``false``. No flight, agronomic, nutrient-dosing,
electrical, storm-certification, clinical, wet-lab, physical, construction, or
habitation readiness is claimed.
"""

from __future__ import annotations

import argparse
from decimal import Decimal
from pathlib import Path
import sys
from typing import Any

from .farm_operations import (
    CEA_TASK_SPECS,
    DEFAULT_FARM_TASKS_PATH,
    FLORIDA_SITE_ID,
    PARCEL_TASKS_SOURCE_REF,
)
from .multiday_storm_and_inventory import (
    DEFAULT_CONTRACT_V7_PATH,
    DEFAULT_MULTIDAY_LEDGER_OUT_PATH,
    DEFAULT_SCENARIO_V7_PATH,
    DEFAULT_STORM_SEQUENCE_PATH,
    PINNED_CONTRACT_V7_BYTES,
    PINNED_CONTRACT_V7_SHA256,
    PINNED_SCENARIO_V7_BYTES,
    PINNED_SCENARIO_V7_ID,
    PINNED_SCENARIO_V7_SHA256,
    PINNED_STORM_SEQUENCE_BYTES,
    PINNED_STORM_SEQUENCE_SHA256,
    build_multiday_storm_and_inventory,
    emit_multiday_storm_and_inventory,
)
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
    BIOPRINT_DAILY_KWH,
    CTL01_DAILY_KWH,
    DEEP_SPACE_HYDRO_TASK_SPECS,
    DRONE_MODELED_ACTUAL_DAILY_KWH,
    DRONE_MODELED_ACTUAL_WEEKLY_KWH,
    OCE_BAY_TOTAL_DAILY_KWH,
    POCKET_PAL_BASE_DAILY_KWH,
    POCKET_PAL_PLUS1_TOTAL_DAILY_KWH,
)
from .settlement_006 import ACTIVE_DEPENDENCY_REPOS
from .settlement_007_contract import (
    CONTRIBUTION_SCHEMA,
    ContractError,
    RETIRED_REPOS,
    SCENARIO_ID,
    canonical_json_bytes,
    canonicalize_contribution,
    fmt_decimal,
    load_scenario,
    load_strict_json,
    sha256_bytes,
    validate_contribution,
)
from .storm_resilience_and_nutrients import (
    OCE_CTL01_AC_ENERGY_KWH_PER_OP_DAY,
    OCE_CTL01_AC_ENERGY_KWH_PER_WEEK,
    OCE_CTL01_CHARGING_EFFICIENCY,
    OCE_CTL01_MACHINE_ENERGY_KWH_PER_WEEK,
    OCE_CTL01_SINGLE_PHASE_CHARGER_KW,
)

DEFAULT_OPERATIONS_V7_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-007" / "operations-contribution.json"
)
GENERATED_BY_V7_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm.settlement_007 emit "
    "--out examples/settlement-007/operations-contribution.json"
)

WATER_LEDGER_MOD_PATH = (
    REPO_ROOT / "src" / "floridafarm" / "water_thermal_nutrient_ledger.py"
)
STORM_RESILIENCE_MOD_PATH = (
    REPO_ROOT / "src" / "floridafarm" / "storm_resilience_and_nutrients.py"
)
PINNED_WATER_LEDGER_MOD_BYTES = 122144
PINNED_WATER_LEDGER_MOD_SHA256 = (
    "aacb84e1922b775f5e8fdff73cb036179d85234129c5a42164e28a84bef597eb"
)
PINNED_STORM_RESILIENCE_MOD_BYTES = 89146
PINNED_STORM_RESILIENCE_MOD_SHA256 = (
    "fbd5426a00eb6b72ccbd2cbd80eea9f089e27bde4aeabe1ee6971961ec6e81e7"
)


def _check_expected_sha(actual: str, expected: str | None, label: str) -> None:
    if expected is None:
        return
    if actual != expected.lower():
        raise ContractError(
            f"{label} SHA-256 mismatch: expected {expected.lower()}, got {actual}"
        )


def build_settlement_007_contribution(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V7_PATH,
    expected_scenario_sha256: str | None = PINNED_SCENARIO_V7_SHA256,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = PINNED_FARM_TASKS_SHA256,
    multiday_doc: dict[str, Any] | None = None,
    generated_by: str = GENERATED_BY_V7_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> dict[str, Any]:
    """Build and strictly validate ``operations-contribution/5`` for ``settlement-007``."""
    scen_file = Path(scenario_path)
    farm_file = Path(farm_tasks_path)

    scenario, scenario_sha = load_scenario(scen_file)
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "settlement-007 scenario")
    if scenario.get("scenario_id") != SCENARIO_ID:
        raise ContractError(
            f"expected scenario_id={SCENARIO_ID!r}, got {scenario.get('scenario_id')!r}"
        )

    farm_tasks_doc, farm_tasks_raw = load_strict_json(farm_file)
    farm_tasks_sha = sha256_bytes(farm_tasks_raw)
    _check_expected_sha(farm_tasks_sha, expected_farm_tasks_sha256, "farm-operations-tasks")
    if not isinstance(farm_tasks_doc, dict) or not isinstance(farm_tasks_doc.get("tasks"), list):
        raise ContractError(f"invalid farm-operations-tasks catalog: {farm_file}")
    if len(farm_tasks_doc["tasks"]) != 9:
        raise ContractError(
            f"expected 9 rural Florida parcel tasks in {farm_file}, got {len(farm_tasks_doc['tasks'])}"
        )

    ledger = (
        multiday_doc
        if multiday_doc is not None
        else build_multiday_storm_and_inventory(
            scenario_path=scen_file,
            expected_scenario_sha256=expected_scenario_sha256,
        )
    )
    ms = ledger["multiday_storm_sequence_analysis"]
    gov = ms["governing_day2_c_min_summary"]
    r135 = ms["pack_tier_rollups"]["135_kwh"]
    r140 = ms["pack_tier_rollups"]["140_kwh"]
    hyb = ledger["hybrid_generator_and_water_prefill_comparison"]
    nom_reg = hyb["nominal_3day_sequence"]
    sq_reg = hyb["hurricane_squall_day2_sensitivity"]
    wp_gov = hyb["water_prefill_3day_governing_targets"]
    variants = ledger["multiday_operational_variants"]
    ctl_var = variants["ctl01_midday_vs_overnight_split_3day_carry"]
    plus1_var = variants["wet_plus1_pocket_pal_3day_carry"]
    inv = ledger["nutrient_30d_closed_loop_inventory_sim"]
    inv_sum = inv["summary"]
    sa_item = inv["items"]["nutrient_salt_a"]
    sb_item = inv["items"]["nutrient_salt_b"]
    sb_so = inv_sum["salt_b_d1_l14_stockout_days_by_delay"]
    wet_base_cmin = gov["all_six_day2_c_min_kwh"]["wet__baseline_bio"]
    wet_aug_cmin = gov["all_six_day2_c_min_kwh"]["wet__augmented_bio"]

    contribution_tasks: list[dict[str, Any]] = []
    # 1. Nine rural Florida parcel tasks (preserved from settlement-003..006).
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

    # 2. Six scale-tiered CEA tasks across the 6 crewed habitats.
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
                "rural-florida-agriculture (farm zone) under settlement-007 (14 active "
                "repositories across 10 zones, 6 retired settlement-004 repositories "
                "excluded from live dependencies, primary allocation tie-break policy "
                "prefer_non_humanoid_stationary_first with standard retained for legacy "
                "comparison). Preserves the 17 farm tasks (9 rural Florida parcel tasks, "
                "6 scale-tiered CEA tasks across the 6 crewed habitats, and 2 comparative "
                "deep-space-ship capillary/porous-tube microgravity hydroponics tasks tied "
                "to habitat-resource-sandbox Ledger 4) and adds the 3-day consecutive "
                "storm sequence (carried SOC & water stock), standalone 135/140 kWh vs "
                "hybrid 25 kW generator comparison, Day-1 water-tank pre-fill sizing, and "
                "30-day closed-loop Nutrient salt A & B inventory logistics simulation in "
                "examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json. "
                "Strictly synthetic and illustrative (R0 simulation-only, "
                "declared_assumption, inventory_logistics_only=true, agronomic_ready=false, "
                "nutrient_dosing_recommendation_allowed=false). BG-001..015 remain "
                "UNRESOLVED, sustainability remains not_assessed, physical_flight_ready "
                "remains false, and habitability_assessed remains false. No flight, "
                "agronomic, nutrient-dosing, electrical, clinical, wet-lab, food-security, "
                "food-safety, yield, nutritional, storm-certification, sustainability, "
                "physical, construction, or habitation readiness is claimed."
            ),
            "tasks": contribution_tasks,
            "capabilities": [],
            "longevity_links": [],
            "longevity_note": (
                "rural-florida-agriculture models synthetic rural Florida parcel operations, "
                "3-day consecutive storm carry resilience (battery/water/generator), "
                "30-day closed-loop declared-assumption inventory logistics simulation, "
                "controlled-environment agriculture (CEA), and comparative microgravity "
                "capillary hydroponics workflows supporting baseline fresh-produce nutrition "
                "rather than direct biological aging-hallmark interventions; structured "
                "evidence_depth-graded, owner_review_status-annotated longevity links, "
                "optional in_silico_or_synthetic_only virtual_cell_tool_hooks, and "
                "non-authorizing owner-s3-adjudication-worksheet/1 packets are authored in "
                "the active bio-lab (bioprinting-workbench), gene-editing-evidence, "
                "medical-research, neonatal-support-research, and training-center "
                "repositories. Plant trait-evidence references "
                "(docs/plant-trait-evidence-linkage.md) remain link-only and non-clinical."
            ),
            "gates": [
                (
                    "Owner review and approval of synthetic settlement-007 farm operations "
                    "contribution and 3-day storm / 30-day nutrient inventory study "
                    "(examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json) "
                    "pending (AI-assisted personal hobby and learning prototype; R0 simulation-only)."
                ),
                (
                    "BG-001..015 remain UNRESOLVED (human authority required; "
                    "constructionBlocked=true, nonHabitable=true, "
                    "constructionAuthorized=false, physical_operation_authorized=false)."
                ),
                (
                    "Sustainability remains not_assessed across all 9 settlement-007 sites "
                    "and farm fixtures; agronomic_ready=false; "
                    "nutrient_dosing_recommendation_allowed=false; "
                    "inventory_logistics_only=true; electrical_design_claim_allowed=false."
                ),
                (
                    "Zero retired settlement-004 repositories are referenced in live "
                    "dependencies; all 8 dependencies target active settlement-007 "
                    "contributing_repos (primary tie-break policy "
                    "prefer_non_humanoid_stationary_first)."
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
                    f"3-day consecutive Florida storm sequence (examples/settlement-007/"
                    f"multiday-storm-and-30d-nutrient-ledger.json, real indoor.simulate_day "
                    f"carry across storm-day-1 4h outage + 3h evening makeup outage 1140..1320 "
                    f"-> storm-day-2 7h outage 12:00-19:00 -> storm-day-3 4h recovery): "
                    f"Day-2 exact C_min spans {gov['lowest_day2_c_min_kwh']} to "
                    f"{gov['governing_day2_c_min_kwh']} kWh ({gov['governing_case_id']}); "
                    f"standalone 135 kWh sheds {r135['max_day2_shed_critical_kwh']} kWh on Day 2 "
                    f"whereas standalone 140 kWh clears all {r140['total_cases']} nominal cases "
                    f"at {r140['max_3day_total_shed_critical_kwh']} kWh critical shed; hybrid "
                    f"135/140 kWh + {hyb['generator_rating_kw']} kW generator burns "
                    f"{nom_reg['max_hybrid_3day_fuel_135kwh_l']}/{nom_reg['max_hybrid_3day_fuel_140kwh_l']} L "
                    f"nominal and {sq_reg['max_hybrid_3day_fuel_135kwh_l']}/{sq_reg['max_hybrid_3day_fuel_140kwh_l']} L "
                    f"under {sq_reg['day2_outage_solar_multiplier']}x squall cloud cover; Day-1 water "
                    f"pre-fill >= {wp_gov['zero_shed_140kwh_or_hybrid_zero_shortfall_l']} / "
                    f"{wp_gov['zero_shed_140kwh_or_hybrid_reserve_protected_l']} L clears all 3 days."
                ),
                (
                    f"30-day closed-loop Nutrient salt A ({sa_item['initial_stock_kg']} kg vs "
                    f"{sa_item['reserve_kg']} kg) & Nutrient salt B ({sb_item['initial_stock_kg']} kg "
                    f"< {sb_item['reserve_kg']} kg, {sb_item['initial_stock_minus_reserve_kg']} kg deficit) "
                    f"inventory logistics simulation ({inv_sum['total_trajectories_simulated']} trajectories "
                    f"across +/-2 d hurricane delivery-delay perturbations): Salt A incurs "
                    f"{inv_sum['salt_a_stockout_trajectories']} stockout trajectories; Salt B incurs "
                    f"{inv_sum['salt_b_stockout_trajectories']} stockout trajectories at d=1 kg/d, L=14 d "
                    f"({sb_so['-2d']}/{sb_so['0d']}/{sb_so['+2d']} stockout days). Strictly procurement "
                    f"bookkeeping (nutrient_dosing_recommendation_allowed=false, agronomic_ready=false, "
                    f"inventory_logistics_only=true); frozen baseline configs and modules remain untouched."
                ),
                (
                    f"CTL-01 3-day storm carry reconciliation: OCE full-attachment "
                    f"{ctl_var['oce_full_attachment_ac_kwh_per_op_day']} kWh/op-day "
                    f"({fmt_decimal(OCE_CTL01_AC_ENERGY_KWH_PER_WEEK)} kWh/wk AC at "
                    f"{fmt_decimal(OCE_CTL01_CHARGING_EFFICIENCY)} eff from "
                    f"{fmt_decimal(OCE_CTL01_MACHINE_ENERGY_KWH_PER_WEEK)} kWh/wk machine energy) "
                    f"vs RFA {ctl_var['rfa_midday_solar_block_kwh_per_op_day']} kWh/op-day midday "
                    f"block requires +{ctl_var['overnight_split_delta_kwh_per_op_day']} kWh/op-day "
                    f"overnight 00:00-07:00 split charging ({ctl_var['overnight_split_power_kw']} kW "
                    f"<= {ctl_var['single_phase_charger_limit_kw']} kW) in wet season to preserve "
                    f"0 kWh 3-day storm shed on a 140 kWh pack."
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
                        "Settlement-007 scenario contract (settlement_007_contract.py, primary "
                        "tie-break prefer_non_humanoid_stationary_first), crew capacity pools "
                        "across earth-surface-rural-florida (80 h/wk), the 6 crewed habitats, "
                        "and comparative deep-space-ship (144 h/wk), power/water utilities "
                        "alignment, and deep-space-ship Ledger 4 "
                        "microgravity_fluid_and_ventilation_separation (41.9625 L/day crop makeup, "
                        "839.25 L/day recirculation, 0.12111 kW capillary delivery/degasser)."
                    ),
                },
                {
                    "on_repo": "open-construction-equipment",
                    "reason": (
                        f"Construction equipment (CTL-01 / BF-001..008 concepts) for Florida parcel "
                        f"tasks, terrestrial fabrication bay loads ({fmt_decimal(OCE_BAY_TOTAL_DAILY_KWH)} "
                        f"kWh/day), and 3-day storm CTL-01 energy reconciliation "
                        f"({ctl_var['oce_full_attachment_ac_kwh_per_op_day']} kWh/op-day / "
                        f"{fmt_decimal(OCE_CTL01_AC_ENERGY_KWH_PER_WEEK)} kWh/wk full-attachment AC "
                        f"demand vs {fmt_decimal(CTL01_DAILY_KWH)} kWh/op-day midday solar block, "
                        f"+{ctl_var['overnight_split_delta_kwh_per_op_day']} kWh/op-day overnight "
                        f"split charging at {ctl_var['overnight_split_power_kw']} kW <= "
                        f"{fmt_decimal(OCE_CTL01_SINGLE_PHASE_CHARGER_KW)} kW in "
                        f"examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json)."
                    ),
                },
                {
                    "on_repo": "follow-me-drone-agent",
                    "reason": (
                        f"Supervised S1 autonomous aerial crop_scouting flights over the rural "
                        f"Florida parcel, citrus screenhouse, and drainage perimeter plus midday "
                        f"solar-surplus battery dock charging (1 kWh/op-day / 6 kWh/wk reserved "
                        f"reconciled against {fmt_decimal(DRONE_MODELED_ACTUAL_DAILY_KWH)} "
                        f"kWh/op-day / {fmt_decimal(DRONE_MODELED_ACTUAL_WEEKLY_KWH)} kWh/wk "
                        f"modeled actual)."
                    ),
                },
                {
                    "on_repo": "aerial-workload-study",
                    "reason": (
                        "Aerial crop-scouting workload budgeting and coverage-gap auditing "
                        "across wet and dry seasons."
                    ),
                },
                {
                    "on_repo": "humanoid-robotics",
                    "reason": (
                        f"Supervised S1/S2 robotic assistance for parcel, controlled-environment, "
                        f"and microgravity capillary hydroponics planting_harvesting and "
                        f"irrigation_maintenance tasks, plus Florida Pocket Pal midday charging "
                        f"({fmt_decimal(POCKET_PAL_BASE_DAILY_KWH)} kWh/day targeted relief vs "
                        f"{fmt_decimal(POCKET_PAL_PLUS1_TOTAL_DAILY_KWH)} kWh/day +1-unit wet "
                        f"3-day storm carry stress at {plus1_var['compound_load_kwh_per_day']} "
                        f"kWh/day in examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json)."
                    ),
                },
                {
                    "on_repo": "bioprinting-workbench",
                    "reason": (
                        f"Sole active bio-lab repository coupled onto the rural Florida campus "
                        f"microgrid ({fmt_decimal(BIOPRINT_DAILY_KWH)} kWh/day reference bench "
                        f"load evaluated across baseline_bio midday deferrable vs augmented_bio "
                        f"24h continuous critical setting wet Day-2 7h C_min = {wet_base_cmin} "
                        f"vs {wet_aug_cmin} kWh in "
                        f"examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json)."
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
                        "Operator safety, 3-day storm-mode checklist, controlled-environment "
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
            "built invalid settlement-007 operations contribution: " + "; ".join(errors),
            errors=errors,
        )

    serialized = canonical_json_bytes(contribution).decode("utf-8")
    for retired in RETIRED_REPOS:
        if retired in serialized:
            raise ContractError(
                f"retired settlement-004 repo {retired!r} must not appear in contribution"
            )
    return contribution


def emit_settlement_007(
    out_path: Path | str = DEFAULT_OPERATIONS_V7_OUT_PATH,
    *,
    multiday_out_path: Path | str | None = None,
    scenario_path: Path | str = DEFAULT_SCENARIO_V7_PATH,
    expected_scenario_sha256: str | None = PINNED_SCENARIO_V7_SHA256,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = PINNED_FARM_TASKS_SHA256,
    generated_by: str = GENERATED_BY_V7_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> tuple[bytes, bytes | None, dict[str, Any], dict[str, Any] | None]:
    """Build, validate, and write canonical ``operations-contribution/5`` (and optional multiday JSON)."""
    contrib_target = Path(out_path)
    check_safe_output_path(contrib_target)
    if contrib_target.resolve() in {
        Path(scenario_path).resolve(),
        Path(farm_tasks_path).resolve(),
    }:
        raise ContractError("output path must be distinct from all input files")

    multiday_bytes: bytes | None = None
    multiday_doc: dict[str, Any] | None = None
    if multiday_out_path is not None:
        multiday_bytes, multiday_doc = emit_multiday_storm_and_inventory(
            multiday_out_path,
            scenario_path=scenario_path,
            expected_scenario_sha256=expected_scenario_sha256,
        )

    contribution = build_settlement_007_contribution(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        farm_tasks_path=farm_tasks_path,
        expected_farm_tasks_sha256=expected_farm_tasks_sha256,
        multiday_doc=multiday_doc,
        generated_by=generated_by,
        repo_root=repo_root,
    )
    contrib_bytes = canonical_json_bytes(contribution)
    contrib_target.parent.mkdir(parents=True, exist_ok=True)
    contrib_target.write_bytes(contrib_bytes)
    return contrib_bytes, multiday_bytes, contribution, multiday_doc


def _cmd_emit(args: argparse.Namespace) -> int:
    try:
        contrib_bytes, multiday_bytes, _, _ = emit_settlement_007(
            args.out,
            multiday_out_path=args.multiday_out,
            scenario_path=args.scenario,
            expected_scenario_sha256=args.expect_scenario_sha256,
            farm_tasks_path=args.farm_tasks,
            repo_root=args.repo_root,
        )
    except (OSError, ContractError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.multiday_out is not None and multiday_bytes is not None:
        print(
            f"Wrote {args.multiday_out} ({len(multiday_bytes)} bytes, "
            f"sha256={sha256_bytes(multiday_bytes)})"
        )
    print(
        f"Wrote {args.out} ({len(contrib_bytes)} bytes, "
        f"sha256={sha256_bytes(contrib_bytes)})"
    )
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    try:
        # 1. Verify vendored contract & scenario pins + protected baseline files.
        contract_raw = DEFAULT_CONTRACT_V7_PATH.read_bytes()
        if (
            len(contract_raw) != PINNED_CONTRACT_V7_BYTES
            or sha256_bytes(contract_raw) != PINNED_CONTRACT_V7_SHA256
        ):
            raise ContractError("vendored settlement_007_contract.py pin mismatch")

        scen_path = Path(args.scenario)
        scen_raw = scen_path.read_bytes()
        if (
            len(scen_raw) != PINNED_SCENARIO_V7_BYTES
            or sha256_bytes(scen_raw) != PINNED_SCENARIO_V7_SHA256
        ):
            raise ContractError("vendored examples/settlement-007/scenario.json pin mismatch")
        scenario, scenario_sha = load_scenario(scen_path)

        for protected_path, exp_len, exp_sha, label in (
            (
                DEFAULT_INDOOR_CONFIG_PATH,
                PINNED_INDOOR_STORM_BYTES,
                PINNED_INDOOR_STORM_SHA256,
                "config/florida-elevated-humid-storm.json",
            ),
            (
                DEFAULT_STORM_SEQUENCE_PATH,
                PINNED_STORM_SEQUENCE_BYTES,
                PINNED_STORM_SEQUENCE_SHA256,
                "config/storm-sequence-example.json",
            ),
            (
                WATER_LEDGER_MOD_PATH,
                PINNED_WATER_LEDGER_MOD_BYTES,
                PINNED_WATER_LEDGER_MOD_SHA256,
                "src/floridafarm/water_thermal_nutrient_ledger.py",
            ),
            (
                STORM_RESILIENCE_MOD_PATH,
                PINNED_STORM_RESILIENCE_MOD_BYTES,
                PINNED_STORM_RESILIENCE_MOD_SHA256,
                "src/floridafarm/storm_resilience_and_nutrients.py",
            ),
        ):
            raw = protected_path.read_bytes()
            if len(raw) != exp_len or sha256_bytes(raw) != exp_sha:
                raise ContractError(f"{label} must remain untouched")

        # 2. Verify byte-exact multiday-storm-and-30d-nutrient-ledger.json.
        multiday_path = Path(args.multiday_file)
        multiday_doc = build_multiday_storm_and_inventory(scenario_path=scen_path)
        rebuilt_multiday_bytes = canonical_json_bytes(multiday_doc)
        committed_multiday_bytes = multiday_path.read_bytes()
        if rebuilt_multiday_bytes != committed_multiday_bytes:
            raise ContractError(
                f"DRIFT in {multiday_path}: committed={sha256_bytes(committed_multiday_bytes)}, "
                f"rebuilt={sha256_bytes(rebuilt_multiday_bytes)}"
            )

        # 3. Verify byte-exact operations-contribution.json & contract validation.
        contrib_path = Path(args.out)
        contrib_doc = build_settlement_007_contribution(
            scenario_path=scen_path,
            farm_tasks_path=args.farm_tasks,
            multiday_doc=multiday_doc,
            repo_root=args.repo_root,
        )
        rebuilt_contrib_bytes = canonical_json_bytes(contrib_doc)
        committed_contrib_bytes = contrib_path.read_bytes()
        if rebuilt_contrib_bytes != committed_contrib_bytes:
            raise ContractError(
                f"DRIFT in {contrib_path}: committed={sha256_bytes(committed_contrib_bytes)}, "
                f"rebuilt={sha256_bytes(rebuilt_contrib_bytes)}"
            )
        committed_obj, _ = load_strict_json(contrib_path)
        errors = validate_contribution(
            committed_obj,
            scenario,
            scenario_sha,
            repo_root=Path(args.repo_root),
            raise_on_error=False,
        )
        if errors:
            raise ContractError("invalid operations-contribution.json: " + "; ".join(errors))
    except (OSError, ContractError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(
        f"OK: scenario={scenario_sha[:12]} ({len(scen_raw)} B), "
        f"multiday={sha256_bytes(committed_multiday_bytes)[:12]} ({len(committed_multiday_bytes)} B), "
        f"contribution={sha256_bytes(committed_contrib_bytes)[:12]} ({len(committed_contrib_bytes)} B, "
        f"schema={contrib_doc['schema']}, tasks={len(contrib_doc['tasks'])}, "
        f"deps={len(contrib_doc['dependencies'])})"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="floridafarm.settlement_007",
        description="Emit or verify rural-florida-agriculture settlement-007 Phase 2 artifacts.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_emit = sub.add_parser("emit", help="Emit canonical operations-contribution/5 JSON.")
    p_emit.add_argument("--out", type=Path, default=DEFAULT_OPERATIONS_V7_OUT_PATH)
    p_emit.add_argument("--multiday-out", type=Path, default=None)
    p_emit.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V7_PATH)
    p_emit.add_argument("--expect-scenario-sha256", default=PINNED_SCENARIO_V7_SHA256)
    p_emit.add_argument("--farm-tasks", type=Path, default=DEFAULT_FARM_TASKS_PATH)
    p_emit.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    p_emit.set_defaults(func=_cmd_emit)

    p_chk = sub.add_parser(
        "check",
        help="Verify vendored pins, protected baselines, multiday ledger JSON, and contribution v5.",
    )
    p_chk.add_argument("--out", type=Path, default=DEFAULT_OPERATIONS_V7_OUT_PATH)
    p_chk.add_argument(
        "--multiday-file", type=Path, default=DEFAULT_MULTIDAY_LEDGER_OUT_PATH
    )
    p_chk.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V7_PATH)
    p_chk.add_argument("--farm-tasks", type=Path, default=DEFAULT_FARM_TASKS_PATH)
    p_chk.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    p_chk.set_defaults(func=_cmd_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


__all__ = [
    "ACTIVE_DEPENDENCY_REPOS",
    "DEFAULT_CONTRACT_V7_PATH",
    "DEFAULT_MULTIDAY_LEDGER_OUT_PATH",
    "DEFAULT_OPERATIONS_V7_OUT_PATH",
    "DEFAULT_SCENARIO_V7_PATH",
    "GENERATED_BY_V7_DEFAULT",
    "PINNED_CONTRACT_V7_BYTES",
    "PINNED_CONTRACT_V7_SHA256",
    "PINNED_FARM_TASKS_BYTES",
    "PINNED_FARM_TASKS_SHA256",
    "PINNED_SCENARIO_V7_BYTES",
    "PINNED_SCENARIO_V7_ID",
    "PINNED_SCENARIO_V7_SHA256",
    "PINNED_STORM_RESILIENCE_MOD_BYTES",
    "PINNED_STORM_RESILIENCE_MOD_SHA256",
    "PINNED_STORM_SEQUENCE_BYTES",
    "PINNED_STORM_SEQUENCE_SHA256",
    "PINNED_WATER_LEDGER_MOD_BYTES",
    "PINNED_WATER_LEDGER_MOD_SHA256",
    "build_settlement_007_contribution",
    "emit_settlement_007",
]


if __name__ == "__main__":
    raise SystemExit(main())
