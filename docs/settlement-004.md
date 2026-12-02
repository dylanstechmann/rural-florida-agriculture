# Settlement-004 solar-microgrid coupling and operations contribution (`rural-florida-agriculture`)

> **AI-assisted personal hobby and learning prototype.** All task hours,
> seasonal solar/dehumidification parameters, midday charging shares, battery
> reserve headroom metrics, and microgravity capillary hydroponics tasks are
> synthetic and illustrative (`declared_assumption`). `BG-001..015` remain
> **UNRESOLVED**, `sustainability` remains **`not_assessed`**,
> `physical_flight_ready` remains **`false`**, and `habitability_assessed`
> remains **`false`**. No flight, agronomic, electrical, food-security,
> food-safety, yield, nutritional, storm-certification, sustainability,
> physical, construction, or habitation readiness is claimed.

This document describes the `farm` zone (`rural-florida-agriculture`) Phase 2
`settlement-004` artifacts produced by `src/floridafarm/settlement_004.py`:

1. **`examples/settlement-004/solar-microgrid-coupling.json`**
   (`floridafarm-solar-microgrid-coupling/1`): directly couples the Mon–Sat
   CTL-01 (`72 kWh/wk`) + follow-me drone (`6 kWh/wk`) midday solar-surplus
   charging schedule (`78 kWh/wk`, `13 kWh/day` inside `[600, 750]` min) from
   `examples/settlement-003/weekly-operations-calendar.json` against
   `config/florida-elevated-humid-storm.json` (`170.2 kWh/day` curtailed solar,
   `15:00`–`19:00` storm grid outage) across baseline, wet-season (Jun–Sep),
   and dry-season (Oct–May) operating profiles.
2. **`examples/settlement-004/operations-contribution.json`**
   (`operations-contribution/2`): canonical `settlement-004` operations
   contribution preserving all 15 tasks from `settlement-003` (9 rural Florida
   parcel + 6 scale-tiered crewed-habitat CEA tasks) plus 2 dedicated
   `deep-space-ship` capillary/porous-tube microgravity hydroponics tasks tied
   to `habitat-resource-sandbox`'s Ledger 4
   (`microgravity_fluid_and_ventilation_separation`).

All `examples/settlement-001/*`, `examples/settlement-002/*`,
`examples/settlement-003/*`, and `src/floridafarm/settlement_operations.py`
artifacts and SHA-256 pins remain untouched.

## Provenance and upstream credits

- **Canonical scenario contract:** vendored byte-exact from
  `habitat-resource-sandbox` into `examples/settlement-004/scenario.json`
  (`settlement-operations-scenario/2`, `12094` bytes, SHA-256
  `a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b`).
- **Hub `settlement-004` contract validator:** vendored byte-exact from
  `habitat-resource-sandbox` into `src/floridafarm/settlement_004_contract.py`
  (`47100` bytes, SHA-256
  `79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47`) and
  cross-checked read-only against
  `habitat-resource-sandbox/settlement_004_contract.py validate-contribution`.
- **Upstream local fixtures (frozen, untouched):**
  - `examples/settlement-003/weekly-operations-calendar.json` (`276924` bytes,
    SHA-256 `7e386f9f5b0c5b27afd4e6c11fa18d2fbcb75dbadc5c2591d6164c62da29825e`)
  - `examples/settlement-003/farm-operations-tasks.json` (`16226` bytes,
    SHA-256 `3d9b6ab6e8be44a99de552fd6c87ce22aa9fc5c05b51da4e26e9010bb0c0075e`)
  - `config/florida-elevated-humid-storm.json` (`5702` bytes, SHA-256
    `f618d06f130c80cc2fb6ac6c2b030e44db43638f13c6240e56da19a1f73508ee`)
  - CEA references: `docs/crop-system-matrix.md`, `docs/water-energy-model.md`,
    `examples/settlement-002/contribution.json`.
- **Cross-repo Ledger 4 reference (`habitat-resource-sandbox`):**
  `examples/settlement-004/deep-space-ship-ledgers-v2.json` Ledger 4
  (`microgravity_fluid_and_ventilation_separation`: porous-tube capillary
  negative matric pressure `0.5`–`3.0 kPa`, bubble point `15.0 kPa`,
  `41.9625 L/day` net crop makeup, `839.25 L/day` recirculation,
  `0.12111 kW` hydroponic delivery & degasser overhead, rotary two-phase
  transpiration separation).
