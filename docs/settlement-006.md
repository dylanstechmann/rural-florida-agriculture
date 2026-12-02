# Settlement-006 Florida storm resilience sizing, Nutrient salt B logistics, CTL-01 reconciliation, and operations contribution (`rural-florida-agriculture`)

> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner review pending).**
> All battery sizing sweeps, cyclic recharge bounds, generator and water-tank
> pre-fill comparisons, declared-assumption Nutrient salt A & B logistics
> replenishment schedules, CTL-01 charging reconciliations, and weekly task
> hours are strictly synthetic and illustrative (`R0` simulation-only,
> `declared_assumption`, `agronomic_ready: false`,
> `nutrient_dosing_recommendation_allowed: false`,
> `electrical_design_claim_allowed: false`). `BG-001..015` remain
> **UNRESOLVED**, `sustainability` remains **`not_assessed`**,
> `physical_flight_ready` remains **`false`**, and `habitability_assessed`
> remains **`false`**. No flight, agronomic, nutrient-dosing, electrical,
> clinical, wet-lab, food-security, food-safety, yield, nutritional,
> storm-certification, sustainability, physical, construction, or habitation
> readiness is claimed.

This document describes the Phase 2 `farm` zone (`rural-florida-agriculture`)
`settlement-006` deliverables across the 14-repository active portfolio (`6`
retired `settlement-004` repositories recorded read-only in
`scenario.retired_repos`, zero retired live dependencies, primary allocation
tie-break policy `prefer_non_humanoid_stationary_first` with `standard`
retained for legacy comparison):

1. **`examples/settlement-006/storm-resilience-and-nutrient-replenishment.json`**
   (`floridafarm-storm-resilience-and-nutrient-replenishment/1`, emitted by
   `src/floridafarm/storm_resilience_and_nutrients.py`): runs the real
   `floridafarm.indoor.simulate_day` engine against frozen
   `config/florida-elevated-humid-storm.json` across all **6** season
   (`dry`, `shoulder`, `wet`) × bio-mode (`baseline_bio`, `augmented_bio`)
   combinations to size Florida storm battery resilience, quantify wet-season
   `+1 Pocket Pal` cyclic recharge bounds, compare a `25 kW` storm-only
   generator and water-tank pre-fill, emit a declared-assumption `Nutrient salt A`
   & `Nutrient salt B` logistics replenishment schedule closing the `-3 kg`
   reserve gap (`9 kg < 12 kg`), and reconcile `open-construction-equipment`'s
   `35.083333 kWh/op-day` full-attachment CTL-01 demand against RFA's
   `12 kWh/op-day` (`09:00–14:00` curtailed solar) charging block.
2. **`examples/settlement-006/operations-contribution.json`**
   (`operations-contribution/4`, emitted by `src/floridafarm/settlement_006.py`
   and verified by vendored `src/floridafarm/settlement_006_contract.py`):
   preserves all 17 farm tasks (`116 h/wk` across 8 covered sites; `0` tasks on
   uncrewed `satellite-platform`), `capabilities: []`, `longevity_links: []`
   with an explicit `longevity_note`, and 8 active dependencies.

All frozen `examples/settlement-001/*`..`examples/settlement-005/*`,
`config/florida-elevated-humid-storm.json`, and
`src/floridafarm/water_thermal_nutrient_ledger.py` files remain completely
untouched and byte-identical.

## Provenance and upstream credits

- **Vendored canonical `settlement-006` scenario:**
  `examples/settlement-006/scenario.json` (`settlement-operations-scenario/4`,
  `16069` bytes, SHA-256
  `ede4fbba0218b1fc2a05c4cf329e0730f952c81094161a45395d13ed16e92ff8`), vendored
  byte-identical from `habitat-resource-sandbox`.
- **Vendored `settlement-006` contract & validator:**
  `src/floridafarm/settlement_006_contract.py` (`96957` bytes, SHA-256
  `334ecabac318a5b1de02e80c9c0de48862f680bea3ca8269428d02e5cadc6aca`), vendored
  byte-identical from `habitat-resource-sandbox`.
