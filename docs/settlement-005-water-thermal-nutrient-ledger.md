# Settlement-005 Phase 4.3: Three-Regime Water, Thermal & Nutrient Ledger and Exact Farm Automation Absorption

> **AI-assisted personal hobby and learning prototype (agent-run analysis; owner review pending).**
> All task hours, Florida water-tank/storm-shortfall numbers, nutrient stock/reserve
> metadata, enclosed CEA utility/food profiles, deep-space Ledgers 1, 2, and 4
> physics figures, and counterfactual `CAP-INC` replays are strictly synthetic and
> illustrative (`declared_assumption`, `R0` simulation-only). `BG-001..015` remain
> **UNRESOLVED**, `sustainability` remains **`not_assessed`**, `agronomic_ready`
> remains **`false`**, `physical_flight_ready` remains **`false`**,
> `habitability_assessed` remains **`false`**, `sterile_fluid_path` remains
> **`false`**, `physical_operation_authorized` remains **`false`**, and
> `nutrient_dosing_recommendation_allowed` remains **`false`**. No flight, agronomic,
> electrical, nutrient-dosing, food-security, food-safety, storm-certification,
> clinical, wet-lab, physical, construction, or habitation readiness is claimed.

This document summarizes Phase 4.3 of `settlement-005` for
`rural-florida-agriculture` (`farm` zone): the deterministic, 100%-offline JSON
ledger `examples/settlement-005/water-thermal-nutrient-ledger.json` (schema
`floridafarm-water-thermal-nutrient-ledger/1`, `164093` bytes, SHA-256
`3d9439b9505ee0639a8452c335d511c34f583f31bd91e302613d02fb2db7b8b9`) emitted by
`src/floridafarm/water_thermal_nutrient_ledger.py`.

## Provenance and upstream credits

- **Frozen Phase 3 hub allocation CSVs** vendored byte-exact from
  `habitat-resource-sandbox` (commit `77cce813` /
  `77cce813e8e77cc1556fadc1c169bbdbab8464cf`) so all emission and unit tests
  execute 100% offline inside `rural-florida-agriculture`:
  - `examples/settlement-005/allocation/counterfactual-task-assignments.csv`
    (`300163` bytes, SHA-256
    `99fa4e219ee1f55dc247cfd14bce75d4d26db9f8589adf05a33bd4f29666e1f1`)
  - `examples/settlement-005/allocation/energy-thermal-overlay.csv` (`4311`
    bytes, SHA-256
    `ddea3d440b0652ba734f93030590a1f3311d415f5f1f3940abb4d1ea7c190df3`)
- **Read-only upstream hub references (unmodified, verified against local math):**
  - `habitat-resource-sandbox/examples/settlement-005/allocation/allocation.json`
    (`1468270` bytes, SHA-256
    `9fb0aadcd290c60f155ef4da096dcb9b797b63fb6bf743c3ead6e6d26f18d178`)
  - `habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json`
    (`49884` bytes, SHA-256
    `a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9`)
- **Frozen local inputs (untouched):**
  - `examples/settlement-005/scenario.json` (`15581` bytes, SHA-256
    `0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217`)
  - `examples/settlement-005/operations-contribution.json` (`16976` bytes,
    SHA-256 `032c50116d76e069f15b0a974bb35e1a61264dfd68e00207175c9df17e409e35`)
  - `examples/settlement-005/compound-microgrid-stress.json` (`149502` bytes,
    SHA-256 `d69176e38d130ba19ab471aab9ef6f7d63071cc8c20578ebcc9793aca774a20e`)
  - `config/florida-elevated-humid-storm.json` (`5702` bytes, SHA-256
    `f618d06f130c80cc2fb6ac6c2b030e44db43638f13c6240e56da19a1f73508ee`)
  - `examples/settlement-003/farm-operations-tasks.json` (`16226` bytes,
    SHA-256 `3d9b6ab6e8be44a99de552fd6c87ce22aa9fc5c05b51da4e26e9010bb0c0075e`)
  - `examples/settlement-002/contribution.json` (`48515` bytes, SHA-256
    `7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08`)
- **Authoring distinction:** `src/floridafarm/water_thermal_nutrient_ledger.py`,
  `examples/settlement-005/water-thermal-nutrient-ledger.json`,
  `docs/settlement-005-water-thermal-nutrient-ledger.md`, and
  `tests/test_water_thermal_nutrient_ledger.py` were agent-drafted and agent-run
  on synthetic fixtures; owner review remains pending.