- **Longevity posture:** `capabilities` is `[]` and `longevity_links` is `[]`
  with an explicit `longevity_note` clarifying that `rural-florida-agriculture`
  models synthetic agricultural workflows supporting baseline fresh-produce
  nutrition rather than direct aging-hallmark interventions; structured
  `evidence_depth`-graded longevity links reside in the bio-lab,
  gene-editing-evidence, medical-research, neonatal-support-research, and
  training-center repositories.
- **Authoring distinction:** `src/floridafarm/settlement_004.py`,
  `examples/settlement-004/solar-microgrid-coupling.json`,
  `examples/settlement-004/operations-contribution.json`,
  `docs/settlement-004.md`, and `tests/test_settlement_004.py` were
  agent-drafted and agent-run on synthetic fixtures; owner review remains
  pending.

## Exact regeneration and read-only validation commands

Regenerate both canonical `settlement-004` JSON artifacts:

```bash
PYTHONPATH=src python3 -B -m floridafarm emit-solar-microgrid-coupling \
  --out examples/settlement-004/solar-microgrid-coupling.json

PYTHONPATH=src python3 -B -m floridafarm emit-settlement-004 \
  --out examples/settlement-004/operations-contribution.json
```

Validate `operations-contribution.json` read-only against the hub validator:

```bash
python3 -B /workspace/habitat-resource-sandbox/settlement_004_contract.py \
  validate-contribution examples/settlement-004/operations-contribution.json \
  --scenario examples/settlement-004/scenario.json \
  --repo-root .
```

## Midday solar-microgrid charging coupling (`earth-surface-rural-florida`)

`examples/settlement-004/solar-microgrid-coupling.json` extracts the Mon–Sat
charging blocks directly from
`examples/settlement-003/weekly-operations-calendar.json` (`13 kWh/day` /
`78 kWh/wk` inside `[600, 750]` min = `10:00`–`12:30`; Sunday held as
rest/storm reserve):

- **OCE-CTL-01 (`yard-charger-1`, `dry-yard-staging-pad-A`):**
  `10:00`–`11:30` (`[600, 690]`), `8 kW` × `1.5 h` = `12 kWh/day` (`72 kWh/wk`
  Mon–Sat: `8 kWh` in interval 10, `4 kWh` in interval 11).
- **Follow-me drone (`yard-charger-3-drone-dock`, `dry-yard-drone-pad`):**
  `11:30`–`12:30` (`[690, 750]`), `1 kW` × `1 h` = `1 kWh/day` (`6 kWh/wk`
  Mon–Sat: `0.5 kWh` in interval 11, `0.5 kWh` in interval 12).

Each operating profile runs paired uncoupled and directly coupled `simulate_day`
replays on `config/florida-elevated-humid-storm.json` (`90 kWh` battery,
`35 kWh` reserve floor, `55 kWh` usable capacity, `49.5 kWh` deliverable at
`0.9` discharge efficiency, `80.5 kWh` initial/recovery target):

