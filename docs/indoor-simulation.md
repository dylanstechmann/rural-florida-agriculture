# Non-operational indoor interval simulation

`config/indoor-simulation.json`, `src/floridafarm/indoor.py` and
`src/floridafarm/indoor_report.py` are a separate synthetic software track.
They do not alter or replace the daily model in `model.py`, the original
`config/scenario.json`, or `docs/scenario-report.md`.

Every input is invented and unvalidated. The generic arid vertical-farm
location is not a selected site and contains no measured Iran site data.
This is deterministic interval bookkeeping, not an equipment controller,
engineering design, agronomic recommendation or performance claim.

## Run and regenerate

Python 3.10 or later, standard library only:

```bash
PYTHONPATH=src python3 -m floridafarm simulate-day \
  --config config/indoor-simulation.json \
  --json-out docs/indoor-simulation.json \
  --markdown-out docs/indoor-simulation-report.md
python3 -m unittest discover -s tests -v
```

Both generated files are pinned by `tests/test_indoor_report.py`. They have
no timestamps, random values, environment lookups or external data reads.
Regenerate both after changing the fixture; never hand-edit either output.

Add `--water-handoff-out farm-water.json` to the same command to exchange
the simulated day with Habitat Resource Sandbox. This writes the configured
agricultural reservoir capacity in liters and the SHA-256 of the emitted
JSON report. Supply both files to the habitat water-budget comparison.
The capacity matters when comparing a different makeup schedule because
overflow can discard water before a later interval needs it.

To prepare a fresh pair for Habitat Resource Sandbox's Earth, Moon and Mars
site comparison, generate the report and its handoff in the same invocation.

```sh
exchange_dir=$(mktemp -d)
PYTHONPATH=src python3 -B -m floridafarm simulate-day \
  --config config/indoor-simulation.json \
  --json-out "$exchange_dir/farm-day.json" \
  --markdown-out "$exchange_dir/farm-day.md" \
  --water-handoff-out "$exchange_dir/farm-water.json"
```

Pass the generated JSON files to `site_comparison.py` as `--farm-report`
and `--farm-handoff`. Preserve their bytes when copying them between project
containers. The handoff checks the JSON report's exact bytes, including
line endings. The replay treats this modeled day as a repeatable farm
withdrawal and recovery schedule. Habitat treatment supplies an alternative
makeup stream to that farm, while internal farm recovery keeps its original
schedule.

Use `--makeup-outage 510 630` to interrupt scheduled makeup from 08:30 until
10:30. The model prorates the configured hourly makeup rate by the minutes
available in each interval. Internal farm recovery follows its own schedule.
A window can cross midnight, and `--makeup-outage 0 1440` removes the whole
day's scheduled makeup. Use distinct output filenames for a scenario variant.
Its JSON and Markdown carry the interruption times and the handoff pins the
variant's JSON. A multi-day habitat replay repeats this farm day, including
its interruption, on every modeled day.

## Bounds, units and schedules

- `intervals.count` is an integer from 1 through 96 and must divide 1440, so
  every interval has an equal whole-minute duration. The fixture uses 24
  one-hour intervals. Per-interval arrays must have exactly that length.
- Minutes use the half-open convention `[start_minute, end_minute)`. Midnight
  is minute 1440 as an end boundary. A start later than its end wraps through
  midnight; equal start/end values are rejected as ambiguous. Use `[0, 1440)`
  for a full day.
- Schedule windows are split at midnight and unioned. Gaps and overlap regions
  are reported, and overlapping windows never multiply photoperiod or energy.
  Partial interval overlap is integrated in minutes.
- Power is kW; energy is kWh; active power is converted with `kW x h`.
  Lighting area is m2, PPFD is umol/m2/s, efficacy is umol/J, photoperiod is
  hours and DLI is mol/m2/day. Water is L. Battery charge is stored kWh.
- Numeric inputs must be finite JSON numbers, not booleans or numeric strings.
  Stocks, powers and rates cannot be negative. Battery efficiencies are in
  `(0, 1]`; charge bounds and list lengths are checked. Unknown keys are
  rejected instead of being silently interpreted.

## 96-interval quarter-hour fixture

`config/indoor-96.json` is a separate schema-v1 fixture that exercises the
upper interval bound. It uses 96 quarter-hour intervals over the same invented
day:

- Lighting profiles, timer and continuous-load powers, schedule windows,
  battery parameters and chemical inventory are reused unchanged from
  `config/indoor-simulation.json`.