## Exact regeneration and test commands

```bash
PYTHONPATH=src python3 -B -m floridafarm emit-water-thermal-nutrient-ledger \
  --out examples/settlement-005/water-thermal-nutrient-ledger.json

PYTHONPATH=src python3 -B -m unittest discover -s tests -v
```

## Regime 1: Terrestrial open-air (`earth-surface-rural-florida`)

Grounded directly by replaying `config/florida-elevated-humid-storm.json` via
`simulate_day` and cross-verifying against frozen
`examples/settlement-005/compound-microgrid-stress.json` (`d69176e38d13…`) and
`examples/settlement-005/allocation/energy-thermal-overlay.csv`:

- **Water tank & power-coupled recovery geometry:** `1200 L` tank capacity,
  `40 L` initial stock and reserve floor, `24 L/h` continuous withdrawal
  (`576 L/d` requested), `18 L/h` pump-skid recovery (`432 L/d` scheduled,
  coupled to `continuous: pump skid (synthetic load)` at `4 kW` critical via
  `same-interval-recovery-service-fraction/1`), and `6 L/h` nominal makeup
  (`0 L/h` during `15:00`–`19:00` storm outage, `12 L/h` during `19:00`–`24:00`
  post-storm recovery = `150 L/d` scheduled makeup).
- **Thermal / microgrid coupling:** `444` / `355.2` / `488.4 kWh/d` seasonal
  solar (`170.2` / `78` / `217.4 kWh/d` curtailed), `15` / `18` / `13.5 kW`
  dehumidification load, `31.351548 kWh/d` base (`40.1943%` of wet curtailed,
  `46.648452 kWh/d` headroom) and `43.351548 kWh/d` `+1` Pocket Pal (`55.5789%`,
  `34.648452 kWh/d` headroom) midday compound loads (`0 kWh` grid import,
  `0 kWh` battery SoC delta, **`0 L` incremental storm water shortfall** when
  scheduled inside `[09:00, 14:00]`). Under targeted fleet relief, Florida adds
  `0` extra Pocket Pal units (saving `84 kWh/wk` capacity and `34.5 kWh/wk`
  allocated charging vs full relief).

### Seasonal & storm-outage water-power shortfalls

