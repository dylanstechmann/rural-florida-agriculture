# Settlement-004 agricultural regime comparison: Florida field vs terrestrial CEA vs deep-space capillary hydroponics

> **AI-assisted personal hobby and learning prototype.** All task hours,
> seasonal parcel factors, midday solar-microgrid charging numbers, enclosed CEA
> utility profiles, Ledgers 2 & 4 microgravity capillary hydroponics figures, and
> counterfactual `CAP-INC` replays are synthetic and illustrative
> (`declared_assumption`). `BG-001..015` remain **UNRESOLVED**, `sustainability`
> remains **`not_assessed`**, `physical_flight_ready` remains **`false`**,
> `habitability_assessed` remains **`false`**, `sterile_fluid_path` remains
> **`false`**, and all hardware remains **R0 / simulation-only**
> (`physical_operation_authorized=false`). No flight, agronomic, electrical,
> food-security, food-safety, yield, nutritional, storm-certification,
> sustainability, physical, construction, or habitation readiness is claimed.

This document summarizes Phase 4 of `settlement-004` for
`rural-florida-agriculture` (`farm` zone): the deterministic three-regime
agricultural comparison (`examples/settlement-004/deep-space-cea-comparison.json`,
schema `floridafarm-deep-space-cea-comparison/1`) emitted by
`src/floridafarm/deep_space_cea_comparison.py`.

It extracts every `zone_id == "farm"` row (`23` task units totaling `116 h/wk`)
from the frozen Phase 3 hub allocation across all 9 sites and compares:

1. **Rural Florida open-air subtropical parcel (`earth-surface-rural-florida`)**:
   `9` tasks, `39 h/wk` baseline (`35` wet / `41` dry), heavy CTL-01 (`23 h/wk`)
   + follow-me drone (`2 h/wk`) automation (`64.1026%` baseline automated),
   coupled to Mon–Sat midday solar-surplus charging (`78 kWh/wk`).
2. **Terrestrial & planetary subsurface / enclosed CEA** (`6` crewed habitats
   across `3` scale tiers: `earth-subsurface`, `moon-subsurface`,
   `mars-subsurface` at `18 h/wk`; `earth-underwater` at `9 h/wk`;
   `orbital-station`, `sky-island` at `4.5 h/wk` — `72 h/wk` total, `100%` crew
   at baseline `R0` until `CAP-INC-03`/`CAP-INC-05` and fleet relief).
3. **Deep-space transit capillary microgravity hydroponics (`deep-space-ship`)**:
   `5 h/wk` (`3 h/wk` `planting_harvesting` `S1` + `2 h/wk`
   `irrigation_maintenance`/`liquid_handling` `S2`, `100%` crew at baseline `R0`),
   tied to `habitat-resource-sandbox` Ledger 4
   (`microgravity_fluid_and_ventilation_separation`: `41.9625 L/day` net crop
   makeup, `839.25 L/day` recirculation, `0.121110 kW` porous-tube delivery and
   membrane degasser overhead) and Ledger 2 (`zero_local_isru_collection`: zero
   local ISRU).

Uncrewed `satellite-platform` (`0` farm tasks, `0 h/wk`) is carried explicitly
in the 9-site reconciliation matrix so every total matches `site-summary.csv`,
`task-assignments.csv`, and `counterfactual-cap-inc.csv` identically.

## Provenance and upstream credits

- **Frozen Phase 3 hub allocation CSVs** (vendored byte-exact from
  `habitat-resource-sandbox`, commit `6bc04917` /
  `6bc049174d0225c6b8f4c5d6b484337808920c3a`):
  - `examples/settlement-004/allocation/task-assignments.csv` (`88578` bytes,
    SHA-256 `43599731aef179761a8af668b6924bee0e7ea557a8e42153152b929889f9e22e`)
  - `examples/settlement-004/allocation/site-summary.csv` (`1432` bytes,
    SHA-256 `14bfa63719dc28f845a0505269a60aeffb91675e274f39c168cc789db6f5aac2`)
  - `examples/settlement-004/allocation/counterfactual-cap-inc.csv` (`6279`
    bytes, SHA-256
    `dda2488f7ee05d3e9878482934e469fc5c8245400f486cda65e166008ebf0776`)