- Each hourly solar power value is repeated across its four quarter-hour
  sub-intervals, and the three-hour grid outage becomes 12 consecutive
  quarter-hour intervals.
- Per-hour water recovery and makeup rates are unchanged; the simulator
  multiplies them by each interval's 0.25-hour duration.

These are invented conventions, not measured solar, load or water data.
Keeping power in kW and rates in L/h means per-interval energy and water are
one quarter of the hourly fixture while nominal daily totals are unchanged
before dispatch effects. Finer battery and shedding granularity can change the
dispatch result. `tests/test_indoor_96_intervals.py` checks the 1-96 interval
bound, the 96-interval boundaries and the exact-length interval series. The
fixture is not a new pinned artifact and does not alter the committed
24-interval JSON or Markdown.

## Lighting arithmetic

Each per-crop profile carries a `source_label`. In the fixture that label
explicitly says the profile is synthetic, not an agronomic target or measured
crop response.

```text
lighting power kW = area_m2 x PPFD_umol_m2_s / efficacy_umol_j / 1000
photoperiod h     = union of scheduled active minutes / 60
DLI mol/m2/day    = PPFD_umol_m2_s x photoperiod_h x 3600 / 1,000,000
requested kWh     = lighting power kW x photoperiod h
served-equivalent DLI mol/m2/day = scheduled DLI x (served lighting kWh / requested lighting kWh)
```

No target DLI, yield response or crop-health outcome is inferred. The two
profiles exist to exercise the arithmetic, source labels, overlap handling
and midnight boundaries.

## Loads, conservation and recovery

Lighting and timers contribute only during their unioned active minutes.
Continuous equipment contributes its kW for every interval. Each load is
labelled `critical` or `noncritical`.

Dispatch is deliberately simple and deterministic:

1. Available solar serves critical load first.
2. With grid available, solar then serves noncritical load, grid covers all
   remaining load, and no battery discharge is used.
3. With grid unavailable, conservation mode sheds all noncritical load.
   Solar and then the battery serve critical load; any remaining critical
   load is explicitly reported as shed. Surplus solar can charge the battery
   rather than serving shed noncritical load.
4. Remaining solar charges the battery up to its power and capacity limits.
   With grid available, bounded grid recovery charging can raise charge to
   the configured recovery target after solar charging.
5. Same-class shortfalls are allocated proportionally across loads in the
   JSON detail. No priority is presented as a real control policy.

For each interval, requested energy equals served plus shed energy;
source-to-load energy equals served energy; and solar availability equals
solar to loads plus solar to battery plus curtailment. Stored battery charge
uses input charge efficiency and output discharge efficiency, never drops
below the configured minimum, and never exceeds capacity. The fixture
intentionally retains 18 kWh of critical and 33 kWh of noncritical outage
shortfall even though the battery later reaches its recovery target.

## Independent water ledger

The interval water ledger is intentionally separate from the existing daily
crop-area water balance. It does not reuse its uptake equations, duplicate
that model, or claim to represent a coupled irrigation controller.

```text
available L = start stock + interval recovery + interval makeup
served withdrawal L = min(requested withdrawal, available)
end stock L = min(capacity, available - served withdrawal)
overflow L = available - served withdrawal - end stock
shortfall L = requested withdrawal - served withdrawal
```

Stock cannot become negative. Reserve is reported metadata, not a hidden
interlock, and ending below reserve is retained as an honest result.

## Complete-blackout regression and schema-v1 handoff

`tests/test_indoor_blackout.py` derives a blackout case in memory from the
committed fixture. It disables grid availability in all 24 intervals, sets all
solar inputs to zero, and sets initial battery charge to the existing 10 kWh
reserve floor. Every other input, including scenario version `2026-11-26` and
the independent agricultural water ledger, remains unchanged. The emitted
artifact remains `schema_version` 1; this regression does not revise the
interface or reinterpret the scientific assumptions.

The current fixture requests and sheds 643.2 kWh, serves 0 kWh, and finishes
with the battery at 10 kWh. It still records 480 L of requested and served
agricultural withdrawal, 315 L recovered and zero water shortfall. Those water
entries are explicit producer inputs and stock arithmetic, not evidence that
recovery can operate without power. Introducing power-coupled producer water
would require an explicit fixture and interface revision rather than a silent
change to this case.