| Profile | Dehum (`kW`) | Outage (`h`) | Requested (`L`) | Delivered recovery (`L`, loss) | Makeup (`L`) | Uncoupled / midday-deferrable shortfall (`L`) | Bio continuous 24h shortfall (`L`, delta) | Final stock (`L`, vs `40 L` res) | Below-reserve intervals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline` | `15` | `4` | `576` | `408.15` (`-23.85`) | `150` | **`7.85`** | `8.317049` (`+0.467049`) | `30` (`-10`) | `9` |
| `wet_season` | `18` | `4` | `576` | `401.243478` (`-30.756522`) | `150` | **`14.756522`** | `15.104838` (`+0.348316`) | `30` (`-10`) | `9` |
| `dry_season_nominal` | `13.5` | `0` | `576` | `432` (`-0`) | `150` | **`0`** | `0` (`+0`) | `46` (`+6`) | `7` |
| `dry_2h_contingency_1500_1700` | `13.5` | `2` | `576` | `432` (`-0`) | `150` | **`0`** | `0` (`+0`) | `46` (`+6`) | `7` |
| `dry_4h_storm_1500_1900` | `13.5` | `4` | `576` | `412.443243` (`-19.556757`) | `150` | **`3.556757`** | `4.106263` (`+0.549507`) | `30` (`-10`) | `9` |

### Florida nutrient inventory audit (metadata-only; no dosing recipe)

| Inventory item | Provenance ID | Stock | Reserve | Margin (`stock - reserve`) | Status | Alert |
| --- | --- | ---: | ---: | ---: | --- | --- |
| `Nutrient salt A (synthetic inventory label)` | `FL-INV-A-001` | `30 kg` | `12 kg` | `+18 kg` | `AT_OR_ABOVE_RESERVE` | OK |
| **`Nutrient salt B (synthetic inventory label)`** | **`FL-INV-B-002`** | **`9 kg`** | **`12 kg`** | **`-3 kg`** | **`BELOW_RESERVE`** | **DEFICIT ALERT** |

## Regime 2: Six enclosed CEA habitats (`terrestrial_planetary_enclosed_cea`)

Couples frozen `examples/settlement-002/contribution.json` farm CEA water makeup
(`41.9625`–`167.85 L/d`), LED/CEA electricity (`196.4`–`811.933333 kWh/d`), and
reference food (`2854.32`–`12263.29 kcal/d`, exact `2854.323288`–`12263.293151`)
directly to each habitat's 14-repo adjusted electrical demand and Pocket Pal
charging savings in `examples/settlement-005/allocation/energy-thermal-overlay.csv`:

| Site | CEA scale tier | Water makeup (`L/d`) | Farm LED/CEA elec (`kWh/d`, avg `kW`) | Area (`m²`) | Reference food (`kcal/d`) | Site 14-repo adj elec (`kWh/d`, farm share) | Site 14-repo elec net (`kWh/d`) | Pocket Pal targeted vs full savings (`cap` / `alloc` `kWh/wk`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `earth-subsurface` | `full_4_zones_1.0x` | `167.85` | `811.933333` (`33.830556` kW) | `620` | `12263.293151` | `976.402514` (`83.1556%`) | `-832.402514` | `84` / `34.5` |
| `moon-subsurface` | `full_4_zones_1.0x` | `167.85` | `785.6` (`32.733333` kW) | `320` | `11417.293151` | `948.390716` (`82.8351%`) | `-828.390716` | `0` / `0` |
| `mars-subsurface` | `full_4_zones_1.0x` | `167.85` | `785.6` (`32.733333` kW) | `320` | `11417.293151` | `948.217892` (`82.8502%`) | `-828.217892` | `0` / `0` |
| `earth-underwater` | `compact_2_zones_0.5x` | `83.925` | `392.8` (`16.366667` kW) | `120` | `5708.646575` | `610.279036` (`64.364%`) | `-478.279036` | `84` / `6` |
| `orbital-station` | `compact_1_zone_0.25x` | `41.9625` | `196.4` (`8.183333` kW) | `60` | `2854.323288` | `311.047819` (`63.1414%`) | `-207.047819` | `0` / `0` |
| `sky-island` | `compact_1_zone_0.25x` | `41.9625` | `196.4` (`8.183333` kW) | `60` | `2854.323288` | `293.264401` (`66.9703%`) | `-233.264401` | `84` / `12` |

Enclosed CEA LED lighting and climate loads account for **`63.1414%`–`83.1556%`**
of total 14-repo adjusted electrical demand across the 6 habitats, making crop
lighting the primary continuous thermal-rejection driver in every enclosed
habitat. Per-site nutrient salt balances remain `not_assessed`.

## Regime 3: `deep-space-ship` capillary hydroponics (`comparative_transit_ledger`, Ledgers 1, 2, 4)

### Verbatim 5-Ledger Canonical Numbering (`deep-space-ship-ledgers-v2.json`, unmodified)

| Ledger # | Canonical Ledger ID | Category | Role in Phase 4.3 |
| ---: | --- | --- | --- |
| **Ledger 1** | `deep_space_radiator_sink` | `thermal` | **Coupled** (Stefan-Boltzmann `50 m²` radiator audit) |
| **Ledger 2** | `zero_local_isru_collection` | `resource_supply` | **Coupled** (`0` local ISRU; `12000 L` H₂O / `2400 kg` O₂ reserves) |
| Ledger 3 | `tanked_propellant_and_consumable_resupply_mass` | `mass_and_propulsion` | Reference only (pre-loaded consumable resupply mass) |
| **Ledger 4** | `microgravity_fluid_and_ventilation_separation` | `eclss_fluid_mechanics` | **Coupled** (capillary root zone, rotary separator, 8 ACH blower) |
| Ledger 5 | `radiation_shielding_and_dose_budget` | `radiation_and_structure` | Reference only (strictly distinct from Ledger 2) |

### Ledger 4 (`microgravity_fluid_and_ventilation_separation`) 14-repo vs 20-repo delta

- **Porous-tube capillary hydroponics:** `41.9625 L/d` net crop makeup out of
  14-repo `185.9625 L/d` (**`22.5650%`**, exact `22.565033%`; vs 20-repo
  `186.4817 L/d` = **`22.5022%`**, exact `22.502208%`; pruned
  `organoid-oxygen-lab` aqueous return = `-0.5192 L/d`), `839.25 L/d`
  recirculation (`20x`, `34.96875 L/h`), `0.5`–`3 kPa` negative matric pressure
  below `15 kPa` bubble point, **`0.12111 kW`** (`0.121110 kW`, `2.906643 kWh/d`)
  hydraulic (`1.110119 W`) + control/membrane degasser (`120 W`) overhead.
- **Rotary two-phase separator (`0.25 kW` base + `0.12 kWh/L`):** 14-repo
  `28.3155 kWh/d` = **`1.179812 kW`** (vs 20-repo `28.377804 kWh/d` =
  `1.182408 kW`, delta `-0.002596 kW` / `-0.062304 kWh/d`; crop's `41.9625 L/d`
  contributes `5.0355 kWh/d` = `0.209812 kW` of variable distillation energy).
- **Forced cabin ventilation (`8 ACH`):** `1.70598 kW` (`40.94352 kWh/d`, unchanged).
- **Combined Ledger 4 overhead:** **`3.006903 kW`** (`72.165663 kWh/d`) under
  the 14-repo active portfolio vs `3.009499 kW` (`72.227967 kWh/d`) in frozen
  20-repo `v2` (delta `-0.002596 kW`).

### Ledger 1 (`deep_space_radiator_sink`) Stefan-Boltzmann radiator audit (`T_r = 290 K`, `ε = 0.85`, `A_nom = 50 m²`)

Electrical reference drops from `318.036569` to `311.047819 kWh/d` (`-6.98875 kWh/d`
pruned `organoid-oxygen-lab` + `organoid-phenotyping`), lowering primary heat load
from `15.651524` to **`15.360326 kW`** (`-0.291198 kW`) and Ledger-4 augmented
heat load from `18.661022` to **`18.367228 kW`** (`-0.293794 kW`). Compact 0.25x
CEA crop lighting (`196.4 kWh/d` = `8.183333 kW`) plus capillary delivery
(`0.12111 kW`) and crop distillation (`0.209812 kW`) equals `8.514256 kW`
(`46.3557%` of 14-repo augmented heat).

| `T_sink` (`K`) | Flux (`W/m²`) | `Q_rej` at `50 m²` (`kW`) | Primary `A_req` 20-repo -> 14-repo (`m²`) | Primary margin 20-repo -> 14-repo (`kW`) | +L4 `A_req` 20-repo -> 14-repo (`m²`) | +L4 margin 20-repo -> 14-repo (`kW`) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `50` | `340.595349` | `17.029767` | `45.953428` -> `45.09846` | `1.378244` -> `1.669442` | `54.789422` -> **`53.926833`** | `-1.631255` -> **`-1.337461`** |
| `200` | `263.779496` | `13.188975` | `59.335634` -> `58.23169` | `-2.462549` -> `-2.171351` | `70.74478` -> **`69.630994`** | `-5.472048` -> **`-5.178254`** |
| `240` | `180.986585` | `9.049329` | `86.478916` -> `84.869968` | `-6.602194` -> `-6.310997` | `103.107213` -> **`101.483921`** | `-9.611693` -> **`-9.317899`** |

Under targeted fleet relief, `deep-space-ship` adds **0 extra Pocket Pal units**
(`0 W` extra transit thermal load, saving `42 kWh/wk` capacity / `9 kWh/wk`
allocated charging vs full relief).

### Ledger 2 (`zero_local_isru_collection`) 14-repo vs 20-repo tanked reserve audit

`local_water_l_per_hour = 0`, `local_o2_kg_per_hour = 0`,
`local_regolith_kg_per_hour = 0`; declared tanks `12000 L` H₂O and `2400 kg` O₂
(`20.16 kg/d` crew O₂):

| Case | Water recovery | Net drawdown 20-repo -> 14-repo (`L/d`) | Water reserve 20-repo -> 14-repo (`d`) | Delta (`d`) |
| --- | ---: | ---: | ---: | ---: |
| `zero_recovery_conservative` | `0` | `186.4817` -> `185.9625` | `64.349478` -> `64.529139` | `+0.179661` |
| `orbital_fixture_40pct_recovery` | `0.4` | `111.88902` -> `111.5775` | `107.24913` -> `107.548565` | `+0.299435` |
| **`subsurface_fixture_75pct_recovery`** | **`0.75`** | **`46.620425` -> `46.490625`** | **`257.397911` -> `258.116556`** | **`+0.718645`** |
| `high_closure_90pct_sensitivity` | `0.9` | `18.64817` -> `18.59625` | `643.494777` -> `645.291389` | `+1.796612` |

At nominal `75%` H₂O / `50%` Sabatier O₂ partial closure, 14-repo tanked water
endurance rises to **`258.116556 d`**, while transit endurance remains strictly
**O₂-limited at `238.095238 d`** (`2400 kg / 10.08 kg/d`, unchanged).

## Exact per-task farm automation absorption (`counterfactual-task-assignments.csv`)

Parsed directly from all `1080` rows (`270` task units × `4` scenarios) in
`examples/settlement-005/allocation/counterfactual-task-assignments.csv` with
**zero pigeonhole bounds**. Every `rural-florida-agriculture:*` row (`23` units
× `4` scenarios = `92` rows) reconciles identically against frozen
`examples/settlement-005/operations-contribution.json`:

### Portfolio farm summary across all 4 scenarios

| Scenario | Farm demand (`h/wk`) | Farm automated (`h/wk`, `%`) | Farm crew (`h/wk`) | Farm crew freed (`h/wk`, `%` of `91`) | CTL-01 (`h/wk`) | Drone (`h/wk`) | Humanoid (`h/wk`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_r0` | `116` | `25` (`21.5517%`) | `91` | `0` (`0%`) | `23` | `2` | `0` |
| `post_cap_inc_same_fleet` | `116` | `104.680007` (`90.2414%`) | **`11.319993`** | `79.680007` (`87.5604%`) | `23` | `2` | `79.680007` |
| **`post_cap_inc_targeted_fleet_relief`** | **`116`** | **`116` (`100%`)** | **`0`** | **`91` (`100%`)** | **`23`** | **`2`** | **`91`** |
| **`post_cap_inc_full_fleet_relief`** | **`116`** | **`116` (`100%`)** | **`0`** | **`91` (`100%`)** | **`23`** | **`2`** | **`91`** |