- **Frozen Phase 2 `settlement-004` and prior local fixtures (untouched):**
  - `examples/settlement-004/scenario.json` (`12094` bytes, SHA-256
    `a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b`)
  - `examples/settlement-004/solar-microgrid-coupling.json` (`35886` bytes,
    SHA-256 `f787a6227b1c9f4cd49d62c3a7e3e7530e243e961572f957b82acb2d4d50b4bf`)
  - `examples/settlement-004/operations-contribution.json` (`15594` bytes,
    SHA-256 `09a2f2b879e87cedd5280d57451bf8c410a89475a9ce99368a342aec5843b872`)
  - `examples/settlement-003/farm-operations-tasks.json` (`16226` bytes,
    SHA-256 `3d9b6ab6e8be44a99de552fd6c87ce22aa9fc5c05b51da4e26e9010bb0c0075e`)
  - `examples/settlement-002/contribution.json` (`48515` bytes, SHA-256
    `7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08`)
- **Cross-repo transit ledger reference (`habitat-resource-sandbox`):**
  `examples/settlement-004/deep-space-ship-ledgers-v2.json` Ledger 4
  (`microgravity_fluid_and_ventilation_separation`) and Ledger 2
  (`zero_local_isru_collection`).
- **Authoring distinction:** `src/floridafarm/deep_space_cea_comparison.py`,
  `examples/settlement-004/deep-space-cea-comparison.json`,
  `docs/settlement-004-cea-comparison.md`, and
  `tests/test_settlement_004_cea_comparison.py` were agent-drafted and
  agent-run on synthetic fixtures; owner review remains pending.

## Exact regeneration command

```bash
PYTHONPATH=src python3 -B -m floridafarm emit-deep-space-cea-comparison \
  --out examples/settlement-004/deep-space-cea-comparison.json
```

All numeric hour, power, energy, water, and ratio fields are formatted via
`Decimal` and `fmt_decimal` from `src/floridafarm/settlement_004_contract.py`
and serialized with `canonical_json_bytes` (sorted keys, 2-space indent,
LF-terminated).

## Three-regime comparison overview

Across all 9 `settlement-004` sites (`911.079854 h/wk` total portfolio demand,
`509.6875 h/wk` total crew), the `farm` zone accounts for **`23` task units**
and **`116 h/wk`** (`12.7321%` of portfolio demand; `91 h/wk` crew =
`17.8541%` of portfolio crew; `25 h/wk` automated = `21.5517%` baseline farm
automation; `0 h/wk` unallocated; `0 h/wk` `S3_crew_judgement_only`).

| Agricultural regime | Sites | Farm units | Farm demand (`h/wk`) | Baseline auto (`h/wk`, `%`) | Baseline crew (`h/wk`) | Dominant automation / bottleneck | Water & energy coupling |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| **1. Florida open-air subtropical field** (`florida_open_air_subtropical_field`) | `earth-surface-rural-florida` | `9` | `39` (`35` wet / `41` dry) | `25` (`64.1026%`) | `14` (`10` plant + `4` irrig, all `S1`) | CTL-01 (`23 h/wk`) + drone (`2 h/wk`) already automated; `14 h/wk` crew unlocked by `CAP-INC-03`/`05` **without** fleet saturation | Rainfall/rainwater + retention pond; `78 kWh/wk` midday solar-surplus charging (`7.6381%` of `170.2 kWh/day` curtailed solar, `0 kWh` SoC delta; `26.5`–`39.3 kWh` 4h storm critical shed) |
| **2. Terrestrial / planetary enclosed CEA** (`terrestrial_planetary_enclosed_cea`) | `earth-subsurface`, `moon-subsurface`, `mars-subsurface` (`18`); `earth-underwater` (`9`); `orbital-station`, `sky-island` (`4.5`) | `12` | `72` | `0` (`0%`) | `72` (`48` `S1` plant + `24` `S2` irrig) | `100%` crew at baseline `R0` until `CAP-INC-03`/`05`; **all 6 sites saturate humanoids** in `same_fleet`, needing fleet relief on 5/6 sites (`orbital-station` still saturated) | Artificial LED + recirculating CEA (`196.4`–`811.933333 kWh/day`, `41.9625`–`167.85 L/day` net makeup from `settlement-002`); zero outdoor CTL-01/drone work |
| **3. Deep-space capillary microgravity CEA** (`deep_space_capillary_microgravity_cea`) | `deep-space-ship` | `2` | `5` | `0` (`0%`) | `5` (`3` `S1` plant + `2` `S2` irrig+liq) | `100%` crew at baseline `R0`; `3 h/wk` needs `CAP-INC-03` while `2 h/wk` needs **both `CAP-INC-05` + `CAP-INC-02`** (`liquid_handling`); clears in `same_fleet` (`18/21` humanoid) | Ledger 4 porous-tube negative matric pressure (`0.5`–`3.0 kPa`, bubble point `15 kPa`), `41.9625 L/day` makeup, `839.25 L/day` recirc, `0.121110 kW` delivery/degasser, `1.182408 kW` rotary separator, **Ledger 2 zero local ISRU** (`12000 L` tanked reserve) |
| *Uncrewed reference (no farm module)* | `satellite-platform` | `0` | `0` | `0` (`0%`) | `0` | No farm module (`4 h/wk` total site demand `100%` automated) | None (`0 kWh/day`, `0 L/day`) |
| **Portfolio total (all 9 sites)** | **9 sites (8 farm-hosted)** | **`23`** | **`116`** | **`25` (`21.5517%`)** | **`91`** | **`89 h/wk` unlockable by `CAP-INC-03`/`05` alone; `91 h/wk` (`100%`) with `CAP-INC-02` co-requisite** | — |

