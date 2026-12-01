# Frontier versus established

**Date:** 2026-11-27

This boundary applies to the agent-run indoor interval fixture and its offline
software checks. "Established" below means reproducible **SOFTWARE** behavior
on the stated synthetic inputs, not measured farm performance or scientific
validation.

## Established SOFTWARE observations

The original pre-integration checkpoint passed **49/49 tests**. After the
fast-forward integration, the final reconciled tree at commit
`17689b1b75c397f6e11f1fead0c4efd4e9648fb4` passed **52/52 tests** before
that commit was pushed. Both counts are retained as software observations;
the increase reflects the reconciled incoming test suite.

The blackout regression derives its case from fixture version `2026-11-26`,
keeps producer artifact `schema_version` 1, disables grid and solar input, and
starts the battery at its 10 kWh minimum charge. Exact JSON serialization and
SHA-256 pins make unintended changes visible.

| Synthetic software check | Established observation |
| --- | --- |
| Complete-blackout electrical ledger | 643.2 kWh requested and shed; 0 kWh served. |
| Independent agricultural water ledger | 480 L requested and served withdrawal; 315 L recovered; zero water shortfall. |
| Producer sequence | Recovery follows shed power at zero-based interval indices 3 through 23. |
| External habitat import comparison | The read-only reproducer matched its archived comparison and reported 21 recovery-after-shed-power conflicts. |

These observations establish deterministic ledger arithmetic, regression
coverage, artifact identity and the consumer adapter's stated classification.
The habitat conflicts are comparisons between two software models, not observed
physical faults. The independent producer water schedule is not evidence that
water recovery actually operates without electrical power.

## Frontier, open or not established

- **Actual farm performance:** no selected site, operating farm, equipment
  measurements, commissioning data, production record or independently
  reviewed performance result establishes real performance.
- **Physical water/power coupling:** pump, treatment, recovery, storage and
  control dependencies remain unmeasured and unvalidated. The producer's
  separate water ledger must not be read as a physical coupling model.
- **Operational sustainability:** resource autonomy, reliability, resilience,
  maintenance, food closure, economics and long-term operation remain open.
- **Real-world and agronomic validation:** crop health, yield, quality,
  lighting response, water quality, nutrient outcomes and food safety are not
  established here. Synthetic ledger outputs are not agronomic evidence.

## Update when evidence changes

Revisit this document whenever the fixture, schema, dispatch or water
assumptions, source pins, tests, or external consumer comparison change, and
when reviewed measurements or validation evidence become available. Date each
update and record the applicable commit, fixture/schema versions, commands,
source provenance and reviewer status. Keep a changed software result separate
from a new physical or agronomic claim; new evidence must not be retroactively
inferred from these synthetic observations.

## Update — chain re-verification (2026-11-27, agent-run)

Re-ran `floridarm simulate-day` — typo-safe: `floridafarm simulate-day` — with
JSON, Markdown and water-handoff outputs: the producer report still hashes to
the recorded `82981f9df5227450aa41d4b4620494564cc56c90f05fe6198d4ba0d3ffc78ba5`.
The 52-test suite passed, and the habitat `farm_water.py` 30-day comparison
reproduced the recorded magnitudes exactly (6,300 L scheduled makeup fully
served; 4,650 L unmet without makeup from hour 42; 348 L reclaimed received
with 4,302 L unmet from hour 44; 354 L produced, 6 L pending, 59 kWh
treatment). No source change was needed; these remain synthetic bookkeeping
results only.

## Update — collision validation (2026-11-27, agent-run)

Applied the prepared path-collision continuation and ran
`PYTHONPATH=src python3 -B -m unittest discover -s tests -v`: **53/53 tests
passed**. A fresh local scratch `simulate-day` run generated JSON, Markdown and
water handoff without replacing committed artifacts. JSON and Markdown matched
the pinned files byte-for-byte. Producer JSON SHA-256 remained
`82981f9df5227450aa41d4b4620494564cc56c90f05fe6198d4ba0d3ffc78ba5`;
Markdown SHA-256 was
`a95851f641e136dda7fe61da6014e036e8f258c7dc9d4d78e88ddd0d932f99c3`, and
water-handoff SHA-256 was
`f2b3f72ea64d3858744acdb4a0a090c595e85525e6a08ff6e349aa6223608aea`.
The handoff pinned the same producer digest and the configured 1000.0 L
reservoir capacity.

The locally recomputed complete-blackout artifact retained SHA-256
`3996c10f0ccb3944bee2e6c53bdf84c8cc544d7f3d47d45dda654692e79bf3bf` and its
established totals: 643.2 kWh requested and shed, 0 kWh served, with 360.0 kWh
critical and 283.2 kWh noncritical shed. The independent water ledger retained
480.0 L requested and served withdrawal, 315.0 L recovered and zero shortfall.
No habitat consumer was run in this wave. These are software-only regression
observations and do not upgrade any engineering or agronomic claim.

## Update — opt-in producer schema v2 (2026-11-28, agent-run)

Added an invented, explicitly labelled same-interval recovery/load service
fraction in a separate fixture. Focused coupling, CLI and historical blackout
checks passed **17/17**; full discovery passed **63/63** with
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -B`. Fresh v1 generation
stayed byte-identical to the committed JSON and Markdown, with producer and
blackout SHA-256 pins unchanged. Two fresh v2 generations were byte-identical;
JSON SHA-256 was
`8dacc6cab27189ecfac324c34d0cb638706b1752c35ca7e87acae60eff168685`,
Markdown SHA-256 was
`fe1004e7be8cdb398d504b4a30f9c2f7872140e20adb05a689fd891d75f24517`,
and handoff SHA-256 was
`cef23782e8d8de52ccba512461f8f303c11bfe676fe4eb0068c6881a4b26ad32`.

These are deterministic software checks only. No habitat consumer was edited
or run in this producer increment. The current habitat consumer tree accepts
matching v1/v2 report and handoff pairs with exact-byte report SHA-256
verification and rejects mixed schemas. The single-load recovery gate
establishes no agronomic, sustainability or water-quality outcome and does not
represent all water-power dependencies.

## Update — storm missing-record markers and served-versus-deferred report (2026-11-30, agent-run)

The storm-sequence producer now marks a day whose sequence entry declares no
yard-task record as `yard_tasks_status: "missing"` and flags its totals
(`yard_task_records_missing`, `yard_totals_complete: false`) instead of
letting the absence read as zero served or deferred work; an explicit empty
task list remains a declared zero. A new opt-in `--report-out` summary
(`synthetic-farm-storm-sequence-report/1`) keeps per-day battery/water carry,
role-level served-versus-deferred kWh totals, units, time basis and input
provenance across consecutive days, with missing days kept null and listed.

The three-day example receipt regenerated byte-identically (SHA-256
`587c9cffaec1baf8a4bdc1f217e93bee49c5c05367055ec1f2c85a83e36bf4e5`, matching
the archived independent audit evidence), and the full suite passed **102/102
tests** with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -B`. These are
synthetic software checks only: the missing-record markers establish
bookkeeping provenance, not task completion, equipment capability, physical
operation or any agronomic result. The earlier standalone prototype audit
(`portfolio-coordination-2026-11-30/storm_receipt_audit.py`, which predates
these markers) passes such receipts without enforcing the missing distinction,
whereas `humanoid-robotics audit-storm-receipt` enforces the receipt markers
fail-closed; the receipt and report markers remain the producer's authoritative
signal.
