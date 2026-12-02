# Rural Florida high-tech agriculture concept

A personal hobby and learning project developed with AI assistance.

The coincident recovery/outage fixture exercises how pump service changes
the water balance during the same electrical outage.

```sh
PYTHONPATH=src python3 -m floridafarm simulate-day \
  --config config/indoor-coincident-recovery-outage.json \
  --json-out /tmp/coincident.json --markdown-out /tmp/coincident.md \
  --water-handoff-out /tmp/coincident-water.json
```

Its three outage intervals serve 100%, 80% and 0% of the pump load.
The invented 15 L/h recovery schedule loses 18 L, leading to 13 L of unmet
withdrawal. The Markdown report shows scheduled and delivered recovery
beside pump service. These agent-run fixture results can be consumed by
Habitat Resource Sandbox through the existing v2 water handoff.

Standalone scenario track: rural Florida, USA — flood-aware, storm-rated,
solar-plus-storage controlled-environment agriculture for higher-value crops.

Status: agent-drafted 2026-10-27 from the owner's direction. Labeled
placeholder assumptions only. No site is chosen, nothing here is
owner-reviewed or independently reviewed, and no number is a measurement,
price quote or performance claim. Regenerate outputs after editing the
scenario file; never hand-edit generated files.

This repository is maintained independently. It began as a scenario track
beside a separate Iran controlled-environment concept and was split into
its own repository so the two can be published, updated and compared
independently.

## Why a scenario track

A separate Iran concept asks how controlled-environment agriculture adapts
across a large, water-constrained country. This repository asks the same
question for a completely different environment: rural Florida — humid,
hurricane-exposed, flood-prone, rain-rich, with strong winter fresh-market
demand and a different pest and disease picture. Keeping it a labeled,
config-driven scenario (rather than a fixed design) is the pattern borrowed
from an earlier private project: a scenario track beside a baseline, never
replacing it.

## Shared conventions

- Color legend: blue water, green nutrients/crops, orange power, purple
  controls, red waste/purge, gray structure.
- Scene pattern: index, campus, systems schematic.
- Honesty rules: concept visualization and placeholder arithmetic, never
  engineering, survey or construction data.

## What is deliberately different

- Cooling and dehumidification instead of winter heating.
- Elevated, storm-rated, above-ground construction (raised-floor placeholder
  1.2 m). NOT an underground bunker: rural Florida means a high water table,
  flood exposure and hurricanes, so below-grade space is a liability there.
- Hurricane-rated ballasted PV racking, storm shutters/straps, a retention
  pond, and rainwater harvest sized against the water balance.
- Citrus (oranges) in a CUPS-style insect-exclusion screenhouse, not in
  stacked indoor racks: citrus is a tall, long-lived tree crop, and the
  Florida-relevant framing is psyllid/HLB exclusion research, not racks.
- High-value fresh crops first (pea shoots, herbs, strawberries, tomatoes,
  peppers). Peas are evaluated honestly: as pea shoots (fast turns, premium
  pricing, genuinely suited to racks) rather than as a bulk protein play.

## Structure