The exact serialized producer SHA-256 pins are
`82981f9df5227450aa41d4b4620494564cc56c90f05fe6198d4ba0d3ffc78ba5`
for the ordinary artifact and
`3996c10f0ccb3944bee2e6c53bdf84c8cc544d7f3d47d45dda654692e79bf3bf`
for the blackout artifact. The producer regression also pins recovery after a
preceding shed-power interval at zero-based indices 3 through 23. The separate
habitat importer interprets those 21 observations as power/water-coupling
conflicts under its delayed, power-coupled consumer model. That consumer
classification is verified by the external comparison reproducer, not by
pretending the producer and consumer share a water model.

## Opt-in schema-v2 power-coupled recovery

`config/indoor-power-coupled-recovery.json` derives from the schema-v1 fixture
but has distinct scenario version/source labels identifying its recovery
coupling as an invented modeling assumption. Its optional water field is:

```json
"recovery_power_load": "continuous: pump skid (synthetic load)"
```

The value must be a nonempty string naming exactly one existing electrical
load in the simulator's emitted load namespace. Each timer needs a unique name
among timers, and each continuous load needs a unique name among continuous
loads. The report uses these names to associate each energy total with its
source and criticality. A timer and continuous load may share a plain name
because their report identifiers include the load kind.

Generate a separate artifact set with:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -B -m floridafarm simulate-day \
  --config config/indoor-power-coupled-recovery.json \
  --json-out farm-day-v2.json \
  --markdown-out farm-day-v2.md \
  --water-handoff-out farm-water-v2.json
```

For each interval, v2 computes `scheduled recovery x served_kwh /
requested_kwh` using that load's same-interval energy. Positive scheduled
recovery with zero requested energy is rejected instead of assigning a
fraction. The existing pump load already contributes to requested, served and
shed energy; no recovery energy is added. Withdrawal, stock, overflow,
shortfall and reserve recurrence are unchanged except that actual recovery
replaces scheduled recovery as the recovery input.

Only the opted-in report uses `schema_version: 2`, top-level
`water_power_coupling` metadata, and per-interval `water_recovery_coupling`
records with scheduled litres, requested/served kWh and service fraction. Its
handoff is `synthetic-farm-water-handoff/2` and adds `recovery_power_load` and
`coupling_model` (`same-interval-recovery-service-fraction/1`) to the exact
report SHA-256 and reservoir capacity. Without `recovery_power_load`, strict
schema-v1 validation, output bytes and `synthetic-farm-water-handoff/1` remain
unchanged.

**The current Habitat Resource Sandbox consumer accepts matching schema-v1
and schema-v2 report and handoff pairs.** It verifies the handoff's report
SHA-256 against the exact report bytes and rejects mixed report/handoff
schemas; the v2 path remains opt-in and synthetic. This remains synthetic
bookkeeping with no agronomic, sustainability or water-quality claim. Gating
recovery on one load's allocated service does not model every pump, treatment,
storage, control or other water-power dependency.

## Chemical/nutrient inventory metadata

Inventory records contain only a name, nonnegative stock and reserve amounts,
one explicit unit (`kg`, `g`, `L` or `mL`), provenance and a source label.
Stock minus reserve and reserve status are calculated per record. There are
no cross-unit totals or conversions. Negative amounts, unsupported/ambiguous
units, duplicate names and unknown fields such as dosing or mixing
instructions are rejected.

These records are not nutrient recipes, application rates, compatibility
instructions or crop-specific dosing recommendations. They do not model
consumption or claim that reserve status is sufficient for any operation.

## Rural Florida elevated humid/storm fixture and multi-task yard schedule

`config/florida-elevated-humid-storm.json` is an additive, explicitly synthetic
schema-v2 fixture for an above-ground elevated rural Florida protected-growing
campus (no below-grade rooms; 1.2 m raised-floor placeholder). All rainwater
makeup, recirculation/condensate recovery, critical dehumidification and
pump-skid loads, solar generation, and afternoon convective storm outage values
are invented software inputs—not measured site data, storm certification, or
agronomic guidance.

```sh
exchange_dir=$(mktemp -d)
PYTHONPATH=src python3 -B -m floridafarm simulate-day \
  --config config/florida-elevated-humid-storm.json \
  --json-out "$exchange_dir/fl-day.json" \
  --markdown-out "$exchange_dir/fl-day.md" \
  --water-handoff-out "$exchange_dir/fl-water.json"
