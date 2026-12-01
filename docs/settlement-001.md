# Settlement-001 farm contribution (`rural-florida-agriculture`)

> **AI-assisted personal hobby and learning prototype.** All quantities,
> schedules, and cross-zone links are synthetic and illustrative.
> `BG-001..015` remain **UNRESOLVED** and `sustainability` remains
> **`not_assessed`**. No agronomic, food-safety, yield, nutrient-dosing,
> storm-certification, site-suitability, physical, construction, or habitation
> readiness is claimed.

This document describes the `farm` zone (`rural-florida-agriculture`)
contribution to the synthetic `settlement-001` multi-repository balance
contract (`settlement-contribution/1`).

## Provenance and upstream credits

- **Canonical scenario contract:** vendored byte-exact from the hub scenario
  into `examples/settlement-001/scenario.json` (`settlement-scenario/1`,
  `6432` bytes, SHA-256
  `7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00`).
- **Hub balance validator:** cross-checked read-only with
  `habitat-resource-sandbox/settlement.py validate-contribution`.
- **Equipment manifest identity:** pinned synthetic BUNKER-01 manifest
  (`tests/fixtures/component-manifest.json`, SHA-256
  `e295a1fd6c7e1519a96bbef4bf86736b5f6d16b393f0f9151eaa8df93b44c736`), sourced
  from the sibling `open-construction-equipment` synthetic plan (identity
  only; one-time construction energy stays separate at `0.0 kWh`).
- **Plant trait evidence link:** link-only cross-map in
  `docs/plant-trait-evidence-linkage.md` referencing `base-editing-evidence`
  plant-stage cards (`substitutes_for_environmental_control: false`, no
  sequence, guide, or dose content).
- **Authoring distinction:** the emitter module (`src/floridafarm/settlement.py`),
  generated contribution (`examples/settlement-001/contribution.json`), and
  tests (`tests/test_settlement.py`) were agent-drafted and agent-run on
  synthetic fixtures; owner review remains pending.

## Exact regeneration command

```bash
PYTHONPATH=src python3 -B -m floridafarm emit-settlement \
  --out examples/settlement-001/contribution.json
```

To also inspect the detailed farm-side daily rollup receipt
(`synthetic-farm-settlement-rollup/1`), pass `--rollup-out /tmp/farm-rollup.json`.

Read-only validation against the hub validator:

```bash
python3 -B /workspace/habitat-resource-sandbox/settlement.py \
  validate-contribution examples/settlement-001/contribution.json
```

## Daily settlement resource rollup (`src/floridafarm/settlement.py`)

`compute_daily_settlement_rollup()` computes every emitted numeric value
directly from existing farm simulation modules rather than hardcoded
constants:

1. **Indoor/water interval simulator** (`floridafarm.indoor.simulate_day` on
   `config/florida-elevated-humid-storm.json`) + **3-day machinery dispatch**
   (`floridafarm.machinery.simulate_machinery_dispatch` on
   `config/machinery-schedule-example.json` with pinned BUNKER-01 manifest):
   - Daily gross electricity demand: `784.6 kWh/day` indoor requested loads
     (`480.0` critical + `304.6` noncritical) + `27.333333 kWh/day` mean
     recurring machinery dispatch (`82.0 kWh / 3 days`; one-time construction
     energy added = `0.0 kWh`) = **`811.933333 kWh/day`**. Above-ground
     Florida PV (`444.0 kWh/day`) is explicitly *not* credited as
     `earth-subsurface` utility supply.
   - Daily net external water demand: `576.0 L/day` gross indoor withdrawal
     minus `408.15 L/day` mean internal power-coupled recovery =
     **`167.85 L/day`** (`150.0 L/day` scheduled makeup, `14.516667 L/day`
     mean shortfall across the 3-day storm/dispatch sequence). Above-ground
     Florida rainwater harvest is *not* credited as `earth-subsurface` utility
     supply.
   - Daily humanoid robot demand: `role_class == "humanoid-concept"` windows
     total `90 min` across 3 days = **`0.5 h/day`** (tracked and wheeled OCE
     machinery hours—`1.166667 h/day` and `0.666667 h/day`—stay separate).
2. **Single-day dry-yard rehearsal** (`floridafarm.yard.yard_schedule` on
   `config/yard-schedule-example.json`):
   - Retained inside the rollup as a cross-check only (`19.0 kWh/day`,
     `1.5 h` humanoid tote-handoff on an active day, `0` conflicts) and
     excluded from additive totals so overlapping `BF-001` and humanoid tasks
     are never double-counted.
3. **Campus layout & crop sizing model** (`floridafarm.model` on
   `config/scenario.json`):
   - Ground floor footprint: `240.0 m2` indoor grow-zone footprint +
     `80.0 m2` packhouse + `300.0 m2` citrus screenhouse = **`620.0 m2`**
     (supporting `960.0 m2` stacked indoor canopy; the separate interval
     fixture `config/florida-elevated-humid-storm.json` models `180.0 m2` of
     lit crop area).
   - Placeholder fresh-mass crop yields: `19,948.0 kg/yr` (`54.652055 kg/day`)
     across 6 crops. Because no kcal/kg or edible-fraction conversion fixture
     exists in this repository, `food_kcal_per_day` remains `not_assessed`
     (`null`) and is never imputed.