### Why `deep-space-ship` differs from compact 0.25x enclosed CEA (`orbital-station`, `sky-island`)

`deep-space-ship` shares the exact same synthetic net crop water makeup scale
(`41.9625 L/day`) and `planting_harvesting` workload (`3 h/wk`, `S1`) as the
compact 1-zone `0.25x` CEA sites (`orbital-station`, `sky-island`), but adds:

- **`+0.5 h/wk` irrigation maintenance (`1.5 -> 2 h/wk`, total `4.5 -> 5 h/wk`)**
  and a mandatory **`liquid_handling` (`CAP-INC-02`) co-requisite** alongside
  `irrigation_maintenance` (`CAP-INC-05`) to maintain negative matric-pressure
  (`0.5`–`3.0 kPa` vs `15.0 kPa` bubble point) porous-tube root zones,
  `839.25 L/day` recirculation (`20x`), and membrane degassers in `0 g`.
- **Active microgravity phase separation and ventilation overhead (Ledger 4):**
  `0.121110 kW` (`2.906643 kWh/day`) porous-tube delivery & degasser overhead,
  coupled to `1.182408 kW` (`28.377804 kWh/day`) rotary two-phase transpiration
  separation and `1.70598 kW` nominal 8 ACH forced cabin ventilation
  (`3.009499 kW` / `72.227967 kWh/day` combined Ledger 4 overhead).
- **Zero local ISRU (Ledger 2):** `local_water_l_per_hour = 0`,
  `local_o2_kg_per_hour = 0`, `local_regolith_kg_per_hour = 0`. Crop makeup
  (`41.9625 L/day`) represents `22.5022%` of total 24-resident water demand
  (`186.4817 L/day`) drawn against finite `12000 L` tanked reserves — unlike
  rural Florida (`1300 mm/yr` rainfall + retention pond) or planetary subsurface
  ISRU baselines (`0.5 L/h` Earth/Mars, `0.25 L/h` Moon).

## Complete 9-site farm matrix (`task-assignments.csv` + `site-summary.csv`)

| Site | Regime | Farm units | Farm demand (`h/wk`) | Farm auto (`h/wk`, `%`) | Farm crew (`h/wk`) | `CAP-INC-03` plant (`h/wk`) | `CAP-INC-05` irrig (`h/wk`) | `CAP-INC-02` liq co-req (`h/wk`) | Site demand (`h/wk`) | Farm share of site demand / crew |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `earth-subsurface` | Enclosed CEA (`1.0x`) | `2` | `18` | `0` (`0%`) | `18` | `12` | `6` | `0` | `157.893568` | `11.4%` / `19.8074%` |
| `moon-subsurface` | Enclosed CEA (`1.0x`) | `2` | `18` | `0` (`0%`) | `18` | `12` | `6` | `0` | `121.869427` | `14.77%` / `23.0584%` |
| `mars-subsurface` | Enclosed CEA (`1.0x`) | `2` | `18` | `0` (`0%`) | `18` | `12` | `6` | `0` | `125.682048` | `14.3219%` / `22.9117%` |
| `earth-underwater` | Enclosed CEA (`0.5x`) | `2` | `9` | `0` (`0%`) | `9` | `6` | `3` | `0` | `112.1337` | `8.0261%` / `13.0317%` |
| `orbital-station` | Enclosed CEA (`0.25x`) | `2` | `4.5` | `0` (`0%`) | `4.5` | `3` | `1.5` | `0` | `109.196775` | `4.121%` / `6.97%` |
| `satellite-platform` | Uncrewed (none) | `0` | `0` | `0` (`0%`) | `0` | `0` | `0` | `0` | `4` | `0%` / `0%` |
| `sky-island` | Enclosed CEA (`0.25x`) | `2` | `4.5` | `0` (`0%`) | `4.5` | `3` | `1.5` | `0` | `124.514718` | `3.614%` / `6.5158%` |
| `earth-surface-rural-florida` | Florida open-air field | `9` | `39` | `25` (`64.1026%`) | `14` | `10` | `4` | `0` | `87.769618` | `44.4345%` / `50%` |
| `deep-space-ship` | Deep-space capillary CEA | `2` | `5` | `0` (`0%`) | `5` | `3` | `2` | `2` | `68.02` | `7.3508%` / `15.873%` |
| **Total** | **9 sites** | **`23`** | **`116`** | **`25` (`21.5517%`)** | **`91`** | **`61`** | **`30`** | **`2` (overlaps `05`)** | **`911.079854`** | **`12.7321%` / `17.8541%`** |