```

In this synthetic 24-hour day, late-morning/midday solar produces 170.2 kWh of
curtailed surplus across 09:00–14:00 (after serving farm loads and filling the
battery), while a four-hour afternoon convective storm grid outage (15:00–19:00)
sheds 26.5 kWh of critical load and 48.4 kWh of noncritical load, reduces pump
service to 0.675 and 0.000 in hours 17–18, cuts 23.85 L of coupled water
recovery, and leaves 7.85 L of unmet withdrawal.

To rehearse multiple above-ground dry-yard equipment and humanoid tasks against
otherwise curtailed solar without double-counting surplus energy, run
`yard-schedule` with a pinned OCE component manifest and task list (such as
`config/yard-schedule-example.json`):

```sh
PYTHONPATH=src python3 -B -m floridafarm yard-schedule \
  --config config/florida-elevated-humid-storm.json \
  --equipment-manifest /path/to/component-manifest.json \
  --expect-equipment-sha256 <producer-sha256> \
  --tasks config/yard-schedule-example.json
```

`yard-schedule` evaluates tasks in listed order, deducts each credited kWh from
the remaining curtailed solar budget of its farm interval so overlapping tasks
cannot claim the same surplus twice, checks `zone` and `charger_id` overlaps as
scheduling conflicts, verifies the equipment manifest SHA-256 and any referenced
`component_id`, and emits `synthetic-farm-yard-schedule/1` with
`scope: "simulation_only"`, `below_grade_rooms: false`,
`physical_operation_authorized: false`, and `measured_field_performance: false`.
The existing single-task `yard-window` command remains unchanged.

## Consecutive-storm day sequence (`simulate-storm-days`)

`simulate-storm-days` repeats the bounded `simulate_day` simulation over a
sequence of consecutive synthetic storm days. The sequence document
(`config/storm-sequence-example.json`, schema
`synthetic-farm-storm-sequence-input/1`) lists per-day entries with an optional
`makeup_outage` window, optional full-length `grid_available_by_interval` and
`solar_power_kw_by_interval` overrides, and an optional `yard_tasks` list in the
yard-schedule task shape (task IDs unique across the sequence):

```sh
PYTHONPATH=src python3 -B -m floridafarm simulate-storm-days \
  --config config/florida-elevated-humid-storm.json \
  --sequence config/storm-sequence-example.json \
  --equipment-manifest /path/to/component-manifest.json \
  --expect-equipment-sha256 <producer-sha256> \
  --json-out /tmp/storm-days.json
```

Each day deep-copies the base scenario and injects the previous day's final
battery charge and water stock as `battery.initial_charge_kwh` and
`water.initial_stock_l`; the base config bytes and `simulate_day` defaults are
never modified. The day's own yard tasks are evaluated first with the
yard-schedule interval math, then unserved task kWh rolls into a FIFO backlog
re-attempted on later days from any remaining interval surplus. In the example
sequence the day-1 14:00-15:00 contrast task defers 6.0 kWh, and the day-2
extended outage (12:00-19:00) both sheds more noncritical load and re-credits
that backlog from its midday surplus; the three-hour evening makeup-water
interruption drops the carried water stock from 40 L to 12 L and raises
subsequent-day shortfalls. The receipt (`synthetic-farm-storm-sequence/1`)
records per-day carry state, energy/water summaries, yard tasks, and the
deferral ledger, and remains `scope: "simulation_only"` with
`physical_operation_authorized: false`, `agronomic_claim_allowed: false`, and
`measured_field_performance: false`.

A day whose sequence entry declares no yard-task record (the `yard_tasks` key
is absent or null) is reported with `yard_tasks_status: "missing"` instead of
silently reading as zero work, and its totals are flagged: `totals` gains
`yard_task_records_missing` (affected `day_index`/`label` entries) and
`yard_totals_complete: false`. The numeric totals still sum only days with
declared task records, so a missing day can never be mistaken for a measured
zero. An explicit empty `yard_tasks` list stays a declared zero with no
marker. The three-day example declares task records on every day, so its
receipt bytes and SHA-256
(`587c9cffaec1baf8a4bdc1f217e93bee49c5c05367055ec1f2c85a83e36bf4e5`) are
unchanged; `tests/test_storm_sequence.py` pins that digest by regenerating the
receipt with the byte-copied synthetic manifest in
`tests/fixtures/component-manifest.json`.

Add `--report-out FILE` to also write
`synthetic-farm-storm-sequence-report/1`, a synthetic served-versus-deferred
summary derived from the receipt. It keeps per-day battery/water carry,
backlog opening/recredited/closing figures, role-level `requested_kwh`,
`served_kwh`, `deferred_kwh` and `backlog_recredited_kwh` totals (served plus
deferred equals requested), explicit units, the 1440-minute day time basis,
the sequence and receipt input digests, and the missing-record markers. A
missing day keeps `roles: null` and `newly_deferred_kwh: null` in the report
and is listed under `totals.missing_task_record_days` with `complete: false`;
its backlog re-credit still flows to the origin role. All of this remains
bookkeeping: no task completion, equipment capability, physical operation or
agronomic result is established.

## Multi-day machinery dispatch (`machinery-schedule`)

`machinery-schedule` dispatches synthetic machinery tasks over consecutive
farm days against otherwise-curtailed solar, grouped by OCE role class and by
pinned asset identity. The schedule document
(`config/machinery-schedule-example.json`, schema
`synthetic-farm-machinery-schedule-input/1`) lists per-day entries with an
optional `makeup_outage` window, optional full-length
`grid_available_by_interval` / `solar_power_kw_by_interval` overrides, and a
required `machinery_tasks` list (an explicit empty list is a declared
zero-work day; task IDs are unique across the schedule):

```sh
PYTHONPATH=src python3 -B -m floridafarm machinery-schedule \
  --config config/florida-elevated-humid-storm.json \
  --schedule config/machinery-schedule-example.json \
  --equipment-manifest /path/to/component-manifest.json \
  --expect-equipment-sha256 <producer-sha256> \
  --json-out /tmp/machinery-dispatch.json