```
rural-florida-agriculture/
├── README.md                  # this file
├── pyproject.toml
├── .gitignore
├── config/
│   ├── scenario.json               # original labeled daily-model assumptions
│   ├── indoor-simulation.json      # separate synthetic interval fixture
│   ├── indoor-power-coupled-recovery.json # opt-in schema-v2 recovery coupling
│   ├── indoor-coincident-recovery-outage.json # pinned v2 coincident outage fixture
│   ├── florida-elevated-humid-storm.json # synthetic elevated FL humid/storm/solar-surplus v2 fixture
│   ├── yard-schedule-example.json  # synthetic BF-001 + pocket-pal multi-task yard schedule
│   ├── storm-sequence-example.json # synthetic three-day consecutive-storm sequence with deferred yard backlog
│   ├── machinery-schedule-example.json # synthetic three-day machinery dispatch schedule with FIFO backlog
│   └── indoor-96.json              # 96 quarter-hour interval fixture
├── docs/
│   ├── crop-system-matrix.md          # hand-written crop reasoning
│   ├── water-energy-model.md          # model equations and regen instructions
│   ├── resilience-and-automation.md   # flood/storm resilience, N+1, local-first
│   ├── scenario-report.md             # GENERATED original report (tests pin it)
│   ├── indoor-simulation.md           # interval units, equations and exact scope
│   ├── indoor-simulation-report.md    # GENERATED indoor Markdown (tests pin it)
│   ├── plant-trait-evidence-linkage.md # link-only map to sibling plant trait-evidence records
│   ├── settlement-001.md              # synthetic settlement-001 farm rollup and provenance notes
│   ├── settlement-002.md              # synthetic settlement-002 7-site profile and caloric sensitivity notes
│   ├── settlement-003.md              # synthetic settlement-003 parcel task catalog and operations notes
│   ├── settlement-003-calendar.md     # synthetic settlement-003 rural Florida Mon-Sat weekly operations calendar notes
│   ├── settlement-004.md              # synthetic settlement-004 solar-microgrid coupling and operations contribution notes
│   ├── settlement-004-cea-comparison.md # synthetic settlement-004 Phase 4 Florida field vs CEA vs deep-space hydroponics comparison
│   └── indoor-simulation.json         # GENERATED indoor JSON (tests pin it)
├── examples/settlement-001/
│   ├── scenario.json                  # vendored canonical settlement-scenario/1 contract
│   └── contribution.json              # GENERATED farm settlement-contribution/1 JSON (tests pin it)
├── examples/settlement-002/
│   ├── scenario.json                  # vendored canonical settlement-scenario/2 contract
│   ├── caloric-sensitivity.json       # GENERATED opt-in low/ref/high kcal sensitivity JSON (tests pin it)
│   └── contribution.json              # GENERATED 7-site farm settlement-contribution/2 JSON (tests pin it)
├── examples/settlement-003/
│   ├── allocation/                    # vendored Phase 3 hub allocation CSVs (task-assignments.csv, site-summary.csv)
│   ├── scenario.json                  # vendored canonical settlement-operations-scenario/1 contract
│   ├── farm-operations-tasks.json     # GENERATED Florida parcel wet/dry seasonal task catalog (tests pin it)
│   ├── operations-contribution.json   # GENERATED farm operations-contribution/1 JSON (tests pin it)
│   └── weekly-operations-calendar.json # GENERATED Mon-Sat rural Florida weekly operations calendar (tests pin it)
├── examples/settlement-004/
│   ├── allocation/                    # vendored Phase 3 hub allocation CSVs (task-assignments, site-summary, counterfactual-cap-inc)
│   ├── scenario.json                  # vendored canonical settlement-operations-scenario/2 contract
│   ├── solar-microgrid-coupling.json  # GENERATED Mon-Sat solar-surplus charging & battery headroom coupling (tests pin it)
│   ├── operations-contribution.json   # GENERATED farm operations-contribution/2 JSON with deep-space-ship tasks (tests pin it)
│   └── deep-space-cea-comparison.json # GENERATED Phase 4 three-regime Florida/CEA/deep-space comparison JSON (tests pin it)
├── src/floridafarm/           # daily model plus isolated indoor simulator and CLIs
├── tests/                     # unittest suite (stdlib only)
└── viz/
    ├── rural-florida-campus.blend   # FLRural_* scenes (separate from Iran blend)
    └── renders/                    # 1920x1080 PNG renders
```

## Run it

Python 3.10 or later, standard library only.

```bash
cd rural-florida-agriculture
PYTHONPATH=src python -m floridafarm validate                      # check the scenario file
PYTHONPATH=src python -m floridafarm report --out docs/scenario-report.md   # regenerate the report
python -m unittest discover -s tests -v                            # run the test suite
```

`tests/test_report.py` fails if the committed `docs/scenario-report.md` no
longer matches the model, so the generated file never silently drifts from
the assumptions.

### Separate NON-OPERATIONAL indoor simulated day

