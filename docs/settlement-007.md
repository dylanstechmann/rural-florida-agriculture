# Settlement-007 3-Day Consecutive Storm Sequence, 30-Day Closed-Loop Nutrient Inventory Simulation, and Operations Contribution (`rural-florida-agriculture`)

> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner review pending).**
> All 3-day consecutive storm carry runs, Day-2 7h governing `C_min` bounds,
> standalone `135/140 kWh` vs hybrid `25 kW` generator comparisons, Day-1
> water-tank pre-fill calculations, 30-day discrete-day closed-loop `Nutrient salt A`
> & `Nutrient salt B` inventory logistics trajectories, and weekly task hours are
> strictly synthetic and illustrative (`R0` simulation-only, `declared_assumption`,
> `inventory_logistics_only: true`, `agronomic_ready: false`,
> `nutrient_dosing_recommendation_allowed: false`,
> `electrical_design_claim_allowed: false`). `BG-001..015` remain **UNRESOLVED**,
> `sustainability` remains **`not_assessed`**, `physical_flight_ready` remains
> **`false`**, and `habitability_assessed` remains **`false`**. No flight,
> agronomic, nutrient-dosing, electrical, clinical, wet-lab, food-security,
> food-safety, yield, nutritional, storm-certification, sustainability, physical,
> construction, or habitation readiness is claimed.

This document describes the Phase 2 `farm` zone (`rural-florida-agriculture`)
`settlement-007` deliverables across the 14-repository active portfolio (`6`
retired `settlement-004` repositories recorded read-only in
`scenario.retired_repos`, zero retired live dependencies, primary allocation
tie-break policy `prefer_non_humanoid_stationary_first` with `standard` retained
for legacy comparison):

1. **`examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json`**
   (`floridafarm-multiday-storm-and-30d-nutrient-ledger/1`, emitted by
   `src/floridafarm/multiday_storm_and_inventory.py`): runs the real
   `floridafarm.indoor.simulate_day` engine with multi-day carried battery SOC
   and water tank stock across the 3-day consecutive storm sequence in untouched
   `config/storm-sequence-example.json` (`storm-day-1` 4h outage + 3h evening
   makeup-water outage `1140..1320` -> `storm-day-2` **7h** convective outage
   `12:00–19:00` -> `storm-day-3` 4h storm recovery) across all 6
   `dry/shoulder/wet × baseline_bio/augmented_bio` cases (plus `+1 Pocket Pal`
   and midday vs overnight-split `CTL-01` variants), compares standalone
   `135/140 kWh` packs against hybrid `135/140 kWh + 25 kW` generator (both
   nominal and `0.25x` Day-2 hurricane squall cloud attenuation) and Day-1
   water-tank pre-fill, and executes a 30-day discrete-day closed-loop
   `Nutrient salt A` (`30 kg`) & `Nutrient salt B` (`9 kg < 12 kg`) inventory
   logistics simulation across `d ∈ {0.25, 0.50, 1.00} kg/d × L ∈ {3, 7, 14} d`
   plus `±2 d` hurricane delivery-delay perturbations (`54` trajectories total).
2. **`examples/settlement-007/operations-contribution.json`**
   (`operations-contribution/5`, emitted by `src/floridafarm/settlement_007.py`
   and verified by vendored `src/floridafarm/settlement_007_contract.py`):
   preserves all 17 farm tasks (`116 h/wk` across 8 covered sites; `0` tasks on
   uncrewed `satellite-platform`), `capabilities: []`, `longevity_links: []`
   with an explicit `longevity_note`, and 8 active dependencies.

All frozen `examples/settlement-001/*`..`examples/settlement-006/*`,
`config/florida-elevated-humid-storm.json`, `config/storm-sequence-example.json`,
`src/floridafarm/water_thermal_nutrient_ledger.py`, and
`src/floridafarm/storm_resilience_and_nutrients.py` files remain completely
untouched and byte-identical.

## Provenance and upstream credits

- **Vendored canonical `settlement-007` scenario:**
  `examples/settlement-007/scenario.json` (`settlement-operations-scenario/5`,
  `16908` bytes, SHA-256
  `c116fd948ed6bd31aa4b4f4145330ab20ae06b77cb656273a021050c145ab475`), vendored
  byte-identical from `habitat-resource-sandbox`.