| Operating profile | Months | Solar scale (`kWh/day`) | Dehum / crit load (`kW`) | Storm outage | Curtailed solar before charging (`kWh/day`) | Charging credited (`kWh/day` / `kWh/wk`) | Charging share of curtailed solar | Remaining curtailed solar (`kWh/day`) | Pre-storm headroom at `15:00` (`kWh`) | Charging SoC impact (`kWh`) | Min daily headroom above `35 kWh` floor (`kWh`) | Critical load shed (`kWh`) |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`baseline`** (unmodified fixture) | `Jan–Dec` (12) | `1.0x` (`444`) | `15` / `20` | `15:00–19:00` (`4 h`) | `170.2` | `13` / `78` | **`7.6381%`** | `157.2` | `55` (`90 kWh` SoC) | **`0`** | `0` (`35 kWh` floor) | `26.5` |
| **`wet_season`** (humid storm stress) | `Jun–Sep` (4) | `0.8x` (`355.2`) | `18` / `23` | `15:00–19:00` (`4 h`) | `78` | `13` / `78` | **`16.6667%`** | `65` | `55` (`90 kWh` SoC) | **`0`** | `0` (`35 kWh` floor) | `39.3` |
| **`dry_season`** (clear-sky routine) | `Oct–May` (8) | `1.1x` (`488.4`) | `13.5` / `18.5` | `None` (`0 h`) | `217.4` | `13` / `78` | **`5.9798%`** | `204.4` | `55` (`90 kWh` SoC) | **`0`** | `45.5` (`80.5 kWh` SoC) | `0` |
| *Dry contingency: 2h outage* | `Oct–May` | `1.1x` (`488.4`) | `13.5` / `18.5` | `15:00–17:00` (`2 h`) | `217.4` | `13` / `78` | `5.9798%` | `204.4` | `55` (`90 kWh` SoC) | `0` | `18.777778` (`53.777778` SoC) | `0` |
| *Dry contingency: 4h storm* | `Oct–May` | `1.1x` (`488.4`) | `13.5` / `18.5` | `15:00–19:00` (`4 h`) | `217.4` | `13` / `78` | `5.9798%` | `204.4` | `55` (`90 kWh` SoC) | `0` | `0` (`35 kWh` floor) | `20.1` |

Key findings printed honestly:

- **Zero battery or grid penalty from midday charging:** across all three
  profiles and both dry-season outage contingencies, the indoor battery reaches
  full `90 kWh` capacity before `10:00`, so midday charging (`[600, 750]`)
  draws purely from otherwise-curtailed solar (`0 kWh` extra grid import,
  `0 kWh` battery SoC delta).
- **Honest storm-autonomy gap:** even with `0 kWh` battery impact from yard
  charging, the `90 kWh` battery (`49.5 kWh` deliverable above the `35 kWh`
  floor) still exhausts its usable headroom during a 4-hour `15:00`–`19:00`
  outage (`26.5 kWh` critical load shed in baseline, `39.3 kWh` in wet season,
  `20.1 kWh` in dry 4h stress; `0 kWh` shed for dry 2h contingency with
  `18.777778 kWh` remaining headroom).
- **Exact annual month-weighted input conservation:**
  `(4 * wet_season + 8 * dry_season) / 12 == baseline` holds exactly for
  `solar_scale` (`1`), `daily_solar_available_kwh` (`444`),
  `dehumidification_kw` (`15`), `weekly_charging_kwh` (`78`), and
  `calendar_work_hours_per_week` (`84.75`).
- **Storm-window counterfactual:** attempting to charge during `15:00`–`19:00`
  encounters `0 kWh` curtailed solar (`13 kWh` unserved, `100%` unserved under
  curtailed-solar-only dispatch), matching
  `config/yard-schedule-example.json#bf001-storm-standby-contrast`.

## Operations contribution (`operations-contribution/2`, 17 tasks)

`examples/settlement-004/operations-contribution.json` preserves all **15 tasks**
from `settlement-003` identically (9 Florida parcel tasks totaling `39 h/wk`
baseline on `earth-surface-rural-florida` + 6 scale-tiered CEA tasks across
the 6 crewed habitats) and adds **2 dedicated `deep-space-ship` tasks**
(`5 h/wk` total) for comparative microgravity transit bookkeeping aligned with
`habitat-resource-sandbox`'s Ledger 4
(`microgravity_fluid_and_ventilation_separation`):

| `task_id` (`rural-florida-agriculture:...`) | Site | Required skills | Safety class | Hours/wk | `source_ref` | Ledger 4 linkage |
| --- | --- | --- | --- | ---: | --- | --- |
| `deep-space-capillary-hydroponics-planting-harvesting` | `deep-space-ship` | `planting_harvesting` | `S1_supervised_low_risk` | `3` | `docs/crop-system-matrix.md` | Microgravity porous-tube capillary crop seeding, pruning, and harvesting (`microgravity_fluid_and_ventilation_separation`) |
| `deep-space-capillary-hydroponics-irrigation-maintenance` | `deep-space-ship` | `irrigation_maintenance`, `liquid_handling` | `S2_human_in_loop` | `2` | `docs/water-energy-model.md` | Negative matric-pressure (`0.5`–`3.0 kPa`, bubble point `15.0 kPa`), recirculation (`839.25 L/day`), and membrane degasser liquid-handling servicing |