## Counterfactual `CAP-INC-03` / `05` / `02` farm automation lift (Simulation-Only / R0)

> **Boundary flags (verbatim from `counterfactual-cap-inc.csv`):**
> `counterfactual_simulation_only=true`, `readiness=R0`,
> `physical_operation_authorized=false`, `sterile_fluid_path=false`,
> `sustainability=not_assessed`, `physical_flight_ready=false`,
> `habitability_assessed=false`, `gates_status=BG-001..015 UNRESOLVED`.

Because `counterfactual-cap-inc.csv` reports site-level and portfolio-level
aggregates rather than per-task post-`CAP-INC` re-assignments, this comparison
reports exact site-level counterfactual outcomes alongside honest mathematical
bounds for farm crew absorption:

- Whenever a site reaches its exact `S3_crew_judgement_only` floor
  (`residual_le_s2_crew_hours == 0`), **100% of that site's farm crew hours are
  guaranteed absorbed** by automation (since all `91 h/wk` of farm crew hours
  are `<= S2_human_in_loop`).
- Whenever a site saturates humanoid capacity (`humanoid_saturated = true`,
  `residual_le_s2_crew_hours > 0`), farm tasks compete with life-support and
  bio-lab `<= S2` tasks; exact pigeonhole bounds
  `[max(0, farm_crew - residual_le_s2), min(farm_crew, site_crew_freed)]` are
  reported without fabricating unrecorded per-task splits.

| Site | Farm crew (`h/wk`) | Site `S3` floor (`h/wk`) | `post_cap_inc_same_fleet` crew / freed (`h/wk`, sat?) | `same_fleet` farm freed bound (`h/wk`) | `post_cap_inc_with_fleet_relief` crew / freed (`h/wk`, sat?) | `fleet_relief` farm freed bound (`h/wk`) |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| `earth-surface-rural-florida` | `14` | `10.5` | `10.5` / `17.5` (`ok`, `17.5/28`) | **`14` (100% guaranteed)** | `10.5` / `17.5` (`ok`, `34.75/70`) | **`14` (100% guaranteed)** |
| `deep-space-ship` | `5` | `16.5` | `16.5` / `15` (`ok`, `18/21`) | **`5` (100% guaranteed)** | `16.5` / `15` (`ok`, `22.5/42`) | **`5` (100% guaranteed)** |
| `earth-subsurface` | `18` | `23.5` | `40.924997` / `49.950003` (`SAT`, `53.700003/53.700003`) | `0.575003`–`18` | `23.5` / `67.375` (`ok`, `76.375/95.700003`) | **`18` (100% guaranteed)** |
| `moon-subsurface` | `18` | `22.5` | `44.107497` / `33.955003` (`SAT`, `41.205003/41.205003`) | `0`–`18` | `22.5` / `55.5625` (`ok`, `62.8125/83.205003`) | **`18` (100% guaranteed)** |
| `mars-subsurface` | `18` | `23` | `41.337496` / `37.225004` (`SAT`, `44.475004/44.475004`) | `0`–`18` | `23` / `55.5625` (`ok`, `62.8125/86.475004`) | **`18` (100% guaranteed)** |
| `earth-underwater` | `9` | `22.5` | `34.3125` / `34.75` (`SAT`, `42/42`) | `0`–`9` | `22.5` / `46.5625` (`ok`, `56.8125/84`) | **`9` (100% guaranteed)** |
| `sky-island` | `4.5` | `23.5` | `34.3125` / `34.75` (`SAT`, `42/42`) | `0`–`4.5` | `23.5` / `45.5625` (`ok`, `58.8125/84`) | **`4.5` (100% guaranteed)** |
| `orbital-station` | `4.5` | `22.5` | `53.8125` / `10.75` (`SAT`, `21/21`) | `0`–`4.5` | `32.8125` / `31.75` (`SAT`, `42/42`) | `0`–`4.5` (`10.3125` site residual `<= S2`) |
| `satellite-platform` | `0` | `0` | `0` / `0` (`ok`, `4/7`) | `0` | `0` / `0` (`ok`, `4/7`) | `0` |
| **Portfolio total** | **`91`** | **`164.5`** | **`275.80749` / `233.88001` (`6` farm sites SAT)** | **`19.575003`–`91` (`38.4267%`–`100%` farm auto)** | **`174.8125` / `334.875` (`1` farm site SAT)** | **`86.5`–`91` (`96.1207%`–`100%` farm auto)** |