## Resource breakdown (`examples/settlement-001/contribution.json`)

| Canonical resource | Direction | Value | Status | Source fixtures |
| --- | --- | ---: | --- | --- |
| `electricity_kwh_per_day` | `demand` | `811.933333` | `derived` | `config/florida-elevated-humid-storm.json`; `config/machinery-schedule-example.json` |
| `water_l_per_day` | `demand` | `167.85` | `derived` | `config/florida-elevated-humid-storm.json`; `config/machinery-schedule-example.json` |
| `floor_area_m2` | `demand` | `620.0` | `derived` | `config/scenario.json` |
| `crew_hours_per_day` | `demand` | `null` | `not_assessed` | `config/machinery-schedule-example.json`; `src/floridafarm/machinery.py` |
| `robot_hours_per_day` | `demand` | `0.5` | `derived` | `config/machinery-schedule-example.json`; `config/yard-schedule-example.json` |
| `drone_flight_minutes_per_day` | `demand` | `null` | `not_assessed` | `docs/resilience-and-automation.md` |
| `oxygen_kg_per_day` | `supply` | `null` | `not_assessed` | `docs/indoor-simulation.md` |
| `consumables_kg_per_day` | `demand` | `null` | `not_assessed` | `config/florida-elevated-humid-storm.json`; `docs/indoor-simulation.md` |
| `food_kcal_per_day` | `supply` | `null` | `not_assessed` | `config/scenario.json`; `src/floridafarm/model.py` |

Summary counts: **4 `derived`**, **0 `declared_assumption`**, **5 `not_assessed`**.

Why the five `not_assessed` resources stay `null`:
- `crew_hours_per_day`: `config/machinery-schedule-example.json` explicitly
  notes *"no labor schedule or safety review is modeled"* (its single 60-min
  `role_class="human"` walkdown window, `0.333333 h/day` mean across 3 days,
  is a 1 kW attended-tooling electrical load placeholder only), and no crop
  tending, harvest, or packhouse staffing model exists.
- `drone_flight_minutes_per_day`: no aerial flight-minutes fixture exists in
  this repository; aerial inspection is declared as a `planned` need from
  `drone-ops`.
- `oxygen_kg_per_day`: no photosynthetic O2 release or canopy gas-exchange
  model exists here.
- `consumables_kg_per_day`: `chemical_inventory` holds static stock and
  reserve metadata only (`30 kg` Nutrient salt A, `9 kg` Nutrient salt B) and
  deliberately models no daily dosing or consumption rate.
- `food_kcal_per_day`: `config/scenario.json` tracks fresh-mass yields only
  (`19,948 kg/yr` = `54.652055 kg/day`) without kcal/kg or edible-fraction
  conversions.

## Cross-zone services

- **`provides` `food_supply`** → `life-support` (`derived`)
- **`needs` `power_and_water_utilities`** → `life-support` (`derived`)
- **`needs` `robot_labor`** → `robotics-bay` (`derived`)
- **`needs` `aerial_inspection`** → `drone-ops` (`planned`)
- **`needs` `excavation_and_earthworks`** → `fabrication-yard` (`derived`)
- **`needs` `equipment_maintenance`** → `fabrication-yard` (`planned`)
- **`needs` `crop_trait_evidence`** → `gene-editing-evidence` (`evidence_only`)

## Site framing note and open gates

This repository's fixtures model an **above-ground, elevated rural Florida
campus** (`1.2 m` raised floor, `below_grade_rooms: false`), whereas
`settlement-001` defaults to `earth-subsurface`. That site mismatch is
explicitly retained as an open gate rather than hidden: above-ground PV
generation and rainwater harvest are never credited as subsurface utility
supply. `BG-001..015` remain UNRESOLVED, `sustainability` remains
`not_assessed`, and owner review is pending.

## Pinned SHA-256 digests

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/settlement-001/scenario.json` | 6432 | `7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00` |
| `examples/settlement-001/contribution.json` | 10908 | `d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c` |
| `tests/fixtures/component-manifest.json` | 20246 | `e295a1fd6c7e1519a96bbef4bf86736b5f6d16b393f0f9151eaa8df93b44c736` |
| `config/scenario.json` | 2941 | `d1b6cac993e02a4653816a0c48b7adf57badde21ad76df1560b7c4c1088b9672` |
| `config/florida-elevated-humid-storm.json` | 5702 | `f618d06f130c80cc2fb6ac6c2b030e44db43638f13c6240e56da19a1f73508ee` |
| `config/machinery-schedule-example.json` | 4583 | `f12748ca41df978d9f93a43c7b4c4e5eb8352d1ada0a9d37834f17b5b4441567` |
| `config/yard-schedule-example.json` | 1684 | `3b18d6f02ec45c535ce85f0fc7e872a9446ed20c96039746a1b19b2a357cf27e` |
