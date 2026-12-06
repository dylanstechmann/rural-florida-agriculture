# Plant trait evidence linkage (link-only)

This page is a link-only cross-map from this repository's environmental-control
models to the separate `base-editing-evidence` repository's plant-stage trait
records. It imports no data and runs no analysis. No sequence, guide, dose,
protocol or construct is provided, reproduced or implied here, no agronomic
claim is made, and the linked records do not substitute for environmental
control: `substitutes_for_environmental_control: false`.

## What is referenced

- `base-editing-evidence` repository, `data/plant_addendum.json` (schema
  `baseevidence-plant-addendum/1`): an additive plant errata and
  domain-boundary record that lists three plant-stage cards without modifying
  the core catalog.
- The three plant-stage card IDs carried by that addendum:
  - `plant-cbe-2017` — base editing in crop plants, linked with a 2025 author
    correction tracked by identifier only.
  - `plant-cbe-offtargets-2019` — whole-genome off-target assessment in rice.
  - `rice-seedcoat-cbe-2021` — cytidine-deaminase base editing of grain-size
    and seed-coat-color loci in rice, indexed as a methods record.
- `base-editing-evidence` repository, `examples/coverage-audit/report.json`
  (schema `baseevidence-coverage-audit/1`): a descriptive catalog-coverage
  snapshot that includes the plant addendum binding and correction linkage.
- Companion general hub [`base-editing-hub`](https://github.com/dylanstechmann/base-editing-hub)
  (interactive reference: https://dylanstechmann.github.io/base-editing-hub/,
  guide: [`applications/crops-and-habitats.md`](https://github.com/dylanstechmann/base-editing-hub/blob/main/applications/crops-and-habitats.md)):
  carries the same link-only separation (`substitutes_for_environmental_control: false`)
  and general crop-editing reference summaries without importing or altering any
  `floridafarm` environmental-control model.

Citation identifiers (PMIDs and DOIs) for these cards live in the sibling
repository's addendum and receipts; this page deliberately repeats only the
card IDs and does not copy their text, register rows or data.

## Boundaries carried from the source records

- All three plant cards remain abstract-only indexed metadata in the source
  repository; this repository copies none of their text, bytes or register
  rows, and links to them by identifier only.
- No sequence-level content is provided here: no guide RNA, PAM design,
  protospacer, editing dose, transformation protocol or construct appears in
  this repository, and none is implied by this map.
- `substitutes_for_environmental_control: false`: sequence conversion in
  protoplasts or regenerated plants does not model or replace the irrigation,
  energy, water, outage-resilience or site-engineering arithmetic tracked in
  this repository.
- No agronomic or field-efficacy claim: reported conversion frequencies are
  not multi-generation field stability, yield, food-safety evidence or a
  recommendation for any crop or site.

## Relationship to this repository's models

The indoor interval simulation, storm-sequence and machinery dispatch fixtures
are environmental-control bookkeeping only. The plant-stage records above are
tracked as external evidence for a possible future trait layer; they are not
inputs to any model in `src/floridafarm/`, and nothing in this repository
adds, consumes or implies an agronomic claim.