Key structural takeaways:

- **Florida field vs enclosed CEA automation inversion:** At baseline `R0`,
  open-air Florida (`64.1026%` automated) outperforms enclosed CEA (`0%`) and
  deep-space capillary CEA (`0%`) because outdoor earthworks/drainage and
  canopy scouting already map to CTL-01 and drone capabilities.
- **Skill unlock vs fleet capacity split:** Unlocking `CAP-INC-03` (`61 h/wk`)
  + `CAP-INC-05` (`28 h/wk` single-skill) alone raises the theoretical farm
  automation ceiling from `21.5517%` to `98.2759%` (`114 / 116 h/wk`), and
  adding `CAP-INC-02` (`liquid_handling` co-requisite on `deep-space-ship`
  irrigation) unlocks the remaining `2 h/wk` (`100%` theoretical ceiling).
  However, **skill unlocks alone (`post_cap_inc_same_fleet`) only guarantee full
  farm absorption on `earth-surface-rural-florida` (`14 h/wk`) and
  `deep-space-ship` (`5 h/wk`)**; all 6 enclosed CEA habitats immediately hit
  humanoid fleet saturation and require fleet relief
  (`post_cap_inc_with_fleet_relief`) to clear 5 of 6 sites (`86.5 h/wk`
  guaranteed portfolio farm crew freed), with `orbital-station` still
  fleet-constrained (`42/42 h/wk`).

## Pinned SHA-256 digests

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/settlement-004/allocation/task-assignments.csv` (vendored, hub `6bc04917`) | 88578 | `43599731aef179761a8af668b6924bee0e7ea557a8e42153152b929889f9e22e` |
| `examples/settlement-004/allocation/site-summary.csv` (vendored, hub `6bc04917`) | 1432 | `14bfa63719dc28f845a0505269a60aeffb91675e274f39c168cc789db6f5aac2` |
| `examples/settlement-004/allocation/counterfactual-cap-inc.csv` (vendored, hub `6bc04917`) | 6279 | `dda2488f7ee05d3e9878482934e469fc5c8245400f486cda65e166008ebf0776` |
| `examples/settlement-004/deep-space-cea-comparison.json` (generated) | 115086 | `711eaa7d8f9ab4cd053a33ceb04ec93176102f8d0a70a29ac608cbdd2ef28ccb` |
| `examples/settlement-004/scenario.json` (Phase 2 frozen, untouched) | 12094 | `a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b` |
| `examples/settlement-004/solar-microgrid-coupling.json` (Phase 2 frozen, untouched) | 35886 | `f787a6227b1c9f4cd49d62c3a7e3e7530e243e961572f957b82acb2d4d50b4bf` |
| `examples/settlement-004/operations-contribution.json` (Phase 2 frozen, untouched) | 15594 | `09a2f2b879e87cedd5280d57451bf8c410a89475a9ce99368a342aec5843b872` |
| `src/floridafarm/settlement_004_contract.py` (Phase 2 frozen, untouched) | 47100 | `79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47` |
| `examples/settlement-003/farm-operations-tasks.json` (frozen, untouched) | 16226 | `3d9b6ab6e8be44a99de552fd6c87ce22aa9fc5c05b51da4e26e9010bb0c0075e` |
| `examples/settlement-002/contribution.json` (frozen, untouched) | 48515 | `7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08` |
| `src/floridafarm/settlement_operations.py` (frozen, untouched) | 43666 | `fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402` |