Uncrewed `satellite-platform` hosts no farm module and receives zero tasks.
`rural-florida-agriculture` declares `capabilities: []` and
`longevity_links: []` with an explicit `longevity_note`.

## Phase 4 three-regime comparison (`emit-deep-space-cea-comparison`)

Phase 4 vendors the frozen Phase 3 hub allocation CSVs from
`habitat-resource-sandbox` (commit `6bc04917`) into
`examples/settlement-004/allocation/` (`task-assignments.csv`,
`site-summary.csv`, `counterfactual-cap-inc.csv`) and adds
`src/floridafarm/deep_space_cea_comparison.py` (`emit-deep-space-cea-comparison`)
to emit `examples/settlement-004/deep-space-cea-comparison.json`
(`floridafarm-deep-space-cea-comparison/1`):

```bash
PYTHONPATH=src python3 -B -m floridafarm emit-deep-space-cea-comparison \
  --out examples/settlement-004/deep-space-cea-comparison.json
```

It extracts all 23 `zone_id == "farm"` rows (`116 h/wk` total across all 9
sites: `25 h/wk` automated, `91 h/wk` crew) and compares rural Florida open-air
subtropical field operations (`39 h/wk` baseline / `35` wet / `41` dry,
`64.1026%` baseline automated, `78 kWh/wk` midday solar-surplus charging),
terrestrial/planetary enclosed CEA across 6 crewed habitats (`72 h/wk`, `0%`
baseline automated, all 6 sites saturating humanoids in `same_fleet`), and
`deep-space-ship` capillary microgravity CEA (`5 h/wk`, `0%` baseline
automated, Ledger 4 `41.9625 L/day` makeup / `0.121110 kW` delivery & degasser
overhead, Ledger 5 zero local ISRU) alongside simulation-only `R0`
`CAP-INC-03`/`05`/`02` counterfactual lift. See
`docs/settlement-004-cea-comparison.md` for full 9-site tables, counterfactual
bounds, and caveats.

## Pinned SHA-256 digests

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/settlement-004/scenario.json` (vendored) | 12094 | `a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b` |
| `src/floridafarm/settlement_004_contract.py` (vendored) | 47100 | `79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47` |
| `examples/settlement-004/solar-microgrid-coupling.json` (generated) | 35886 | `f787a6227b1c9f4cd49d62c3a7e3e7530e243e961572f957b82acb2d4d50b4bf` |
| `examples/settlement-004/operations-contribution.json` (generated) | 15594 | `09a2f2b879e87cedd5280d57451bf8c410a89475a9ce99368a342aec5843b872` |
| `examples/settlement-004/allocation/task-assignments.csv` (vendored, hub `6bc04917`) | 88578 | `43599731aef179761a8af668b6924bee0e7ea557a8e42153152b929889f9e22e` |
| `examples/settlement-004/allocation/site-summary.csv` (vendored, hub `6bc04917`) | 1432 | `14bfa63719dc28f845a0505269a60aeffb91675e274f39c168cc789db6f5aac2` |
| `examples/settlement-004/allocation/counterfactual-cap-inc.csv` (vendored, hub `6bc04917`) | 6279 | `dda2488f7ee05d3e9878482934e469fc5c8245400f486cda65e166008ebf0776` |
| `examples/settlement-004/deep-space-cea-comparison.json` (generated, Phase 4) | 115086 | `e87b614031e64de7848ffdf403d595d7f963e16219c42d467d86c8df7fdab4ec` |
| `examples/settlement-003/weekly-operations-calendar.json` (untouched) | 276924 | `7e386f9f5b0c5b27afd4e6c11fa18d2fbcb75dbadc5c2591d6164c62da29825e` |
| `examples/settlement-003/operations-contribution.json` (untouched) | 12580 | `060cced164d3326b0cce23c1f724e732efbc2a6c3afd5b0e9a3483e629b92ff2` |
| `src/floridafarm/settlement_operations.py` (untouched) | 43666 | `fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402` |
