"""Synthetic settlement-006 operations-contribution/4 emitter and verifier for rural-florida-agriculture.

AI-assisted personal hobby and learning prototype for ``rural-florida-agriculture``
(``farm`` zone) under ``settlement-006`` (14 active repositories across 10 zones,
6 retired ``settlement-004`` repositories pinned read-only in ``scenario.retired_repos``,
9 sites including comparative 5/5 ledger ``deep-space-ship``, primary allocation
tie-break policy ``prefer_non_humanoid_stationary_first`` with ``standard`` retained
for legacy comparison).

Preserves all 17 farm tasks (9 rural Florida parcel tasks, 6 scale-tiered CEA tasks
across the 6 crewed habitats, and 2 comparative ``deep-space-ship`` capillary/porous-tube
microgravity hydroponics tasks tied to Ledger 4), keeps ``capabilities: []`` and
``longevity_links: []`` with an explicit ``longevity_note``, restricts all 8 live
dependencies to active ``settlement-006`` ``contributing_repos``, and pins the
Phase-2 Florida storm resilience sizing, Nutrient salt A & B logistics replenishment,
and CTL-01 energy reconciliation study in
``examples/settlement-006/storm-resilience-and-nutrient-replenishment.json``.

Strictly synthetic and illustrative (``R0`` simulation-only, ``declared_assumption``,
``agronomic_ready: false``, ``nutrient_dosing_recommendation_allowed: false``).
``BG-001..015`` remain UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, and ``habitability_assessed`` remains
``false``. No flight, agronomic, nutrient-dosing, electrical, storm-certification,
clinical, wet-lab, physical, construction, or habitation readiness is claimed.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Any

from .farm_operations import (
    CEA_TASK_SPECS,
    DEFAULT_FARM_TASKS_PATH,
    FLORIDA_SITE_ID,
    PARCEL_TASKS_SOURCE_REF,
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
from .settlement_005 import DEEP_SPACE_HYDRO_TASK_SPECS
from .settlement_006_contract import (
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
    DEFAULT_CONTRACT_V6_PATH,
    DEFAULT_SCENARIO_V6_PATH,
    DEFAULT_STORM_RESILIENCE_OUT_PATH,
    PINNED_CONTRACT_V6_BYTES,
    PINNED_CONTRACT_V6_SHA256,
    PINNED_SCENARIO_V6_BYTES,
    PINNED_SCENARIO_V6_ID,
    PINNED_SCENARIO_V6_SHA256,
    build_storm_resilience_and_nutrients,
    emit_storm_resilience_and_nutrients,
)

DEFAULT_OPERATIONS_V6_OUT_PATH = (
    REPO_ROOT / "examples" / "settlement-006" / "operations-contribution.json"
)
GENERATED_BY_V6_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm.settlement_006 emit "
    "--out examples/settlement-006/operations-contribution.json"
)

ACTIVE_DEPENDENCY_REPOS: tuple[str, ...] = (
    "aerial-workload-study",
    "base-editing-evidence",
    "bioprinting-workbench",
    "follow-me-drone-agent",
    "habitat-resource-sandbox",
    "humanoid-robotics",
    "open-construction-equipment",
    "uniStemCourseSimulators",
)


def _check_expected_sha(actual: str, expected: str | None, label: str) -> None:
    if expected is None:
        return
    if actual != expected.lower():
        raise ContractError(
            f"{label} SHA-256 mismatch: expected {expected.lower()}, got {actual}"
        )


def build_settlement_006_contribution(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V6_PATH,
    expected_scenario_sha256: str | None = PINNED_SCENARIO_V6_SHA256,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = PINNED_FARM_TASKS_SHA256,
    generated_by: str = GENERATED_BY_V6_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> dict[str, Any]:
    """Build and strictly validate ``operations-contribution/4`` for ``settlement-006``."""
    scen_file = Path(scenario_path)
    farm_file = Path(farm_tasks_path)

    scenario, scenario_sha = load_scenario(scen_file)
    _check_expected_sha(scenario_sha, expected_scenario_sha256, "settlement-006 scenario")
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

    contribution_tasks: list[dict[str, Any]] = []
    # 1. Nine rural Florida parcel tasks (preserved from settlement-003..005).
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
                "rural-florida-agriculture (farm zone) under settlement-006 (14 active "
                "repositories across 10 zones, 6 retired settlement-004 repositories "
                "excluded from live dependencies, primary allocation tie-break policy "
                "prefer_non_humanoid_stationary_first with standard retained for legacy "
                "comparison). Preserves the 17 farm tasks (9 rural Florida parcel tasks, "
                "6 scale-tiered CEA tasks across the 6 crewed habitats, and 2 comparative "
                "deep-space-ship capillary/porous-tube microgravity hydroponics tasks tied "
                "to habitat-resource-sandbox Ledger 4) and adds Florida storm resilience "
                "battery sizing, wet +1 Pocket Pal cyclic recharge bounds, 25 kW generator "
                "and water-tank pre-fill comparison, Nutrient salt A & B logistics "
                "replenishment, and OCE CTL-01 energy reconciliation in "
                "examples/settlement-006/storm-resilience-and-nutrient-replenishment.json. "
                "Strictly synthetic and illustrative (R0 simulation-only, "
                "declared_assumption, agronomic_ready=false, "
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
                "storm resilience battery/water/generator sizing, declared-assumption "
                "inventory logistics replenishment, controlled-environment agriculture (CEA), "
                "and comparative microgravity capillary hydroponics workflows supporting "
                "baseline fresh-produce nutrition rather than direct biological aging-hallmark "
                "interventions; structured evidence_depth-graded, owner_review_status-annotated "
                "longevity links and non-authorizing owner-s3-adjudication-worksheet/1 packets "
                "are authored in the active bio-lab (bioprinting-workbench), "
                "gene-editing-evidence, medical-research, neonatal-support-research, and "
                "training-center repositories. Plant trait-evidence references "
                "(docs/plant-trait-evidence-linkage.md) remain link-only and non-clinical."
            ),
            "gates": [
                (
                    "Owner review and approval of synthetic settlement-006 farm operations "
                    "contribution and storm resilience / nutrient logistics study "
                    "(examples/settlement-006/storm-resilience-and-nutrient-replenishment.json) "
                    "pending (AI-assisted personal hobby and learning prototype; R0 simulation-only)."
                ),
                (
                    "BG-001..015 remain UNRESOLVED (human authority required; "
                    "constructionBlocked=true, nonHabitable=true, "
                    "constructionAuthorized=false, physical_operation_authorized=false)."
                ),
                (
                    "Sustainability remains not_assessed across all 9 settlement-006 sites "
                    "and farm fixtures; agronomic_ready=false; "
                    "nutrient_dosing_recommendation_allowed=false; electrical_design_claim_allowed=false."
                ),
                (
                    "Zero retired settlement-004 repositories are referenced in live "
                    "dependencies; all 8 dependencies target active settlement-006 "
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
                    "Florida storm resilience sizing (examples/settlement-006/"
                    "storm-resilience-and-nutrient-replenishment.json, real indoor.simulate_day "
                    "across all 6 season x bio-mode combinations): exact C_min spans "
                    "112.333333 to 134.537324 kWh; 135/140 kWh packs yield 0 kWh critical shed, "
                    "0 L water shortfall, and 0 kWh extra grid-to-battery import under "
                    "targeted-relief 31.351548 kWh/d compound load; wet +1 Pocket Pal "
                    "(43.351548 kWh/d) exposes cyclic bounds recovery_target >= 91.250637 kWh "
                    "and grid_recovery >= 11.842239 kW; 25 kW storm generator covers peak "
                    "23.195898 kW; water pre-fill >= 55.104838 / 95.104838 L protects 90 kWh pack."
                ),
                (
                    "Nutrient salt A (30 kg vs 12 kg) and Nutrient salt B (9 kg < 12 kg, "
                    "-3 kg deficit) logistics replenishment schedule (ROP = reserve + d * L "
                    "for d in {0.25, 0.50, 1.00} kg/d and L in {3, 7, 14} d) is procurement "
                    "bookkeeping only (nutrient_dosing_recommendation_allowed=false, "
                    "agronomic_ready=false); config/florida-elevated-humid-storm.json and "
                    "water_thermal_nutrient_ledger.py remain unmodified."
                ),
                (
                    "CTL-01 energy reconciliation: OCE full-attachment 35.083333 kWh/op-day "
                    "(210.5 kWh/wk AC at 0.90 eff from 189.45 kWh/wk machine energy) exceeds "
                    "RFA's 12 kWh/op-day midday solar block by +23.083333 kWh/op-day "
                    "(+138.5 kWh/wk); dry/shoulder absorb full 35.083333 kWh/op-day in midday "
                    "solar on 135/140 kWh packs while wet season requires overnight 00:00-07:00 "
                    "split charging (3.297619 kW <= 3.3 kW) to preserve 0 kWh storm critical shed."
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
                        "Settlement-006 scenario contract (settlement_006_contract.py, primary "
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
                        "Construction equipment (CTL-01 / BF-001..008 concepts) for Florida parcel "
                        "tasks, terrestrial fabrication bay loads (5.65 kWh/day), and CTL-01 "
                        "energy reconciliation (35.083333 kWh/op-day / 210.5 kWh/wk full-attachment "
                        "AC demand vs 12 kWh/op-day midday solar block, +23.083333 kWh/op-day "
                        "overnight split charging at 3.297619 kW <= 3.3 kW in "
                        "examples/settlement-006/storm-resilience-and-nutrient-replenishment.json)."
                    ),
                },
                {
                    "on_repo": "follow-me-drone-agent",
                    "reason": (
                        "Supervised S1 autonomous aerial crop_scouting flights over the rural "
                        "Florida parcel, citrus screenhouse, and drainage perimeter plus midday "
                        "solar-surplus battery dock charging (1 kWh/op-day / 6 kWh/wk reserved "
                        "reconciled against 0.250729 kWh/op-day / 1.504376 kWh/wk modeled actual)."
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
                        "Supervised S1/S2 robotic assistance for parcel, controlled-environment, "
                        "and microgravity capillary hydroponics planting_harvesting and "
                        "irrigation_maintenance tasks, plus Florida Pocket Pal midday charging "
                        "(8 kWh/day targeted relief vs 20 kWh/day +1-unit wet cyclic stress "
                        "exposing recovery_target >= 91.250637 kWh and grid_recovery >= 11.842239 kW "
                        "in examples/settlement-006/storm-resilience-and-nutrient-replenishment.json)."
                    ),
                },
                {
                    "on_repo": "bioprinting-workbench",
                    "reason": (
                        "Sole active bio-lab repository coupled onto the rural Florida campus "
                        "microgrid (4.701548 kWh/day reference bench load evaluated across "
                        "baseline_bio midday deferrable vs augmented_bio 24h continuous critical "
                        "setting wet C_min = 133.666667 vs 134.537324 kWh in "
                        "examples/settlement-006/storm-resilience-and-nutrient-replenishment.json)."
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
            "built invalid settlement-006 operations contribution: " + "; ".join(errors),
            errors=errors,
        )

    serialized = canonical_json_bytes(contribution).decode("utf-8")
    for retired in RETIRED_REPOS:
        if retired in serialized:
            raise ContractError(
                f"retired settlement-004 repo {retired!r} must not appear in contribution"
            )
    return contribution


def emit_settlement_006(
    out_path: Path | str = DEFAULT_OPERATIONS_V6_OUT_PATH,
    *,
    storm_out_path: Path | str | None = None,
    scenario_path: Path | str = DEFAULT_SCENARIO_V6_PATH,
    expected_scenario_sha256: str | None = PINNED_SCENARIO_V6_SHA256,
    farm_tasks_path: Path | str = DEFAULT_FARM_TASKS_PATH,
    expected_farm_tasks_sha256: str | None = PINNED_FARM_TASKS_SHA256,
    generated_by: str = GENERATED_BY_V6_DEFAULT,
    repo_root: Path | None = REPO_ROOT,
) -> tuple[bytes, bytes | None, dict[str, Any], dict[str, Any] | None]:
    """Build, validate, and write canonical ``operations-contribution/4`` (and optional storm JSON)."""
    contrib_target = Path(out_path)
    check_safe_output_path(contrib_target)
    if contrib_target.resolve() in {Path(scenario_path).resolve(), Path(farm_tasks_path).resolve()}:
        raise ContractError("output path must be distinct from all input files")

    storm_bytes: bytes | None = None
    storm_doc: dict[str, Any] | None = None
    if storm_out_path is not None:
        storm_bytes, storm_doc = emit_storm_resilience_and_nutrients(
            storm_out_path,
            scenario_path=scenario_path,
            expected_scenario_sha256=expected_scenario_sha256,
        )

    contribution = build_settlement_006_contribution(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        farm_tasks_path=farm_tasks_path,
        expected_farm_tasks_sha256=expected_farm_tasks_sha256,
        generated_by=generated_by,
        repo_root=repo_root,
    )
    contrib_bytes = canonical_json_bytes(contribution)
    contrib_target.parent.mkdir(parents=True, exist_ok=True)
    contrib_target.write_bytes(contrib_bytes)
    return contrib_bytes, storm_bytes, contribution, storm_doc


def _cmd_emit(args: argparse.Namespace) -> int:
    try:
        contrib_bytes, storm_bytes, _, _ = emit_settlement_006(
            args.out,
            storm_out_path=args.storm_out,
            scenario_path=args.scenario,
            expected_scenario_sha256=args.expect_scenario_sha256,
            farm_tasks_path=args.farm_tasks,
            repo_root=args.repo_root,
        )
    except (OSError, ContractError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.storm_out is not None and storm_bytes is not None:
        print(
            f"Wrote {args.storm_out} ({len(storm_bytes)} bytes, "
            f"sha256={sha256_bytes(storm_bytes)})"
        )
    print(
        f"Wrote {args.out} ({len(contrib_bytes)} bytes, "
        f"sha256={sha256_bytes(contrib_bytes)})"
    )
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    try:
        # 1. Verify vendored contract & scenario pins + untouched indoor fixture.
        contract_raw = DEFAULT_CONTRACT_V6_PATH.read_bytes()
        if (
            len(contract_raw) != PINNED_CONTRACT_V6_BYTES
            or sha256_bytes(contract_raw) != PINNED_CONTRACT_V6_SHA256
        ):
            raise ContractError("vendored settlement_006_contract.py pin mismatch")

        scen_path = Path(args.scenario)
        scen_raw = scen_path.read_bytes()
        if (
            len(scen_raw) != PINNED_SCENARIO_V6_BYTES
            or sha256_bytes(scen_raw) != PINNED_SCENARIO_V6_SHA256
        ):
            raise ContractError("vendored examples/settlement-006/scenario.json pin mismatch")
        scenario, scenario_sha = load_scenario(scen_path)

        indoor_raw = DEFAULT_INDOOR_CONFIG_PATH.read_bytes()
        if (
            len(indoor_raw) != PINNED_INDOOR_STORM_BYTES
            or sha256_bytes(indoor_raw) != PINNED_INDOOR_STORM_SHA256
        ):
            raise ContractError("config/florida-elevated-humid-storm.json must remain untouched")

        # 2. Verify byte-exact storm-resilience-and-nutrient-replenishment.json.
        storm_path = Path(args.storm_file)
        storm_doc = build_storm_resilience_and_nutrients(scenario_path=scen_path)
        rebuilt_storm_bytes = canonical_json_bytes(storm_doc)
        committed_storm_bytes = storm_path.read_bytes()
        if rebuilt_storm_bytes != committed_storm_bytes:
            raise ContractError(
                f"DRIFT in {storm_path}: committed={sha256_bytes(committed_storm_bytes)}, "
                f"rebuilt={sha256_bytes(rebuilt_storm_bytes)}"
            )

        # 3. Verify byte-exact operations-contribution.json & contract validation.
        contrib_path = Path(args.out)
        contrib_doc = build_settlement_006_contribution(
            scenario_path=scen_path,
            farm_tasks_path=args.farm_tasks,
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
        f"storm={sha256_bytes(committed_storm_bytes)[:12]} ({len(committed_storm_bytes)} B), "
        f"contribution={sha256_bytes(committed_contrib_bytes)[:12]} ({len(committed_contrib_bytes)} B, "
        f"schema={contrib_doc['schema']}, tasks={len(contrib_doc['tasks'])}, "
        f"deps={len(contrib_doc['dependencies'])})"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="floridafarm.settlement_006",
        description="Emit or verify rural-florida-agriculture settlement-006 Phase 2 artifacts.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_emit = sub.add_parser("emit", help="Emit canonical operations-contribution/4 JSON.")
    p_emit.add_argument("--out", type=Path, default=DEFAULT_OPERATIONS_V6_OUT_PATH)
    p_emit.add_argument("--storm-out", type=Path, default=None)
    p_emit.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V6_PATH)
    p_emit.add_argument("--expect-scenario-sha256", default=PINNED_SCENARIO_V6_SHA256)
    p_emit.add_argument("--farm-tasks", type=Path, default=DEFAULT_FARM_TASKS_PATH)
    p_emit.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    p_emit.set_defaults(func=_cmd_emit)

    p_chk = sub.add_parser(
        "check",
        help="Verify vendored pins, untouched indoor config, storm resilience JSON, and contribution v4.",
    )
    p_chk.add_argument("--out", type=Path, default=DEFAULT_OPERATIONS_V6_OUT_PATH)
    p_chk.add_argument("--storm-file", type=Path, default=DEFAULT_STORM_RESILIENCE_OUT_PATH)
    p_chk.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V6_PATH)
    p_chk.add_argument("--farm-tasks", type=Path, default=DEFAULT_FARM_TASKS_PATH)
    p_chk.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    p_chk.set_defaults(func=_cmd_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


__all__ = [
    "ACTIVE_DEPENDENCY_REPOS",
    "DEFAULT_CONTRACT_V6_PATH",
    "DEFAULT_OPERATIONS_V6_OUT_PATH",
    "DEFAULT_SCENARIO_V6_PATH",
    "DEFAULT_STORM_RESILIENCE_OUT_PATH",
    "GENERATED_BY_V6_DEFAULT",
    "PINNED_CONTRACT_V6_BYTES",
    "PINNED_CONTRACT_V6_SHA256",
    "PINNED_FARM_TASKS_BYTES",
    "PINNED_FARM_TASKS_SHA256",
    "PINNED_SCENARIO_V6_BYTES",
    "PINNED_SCENARIO_V6_ID",
    "PINNED_SCENARIO_V6_SHA256",
    "build_settlement_006_contribution",
    "emit_settlement_006",
]


if __name__ == "__main__":
    raise SystemExit(main())