- **Frozen local inputs (untouched):**
  - `config/florida-elevated-humid-storm.json` (`5702` bytes, SHA-256
    `f618d06f130c80cc2fb6ac6c2b030e44db43638f13c6240e56da19a1f73508ee`)
  - `src/floridafarm/water_thermal_nutrient_ledger.py` (`122144` bytes, SHA-256
    `aacb84e1922b775f5e8fdff73cb036179d85234129c5a42164e28a84bef597eb`)
  - `examples/settlement-003/farm-operations-tasks.json` (`16226` bytes, SHA-256
    `3d9b6ab6e8be44a99de552fd6c87ce22aa9fc5c05b51da4e26e9010bb0c0075e`)
  - `examples/settlement-003/weekly-operations-calendar.json` (`276924` bytes,
    SHA-256 `7e386f9f5b0c5b27afd4e6c11fa18d2fbcb75dbadc5c2591d6164c62da29825e`)
  - `examples/settlement-005/compound-microgrid-stress.json` (`149502` bytes,
    SHA-256 `d69176e38d130ba19ab471aab9ef6f7d63071cc8c20578ebcc9793aca774a20e`)
  - `examples/settlement-005/water-thermal-nutrient-ledger.json` (`164093`
    bytes, SHA-256
    `3d9439b9505ee0639a8452c335d511c34f583f31bd91e302613d02fb2db7b8b9`)
- **Cross-repo references credited (read-only offline citations):**
  - `open-construction-equipment` (`examples/settlement-003/implement-matrix.json`
    `189.45 kWh/wk` over `24 h/wk` rural Florida CTL-01 attachments;
    `examples/operations/synthetic-operating-handoff.json` `0.90` charging
    efficiency and `3.3 kW` single-phase charger -> `210.5 kWh/wk` =
    `35.083333 kWh/op-day` AC).
  - `bioprinting-workbench` (sole active `bio-lab` repo, `4.701548 kWh/d` bench
    load: deferrable midday `baseline_bio` vs 24h continuous critical
    `augmented_bio`).
  - `humanoid-robotics` (Pocket Pal Florida charging: `8 kWh/d` targeted relief
    vs `20 kWh/d` `+1`-unit wet cyclic stress).
- **Authoring distinction:** `src/floridafarm/storm_resilience_and_nutrients.py`,
  `src/floridafarm/settlement_006.py`,
  `examples/settlement-006/storm-resilience-and-nutrient-replenishment.json`,
  `examples/settlement-006/operations-contribution.json`, `docs/settlement-006.md`,
  and `tests/test_settlement_006.py` were agent-drafted and agent-run on
  synthetic fixtures; owner review remains pending.

## Exact regeneration and verification commands

```bash
PYTHONPATH=src python3 -B -m floridafarm.storm_resilience_and_nutrients emit \
  --out examples/settlement-006/storm-resilience-and-nutrient-replenishment.json
PYTHONPATH=src python3 -B -m floridafarm.storm_resilience_and_nutrients check

PYTHONPATH=src python3 -B -m floridafarm.settlement_006 emit \
  --out examples/settlement-006/operations-contribution.json
PYTHONPATH=src python3 -B -m floridafarm.settlement_006 check

python3 -B src/floridafarm/settlement_006_contract.py \
  validate-scenario examples/settlement-006/scenario.json
python3 -B src/floridafarm/settlement_006_contract.py \
  validate-contribution examples/settlement-006/operations-contribution.json \
  --scenario examples/settlement-006/scenario.json --repo-root .

PYTHONPATH=src python3 -B -m unittest discover -s tests -v
```

## 1. Battery pack sizing sweep (6 season × bio-mode cases via `indoor.simulate_day`)

Under targeted-relief compound load (`31.351548 kWh/d`), keeping the unmodified
`35 kWh` floor, `80.5 kWh` initial/recovery target, `0.95` / `0.90` charge /
discharge efficiency, `25 kW` power rating, `10 kW` evening grid recovery, and
`15:00–19:00` 4h storm outage:

| Case (`season × bio_mode`) | Dehum (`kW`) | Net 4h outage demand (`kWh`) | Exact `C_min` (`kWh`) | `90 kWh` crit shed (`kWh`) / water (`L`) | `115 kWh` shed (`kWh`) | `125 kWh` shed (`kWh`) | `135 kWh` shed / water / `Δg2b` vs 90 | `140 kWh` shed / water / `Δg2b` vs 90 | `150 kWh` shed / water / `Δg2b` vs 90 |
| --- | ---: | ---: | ---: | --- | ---: | ---: | --- | --- | --- |
| `dry × baseline_bio` | `13.5` | `69.6` | **`112.333333`** | `20.1` / `3.556757` | `0` | `0` | `0` / `0` / `-23.859649` | `0` / `0` / `-29.122807` | `0` / `0` / `-39.649123` |
| `dry × augmented_bio` | `13.5` | `70.383591` | `113.20399` | `20.883591` / `4.106263` | `0` | `0` | `0` / `0` / `-22.943168` | `0` / `0` / `-28.206326` | `0` / `0` / `-38.732642` |
| `shoulder × baseline_bio` | `15` | `76` | `119.444444` | `26.5` / `7.85` | `4` | `0` | `0` / `0` / `-16.374269` | `0` / `0` / `-21.637427` | `0` / `0` / `-32.163743` |
| `shoulder × augmented_bio` | `15` | `76.783591` | `120.315101` | `27.283591` / `8.317049` | `4.783591` | `0` | `0` / `0` / `-15.457788` | `0` / `0` / `-20.720946` | `0` / `0` / `-31.247262` |
| `wet × baseline_bio` | `18` | `88.8` | `133.666667` | `39.3` / `14.756522` | `16.8` | `7.8` | `0` / `0` / `-0.68354` | `0` / `0` / `-0.68354` | `0` / `0` / `-0.68354` |
| **`wet × augmented_bio`** | **`18`** | **`89.583591`** | **`134.537324`** | `40.083591` / `15.104838` | `17.583591` | `8.583591` | **`0` / `0` / `-0.487028`** | **`0` / `0` / `-3.489118`** | **`0` / `0` / `-3.489118`** |

- Both **`135 kWh`** (minimal integer pack, `+0.462676 kWh` worst-case trough
  margin above the `35 kWh` floor) and **`140 kWh`** (recommended practical
  margin pack, capturing the final `3.00209 kWh` of wet-season solar in
  `wet × augmented_bio` to lift trough margin to `+3.314662 kWh`) achieve
  **`0.0 kWh` critical load shed**, **`0.0 L` water shortfall**, exact same-day
  cyclic closure to `80.5 kWh`, and **`0 kWh` extra grid-to-battery import**
  relative to the `90 kWh` baseline (in fact saving `0.487028`–`29.122807 kWh/d`
  of evening grid-to-battery import by storing otherwise-curtailed midday solar).

## 2. Wet-season `+1 Pocket Pal` (`43.351548 kWh/d`) cyclic recharge stress

Adding `+1 Pocket Pal` (`+12 kWh/d` midday -> `43.351548 kWh/d`) in wet season
exhausts midday surplus solar before reaching `C_min` if `initial_charge =
recovery_target = 80.5 kWh` is left unchanged, causing `9.675574 kWh` critical
shed (`baseline_bio`, `soc_15 = 122.916029 kWh`) and `7.276805 kWh`
(`augmented_bio`, `soc_15 = 126.451985 kWh`) even on a `135` or `140 kWh` pack:

| Bio mode (wet `+1 Pocket Pal`) | `C_min` (`kWh`) | Max midday solar stored (`kWh`) | Exact `recovery_target` bound (`kWh`) | Exact `grid_recovery` bound (`kW`, 5h @ 0.95) | Extra evening `g2b` vs `90 kWh` (`kWh/d`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| **`baseline_bio`** *(governing)* | `133.666667` | `42.416029` (`44.648452 × 0.95`) | **`>= 91.250637`** *(ceil `91.250638`)* | **`>= 11.842239`** *(ceil `11.84224`)* | `+11.31646` |
| `augmented_bio` | `134.537324` | `45.951985` (`48.370511 × 0.95`) | `>= 88.585338` | `>= 11.281124` | `+8.510883` |

- Raising setpoints to `recovery_target >= 91.250638 kWh` (practical `92 kWh`)
  and `grid_recovery >= 11.84224 kW` (practical `12 kW`) passes exact **2-day
  consecutive storm cyclic closure** (`0.0 kWh` shed, `0.0 L` water shortfall on
  both days), confirming why Hub Phase-3 targeted fleet relief (`0` extra Pocket
  Pal units in Florida) avoids `+11.31646 kWh/d` extra evening grid import.

## 3. Alternative mitigations: `25 kW` storm-only generator & water-tank pre-fill

- **`25 kW` storm-only generator:** covers all 6 cases within the existing
  `25 kW` bus (peak `23.195898 kW` in `wet × augmented_bio` = `92.7836%` load,
  `+1.804102 kW` headroom), verifying `0.0 kWh` critical shed and `0.0 L` water
  shortfall. Declared-assumption fuel placeholder (`0.3 L/kWh`):
  `20.88–26.875077 L/storm` (full 4h net `69.6–89.583591 kWh`) or
  `6.03–12.025077 L/storm` (hybrid shortfall-only `20.1–40.083591 kWh` after
  the `90 kWh` battery), trading battery CAPEX for fuel storage, emissions,
  maintenance, and transfer-switch qualification.
- **Water-tank pre-fill inside the existing `1200 L` tank (`reserve = 40 L`):**
  - On the **unmodified `90 kWh` pack**: pre-filling to **`>= 55.104838 L`**
    (`55.11 L` conservative ceiling, `4.59%` of `1200 L`) eliminates `100%` of
    water shortfall across all 6 cases (`shortfall_l = 0`); pre-filling to
    **`>= 95.104838 L`** (`95.11 L`, `7.93%` of `1200 L`) also yields `0`
    below-reserve intervals (`min_stock >= 40 L`). Water pre-fill alone does
    NOT remove electrical critical shed on dehumidification and controls.
  - On the **upgraded `135 / 140 kWh` pack**: baseline `40 L` initial stock
    already yields `0.0 L` water shortfall (`min_stock = 16 L`), and pre-filling
    to **`64 L`** (`40 + 24 L`) eliminates all below-reserve intervals.

## 4. Nutrient salt A & B logistics replenishment schedule (procurement bookkeeping only)

> **`nutrient_dosing_recommendation_allowed = false`, `agronomic_ready = false`,
> `mixing_instructions_included = false`, `inventory_logistics_only = true`.**

Baseline from untouched `config/florida-elevated-humid-storm.json`:
- `Nutrient salt A` (`FL-INV-A-001`): `30 kg` stock vs `12 kg` reserve (`+18 kg`, `AT_OR_ABOVE_RESERVE`).
- **`Nutrient salt B` (`FL-INV-B-002`)**: **`9 kg` stock vs `12 kg` reserve (`-3 kg` deficit, `BELOW_RESERVE`)**.

Declared-assumption logistics matrix (`ROP = reserve + d × L`, `reserve = 12 kg`):

| `d` (`kg/d`) | `L` (`d`) | `d × L` (`kg`) | `ROP` (`kg`) | Salt A (`30 kg`) trigger (`d`) | Salt B (`9 kg`) immediate reorder? | Salt B min order to clear `12 kg` at delivery (`kg`) | Salt B restock to `30 kg` parity at delivery (`kg`) | Salt B stockout before delivery? |
| ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | :---: |
| `0.25` | `3` | `0.75` | `12.75` | `69` | **YES (day 0)** | `3.75` | `21.75` | No (`+8.25 kg`) |
| `0.25` | `7` | `1.75` | `13.75` | `65` | **YES (day 0)** | `4.75` | `22.75` | No (`+7.25 kg`) |
| `0.25` | `14` | `3.5` | `15.5` | `58` | **YES (day 0)** | `6.5` | `24.5` | No (`+5.5 kg`) |
| `0.5` | `3` | `1.5` | `13.5` | `33` | **YES (day 0)** | `4.5` | `22.5` | No (`+7.5 kg`) |
| `0.5` | `7` | `3.5` | `15.5` | `29` | **YES (day 0)** | `6.5` | `24.5` | No (`+5.5 kg`) |
| `0.5` | `14` | `7` | `19` | `22` | **YES (day 0)** | `10` | `28` | No (`+2 kg`) |
| `1` | `3` | `3` | `15` | `15` | **YES (day 0)** | `6` | `24` | No (`+6 kg`) |
| `1` | `7` | `7` | `19` | `11` | **YES (day 0)** | `10` | `28` | No (`+2 kg`) |
| `1` | `14` | `14` | `26` | `4` | **YES (day 0)** | `17` | `35` | **YES (`-5 kg`, expedite `L <= 9 d`)** |

## 5. OCE CTL-01 (`35.083333 kWh/op-day`) vs RFA (`12 kWh/op-day`) reconciliation

- **OCE full-attachment rural-Florida CTL-01 demand:** `189.45 kWh/wk` machine
  energy across `24 h/wk` (`open-construction-equipment:examples/settlement-003/implement-matrix.json`)
  divided by `0.90` charging efficiency (`synthetic-operating-handoff.json`) =
  **`210.5 kWh/wk`** AC = **`35.083333 kWh/op-day`** across 6 Mon–Sat operating
  days.
- **RFA midday solar charging block:** `12 kWh/op-day` (`72 kWh/wk`, `8 kW × 1.5 h`
  in `10:00–11:30` inside `[09:00, 14:00]`), covering **`34.2043%`** (`72 / 210.5`)
  and leaving a **`+23.083333 kWh/op-day`** (`+138.5 kWh/wk`) gap (`2.923611×`
  ratio).
- **Real `simulate_day` replays on `135 / 140 kWh` storm packs:**
  - **`dry` and `shoulder` seasons:** all `35.083333 kWh/op-day` (`54.434881 kWh/d`
    total compound) is absorbed 100% by `[09:00, 14:00]` curtailed solar with
    **`0 kWh` extra grid import** and **`0 kWh` storm critical shed**.
  - **`wet` season:** full midday charging starves the `135 / 140 kWh` storm
    pre-charge (`soc_15 = 112.386862 kWh` -> `19.151824 kWh` critical shed).
    Splitting the `+23.083333 kWh/op-day` delta onto overnight off-storm grid
    charging (`00:00–07:00`, `7 h × 3.297619 kW <= 3.3 kW` OCE single-phase
    charger) restores **`0 kWh` wet-season storm shed** and **`0 L` water
    shortfall** while preserving 100% of OCE's `24 h/wk` attachment duty.

## 6. Operations contribution (`operations-contribution/4`) and SHA-256 pins

`examples/settlement-006/operations-contribution.json` preserves all **17 farm
tasks** (`116 h/wk` across 8 sites; `0` on `satellite-platform`),
`capabilities: []`, `longevity_links: []` with an explicit `longevity_note`,
and **8 active dependencies** (zero retired repos).

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/settlement-006/scenario.json` (vendored) | 16069 | `ede4fbba0218b1fc2a05c4cf329e0730f952c81094161a45395d13ed16e92ff8` |
| `src/floridafarm/settlement_006_contract.py` (vendored) | 96957 | `334ecabac318a5b1de02e80c9c0de48862f680bea3ca8269428d02e5cadc6aca` |
| `examples/settlement-006/storm-resilience-and-nutrient-replenishment.json` (generated) | 154771 | `ccd5c0f823c5f7aa4cd5e6ec56723562001b13350b93c6d0163d78866dfef65b` |
| `examples/settlement-006/operations-contribution.json` (generated) | 18262 | `d4862138c874b2d8feb63f9837c34d39b45a3d527d0b376838bfb87b84629f1c` |
| `config/florida-elevated-humid-storm.json` (frozen, untouched) | 5702 | `f618d06f130c80cc2fb6ac6c2b030e44db43638f13c6240e56da19a1f73508ee` |
| `src/floridafarm/water_thermal_nutrient_ledger.py` (frozen, untouched) | 122144 | `aacb84e1922b775f5e8fdff73cb036179d85234129c5a42164e28a84bef597eb` |
