# Settlement-003 farm operations contribution (`rural-florida-agriculture`)

> **AI-assisted personal hobby and learning prototype.** All quantities, weekly
> task hours, wet/dry seasonal multipliers, site scaling tiers, and cross-zone
> links are synthetic and illustrative (`declared_assumption`). `BG-001..015`
> remain **UNRESOLVED**, `sustainability` remains **`not_assessed`**, and
> integrated `deep-space-ship` remains **`exploratory_deferred`**. No
> agronomic, food-security, food-safety, yield, nutritional,
> storm-certification, sustainability, physical, construction, or habitation
> readiness is claimed.

This document describes the `farm` zone (`rural-florida-agriculture`)
`settlement-003` operations task catalog
(`examples/settlement-003/farm-operations-tasks.json`,
`synthetic-farm-operations-tasks/1`) and canonical operations contribution
(`examples/settlement-003/operations-contribution.json`,
`operations-contribution/1`). All `examples/settlement-001/*` and
`examples/settlement-002/*` artifacts and pins remain untouched.

## Provenance and upstream credits

- **Canonical scenario contract:** vendored byte-exact from the hub scenario
  into `examples/settlement-003/scenario.json` (`settlement-operations-scenario/1`,
  `11221` bytes, SHA-256
  `c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6`).
- **Hub operations validator/helpers:** vendored byte-exact from the hub into
  `src/floridafarm/settlement_operations.py` (`43666` bytes, SHA-256
  `fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402`) and
  cross-checked read-only against
  `habitat-resource-sandbox/settlement_operations.py validate-contribution`.
- **Local fixture grounding:** climate and campus parameters from
  `config/scenario.json`, elevated humid/storm water-loop model from
  `config/florida-elevated-humid-storm.json`, multi-day yard and machinery
  rehearsals from `config/machinery-schedule-example.json`,
  `config/yard-schedule-example.json`, and `config/storm-sequence-example.json`,
  6-site indoor CEA scaling from `examples/settlement-002/contribution.json`,
  and qualitative resilience/crop notes from `docs/crop-system-matrix.md`,
  `docs/water-energy-model.md`, and `docs/resilience-and-automation.md`.
- **Longevity posture:** `longevity_links` is empty (`[]`) with an explicit
  `longevity_note` stating that controlled-environment and parcel crop
  operations support baseline nutrition rather than direct aging-hallmark
  intervention; `docs/plant-trait-evidence-linkage.md` remains link-only and
  non-clinical (`substitutes_for_environmental_control: false`).
- **Authoring distinction:** `src/floridafarm/farm_operations.py`,
  `examples/settlement-003/farm-operations-tasks.json`,
  `examples/settlement-003/operations-contribution.json`, and
  `tests/test_settlement_operations.py` were agent-drafted and agent-run on
  synthetic fixtures; owner review remains pending.

## Exact regeneration and read-only validation commands

Regenerate both canonical JSON artifacts:

```bash
PYTHONPATH=src python3 -B -m floridafarm emit-settlement-003 \
  --out examples/settlement-003/operations-contribution.json \
  --tasks-out examples/settlement-003/farm-operations-tasks.json
```

Validate read-only against the hub validator:

```bash
python3 -B /workspace/habitat-resource-sandbox/settlement_operations.py \
  validate-contribution examples/settlement-003/operations-contribution.json \
  --scenario examples/settlement-003/scenario.json \
  --repo-root .
```

## Florida parcel operations task catalog (`earth-surface-rural-florida`)

`examples/settlement-003/farm-operations-tasks.json` defines 9 synthetic parcel
operations tasks with **wet-season (Jun–Sep, 4 months)** and **dry-season
(Oct–May, 8 months)** multipliers calibrated so the annual month-weighted mean
`(4 * wet + 8 * dry) / 12` equals each task's `baseline_hours_per_week` exactly:

| `task_id` (`rural-florida-agriculture:...`) | Required skills | Safety class | Baseline (h/wk) | Wet factor (Jun–Sep) | Wet (h/wk) | Dry factor (Oct–May) | Dry (h/wk) | Expected performers |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `parcel-palmetto-scrub-clearing` | `earthmoving_bulk` | `S2_human_in_loop` | `4` | `0.5` | `2` | `1.25` | `5` | `construction_equipment`, `crew` |
| `parcel-fencing-post-holes` | `material_transport`, `trenching` | `S2_human_in_loop` | `4` | `0.5` | `2` | `1.25` | `5` | `construction_equipment`, `crew` |
| `parcel-irrigation-trenching` | `trenching` | `S2_human_in_loop` | `3` | `0.5` | `1.5` | `1.25` | `3.75` | `construction_equipment`, `crew` |
| `parcel-irrigation-line-maintenance` | `irrigation_maintenance` | `S1_supervised_low_risk` | `4` | `0.75` | `3` | `1.125` | `4.5` | `humanoid`, `crew` |
| `parcel-raised-bed-shaping` | `grading` | `S1_supervised_low_risk` | `4` | `0.5` | `2` | `1.25` | `5` | `construction_equipment`, `crew` |
| `parcel-planting-harvesting` | `planting_harvesting` | `S1_supervised_low_risk` | `10` | `0.8` | `8` | `1.1` | `11` | `humanoid`, `crew` |
| `parcel-weekly-crop-scouting` | `crop_scouting` | `S1_supervised_low_risk` | `2` | `1.25` | `2.5` | `0.875` | `1.75` | `drone`, `crew` |
| `parcel-retention-pond-ditch-maintenance` | `earthmoving_bulk`, `grading` | `S2_human_in_loop` | `4` | `1.5` | `6` | `0.75` | `3` | `construction_equipment`, `crew` |
| `parcel-hurricane-prep-debris-clearance` | `lifting_heavy`, `material_transport` | `S2_human_in_loop` | `4` | `2` | `8` | `0.5` | `2` | `construction_equipment`, `crew` |
| **Parcel total (9 tasks)** | — | — | **`39`** | — | **`35`** | — | **`41`** | — |

