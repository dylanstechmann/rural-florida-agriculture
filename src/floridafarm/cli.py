"""Command-line entry points for the rural-Florida scenario."""

import argparse
import hashlib
import json
from pathlib import Path

from .config import load_scenario
from .deep_space_cea_comparison import (
    DEFAULT_CEA_COMPARISON_OUT_PATH,
    DEFAULT_COUNTERFACTUAL_V4_PATH,
    DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
    DEFAULT_SITE_SUMMARY_V4_PATH,
    DEFAULT_TASK_ASSIGNMENTS_V4_PATH,
    emit_deep_space_cea_comparison,
)
from .farm_operations import (
    DEFAULT_FARM_TASKS_PATH,
    DEFAULT_OPERATIONS_CONTRIBUTION_PATH,
    DEFAULT_SCENARIO_V3_PATH,
    emit_settlement_003,
)
from .indoor import (
    RECOVERY_COUPLING_MODEL, IndoorScenarioError, load_indoor_scenario, simulate_day,
)
from .indoor_report import render_indoor_json, render_indoor_markdown
from .machinery import machinery_dispatch_bytes, simulate_machinery_dispatch
from .operations_calendar import (
    DEFAULT_CALENDAR_OUT_PATH,
    DEFAULT_SITE_SUMMARY_PATH,
    DEFAULT_TASK_ASSIGNMENTS_PATH,
    emit_operations_calendar,
)
from .report import render_report
from .settlement import (
    DEFAULT_CAMPUS_CONFIG_PATH,
    DEFAULT_EQUIPMENT_MANIFEST_PATH,
    DEFAULT_INDOOR_CONFIG_PATH,
    DEFAULT_MACHINERY_SCHEDULE_PATH,
    DEFAULT_SCENARIO_PATH,
    DEFAULT_YARD_TASKS_PATH,
    PINNED_EQUIPMENT_MANIFEST_SHA256,
    emit_settlement_contribution,
    sha256_bytes,
)
from .settlement_004 import (
    DEFAULT_OPERATIONS_V4_OUT_PATH,
    DEFAULT_SCENARIO_V4_PATH,
    DEFAULT_SOLAR_COUPLING_OUT_PATH,
    emit_settlement_004,
    emit_solar_microgrid_coupling,
)
from .settlement_005 import (
    DEFAULT_COMPOUND_STRESS_OUT_PATH,
    DEFAULT_OPERATIONS_V5_OUT_PATH,
    DEFAULT_SCENARIO_V5_PATH,
    DEFAULT_SOLAR_COUPLING_V4_PATH,
    emit_compound_microgrid_stress,
    emit_settlement_005,
)
from .settlement_multisite import (
    DEFAULT_SCENARIO_V2_PATH,
    emit_settlement_multisite_contribution,
)
from .storm_sequence import (
    receipt_bytes, render_storm_sequence_report, simulate_storm_days,
)
from .water_thermal_nutrient_ledger import (
    DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH,
    DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH,
    DEFAULT_WATER_THERMAL_NUTRIENT_OUT_PATH,
    emit_water_thermal_nutrient_ledger,
)
from .yard import yard_schedule, yard_window


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="floridafarm",
        description=(
            "Rural-Florida agriculture planning fixtures. Labeled placeholder "
            "arithmetic only: never a measurement, design or performance claim."
        ),
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    rep = sub.add_parser("report", help="generate the Markdown scenario report")
    rep.add_argument("--config", default="config/scenario.json")
    rep.add_argument("--out", required=True)
    rep.add_argument("--title", default=None)

    val = sub.add_parser("validate", help="validate the scenario file")
    val.add_argument("--config", default="config/scenario.json")

    day = sub.add_parser(
        "simulate-day", help="run the bounded NON-OPERATIONAL indoor interval simulation"
    )
    day.add_argument("--config", default="config/indoor-simulation.json")
    day.add_argument("--json-out", required=True)
    day.add_argument("--markdown-out", required=True)
    day.add_argument("--makeup-outage", nargs=2, type=int, metavar=("START_MINUTE", "END_MINUTE"),
                     help="Interrupt scheduled makeup water for a window of the simulated day")
    day.add_argument("--water-handoff-out", type=Path,
                     help="Write reservoir capacity and the exact JSON report digest for water-budget replay")

    yard = sub.add_parser("yard-window", help="compare an above-ground mock tote transfer with curtailed farm solar")
    yard.add_argument("--config", default="config/indoor-simulation.json")
    yard.add_argument("--equipment-manifest", required=True, type=Path)
    yard.add_argument("--expect-equipment-sha256", required=True)
    yard.add_argument("--window", required=True, nargs=2, type=int, metavar=("START_MINUTE", "END_MINUTE"))
    yard.add_argument("--task-power-kw", required=True, type=float,
                      help="Invented constant task load for the window")

    sched = sub.add_parser(
        "yard-schedule",
        help="evaluate multiple synthetic above-ground yard tasks without double-counting curtailed solar",
    )
    sched.add_argument("--config", default="config/florida-elevated-humid-storm.json")
    sched.add_argument("--equipment-manifest", required=True, type=Path)
    sched.add_argument("--expect-equipment-sha256", required=True)
    sched.add_argument("--tasks", required=True, type=Path,
                       help="JSON file containing a list of synthetic dry-yard tasks or an object with a 'tasks' list")

    storm = sub.add_parser(
        "simulate-storm-days",
        help="run a consecutive-storm day sequence with carried battery/water state and a deferred yard backlog",
    )
    storm.add_argument("--config", default="config/florida-elevated-humid-storm.json")
    storm.add_argument("--sequence", default="config/storm-sequence-example.json",
                       help="synthetic-farm-storm-sequence-input/1 document with per-day overrides and yard tasks")
    storm.add_argument("--equipment-manifest", required=True, type=Path)
    storm.add_argument("--expect-equipment-sha256", required=True)
    storm.add_argument("--json-out", required=True, type=Path)
    storm.add_argument("--report-out", type=Path, default=None,
                       help="Optional path for a synthetic served-versus-deferred "
                            "summary report derived from the receipt")

    mach = sub.add_parser(
        "machinery-schedule",
        help="dispatch synthetic multi-day machinery tasks over curtailed solar with a FIFO backlog",
    )
    mach.add_argument("--config", default="config/florida-elevated-humid-storm.json")
    mach.add_argument("--schedule", default="config/machinery-schedule-example.json",
                      help="synthetic-farm-machinery-schedule-input/1 document with per-day machinery tasks")
    mach.add_argument("--equipment-manifest", required=True, type=Path)
    mach.add_argument("--expect-equipment-sha256", required=True)
    mach.add_argument("--json-out", required=True, type=Path)

    settle = sub.add_parser(
        "emit-settlement",
        help="compute daily farm resource rollup and emit a settlement-contribution/1 JSON file",
    )
    settle.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_PATH,
                        help="Path to vendored settlement-scenario/1 JSON file")
    settle.add_argument("--expect-scenario-sha256", default=None,
                        help="Optional expected SHA-256 hex digest for the scenario file")
    settle.add_argument("--site", default=None,
                        help="Target site from scenario.sites (default: scenario.default_site)")
    settle.add_argument("--campus-config", type=Path, default=DEFAULT_CAMPUS_CONFIG_PATH)
    settle.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH)
    settle.add_argument("--machinery-schedule", type=Path, default=DEFAULT_MACHINERY_SCHEDULE_PATH)
    settle.add_argument("--yard-tasks", type=Path, default=DEFAULT_YARD_TASKS_PATH)
    settle.add_argument("--equipment-manifest", type=Path, default=DEFAULT_EQUIPMENT_MANIFEST_PATH)
    settle.add_argument("--expect-equipment-sha256", default=PINNED_EQUIPMENT_MANIFEST_SHA256)
    settle.add_argument("--out", required=True, type=Path,
                        help="Output path for canonical settlement-contribution/1 JSON")
    settle.add_argument("--rollup-out", type=Path, default=None,
                        help="Optional output path for the farm daily settlement rollup JSON")

    settle2 = sub.add_parser(
        "emit-settlement-002",
        help="compute 7-site farm profiles and opt-in caloric sensitivity and emit settlement-contribution/2 JSON",
    )
    settle2.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V2_PATH,
                         help="Path to vendored settlement-scenario/2 JSON file")
    settle2.add_argument("--expect-scenario-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for the v2 scenario file")
    settle2.add_argument("--campus-config", type=Path, default=DEFAULT_CAMPUS_CONFIG_PATH)
    settle2.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH)
    settle2.add_argument("--machinery-schedule", type=Path, default=DEFAULT_MACHINERY_SCHEDULE_PATH)
    settle2.add_argument("--yard-tasks", type=Path, default=DEFAULT_YARD_TASKS_PATH)
    settle2.add_argument("--equipment-manifest", type=Path, default=DEFAULT_EQUIPMENT_MANIFEST_PATH)
    settle2.add_argument("--expect-equipment-sha256", default=PINNED_EQUIPMENT_MANIFEST_SHA256)
    settle2.add_argument("--out", required=True, type=Path,
                         help="Output path for canonical settlement-contribution/2 JSON")
    settle2.add_argument("--caloric-out", type=Path, default=None,
                         help="Optional output path for canonical synthetic-farm-caloric-sensitivity/1 JSON")
    settle2.add_argument("--rollup-out", type=Path, default=None,
                         help="Optional output path for the farm daily settlement rollup JSON")

    settle3 = sub.add_parser(
        "emit-settlement-003",
        help="emit settlement-003 Florida parcel task catalog and operations-contribution/1 JSON",
    )
    settle3.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V3_PATH,
                         help="Path to vendored settlement-operations-scenario/1 JSON file")
    settle3.add_argument("--expect-scenario-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for the settlement-003 scenario file")
    settle3.add_argument("--campus-config", type=Path, default=DEFAULT_CAMPUS_CONFIG_PATH)
    settle3.add_argument("--out", type=Path, default=DEFAULT_OPERATIONS_CONTRIBUTION_PATH,
                         help="Output path for canonical operations-contribution/1 JSON")
    settle3.add_argument("--tasks-out", type=Path, default=DEFAULT_FARM_TASKS_PATH,
                         help="Output path for canonical synthetic-farm-operations-tasks/1 JSON")

    cal = sub.add_parser(
        "emit-operations-calendar",
        help="emit settlement-003 rural Florida Mon-Sat weekly operations calendar JSON",
    )
    cal.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V3_PATH,
                     help="Path to vendored settlement-operations-scenario/1 JSON file")
    cal.add_argument("--expect-scenario-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for the scenario file")
    cal.add_argument("--farm-tasks", type=Path, default=DEFAULT_FARM_TASKS_PATH,
                     help="Path to synthetic-farm-operations-tasks/1 JSON file")
    cal.add_argument("--expect-farm-tasks-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for farm-operations-tasks.json")
    cal.add_argument("--task-assignments", type=Path, default=DEFAULT_TASK_ASSIGNMENTS_PATH,
                     help="Path to vendored Phase 3 task-assignments.csv")
    cal.add_argument("--expect-task-assignments-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for task-assignments.csv")
    cal.add_argument("--site-summary", type=Path, default=DEFAULT_SITE_SUMMARY_PATH,
                     help="Path to vendored Phase 3 site-summary.csv")
    cal.add_argument("--expect-site-summary-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for site-summary.csv")
    cal.add_argument("--yard-tasks", type=Path, default=DEFAULT_YARD_TASKS_PATH,
                     help="Path to yard-schedule-example.json fixture")
    cal.add_argument("--expect-yard-tasks-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for yard-schedule-example.json")
    cal.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH,
                     help="Path to florida-elevated-humid-storm.json fixture")
    cal.add_argument("--expect-indoor-config-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for florida-elevated-humid-storm.json")
    cal.add_argument("--out", type=Path, default=DEFAULT_CALENDAR_OUT_PATH,
                     help="Output path for canonical floridafarm-weekly-operations-calendar/1 JSON")

    coup = sub.add_parser(
        "emit-solar-microgrid-coupling",
        help="emit settlement-004 rural Florida midday solar-microgrid charging coupling JSON",
    )
    coup.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V4_PATH,
                      help="Path to vendored settlement-operations-scenario/2 JSON file")
    coup.add_argument("--expect-scenario-sha256", default=None,
                      help="Optional expected SHA-256 hex digest for the settlement-004 scenario file")
    coup.add_argument("--calendar", type=Path, default=DEFAULT_CALENDAR_OUT_PATH,
                      help="Path to settlement-003 weekly-operations-calendar.json fixture")
    coup.add_argument("--expect-calendar-sha256", default=None,
                      help="Optional expected SHA-256 hex digest for weekly-operations-calendar.json")
    coup.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH,
                      help="Path to florida-elevated-humid-storm.json fixture")
    coup.add_argument("--expect-indoor-config-sha256", default=None,
                      help="Optional expected SHA-256 hex digest for florida-elevated-humid-storm.json")
    coup.add_argument("--out", type=Path, default=DEFAULT_SOLAR_COUPLING_OUT_PATH,
                      help="Output path for canonical floridafarm-solar-microgrid-coupling/1 JSON")

    settle4 = sub.add_parser(
        "emit-settlement-004",
        help="emit settlement-004 operations-contribution/2 JSON (and optional solar-microgrid coupling)",
    )
    settle4.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V4_PATH,
                         help="Path to vendored settlement-operations-scenario/2 JSON file")
    settle4.add_argument("--expect-scenario-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for the settlement-004 scenario file")
    settle4.add_argument("--farm-tasks", type=Path, default=DEFAULT_FARM_TASKS_PATH,
                         help="Path to settlement-003 farm-operations-tasks.json parcel catalog")
    settle4.add_argument("--expect-farm-tasks-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for farm-operations-tasks.json")
    settle4.add_argument("--calendar", type=Path, default=DEFAULT_CALENDAR_OUT_PATH,
                         help="Path to weekly-operations-calendar.json (used when --coupling-out is set)")
    settle4.add_argument("--expect-calendar-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for weekly-operations-calendar.json")
    settle4.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH,
                         help="Path to florida-elevated-humid-storm.json (used when --coupling-out is set)")
    settle4.add_argument("--expect-indoor-config-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for florida-elevated-humid-storm.json")
    settle4.add_argument("--out", type=Path, default=DEFAULT_OPERATIONS_V4_OUT_PATH,
                         help="Output path for canonical operations-contribution/2 JSON")
    settle4.add_argument("--coupling-out", type=Path, default=None,
                         help="Optional output path for canonical floridafarm-solar-microgrid-coupling/1 JSON")

    cea_cmp = sub.add_parser(
        "emit-deep-space-cea-comparison",
        help=(
            "emit settlement-004 Phase 4 Florida Field vs Terrestrial CEA vs "
            "Deep-Space Capillary Hydroponics comparison JSON"
        ),
    )
    cea_cmp.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V4_PATH,
                         help="Path to vendored settlement-operations-scenario/2 JSON file")
    cea_cmp.add_argument("--expect-scenario-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for the settlement-004 scenario file")
    cea_cmp.add_argument("--task-assignments", type=Path, default=DEFAULT_TASK_ASSIGNMENTS_V4_PATH,
                         help="Path to vendored settlement-004 Phase 3 task-assignments.csv")
    cea_cmp.add_argument("--expect-task-assignments-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for task-assignments.csv")
    cea_cmp.add_argument("--site-summary", type=Path, default=DEFAULT_SITE_SUMMARY_V4_PATH,
                         help="Path to vendored settlement-004 Phase 3 site-summary.csv")
    cea_cmp.add_argument("--expect-site-summary-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for site-summary.csv")
    cea_cmp.add_argument("--counterfactual", type=Path, default=DEFAULT_COUNTERFACTUAL_V4_PATH,
                         help="Path to vendored settlement-004 Phase 3 counterfactual-cap-inc.csv")
    cea_cmp.add_argument("--expect-counterfactual-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for counterfactual-cap-inc.csv")
    cea_cmp.add_argument("--solar-coupling", type=Path, default=DEFAULT_SOLAR_COUPLING_OUT_PATH,
                         help="Path to frozen settlement-004 solar-microgrid-coupling.json")
    cea_cmp.add_argument("--expect-solar-coupling-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for solar-microgrid-coupling.json")
    cea_cmp.add_argument("--operations-contribution", type=Path, default=DEFAULT_OPERATIONS_V4_OUT_PATH,
                         help="Path to frozen settlement-004 operations-contribution.json")
    cea_cmp.add_argument("--expect-operations-contribution-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for operations-contribution.json")
    cea_cmp.add_argument("--farm-tasks", type=Path, default=DEFAULT_FARM_TASKS_PATH,
                         help="Path to frozen settlement-003 farm-operations-tasks.json")
    cea_cmp.add_argument("--expect-farm-tasks-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for farm-operations-tasks.json")
    cea_cmp.add_argument("--settlement-v2-contribution", type=Path, default=DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
                         help="Path to frozen settlement-002 contribution.json")
    cea_cmp.add_argument("--expect-settlement-v2-contribution-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for settlement-002 contribution.json")
    cea_cmp.add_argument("--out", type=Path, default=DEFAULT_CEA_COMPARISON_OUT_PATH,
                         help="Output path for canonical floridafarm-deep-space-cea-comparison/1 JSON")

    cstress = sub.add_parser(
        "emit-compound-microgrid-stress",
        help="emit settlement-005 rural Florida compound 5-load microgrid stress JSON",
    )
    cstress.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V5_PATH,
                         help="Path to vendored settlement-operations-scenario/3 JSON file")
    cstress.add_argument("--expect-scenario-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for the settlement-005 scenario file")
    cstress.add_argument("--calendar", type=Path, default=DEFAULT_CALENDAR_OUT_PATH,
                         help="Path to settlement-003 weekly-operations-calendar.json fixture")
    cstress.add_argument("--expect-calendar-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for weekly-operations-calendar.json")
    cstress.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH,
                         help="Path to florida-elevated-humid-storm.json fixture")
    cstress.add_argument("--expect-indoor-config-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for florida-elevated-humid-storm.json")
    cstress.add_argument("--solar-coupling-v4", type=Path, default=DEFAULT_SOLAR_COUPLING_V4_PATH,
                         help="Path to frozen settlement-004 solar-microgrid-coupling.json fixture")
    cstress.add_argument("--expect-solar-coupling-v4-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for settlement-004 solar-microgrid-coupling.json")
    cstress.add_argument("--out", type=Path, default=DEFAULT_COMPOUND_STRESS_OUT_PATH,
                         help="Output path for canonical floridafarm-compound-microgrid-stress/1 JSON")

    settle5 = sub.add_parser(
        "emit-settlement-005",
        help="emit settlement-005 operations-contribution/3 JSON (and optional compound microgrid stress)",
    )
    settle5.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V5_PATH,
                         help="Path to vendored settlement-operations-scenario/3 JSON file")
    settle5.add_argument("--expect-scenario-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for the settlement-005 scenario file")
    settle5.add_argument("--farm-tasks", type=Path, default=DEFAULT_FARM_TASKS_PATH,
                         help="Path to settlement-003 farm-operations-tasks.json parcel catalog")
    settle5.add_argument("--expect-farm-tasks-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for farm-operations-tasks.json")
    settle5.add_argument("--calendar", type=Path, default=DEFAULT_CALENDAR_OUT_PATH,
                         help="Path to weekly-operations-calendar.json (used when --stress-out is set)")
    settle5.add_argument("--expect-calendar-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for weekly-operations-calendar.json")
    settle5.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH,
                         help="Path to florida-elevated-humid-storm.json (used when --stress-out is set)")
    settle5.add_argument("--expect-indoor-config-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for florida-elevated-humid-storm.json")
    settle5.add_argument("--solar-coupling-v4", type=Path, default=DEFAULT_SOLAR_COUPLING_V4_PATH,
                         help="Path to frozen settlement-004 solar-microgrid-coupling.json (used when --stress-out is set)")
    settle5.add_argument("--expect-solar-coupling-v4-sha256", default=None,
                         help="Optional expected SHA-256 hex digest for settlement-004 solar-microgrid-coupling.json")
    settle5.add_argument("--out", type=Path, default=DEFAULT_OPERATIONS_V5_OUT_PATH,
                         help="Output path for canonical operations-contribution/3 JSON")
    settle5.add_argument("--stress-out", type=Path, default=None,
                         help="Optional output path for canonical floridafarm-compound-microgrid-stress/1 JSON")

    wtn = sub.add_parser(
        "emit-water-thermal-nutrient-ledger",
        help=(
            "emit settlement-005 Phase 4.3 three-regime water, thermal, nutrient, "
            "and exact per-task farm automation absorption ledger JSON"
        ),
    )
    wtn.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO_V5_PATH,
                     help="Path to vendored settlement-operations-scenario/3 JSON file")
    wtn.add_argument("--expect-scenario-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for the settlement-005 scenario file")
    wtn.add_argument("--counterfactual-tasks", type=Path, default=DEFAULT_COUNTERFACTUAL_TASKS_V5_PATH,
                     help="Path to vendored settlement-005 Phase 3 counterfactual-task-assignments.csv")
    wtn.add_argument("--expect-counterfactual-tasks-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for counterfactual-task-assignments.csv")
    wtn.add_argument("--energy-thermal-overlay", type=Path, default=DEFAULT_ENERGY_THERMAL_OVERLAY_V5_PATH,
                     help="Path to vendored settlement-005 Phase 3 energy-thermal-overlay.csv")
    wtn.add_argument("--expect-energy-thermal-overlay-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for energy-thermal-overlay.csv")
    wtn.add_argument("--compound-stress", type=Path, default=DEFAULT_COMPOUND_STRESS_OUT_PATH,
                     help="Path to frozen settlement-005 compound-microgrid-stress.json")
    wtn.add_argument("--expect-compound-stress-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for compound-microgrid-stress.json")
    wtn.add_argument("--operations-contribution", type=Path, default=DEFAULT_OPERATIONS_V5_OUT_PATH,
                     help="Path to frozen settlement-005 operations-contribution.json")
    wtn.add_argument("--expect-operations-contribution-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for operations-contribution.json")
    wtn.add_argument("--indoor-config", type=Path, default=DEFAULT_INDOOR_CONFIG_PATH,
                     help="Path to frozen config/florida-elevated-humid-storm.json")
    wtn.add_argument("--expect-indoor-config-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for florida-elevated-humid-storm.json")
    wtn.add_argument("--farm-tasks", type=Path, default=DEFAULT_FARM_TASKS_PATH,
                     help="Path to frozen settlement-003 farm-operations-tasks.json")
    wtn.add_argument("--expect-farm-tasks-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for farm-operations-tasks.json")
    wtn.add_argument("--settlement-v2-contribution", type=Path, default=DEFAULT_SETTLEMENT_V2_CONTRIBUTION_PATH,
                     help="Path to frozen settlement-002 contribution.json")
    wtn.add_argument("--expect-settlement-v2-contribution-sha256", default=None,
                     help="Optional expected SHA-256 hex digest for settlement-002 contribution.json")
    wtn.add_argument("--out", type=Path, default=DEFAULT_WATER_THERMAL_NUTRIENT_OUT_PATH,
                     help="Output path for canonical floridafarm-water-thermal-nutrient-ledger/1 JSON")

    args = parser.parse_args(argv)
    if args.cmd == "emit-water-thermal-nutrient-ledger":
        try:
            wtn_payload, _ = emit_water_thermal_nutrient_ledger(
                args.out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                counterfactual_tasks_path=args.counterfactual_tasks,
                expected_counterfactual_tasks_sha256=args.expect_counterfactual_tasks_sha256,
                energy_thermal_overlay_path=args.energy_thermal_overlay,
                expected_energy_thermal_overlay_sha256=args.expect_energy_thermal_overlay_sha256,
                compound_stress_path=args.compound_stress,
                expected_compound_stress_sha256=args.expect_compound_stress_sha256,
                operations_contribution_path=args.operations_contribution,
                expected_operations_contribution_sha256=args.expect_operations_contribution_sha256,
                indoor_config_path=args.indoor_config,
                expected_indoor_config_sha256=args.expect_indoor_config_sha256,
                farm_tasks_path=args.farm_tasks,
                expected_farm_tasks_sha256=args.expect_farm_tasks_sha256,
                settlement_v2_contribution_path=args.settlement_v2_contribution,
                expected_settlement_v2_contribution_sha256=args.expect_settlement_v2_contribution_sha256,
            )
        except (OSError, ValueError) as error:
            wtn.error(str(error))
        print(
            f"wrote {args.out} ({len(wtn_payload)} bytes, sha256={sha256_bytes(wtn_payload)})"
        )
        return 0
    if args.cmd == "emit-compound-microgrid-stress":
        try:
            stress_payload, _ = emit_compound_microgrid_stress(
                args.out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                calendar_path=args.calendar,
                expected_calendar_sha256=args.expect_calendar_sha256,
                indoor_config_path=args.indoor_config,
                expected_indoor_config_sha256=args.expect_indoor_config_sha256,
                solar_coupling_v4_path=args.solar_coupling_v4,
                expected_solar_coupling_v4_sha256=args.expect_solar_coupling_v4_sha256,
            )
        except (OSError, ValueError) as error:
            cstress.error(str(error))
        print(
            f"wrote {args.out} ({len(stress_payload)} bytes, sha256={sha256_bytes(stress_payload)})"
        )
        return 0
    if args.cmd == "emit-settlement-005":
        try:
            contrib_payload, stress_payload, _, _ = emit_settlement_005(
                args.out,
                stress_out_path=args.stress_out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                farm_tasks_path=args.farm_tasks,
                expected_farm_tasks_sha256=args.expect_farm_tasks_sha256,
                calendar_path=args.calendar,
                expected_calendar_sha256=args.expect_calendar_sha256,
                indoor_config_path=args.indoor_config,
                expected_indoor_config_sha256=args.expect_indoor_config_sha256,
                solar_coupling_v4_path=args.solar_coupling_v4,
                expected_solar_coupling_v4_sha256=args.expect_solar_coupling_v4_sha256,
            )
        except (OSError, ValueError) as error:
            settle5.error(str(error))
        if args.stress_out is not None and stress_payload is not None:
            print(
                f"wrote {args.stress_out} ({len(stress_payload)} bytes, sha256={sha256_bytes(stress_payload)})"
            )
        print(
            f"wrote {args.out} ({len(contrib_payload)} bytes, sha256={sha256_bytes(contrib_payload)})"
        )
        return 0
    if args.cmd == "emit-deep-space-cea-comparison":
        try:
            cmp_payload, _ = emit_deep_space_cea_comparison(
                args.out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                task_assignments_path=args.task_assignments,
                expected_task_assignments_sha256=args.expect_task_assignments_sha256,
                site_summary_path=args.site_summary,
                expected_site_summary_sha256=args.expect_site_summary_sha256,
                counterfactual_path=args.counterfactual,
                expected_counterfactual_sha256=args.expect_counterfactual_sha256,
                solar_coupling_path=args.solar_coupling,
                expected_solar_coupling_sha256=args.expect_solar_coupling_sha256,
                operations_contribution_path=args.operations_contribution,
                expected_operations_contribution_sha256=args.expect_operations_contribution_sha256,
                farm_tasks_path=args.farm_tasks,
                expected_farm_tasks_sha256=args.expect_farm_tasks_sha256,
                settlement_v2_contribution_path=args.settlement_v2_contribution,
                expected_settlement_v2_contribution_sha256=args.expect_settlement_v2_contribution_sha256,
            )
        except (OSError, ValueError) as error:
            cea_cmp.error(str(error))
        print(
            f"wrote {args.out} ({len(cmp_payload)} bytes, sha256={sha256_bytes(cmp_payload)})"
        )
        return 0
    if args.cmd == "emit-solar-microgrid-coupling":
        try:
            coup_payload, _ = emit_solar_microgrid_coupling(
                args.out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                calendar_path=args.calendar,
                expected_calendar_sha256=args.expect_calendar_sha256,
                indoor_config_path=args.indoor_config,
                expected_indoor_config_sha256=args.expect_indoor_config_sha256,
            )
        except (OSError, ValueError) as error:
            coup.error(str(error))
        print(
            f"wrote {args.out} ({len(coup_payload)} bytes, sha256={sha256_bytes(coup_payload)})"
        )
        return 0
    if args.cmd == "emit-settlement-004":
        try:
            contrib_payload, coup_payload, _, _ = emit_settlement_004(
                args.out,
                coupling_out_path=args.coupling_out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                farm_tasks_path=args.farm_tasks,
                expected_farm_tasks_sha256=args.expect_farm_tasks_sha256,
                calendar_path=args.calendar,
                expected_calendar_sha256=args.expect_calendar_sha256,
                indoor_config_path=args.indoor_config,
                expected_indoor_config_sha256=args.expect_indoor_config_sha256,
            )
        except (OSError, ValueError) as error:
            settle4.error(str(error))
        if args.coupling_out is not None and coup_payload is not None:
            print(
                f"wrote {args.coupling_out} ({len(coup_payload)} bytes, sha256={sha256_bytes(coup_payload)})"
            )
        print(
            f"wrote {args.out} ({len(contrib_payload)} bytes, sha256={sha256_bytes(contrib_payload)})"
        )
        return 0
    if args.cmd == "emit-operations-calendar":
        try:
            cal_payload, _ = emit_operations_calendar(
                args.out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                farm_tasks_path=args.farm_tasks,
                expected_farm_tasks_sha256=args.expect_farm_tasks_sha256,
                task_assignments_path=args.task_assignments,
                expected_task_assignments_sha256=args.expect_task_assignments_sha256,
                site_summary_path=args.site_summary,
                expected_site_summary_sha256=args.expect_site_summary_sha256,
                yard_tasks_path=args.yard_tasks,
                expected_yard_tasks_sha256=args.expect_yard_tasks_sha256,
                indoor_config_path=args.indoor_config,
                expected_indoor_config_sha256=args.expect_indoor_config_sha256,
            )
        except (OSError, ValueError) as error:
            cal.error(str(error))
        print(
            f"wrote {args.out} ({len(cal_payload)} bytes, sha256={sha256_bytes(cal_payload)})"
        )
        return 0
    if args.cmd == "emit-settlement-003":
        try:
            contrib_payload, tasks_payload, _, _ = emit_settlement_003(
                args.out,
                tasks_out_path=args.tasks_out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                campus_config_path=args.campus_config,
            )
        except (OSError, ValueError) as error:
            settle3.error(str(error))
        print(
            f"wrote {args.tasks_out} ({len(tasks_payload)} bytes, sha256={sha256_bytes(tasks_payload)})"
        )
        print(
            f"wrote {args.out} ({len(contrib_payload)} bytes, sha256={sha256_bytes(contrib_payload)})"
        )
        return 0
    if args.cmd == "emit-settlement-002":
        try:
            contrib_payload, caloric_payload, _, _, _ = emit_settlement_multisite_contribution(
                args.out,
                caloric_out_path=args.caloric_out,
                rollup_out_path=args.rollup_out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                campus_config_path=args.campus_config,
                indoor_config_path=args.indoor_config,
                machinery_schedule_path=args.machinery_schedule,
                yard_tasks_path=args.yard_tasks,
                equipment_manifest_path=args.equipment_manifest,
                expected_equipment_sha256=args.expect_equipment_sha256,
            )
        except (OSError, ValueError) as error:
            settle2.error(str(error))
        print(
            f"wrote {args.out} ({len(contrib_payload)} bytes, sha256={sha256_bytes(contrib_payload)})"
        )
        if args.caloric_out is not None:
            print(
                f"wrote {args.caloric_out} ({len(caloric_payload)} bytes, sha256={sha256_bytes(caloric_payload)})"
            )
        return 0
    if args.cmd == "emit-settlement":
        try:
            payload, _, _ = emit_settlement_contribution(
                args.out,
                rollup_out_path=args.rollup_out,
                scenario_path=args.scenario,
                expected_scenario_sha256=args.expect_scenario_sha256,
                site=args.site,
                campus_config_path=args.campus_config,
                indoor_config_path=args.indoor_config,
                machinery_schedule_path=args.machinery_schedule,
                yard_tasks_path=args.yard_tasks,
                equipment_manifest_path=args.equipment_manifest,
                expected_equipment_sha256=args.expect_equipment_sha256,
            )
        except (OSError, ValueError) as error:
            settle.error(str(error))
        print(
            f"wrote {args.out} ({len(payload)} bytes, sha256={sha256_bytes(payload)})"
        )
        return 0
    if args.cmd == "yard-window":
        try:
            report = yard_window(args.config, args.equipment_manifest, args.expect_equipment_sha256,
                                 *args.window, args.task_power_kw)
        except (OSError, ValueError) as error:
            yard.error(str(error))
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0

    if args.cmd == "yard-schedule":
        try:
            report = yard_schedule(args.config, args.equipment_manifest,
                                   args.expect_equipment_sha256, args.tasks)
        except (OSError, ValueError) as error:
            sched.error(str(error))
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0

    if args.cmd == "simulate-storm-days":
        values = [args.config, args.sequence, args.equipment_manifest, args.json_out]
        if args.report_out is not None:
            values.append(args.report_out)
        paths = [Path(value).resolve() for value in values]
        if len(set(paths)) != len(paths):
            storm.error("config, sequence, manifest and output files must have distinct paths")
        try:
            report = simulate_storm_days(args.config, args.sequence,
                                         args.equipment_manifest, args.expect_equipment_sha256)
        except (OSError, ValueError) as error:
            storm.error(str(error))
        payload = receipt_bytes(report)
        Path(args.json_out).write_bytes(payload)
        if args.report_out is not None:
            summary = render_storm_sequence_report(report)
            args.report_out.write_bytes(
                (json.dumps(summary, indent=2, allow_nan=False) + "\n").encode("utf-8")
            )
        print(payload.decode("utf-8"), end="")
        return 0

    if args.cmd == "machinery-schedule":
        values = [args.config, args.schedule, args.equipment_manifest, args.json_out]
        paths = [Path(value).resolve() for value in values]
        if len(set(paths)) != len(paths):
            mach.error("config, schedule, manifest and output files must have distinct paths")
        try:
            report = simulate_machinery_dispatch(args.config, args.schedule,
                                                 args.equipment_manifest,
                                                 args.expect_equipment_sha256)
        except (OSError, ValueError) as error:
            mach.error(str(error))
        payload = machinery_dispatch_bytes(report)
        Path(args.json_out).write_bytes(payload)
        print(payload.decode("utf-8"), end="")
        return 0

    if args.cmd == "simulate-day":
        values = [args.config, args.json_out, args.markdown_out]
        if args.water_handoff_out is not None:
            values.append(args.water_handoff_out)
        paths = [Path(value).resolve() for value in values]
        if len(set(paths)) != len(paths) or any(
            a.exists() and b.exists() and a.samefile(b)
            for i, a in enumerate(paths) for b in paths[:i]
        ):
            day.error("config and output files must have distinct paths")
        try:
            indoor_cfg = load_indoor_scenario(args.config)
            result = simulate_day(indoor_cfg, makeup_outage=args.makeup_outage)
        except IndoorScenarioError as error:
            day.error(str(error))
        report_bytes = render_indoor_json(result).encode("utf-8")
        Path(args.json_out).write_bytes(report_bytes)
        with open(args.markdown_out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render_indoor_markdown(result))
        if args.water_handoff_out is not None:
            handoff = {
                "schema": "synthetic-farm-water-handoff/1",
                "report_sha256": hashlib.sha256(report_bytes).hexdigest(),
                "reservoir_capacity_l": indoor_cfg["water"]["capacity_l"],
            }
            if result["schema_version"] == 2:
                handoff.update({
                    "schema": "synthetic-farm-water-handoff/2",
                    "recovery_power_load": indoor_cfg["water"]["recovery_power_load"],
                    "coupling_model": RECOVERY_COUPLING_MODEL,
                })
            args.water_handoff_out.write_bytes((json.dumps(handoff, indent=2) + "\n").encode("utf-8"))
        print("wrote", args.json_out, "and", args.markdown_out)
        return 0

    cfg = load_scenario(args.config)

    if args.cmd == "validate":
        print("scenario config valid:", cfg["scenario"]["name"])
        return 0

    markdown = render_report(cfg, title=args.title)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(markdown)
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