### Exact `post_cap_inc_same_fleet` farm overflow (`11.319993 h/wk` across 3 tasks)

Every irrigation-maintenance task (`30/30 h/wk`) and all 5 non-saturated sites
(`earth-surface-rural-florida`, `earth-subsurface`, `earth-underwater`,
`sky-island`, `deep-space-ship`) achieve `100%` farm absorption even under
`post_cap_inc_same_fleet`. The entire `11.319993 h/wk` farm crew overflow
occurs on 3 `planting_harvesting` tasks on the 3 humanoid-saturated sites:

| Site | Task ID | Demand (`h/wk`) | Automated (`h/wk`) | Exact crew overflow (`h/wk`) |
| --- | --- | ---: | ---: | ---: |
| `moon-subsurface` | `rural-florida-agriculture:cea-full-planting-harvesting` | `12` | `6.205003` | **`5.794997`** |
| `mars-subsurface` | `rural-florida-agriculture:cea-full-planting-harvesting` | `12` | `9.475004` | **`2.524996`** |
| `orbital-station` | `rural-florida-agriculture:cea-compact-quarter-planting-harvesting` | `3` | `0` | **`3`** |
| **Total farm overflow** | **3 planting-harvesting tasks** | **`27`** | **`15.680007`** | **`11.319993`** |