A bounded interval fixture exercises lighting, timers, energy dispatch,
battery recovery, water stock and inventory metadata without changing the
original daily scenario or its generated report:

```bash
PYTHONPATH=src python3 -m floridafarm simulate-day \
  --config config/indoor-simulation.json \
  --json-out docs/indoor-simulation.json \
  --markdown-out docs/indoor-simulation-report.md
```

The default is 24 hourly intervals; a configured count must divide 1440 and
is capped at 96. Source-labelled synthetic PPFD schedules produce union
photoperiod and DLI arithmetic. Half-open timer windows support gaps,
overlaps and midnight wrapping. The energy ledger accounts for continuous
and scheduled loads, solar/grid availability, battery state, critical and
noncritical served/shed energy, conservation and recovery. A separate water
ledger tracks stock, recovery, makeup, shortfall and reserve. Chemical and
nutrient records are provenance/stock/reserve metadata only.

This track is **NON-OPERATIONAL simulation**: no actuator or hardware
interface, no real-site measurements, no crop-specific nutrient dosing or
mixing recommendation, no food-safety claim, and no storm-resilience
certification. The generic arid fixture is not measured Iran site data.
Plant base editing is outside this model and, if discussed elsewhere, is a
separate trait-evidence layer (see `docs/plant-trait-evidence-linkage.md`)
rather than an environmental-control substitute. See
`docs/indoor-simulation.md` for equations, validation and all unvalidated
assumptions. Both indoor outputs are deterministic and pinned by
`tests/test_indoor_report.py`.

For an explicit, invented same-interval recovery/power assumption, use
`config/indoor-power-coupled-recovery.json`. It emits schema v2 and scales
scheduled recovery by the existing pump load's `served_kwh / requested_kwh`
without adding energy or changing water-stock recurrence. Its
`synthetic-farm-water-handoff/2` includes the report digest, reservoir
capacity, load identity and coupling model. The current Habitat Resource
Sandbox consumer accepts matching v1 or v2 report and handoff pairs, verifies
the handoff's exact report SHA-256 against the report bytes, and rejects mixed
schemas. Schema v2 remains opt-in and synthetic. This single-load gate is not
an agronomic, sustainability or water-quality claim and does not model all
water-power dependencies. See `docs/indoor-simulation.md` for the v2 command
and exact metadata.

`tests/test_indoor_blackout.py` also pins the studied schema-v1 blackout
artifact: with grid and solar disabled and the battery at its reserve floor,
all 643.2 kWh are shed while the deliberately independent agricultural water
ledger still records 480 L served withdrawal and 315 L recovered. The separate
habitat consumer's 21 power/water-coupling conflicts remain an external
integration result; the producer does not silently adopt that coupling.

## 3D visualizations

`viz/rural-florida-campus.blend` holds three labeled scenes:
`FLRural_Index` (title card and legend), `FLRural_Campus` (elevated
flood-aware campus: grow halls on piers, CUPS-style citrus screenhouse,
packhouse, battery + generator shed, rain tanks and treatment skid, solar
field, retention pond) and `FLRural_Systems` (node-link schematic of water,
power, controls, N+1 and storm mode). Renders are in `viz/renders/`.
Metric units: 1 Blender unit = 1 metre.

## Pattern borrowed from an earlier private project

- A labeled side scenario beside a baseline, never replacing it.
- Config-driven assumptions; regenerate outputs instead of hand-editing.
- A generated report pinned by tests (report/model agreement enforced).
- Local-first control: the facility keeps running safely without internet.
- N+1 redundancy for pumps, controllers, dosing and the critical power path.
- A qualification ladder: simulated day → wet test → commissioning → first
  crop-cycle audit. Demonstrations are never promoted to dependable capability.
- Honest negatives printed instead of hidden — for example, the placeholder
  battery falls short of the 12-hour critical-load autonomy target, and the
  report says so rather than resizing silently.

## Honesty rules

This is concept visualization and placeholder arithmetic. Real deployment
needs site selection, soil and water-table
studies, wind and flood design to real codes, permits, water rights, market
research, food-safety plans and local agronomy.