- **Vendored `settlement-007` contract & validator:**
  `src/floridafarm/settlement_007_contract.py` (`107744` bytes, SHA-256
  `90c3245a41067833281c309ffb885be0e30c7be7a5256885f92b5f444c2f511e`), vendored
  byte-identical from `habitat-resource-sandbox`.
- **Frozen protected local baselines (untouched):**
  - `config/florida-elevated-humid-storm.json` (`5702` bytes, SHA-256
    `f618d06f130c80cc2fb6ac6c2b030e44db43638f13c6240e56da19a1f73508ee`)
  - `config/storm-sequence-example.json` (`2983` bytes, SHA-256
    `17e31b49c2ea20d4c61527f9f0379fae7872a726279dc5026c898ffd8624a4e1`)
  - `src/floridafarm/water_thermal_nutrient_ledger.py` (`122144` bytes, SHA-256
    `aacb84e1922b775f5e8fdff73cb036179d85234129c5a42164e28a84bef597eb`)
  - `src/floridafarm/storm_resilience_and_nutrients.py` (`89146` bytes, SHA-256
    `fbd5426a00eb6b72ccbd2cbd80eea9f089e27bde4aeabe1ee6971961ec6e81e7`)
  - `examples/settlement-006/storm-resilience-and-nutrient-replenishment.json`
    (`154771` bytes, SHA-256
    `ccd5c0f823c5f7aa4cd5e6ec56723562001b13350b93c6d0163d78866dfef65b`)
- **Authoring distinction:** `src/floridafarm/multiday_storm_and_inventory.py`,
  `src/floridafarm/settlement_007.py`,
  `examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json`,
  `examples/settlement-007/operations-contribution.json`, `docs/settlement-007.md`,
  and `tests/test_settlement_007.py` were agent-drafted and agent-run on
  synthetic fixtures; owner review remains pending.

## Exact regeneration and verification commands

```bash
PYTHONPATH=src python3 -B -m floridafarm.multiday_storm_and_inventory emit \
  --out examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json
PYTHONPATH=src python3 -B -m floridafarm.multiday_storm_and_inventory check

PYTHONPATH=src python3 -B -m floridafarm.settlement_007 emit \
  --out examples/settlement-007/operations-contribution.json
PYTHONPATH=src python3 -B -m floridafarm.settlement_007 check

python3 -B src/floridafarm/settlement_007_contract.py \
  validate-scenario examples/settlement-007/scenario.json
python3 -B src/floridafarm/settlement_007_contract.py \
  validate-contribution examples/settlement-007/operations-contribution.json \
  --scenario examples/settlement-007/scenario.json --repo-root .

PYTHONPATH=src python3 -B -m unittest discover -s tests -q
```

## 1. 3-Day Consecutive Storm Sequence & Day-2 7h Governing `C_min`

Using `config/storm-sequence-example.json` (`storm-day-1` 4h outage `15:00–19:00`
+ 3h evening makeup-water outage `1140..1320` -> `storm-day-2` **7h** convective
outage `12:00–19:00` -> `storm-day-3` 4h storm recovery) under targeted-relief
`31.351548 kWh/d` compound load with carried battery SOC and water tank stock:

| Case (`season × bio_mode`) | Peak critical (`kW`) | Day-2 7h exact `C_min` (`kWh`) | `135 kWh` Day-2 shed (`kWh`) | `136 kWh` 3d shed (`kWh`) | `140 kWh` 3d shed (`kWh`) | `135 kWh` hybrid fuel (`L`) | `140 kWh` hybrid fuel (`L`) | 3d gen-only fuel (`L`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dry × baseline_bio` | `18.5` | `112.333333` | `0` | `0` | `0` | `0` | `0` | `62.64` |
| `dry × augmented_bio` | `18.695898` | `113.20399` | `0` | `0` | `0` | `0` | `0` | `63.345232` |
| `shoulder × baseline_bio` | `20` | `119.444444` | `0` | `0` | `0` | `0` | `0` | `68.4` |
| `shoulder × augmented_bio` | `20.195898` | `120.315101` | `0` | `0` | `0` | `0` | `0` | `69.105232` |
| `wet × baseline_bio` | `23` | `134.333333` | `0` | `0` | `0` | `0` | `0` | `80.1` |
| **`wet × augmented_bio`** | **`23.195898`** | **`135.421655`** | **`0.379489`** | **`0`** | **`0`** | **`0.113847`** | **`0`** | **`80.864002`** |

- **Why `135 kWh` fails Day-2's 7h outage:** in `wet` season, `14:00–15:00` solar
  (`22.4 kW`) drops below critical demand (`23 kW` / `23.195898 kW`) while the
  grid is still down, forcing battery discharge an hour earlier and lifting exact
  Day-2 `C_min` to **`135.421655 kWh`** (`wet × augmented_bio`). Standalone
  `135 kWh` sheds `0.379489 kWh` on Day 2 (`5/6` cases pass), making **`136 kWh`**
  the minimal integer pack (`+0.578345 kWh` trough margin) and **`140 kWh`** the
  recommended nominal margin pack (`6/6` cases at `0 kWh` critical shed across all
  3 days; `+0.649363 kWh` 3-day worst-case trough margin set by Day-1/Day-3
  `wet × baseline_bio` solar pre-charge).
- **Operational variants over 3-day carry:**
  - **Wet `+1 Pocket Pal` (`43.351548 kWh/d`):** default `80.5 kWh / 10 kW` sheds
    `9.675574 kWh/d` (`19.351147 kWh` 3-day total in `baseline_bio`) and
    `7.276805 kWh/d` (`14.553609 kWh` 3-day total in `augmented_bio`) on `140 kWh`.
    Practical `92 kWh / 12 kW` achieves `0 kWh` 3-day critical shed on `140 kWh`
    across both bio modes (while `135 kWh` still sheds `0.379489 kWh` on Day 2 in
    `augmented_bio`).
  - **`CTL-01` full-attachment midday (`35.083333 kWh/op-day`) vs overnight split:**
    `dry` and `shoulder` absorb full midday `CTL-01` at `0 kWh` 3-day shed on
    `135/140 kWh`. In `wet` season, full midday `CTL-01` sheds `19.151824 kWh/d`
    (`38.303647 kWh` 3-day total in `baseline_bio`) and `16.753055 kWh/d`
    (`33.506109 kWh` on `140 kWh` / `33.885598 kWh` on `135 kWh` in
    `augmented_bio`). Splitting `+23.083333 kWh/op-day` to `00:00–07:00` overnight
    grid (`3.297619 kW <= 3.3 kW`) restores **`0 kWh`** 3-day shed on `140 kWh`
    across all 6 cases.

## 2. Hybrid `135/140 kWh` + `25 kW` Generator & Day-1 Water Pre-Fill

- **Day-2 hurricane squall cloud attenuation sensitivity (`0.25x` solar during
  `12:00–19:00` outage):**
  - In `wet` season, morning solar (`06:00–12:00`) caps pre-outage battery SOC at
    `120.570265–122.245191 kWh` vs `178.777778–180.301428 kWh` required, causing
    **`52.386762 kWh`** (`baseline_bio`) / **`52.250613 kWh`** (`augmented_bio`)
    standalone critical shed on BOTH `135` and `140 kWh` packs (and even on a
    `400 kWh` battery!).
  - **Hybrid `135/140 kWh` + `25 kW` generator** (`peak 23.195898 kW`,
    `+1.804102 kW` headroom, `92.7836%` utilization) eliminates 100% of critical
    shed across all 6 cases using **`15.716029 L`** (`wet × baseline_bio`) /
    **`15.675184 L`** (`wet × augmented_bio`) Day-2 hybrid fuel at declared
    `0.3 L/kWh` (vs `92.1–92.98154 L` 3-day generator-only fuel).
- **Day-1 3h evening makeup-water outage (`1140..1320`) cascade & pre-fill inside
  the `1200 L` tank (`reserve = 40 L`):**
  - Baseline `40 L` initial water stock drops to `0 L` on Day 1 (`2 L` shortfall,
    ending at `12 L`), which carries into Day 2 causing `12 L` additional shortfall
    (**`14 L` total 3-day shortfall**, `57` below-reserve intervals across 72 h)
    even on a zero-shed `140 kWh` pack or hybrid generator configuration.
  - **Zero-shed `140 kWh` standalone or hybrid `135/140 kWh + 25 kW` generator:**
    Day-1 pre-fill **`>= 54 L`** (`4.5%` of `1200 L`) eliminates all 3-day water
    shortfall (`0 L`), and **`>= 94 L`** (`7.8333%` of `1200 L`) eliminates all
    below-reserve intervals across all 72 hours (`0` below-reserve intervals,
    `min_stock = 40 L`).
  - **Standalone `135 kWh` (without generator):** `54.294484 L` (zero shortfall) /
    `94.294484 L` (reserve-protected); **standalone `90 kWh`:** `141.932131 L` /
    `181.932131 L`.

## 3. 30-Day Discrete-Day Closed-Loop Nutrient Salt Inventory Simulation

> **`inventory_logistics_only = true`, `nutrient_dosing_recommendation_allowed = false`,
> `agronomic_ready = false`, `mixing_instructions_included = false`.**

Closed-loop `(ROP, S)` discrete-day policy (`ROP = 12 + d × L_nom`,
`S = 30 + d × L_nom`, evaluated daily on `inventory_position = on_hand + in_transit`,
lost-demand during stockout) across `d ∈ {0.25, 0.5, 1} kg/d × L_nom ∈ {3, 7, 14} d ×
delay ∈ {-2, 0, +2} d` (`27` trajectories per salt = `54` total, exact mass and
demand conservation verified on every trajectory):

- **`Nutrient salt A` (`FL-INV-A-001`, `30 kg` initial vs `12 kg` reserve):**
  **`0`** stockout trajectories across all 27 runs; `0` below-reserve days at
  nominal `0 d` delay (`min_closing_stock = 12 kg` at `d = 1 kg/d`), and at most
  `2` below-reserve days under `+2 d` hurricane delay (`min_closing_stock = 10 kg`);
  30-day reorder totals span `0–36 kg`.
- **`Nutrient salt B` (`FL-INV-B-002`, `9 kg < 12 kg`, `-3 kg` deficit):**
  triggers an immediate Day-1 reorder across all 27 runs (30-day reorder totals
  `21.75–53 kg`):
  - **Stockout trajectories (`3/27`):** all occur at `d = 1 kg/d, L_nom = 14 d`:
    - `delay = -2 d` (`actual L = 12 d`): **`3` stockout days** (`3 kg` unmet, `12` below-reserve days)
    - `delay = 0 d` (`actual L = 14 d`): **`5` stockout days** (`5 kg` unmet, `14` below-reserve days)
    - `delay = +2 d` (`actual L = 16 d`): **`7` stockout days** (`7 kg` unmet, `16` below-reserve days)
  - **Boundary sensitivity at `d = 1 kg/d, L_nom = 7 d, delay = +2 d` (`actual L = 9 d`):**
    hits exact `min_closing_stock = 0 kg` at end of Day 9 (`11` below-reserve days,
    `0` stockout days) with zero remaining hurricane-delay margin.

## 4. Operations Contribution (`operations-contribution/5`) and SHA-256 Pins

`examples/settlement-007/operations-contribution.json` preserves all **17 farm
tasks** (`116 h/wk` across 8 sites; `0` on `satellite-platform`),
`capabilities: []`, `longevity_links: []` with an explicit `longevity_note`, and
**8 active dependencies** (zero retired repos).

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/settlement-007/scenario.json` (vendored) | 16908 | `c116fd948ed6bd31aa4b4f4145330ab20ae06b77cb656273a021050c145ab475` |
| `src/floridafarm/settlement_007_contract.py` (vendored) | 107744 | `90c3245a41067833281c309ffb885be0e30c7be7a5256885f92b5f444c2f511e` |
| `examples/settlement-007/multiday-storm-and-30d-nutrient-ledger.json` (generated) | 590764 | `7737a5e8375b43939674bb1bbd2f7ff201127776f8f9480cd4e088f82d4517cd` |
| `examples/settlement-007/operations-contribution.json` (generated) | 18451 | `36d5625edec88f1c9ab55967dca3f103c5b0ac2180e8ef336ceab0050b69803b` |
| `config/florida-elevated-humid-storm.json` (frozen, untouched) | 5702 | `f618d06f130c80cc2fb6ac6c2b030e44db43638f13c6240e56da19a1f73508ee` |
| `config/storm-sequence-example.json` (frozen, untouched) | 2983 | `17e31b49c2ea20d4c61527f9f0379fae7872a726279dc5026c898ffd8624a4e1` |
| `src/floridafarm/water_thermal_nutrient_ledger.py` (frozen, untouched) | 122144 | `aacb84e1922b775f5e8fdff73cb036179d85234129c5a42164e28a84bef597eb` |
| `src/floridafarm/storm_resilience_and_nutrients.py` (frozen, untouched) | 89146 | `fbd5426a00eb6b72ccbd2cbd80eea9f089e27bde4aeabe1ee6971961ec6e81e7` |