### Complete 9-site farm absorption matrix across all 4 scenarios

| Site | Regime | Units | Demand (`h/wk`) | `baseline_r0` auto / crew (`%` auto) | `same_fleet` auto / crew (`%` crew abs) | `targeted_fleet_relief` auto / crew (`%` crew abs) | `full_fleet_relief` auto / crew (`%` crew abs) |
| --- | --- | ---: | ---: | --- | --- | --- | --- |
| `earth-subsurface` | `terrestrial_planetary_enclosed_cea` | `2` | `18` | `0` / `18` (`0%`) | `18` / `0` (`100%`) | `18` / `0` (`100%`) | `18` / `0` (`100%`) |
| `moon-subsurface` | `terrestrial_planetary_enclosed_cea` | `2` | `18` | `0` / `18` (`0%`) | `12.205003` / `5.794997` (`67.8056%`) | `18` / `0` (`100%`) | `18` / `0` (`100%`) |
| `mars-subsurface` | `terrestrial_planetary_enclosed_cea` | `2` | `18` | `0` / `18` (`0%`) | `15.475004` / `2.524996` (`85.9722%`) | `18` / `0` (`100%`) | `18` / `0` (`100%`) |
| `earth-underwater` | `terrestrial_planetary_enclosed_cea` | `2` | `9` | `0` / `9` (`0%`) | `9` / `0` (`100%`) | `9` / `0` (`100%`) | `9` / `0` (`100%`) |
| `orbital-station` | `terrestrial_planetary_enclosed_cea` | `2` | `4.5` | `0` / `4.5` (`0%`) | `1.5` / `3` (`33.3333%`) | `4.5` / `0` (`100%`) | `4.5` / `0` (`100%`) |
| `satellite-platform` | `uncrewed_no_farm_module` | `0` | `0` | `0` / `0` (`0%`) | `0` / `0` (`0%`) | `0` / `0` (`0%`) | `0` / `0` (`0%`) |
| `sky-island` | `terrestrial_planetary_enclosed_cea` | `2` | `4.5` | `0` / `4.5` (`0%`) | `4.5` / `0` (`100%`) | `4.5` / `0` (`100%`) | `4.5` / `0` (`100%`) |
| `earth-surface-rural-florida` | `terrestrial_open_air_rural_florida` | `9` | `39` | `25` / `14` (`64.1026%`) | `39` / `0` (`100%`) | `39` / `0` (`100%`) | `39` / `0` (`100%`) |
| `deep-space-ship` | `deep_space_capillary_microgravity_cea` | `2` | `5` | `0` / `5` (`0%`) | `5` / `0` (`100%`) | `5` / `0` (`100%`) | `5` / `0` (`100%`) |
| **Portfolio total** | **9 sites (8 farm-hosted)** | **`23`** | **`116`** | **`25` / `91` (`21.5517%`)** | **`104.680007` / `11.319993` (`87.5604%`)** | **`116` / `0` (`100%`)** | **`116` / `0` (`100%`)** |