### Above-ground yard energy

The `yard-window` command uses the OCE BUNKER-01 manifest's BF-001 fleet
identity for a synthetic tagged tote transfer in a dry yard. Supply the
SHA-256 recorded by the producer and a placeholder constant task load.
From the farm repository, read the JSON report on stdout with

```sh
PYTHONPATH=src python3 -m floridafarm yard-window --config config/indoor-simulation.json \
  --equipment-manifest /path/to/component-manifest.json \
  --expect-equipment-sha256 e295a1fd6c7e1519a96bbef4bf86736b5f6d16b393f0f9151eaa8df93b44c736 \
  --window 690 780 --task-power-kw 2
```

The window includes its start minute and ends before its end minute.
The report credits only curtailed solar remaining after the farm's own
dispatch, assuming that energy is spread evenly inside each farm interval.
Unused energy in one interval cannot satisfy a later shortage. The default
farm fixture has no curtailed solar and all 3 kWh of this invented task
remain unserved. Its task load is independent of OCE's one-time construction
assumptions. The farm report digest supports comparison with `simulate-day`.

For a synthetic Florida-context elevated campus (no below-grade rooms) with
midday curtailed solar surplus and a late-afternoon convective storm outage,
use `config/florida-elevated-humid-storm.json` with `simulate-day` or the
multi-task `yard-schedule` command (`schema: "synthetic-farm-yard-schedule/1"`):

```sh
PYTHONPATH=src python3 -B -m floridafarm yard-schedule \
  --config config/florida-elevated-humid-storm.json \
  --equipment-manifest /path/to/component-manifest.json \
  --expect-equipment-sha256 <producer-sha256> \
  --tasks config/yard-schedule-example.json
```

`yard-schedule` deducts credited energy from each interval's remaining curtailed
solar budget so overlapping tasks cannot double-count surplus energy, flags
same-zone and shared-charger overlaps, and remains strictly `simulation_only`
with no physical operation authorization or measured field performance claims.
See `docs/indoor-simulation.md` for details.

For a multi-day consecutive-storm rehearsal, `simulate-storm-days` repeats the
bounded `simulate_day` simulation over a per-day sequence
(`config/storm-sequence-example.json`, schema
`synthetic-farm-storm-sequence-input/1`), deep-copying the base scenario each
day and carrying the previous day's final battery charge and water stock
forward. Unserved yard-task energy on a storm day rolls into a FIFO backlog
that later days re-attempt from any remaining curtailed solar. The receipt
(schema `synthetic-farm-storm-sequence/1`) stays `simulation_only` with
`physical_operation_authorized: false` and `agronomic_claim_allowed: false`:

```sh
PYTHONPATH=src python3 -B -m floridafarm simulate-storm-days \
  --config config/florida-elevated-humid-storm.json \
  --sequence config/storm-sequence-example.json \
  --equipment-manifest /path/to/component-manifest.json \
  --expect-equipment-sha256 <producer-sha256> \
  --json-out /tmp/storm-days.json
```

A day whose sequence entry omits (or nulls) `yard_tasks` is marked
`yard_tasks_status: "missing"` with `totals.yard_task_records_missing` and
`yard_totals_complete: false`, so an absent task record can never read as zero
served or deferred work; an explicit empty list stays a declared zero. Adding
`--report-out /tmp/storm-days-report.json` writes a
`synthetic-farm-storm-sequence-report/1` served-versus-deferred summary with
role-level kWh totals, units, time basis and input provenance across
consecutive days. The existing three-day example output remains byte-identical
(receipt SHA-256 starts `587c9cff`).

For a multi-day machinery dispatch grouped by OCE role class and pinned asset
identity, `machinery-schedule` repeats the bounded `simulate_day` simulation
over a per-day schedule (`config/machinery-schedule-example.json`, schema
`synthetic-farm-machinery-schedule-input/1`), carries battery/water state and
a FIFO backlog across days, validates the pinned OCE manifest, and accepts an
optional fail-closed `work_package_id` (`BW-###`) cross-reference. Its receipt
(schema `synthetic-farm-machinery-dispatch/1`) reports role-level and
asset-level kWh totals and keeps one-time construction energy separate from
the recurring operating ledger:

