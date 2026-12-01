# Settlement-002 multi-site farm contribution (`rural-florida-agriculture`)

> **AI-assisted personal hobby and learning prototype.** All quantities,
> schedules, caloric placeholder bands, site scaling factors, and cross-zone
> links are synthetic and illustrative. `BG-001..015` remain **UNRESOLVED**,
> integrated `deep-space-ship` remains **deferred**, and `sustainability`
> remains **`not_assessed`**. No agronomic, food-safety, yield, nutritional,
> nutrient-dosing, storm-certification, site-suitability, physical,
> construction, or habitation readiness is claimed.

This document describes the `farm` zone (`rural-florida-agriculture`) 7-site
comparative contribution (`settlement-contribution/2`) and opt-in caloric-band
sensitivity artifact (`synthetic-farm-caloric-sensitivity/1`) for
`settlement-002`. All `examples/settlement-001/*` artifacts and pins remain
untouched.

## Provenance and upstream credits

- **Canonical scenario contract:** vendored byte-exact from the hub scenario
  into `examples/settlement-002/scenario.json` (`settlement-scenario/2`,
  `9129` bytes, SHA-256
  `6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea`).
- **Hub multi-site validator:** cross-checked read-only with
  `habitat-resource-sandbox/settlement_multisite.py validate-contribution`.