**Key structural takeaway:** Both `post_cap_inc_targeted_fleet_relief` and
`post_cap_inc_full_fleet_relief` achieve **exact `100%` (`91/91 h/wk`) farm crew
absorption**, while targeted 3-site relief (`moon-subsurface`,
`mars-subsurface`, `orbital-station`) saves **`378 kWh/wk`** Pocket Pal charging
capacity and **`96 kWh/wk`** allocated charging portfolio-wide (including `0`
extra Pocket Pal units on both `earth-surface-rural-florida` and
`deep-space-ship`).

## Pinned SHA-256 digests

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/settlement-005/allocation/counterfactual-task-assignments.csv` (vendored, hub `77cce813`) | 300163 | `99fa4e219ee1f55dc247cfd14bce75d4d26db9f8589adf05a33bd4f29666e1f1` |
| `examples/settlement-005/allocation/energy-thermal-overlay.csv` (vendored, hub `77cce813`) | 4311 | `ddea3d440b0652ba734f93030590a1f3311d415f5f1f3940abb4d1ea7c190df3` |
| `examples/settlement-005/water-thermal-nutrient-ledger.json` (generated) | 164093 | `3d9439b9505ee0639a8452c335d511c34f583f31bd91e302613d02fb2db7b8b9` |
| `examples/settlement-005/scenario.json` (Phase 2 frozen, untouched) | 15581 | `0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217` |
| `examples/settlement-005/operations-contribution.json` (Phase 2 frozen, untouched) | 16976 | `032c50116d76e069f15b0a974bb35e1a61264dfd68e00207175c9df17e409e35` |
| `examples/settlement-005/compound-microgrid-stress.json` (Phase 2 frozen, untouched) | 149502 | `d69176e38d130ba19ab471aab9ef6f7d63071cc8c20578ebcc9793aca774a20e` |
| `config/florida-elevated-humid-storm.json` (frozen, untouched) | 5702 | `f618d06f130c80cc2fb6ac6c2b030e44db43638f13c6240e56da19a1f73508ee` |
| `examples/settlement-003/farm-operations-tasks.json` (frozen, untouched) | 16226 | `3d9b6ab6e8be44a99de552fd6c87ce22aa9fc5c05b51da4e26e9010bb0c0075e` |
| `examples/settlement-002/contribution.json` (frozen, untouched) | 48515 | `7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08` |
| Upstream `habitat-resource-sandbox/examples/settlement-005/allocation/allocation.json` (read-only ref) | 1468270 | `9fb0aadcd290c60f155ef4da096dcb9b797b63fb6bf743c3ead6e6d26f18d178` |
| Upstream `habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json` (read-only ref) | 49884 | `a454387f3a9640b0a123eab80d4943db8b4a233a339245838b4953b2645945d9` |