```sh
PYTHONPATH=src python3 -B -m floridafarm machinery-schedule \
  --config config/florida-elevated-humid-storm.json \
  --schedule config/machinery-schedule-example.json \
  --equipment-manifest /path/to/component-manifest.json \
  --expect-equipment-sha256 <producer-sha256> \
  --json-out /tmp/machinery-dispatch.json
```

Each day is bounded to `MAX_TASKS_PER_DAY` (100) machinery tasks so the
pairwise conflict scan stays bounded; an over-cap day fails closed.

### Plant trait evidence linkage (link-only)

`docs/plant-trait-evidence-linkage.md` is a link-only cross-map to the sibling
`base-editing-evidence` repository's plant-stage records
(`data/plant_addendum.json`, schema `baseevidence-plant-addendum/1`; the three
card IDs `plant-cbe-2017`, `plant-cbe-offtargets-2019` and
`rice-seedcoat-cbe-2021`; and `examples/coverage-audit/report.json`, schema
`baseevidence-coverage-audit/1`). It imports no data, provides no sequence,
guide or dose, makes no agronomic claim, and records
`substitutes_for_environmental_control: false`: trait evidence is a separate
layer and never a substitute for this repository's environmental-control,
energy, water or outage models.

### Settlement-001 contribution (`emit-settlement`)

`src/floridafarm/settlement.py` computes a deterministic daily farm resource
rollup directly from the campus sizing model (`config/scenario.json`), indoor
humid/storm simulator (`config/florida-elevated-humid-storm.json`), 3-day
machinery dispatch (`config/machinery-schedule-example.json`), and single-day
dry-yard rehearsal cross-check (`config/yard-schedule-example.json`) without
double-counting overlapping yard schedules or imputing unmodeled quantities.
Regenerate the pinned `farm` zone contribution for the vendored synthetic
`settlement-001` scenario (`examples/settlement-001/scenario.json`) with:

```sh
PYTHONPATH=src python3 -B -m floridafarm emit-settlement \
  --out examples/settlement-001/contribution.json
```

See `docs/settlement-001.md` for the resource breakdown (4 `derived`, 0
`declared_assumption`, 5 `not_assessed` kept `null`), cross-zone service
links, open gates (`BG-001..015` UNRESOLVED, `sustainability: not_assessed`),
and pinned SHA-256 digests. All outputs remain agent-run synthetic prototypes
with no agronomic, physical, construction, or habitation readiness claims.

### Settlement-002 multi-site contribution (`emit-settlement-002`)

`src/floridafarm/settlement_multisite.py` extends the deterministic farm rollup
across all 7 modeled sites in `examples/settlement-002/scenario.json`
(`earth-subsurface`, `earth-underwater`, `mars-subsurface`, `moon-subsurface`,
`orbital-station`, `satellite-platform`, `sky-island`; `deep-space-ship`
deferred) and adds an opt-in low/reference/high caloric-band sensitivity table
(`examples/settlement-002/caloric-sensitivity.json`) emitted strictly as
`declared_assumption` while keeping `examples/settlement-001/*` unchanged:

```sh
PYTHONPATH=src python3 -B -m floridafarm emit-settlement-002 \
  --out examples/settlement-002/contribution.json \
  --caloric-out examples/settlement-002/caloric-sensitivity.json
```

See `docs/settlement-002.md` for the 7-site scaling table, USDA-FoodData-Central-style
placeholder caloric sensitivity bands, cross-zone services (including planned
`fabrication_bay_time`), open gates (`BG-001..015` UNRESOLVED,
`sustainability: not_assessed`), and pinned SHA-256 digests.

### Settlement-003 operations contribution and weekly calendar (`emit-settlement-003`, `emit-operations-calendar`)