```

Each day is bounded to `MAX_TASKS_PER_DAY` (100) machinery tasks so the
pairwise conflict scan stays bounded; an over-cap day fails closed.
Role classes must use the OCE vocabulary (`human`, `wheeled-concept`,
`tracked-concept`, `humanoid-concept`). Each task may reference a
`component_id` from the pinned BUNKER-01 manifest and an optional
`work_package_id` (`BW-###`, the schedule's snake_case counterpart of the OCE
operating-handoff `workPackageId` identity). The work-package link is
fail-closed identity
only: a declared `BW-###` absent from the manifest's work-package rows rejects
the whole dispatch, mirroring the OCE operating-handoff linkage, and adds no
one-time construction energy. Tasks without a `component_id` group under
`unassigned` in the asset totals.

Like `simulate-storm-days`, each day deep-copies the base scenario and carries
the previous day's final battery charge and water stock forward, then
evaluates the day's machinery tasks in listed order against that day's
curtailed solar with per-interval budgets deducted after each task. Unserved
kWh rolls into a FIFO backlog re-attempted on later days. The receipt
(`synthetic-farm-machinery-dispatch/1`) keeps `scope: "simulation_only"`,
`physical_operation_authorized: false`, `agronomic_claim_allowed: false` and
`measured_field_performance: false`, and reports role-level and asset-level
`requested_kwh` / `served_kwh` / `deferred_kwh` / `backlog_recredited_kwh`
totals. Only otherwise-curtailed solar is credited: manifest
`electricEnergy_kWh` values are one-time construction allowances (null means
unknown) and `energy_separation.one_time_construction_energy_added_kwh` stays
`0.0`, so the recurring operating ledger never absorbs construction energy. In
the example schedule, day 1 serves all 17.0 kWh of its tasks, day 2's
high-draw excavator staging credits 41.2 of 50.0 kWh and defers 8.8 kWh into
the day-3 FIFO backlog, and day 3 re-credits that backlog in full; no
equipment capability, site suitability or agronomic result is established.

## Exact exclusions and unvalidated assumptions

- **NON-OPERATIONAL:** there is no actuator interface, device driver, network
  call, real-time clock, hardware discovery or control side effect. "Served"
  and "shed" are labels in arithmetic, not commands to equipment.
- No food-safety claim, storm-resilience certification, structural/electrical
  design, site suitability conclusion or real backup-autonomy claim.
- No crop-specific nutrient dosing/mixing recommendation, plant-health claim,
  measured yield, economic forecast or validated lighting setpoint.
- Plant base editing belongs, if addressed elsewhere, to a separate
  trait-evidence layer. It is not modeled here and is never a substitute for
  environmental control, energy, water or inventory accounting. The
  link-only cross-map to the sibling `base-editing-evidence` plant records is
  `docs/plant-trait-evidence-linkage.md`; it carries no sequence, guide, dose
  or agronomic content.
- Timer behavior, solar availability, grid outages, equipment powers,
  battery efficiency, water recovery/makeup and all reserves are invented
  software inputs. Real qualification would require separate measurements,
  engineering review and commissioning outside this repository increment.