The parcel demand (`39 h/wk` baseline, `35 h/wk` wet season, `41 h/wk` dry
season) sits comfortably alongside the `80 h/wk` terrestrial field-site crew
pool declared by `habitat-resource-sandbox` plus sibling `open-construction-equipment`
(CTL-01 / construction equipment), `follow-me-drone-agent` (`crop_scouting` at
`S1`), and `humanoid-robotics` (`planting_harvesting`, `irrigation_maintenance`)
performer capabilities. `rural-florida-agriculture` declares `capabilities: []`.

## Controlled-environment agriculture (CEA) tasks on the 6 crewed habitat sites

Consistent with the indoor zone scaling tiers established in `settlement-002`
(`examples/settlement-002/contribution.json`), `operations-contribution.json`
emits 6 scale-tiered CEA tasks covering all 6 crewed habitat sites (all
`declared_assumption`, `longevity_hallmarks: []`):

| Scale tier | Sites | `planting_harvesting` (`S1_supervised_low_risk`, h/wk) | `irrigation_maintenance` (`S2_human_in_loop`, h/wk) | Site total (h/wk) |
| --- | --- | ---: | ---: | ---: |
| Full 4-zone indoor (`1.0x`) | `earth-subsurface`, `mars-subsurface`, `moon-subsurface` | `12` | `6` | `18` |
| Compact 2-zone (`0.5x`) | `earth-underwater` | `6` | `3` | `9` |
| Compact 1-zone (`0.25x`) | `orbital-station`, `sky-island` | `3` | `1.5` | `4.5` |
| No farm / deferred | `satellite-platform`, `deep-space-ship` | `0` (omitted) | `0` (omitted) | `0` |

## Phase 4 weekly operations calendar (`emit-operations-calendar`)

Phase 4 vendors the frozen Phase 3 hub allocation tables from
`habitat-resource-sandbox` (commit `00508c63`) into
`examples/settlement-003/allocation/task-assignments.csv` and
`examples/settlement-003/allocation/site-summary.csv`, and emits the
deterministic Mon–Sat weekly operations calendar for
`earth-surface-rural-florida` (`26` task units, `84.75 h/wk` baseline /
`80.75 h/wk` wet season / `86.75 h/wk` dry season, midday `10:00`–`12:30`
solar-surplus charging for CTL-01 and follow-me drone batteries) via:

```bash
PYTHONPATH=src python3 -B -m floridafarm emit-operations-calendar \
  --out examples/settlement-003/weekly-operations-calendar.json
```

See `docs/settlement-003-calendar.md` for the Mon–Sat performer schedule,
midday solar-surplus charging alignment with `config/yard-schedule-example.json`
and `config/florida-elevated-humid-storm.json`, and wet/dry season comparison.

## Open gates

- Owner review and approval pending for synthetic `settlement-003` parcel tasks
  and operations contribution.
- `BG-001..015` remain **UNRESOLVED** (`constructionAuthorized=false`,
  `physical_operation_authorized=false`).
- `sustainability` remains **`not_assessed`** across all 9 sites and fixtures.
- Integrated `deep-space-ship` remains **`exploratory_deferred`**; uncrewed
  `satellite-platform` hosts no farm module.
- All weekly task hours and wet/dry seasonal factors are synthetic illustrative
  `declared_assumption` placeholders; no agronomic, food-security, food-safety,
  storm-certification, or sustainability readiness is claimed.

## Pinned SHA-256 digests

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/settlement-003/scenario.json` | 11221 | `c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6` |
| `src/floridafarm/settlement_operations.py` | 43666 | `fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402` |
| `examples/settlement-003/farm-operations-tasks.json` | 16226 | `3d9b6ab6e8be44a99de552fd6c87ce22aa9fc5c05b51da4e26e9010bb0c0075e` |
| `examples/settlement-003/operations-contribution.json` | 12580 | `060cced164d3326b0cce23c1f724e732efbc2a6c3afd5b0e9a3483e629b92ff2` |
| `examples/settlement-003/allocation/task-assignments.csv` (vendored, hub `00508c63`) | 58040 | `0e73d982f5144aea876083c8b609c3e941a16a8ce5a08a9a8041407f1d7d1d12` |
| `examples/settlement-003/allocation/site-summary.csv` (vendored, hub `00508c63`) | 1371 | `5d8506448738a1e22b480001dc7b0a85fac595ae87d881731caa9fc5fa060d74` |
| `examples/settlement-003/weekly-operations-calendar.json` | 276924 | `7e386f9f5b0c5b27afd4e6c11fa18d2fbcb75dbadc5c2591d6164c62da29825e` |
| `examples/settlement-002/contribution.json` (unchanged) | 48515 | `7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08` |
| `examples/settlement-001/contribution.json` (unchanged) | 10908 | `d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c` |