`src/floridafarm/farm_operations.py` (with vendored contract validator
`src/floridafarm/settlement_operations.py`) emits the synthetic
`settlement-003` Florida parcel wet/dry seasonal task catalog
(`examples/settlement-003/farm-operations-tasks.json`) and
`operations-contribution/1` fixture
(`examples/settlement-003/operations-contribution.json`, 9 parcel tasks plus 6
crewed-habitat CEA tasks, `sustainability: not_assessed`); see
`docs/settlement-003.md`.

`src/floridafarm/operations_calendar.py` (`emit-operations-calendar`) consumes
the vendored Phase 3 hub allocation tables
(`examples/settlement-003/allocation/task-assignments.csv` and
`site-summary.csv`), `examples/settlement-003/farm-operations-tasks.json`,
`config/yard-schedule-example.json`, and
`config/florida-elevated-humid-storm.json` to emit the deterministic Mon–Sat
weekly operations calendar for `earth-surface-rural-florida`
(`examples/settlement-003/weekly-operations-calendar.json`, schema
`floridafarm-weekly-operations-calendar/1`) with baseline (`84.75 h/wk`),
wet-season (`80.75 h/wk`), and dry-season (`86.75 h/wk`) variants plus daily
midday solar-surplus charging blocks (`10:00`–`12:30`); see
`docs/settlement-003-calendar.md`.

### Settlement-004 solar-microgrid coupling, operations contribution, and three-regime CEA comparison (`emit-solar-microgrid-coupling`, `emit-settlement-004`, `emit-deep-space-cea-comparison`)

`src/floridafarm/settlement_004.py` (with vendored contract validator
`src/floridafarm/settlement_004_contract.py`) and
`src/floridafarm/deep_space_cea_comparison.py` add synthetic `settlement-004`
fixtures while leaving all `settlement-001`..`003` artifacts untouched:

- `emit-solar-microgrid-coupling` emits
  `examples/settlement-004/solar-microgrid-coupling.json`
  (`floridafarm-solar-microgrid-coupling/1`), coupling Mon–Sat CTL-01
  (`72 kWh/wk`) + drone (`6 kWh/wk`) midday charging (`78 kWh/wk`, `13 kWh/day`
  inside `[600, 750]` min = `7.6381%` of `170.2 kWh/day` baseline curtailed
  solar) directly against `config/florida-elevated-humid-storm.json` across
  baseline, wet-season (Jun–Sep), and dry-season (Oct–May) profiles
  (`sustainability: not_assessed`).
- `emit-settlement-004` emits
  `examples/settlement-004/operations-contribution.json`
  (`operations-contribution/2`, `17` tasks: the `15` `settlement-003` tasks
  plus `2` comparative `deep-space-ship` capillary/porous-tube microgravity
  hydroponics tasks tied to `habitat-resource-sandbox` Ledger 4
  `microgravity_fluid_and_ventilation_separation`; `capabilities: []`,
  `longevity_links: []` with honest `longevity_note`).
- `emit-deep-space-cea-comparison` consumes the vendored Phase 3 hub allocation
  CSVs (`examples/settlement-004/allocation/task-assignments.csv`,
  `site-summary.csv`, `counterfactual-cap-inc.csv`) plus frozen Phase 2
  fixtures to emit `examples/settlement-004/deep-space-cea-comparison.json`
  (`floridafarm-deep-space-cea-comparison/1`), comparing rural Florida open-air
  field operations (`39 h/wk`, `64.1026%` baseline automated, `78 kWh/wk`
  midday solar-surplus charging), terrestrial/planetary enclosed CEA across 6
  crewed habitats (`72 h/wk`, `0%` baseline automated), and `deep-space-ship`
  microgravity capillary hydroponics (`5 h/wk`, Ledger 4 `41.9625 L/day` makeup
  / `0.121110 kW` delivery overhead, zero local ISRU) alongside simulation-only
  `R0` `CAP-INC-03`/`05`/`02` counterfactual lift.

See `docs/settlement-004.md` and `docs/settlement-004-cea-comparison.md` for
exact regeneration commands, read-only hub validation, seasonal battery reserve
headroom tables, 9-site regime matrices, and pinned SHA-256 digests.