- **Caloric-band reference concepts:** illustrative order-of-magnitude
  kcal/100 g and refuse/edible-fraction categories informed by
  [USDA FoodData Central](https://fdc.nal.usda.gov/) public food-composition
  tables; exact low/reference/high bounds are agent-drafted synthetic
  placeholders emitted strictly as `declared_assumption`, never laboratory
  calorimetry or agronomic calibration.
- **Equipment manifest identity:** pinned synthetic BUNKER-01 manifest
  (`tests/fixtures/component-manifest.json`, SHA-256
  `e295a1fd6c7e1519a96bbef4bf86736b5f6d16b393f0f9151eaa8df93b44c736`), sourced
  from sibling `open-construction-equipment` (identity only; one-time
  construction energy stays separate at `0.0 kWh`).
- **Plant trait evidence link:** link-only cross-map in
  `docs/plant-trait-evidence-linkage.md` referencing `base-editing-evidence`
  plant-stage records (`substitutes_for_environmental_control: false`, no
  sequence, guide, or dose content).
- **Authoring distinction:** `src/floridafarm/settlement_multisite.py`,
  `examples/settlement-002/contribution.json`,
  `examples/settlement-002/caloric-sensitivity.json`, and
  `tests/test_settlement_multisite.py` were agent-drafted and agent-run on
  synthetic fixtures; owner review remains pending.

## Exact regeneration and read-only validation commands

Regenerate both canonical JSON artifacts:

```bash
PYTHONPATH=src python3 -B -m floridafarm emit-settlement-002 \
  --out examples/settlement-002/contribution.json \
  --caloric-out examples/settlement-002/caloric-sensitivity.json
```

Validate read-only against the hub validator:

```bash
python3 -B /workspace/habitat-resource-sandbox/settlement_multisite.py \
  validate-contribution examples/settlement-002/contribution.json
```

## Opt-in caloric-band sensitivity (`examples/settlement-002/caloric-sensitivity.json`)

In `settlement-001`, `food_kcal_per_day` remained `not_assessed` (`null`)
because `config/scenario.json` models fresh-mass yields only (`19,948.0 kg/yr`
= `54.652055 kg/day` across 6 specialty crops) without caloric conversion
factors. `settlement-001` keeps that exact behavior untouched.

For `settlement-002`, `src/floridafarm/settlement_multisite.py` adds a
transparent, explicitly labeled **placeholder caloric-band table**
(`low / reference / high` kcal/kg edible fresh weight plus explicit edible
fraction) and emits `food_kcal_per_day` strictly as **`declared_assumption`**
(never `derived`):

| Crop (`config/scenario.json`) | System | Annual fresh (kg/yr) | Daily fresh (kg/d) | Edible frac | Edible kcal/kg (low / ref / high) | Daily kcal (low / ref / high) | Enclosed indoor? |
| --- | --- | ---: | ---: | ---: | --- | --- | --- |
| Pea shoots | NFT multi-tier | 6,400.0 | 17.534247 | 0.90 | 220 / 270 / 330 | 3,471.78 / 4,260.82 / 5,207.67 | Yes |
| Basil and specialty herbs | NFT multi-tier | 4,608.0 | 12.624658 | 0.85 | 200 / 250 / 340 | 2,146.19 / 2,682.74 / 3,648.53 | Yes |
| Strawberries | indoor stacked | 1,920.0 | 5.260274 | 0.92 | 280 / 320 / 370 | 1,355.05 / 1,548.62 / 1,790.60 | Yes |
| Tomatoes | drip substrate | 4,800.0 | 13.150685 | 0.91 | 160 / 180 / 220 | 1,914.74 / 2,154.08 / 2,632.77 | Yes |
| Sweet peppers | drip substrate | 1,320.0 | 3.616438 | 0.82 | 200 / 260 / 310 | 593.10 / 771.02 / 919.30 | Yes |
| Oranges (citrus) | screenhouse + protected enclosure | 900.0 | 2.465753 | 0.73 | 420 / 470 / 530 | 756.00 / 846.00 / 954.00 | No (Earth only) |
| **5 enclosed indoor crops** | **Indoor only** | **19,048.0** | **52.186301** | — | — | **9,480.85 / 11,417.29 / 14,198.86** | **Yes** |
| **All 6 campus crops** | **Full campus** | **19,948.0** | **54.652055** | — | — | **10,236.85 / 12,263.29 / 15,152.86** | — |

Against the `settlement-002` illustrative 24-resident dietary reference
(`24 * 2,200 = 52,800 kcal/day`), the full 6-crop specialty fresh-produce
campus covers **23.2%** (`19.4%` low to `28.7%` high), and the 5 enclosed
indoor crops cover **21.6%** (`18.0%` low to `26.9%` high). This reflects the
explicit crop-selection thesis in `docs/crop-system-matrix.md`: high-value
fresh produce supplements crew nutrition rather than replacing staple calorie
crops or resupply.

## 7-site farm scaling and resource summary

`site_profiles` in `examples/settlement-002/contribution.json` covers all 7
canonical sites (sorted alphabetically by `site_id`). Every site covers all 9
canonical resources; `crew_hours_per_day`, `drone_flight_minutes_per_day`,
`oxygen_kg_per_day`, and `consumables_kg_per_day` remain **`not_assessed`**
(`null`) across all 7 sites and are never imputed.

| `site_id` | Applicability | Module / scale basis | Electricity demand (kWh/d) | Water demand (L/d) | Floor area demand (m2) | Robot demand (h/d) | Food supply ref (kcal/d) | Food band (low–high kcal/d) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `earth-subsurface` | `applicable` | Full 620 m2 campus (6 crops, incl. screenhouse + 3-day yard machinery) | `811.933333` (`derived`) | `167.85` (`derived`) | `620.0` (`derived`) | `0.5` (`derived`) | `12,263.293151` (`declared_assumption`) | `10,236.85`–`15,152.86` |
| `earth-underwater` | `limited_envelope` | Compact 2/4 indoor zones (`0.5x`, 120 m2, 5 indoor crops) | `392.8` (`declared_assumption`) | `83.925` (`declared_assumption`) | `120.0` (`declared_assumption`) | `0.25` (`declared_assumption`) | `5,708.646575` (`declared_assumption`) | `4,740.43`–`7,099.43` |
| `mars-subsurface` | `applicable` | Enclosed 4/4 indoor + packhouse (320 m2, 5 indoor crops; no screenhouse or dry-yard earthmoving) | `785.6` (`derived`) | `167.85` (`derived`) | `320.0` (`derived`) | `0.5` (`derived`) | `11,417.293151` (`declared_assumption`) | `9,480.85`–`14,198.86` |
| `moon-subsurface` | `applicable` | Enclosed 4/4 indoor + packhouse (320 m2, 5 indoor crops; no screenhouse or dry-yard earthmoving) | `785.6` (`derived`) | `167.85` (`derived`) | `320.0` (`derived`) | `0.5` (`derived`) | `11,417.293151` (`declared_assumption`) | `9,480.85`–`14,198.86` |
| `orbital-station` | `limited_envelope` | Compact 1/4 indoor zone (`0.25x`, 60 m2, 5 indoor crops) | `196.4` (`declared_assumption`) | `41.9625` (`declared_assumption`) | `60.0` (`declared_assumption`) | `0.125` (`declared_assumption`) | `2,854.323288` (`declared_assumption`) | `2,370.21`–`3,549.72` |
| `satellite-platform` | `not_applicable` | Uncrewed/tended platform (0 zones; no farm deployed) | `0.0` (`declared_assumption`) | `0.0` (`declared_assumption`) | `0.0` (`declared_assumption`) | `0.0` (`declared_assumption`) | `0.0` (`declared_assumption`) | `0.0`–`0.0` |
| `sky-island` | `limited_envelope` | Compact 1/4 indoor zone (`0.25x`, 60 m2, 5 indoor crops) | `196.4` (`declared_assumption`) | `41.9625` (`declared_assumption`) | `60.0` (`declared_assumption`) | `0.125` (`declared_assumption`) | `2,854.323288` (`declared_assumption`) | `2,370.21`–`3,549.72` |

Notes on site-adaptation grounding:
- **`moon-subsurface` & `mars-subsurface`:** `785.6 kWh/day` equals the
  `784.6 kWh/day` enclosed indoor requested load from
  `config/florida-elevated-humid-storm.json` plus `1.0 kWh/day` mean
  `humanoid-concept` tote/rack handling charging (`3.0 kWh / 3 days` from
  `config/machinery-schedule-example.json`), omitting the `26.333333 kWh/day`
  of above-ground Florida dry-yard tracked/wheeled/human machinery tasks.
  Floor area (`320.0 m2`) is `240.0 m2` indoor grow-zone + `80.0 m2` packhouse
  (`controlled_area_m2` in `floridafarm.model.energy_balance`), omitting the
  `300.0 m2` above-ground outdoor citrus screenhouse. Partial gravity, vacuum
  or thin-CO2 thermal rejection, dust/perchlorate isolation, and pressure
  vessels are explicitly *not* modeled here.
- **`earth-underwater`, `orbital-station`, `sky-island`:** Compact hydroponics
  modules scale the enclosed indoor baseline (`785.6 kWh/day`, `167.85 L/day`,
  `240.0 m2` indoor grow zone, `0.5 h/day` robot tending, and 5 enclosed indoor
  crops) linearly by integer zone fractions (`2/4 = 0.5x` on
  `earth-underwater`, `1/4 = 0.25x` on `orbital-station` and `sky-island`),
  excluding separate packhouse and outdoor screenhouse footprints, and emit
  every scaled value strictly as `declared_assumption`.
- **`satellite-platform`:** Uncrewed/periodically tended platform hosts no
  farm module; active farm demands and caloric supply are declared as `0.0`
  (`declared_assumption`), while unmodeled ledgers stay `not_assessed` (`null`).

## Cross-zone services

- **`provides` `food_supply`** → `life-support` (`declared_assumption`)
- **`needs` `power_and_water_utilities`** → `life-support` (`derived`)
- **`needs` `robot_labor`** → `robotics-bay` (`derived`)
- **`needs` `aerial_inspection`** → `drone-ops` (`planned`)
- **`needs` `excavation_and_earthworks`** → `fabrication-yard` (`derived`)
- **`needs` `equipment_maintenance`** → `fabrication-yard` (`planned`)
- **`needs` `fabrication_bay_time`** → `fabrication-yard` (`planned` — hydroponic rack brackets, irrigation manifolds, and enclosure fittings)
- **`needs` `crop_trait_evidence`** → `gene-editing-evidence` (`evidence_only`)

## Open gates

- Owner review and approval pending for `settlement-002` 7-site farm profiles
  and opt-in caloric sensitivity placeholders.
- `BG-001..015` remain **UNRESOLVED** (`constructionAuthorized=false`,
  `physical_operation_authorized=false`).
- `sustainability` remains **`not_assessed`** across all 7 sites and fixtures.
- Integrated `deep-space-ship` remains **deferred** per
  `examples/settlement-002/scenario.json`.
- Above-ground Florida PV and rainwater harvest are never credited as utility
  supply on subsurface, underwater, orbital, or sky-island sites.
- Plant trait evidence linkage (`docs/plant-trait-evidence-linkage.md`) stays
  `evidence_only` with `substitutes_for_environmental_control: false`.

## Pinned SHA-256 digests

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/settlement-002/scenario.json` | 9129 | `6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea` |
| `examples/settlement-002/contribution.json` | 48515 | `7f71409d6db8920073b971e4c7e652752be8c549a8bb0a2af99762bd6bf13d08` |
| `examples/settlement-002/caloric-sensitivity.json` | 14944 | `d9a52673b0e6c414cd12bdbe8ce3c75112e85dd97e62d2587ad752e6bdb56160` |
| `examples/settlement-001/scenario.json` (unchanged) | 6432 | `7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00` |
| `examples/settlement-001/contribution.json` (unchanged) | 10908 | `d410f7d9ae16c4f06f499b00e09a5e3ea6a214766dcae6cf7287bd357be8208c` |
