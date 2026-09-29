# Physical WSE-3 validation preregistration draft

Status: **DRAFT — not frozen and not a preregistration**

This file must remain a draft until every item marked `TBD` is resolved. It
must then be reviewed, hashed, renamed
`HARDWARE_VALIDATION_PREREGISTRATION_V1.md`, and frozen before any retained
hardware timing is inspected.

## Question

Does the final graph-selective WaferQEq solver reduce complete QEq solve time
relative to the strongest WSE collective baseline on physical WSE-3, and does
the frozen schedule-aware model predict the ordering and magnitude of those
results?

## Target and environment

- Physical system/site: `TBD`
- WSE generation and usable fabric dimensions: `TBD`
- SDK release and container/image digest: `TBD`
- Firmware/runtime versions: `TBD`
- Host and fabric clock semantics: `TBD`
- Queue/exclusivity policy: `TBD`
- Available power/energy counters and sampling semantics: `TBD`
- Allocation identifier and permitted publication scope: `TBD`

## Frozen scientific inputs

The retained cohort will include at least three provenance-reviewed chemistry
families and at least two trajectory regimes. Candidate families are:

- CHO hydrocarbon/combustion;
- aqueous or oxide chemistry; and
- an energetic molecular system such as RDX.

Candidate hardware sizes are approximately 1K, 4K, 16K, 64K, and 256K atoms.
Exact atom counts, frame IDs, force-field sources, redistribution permissions,
payload hashes, and system construction procedures are `TBD`.

Synthetic or byte-replicated payloads may be used for calibration
microbenchmarks but not as primary chemistry scaling evidence. Interacting
periodic supercells are eligible only when neighbor lists, coefficients, and
reference solutions are recomputed for the resulting physical system.

## Arms

Provisional arms:

- `C`: strongest SDK/global-collective WaferQEq baseline;
- `P`: best exact planar implementation;
- `G`: graph-selective sparse dual-RHS exchange;
- `A`: frozen model-selected hybrid.

Exact source hashes, compile parameters, mapping policies, route construction,
preconditioner, tolerance, replacement interval, iteration cap, and predictor
policy are `TBD`. Arm `A` must use a selector frozen using calibration data
that exclude all retained cases.

## Qualification barrier

Before retained timing:

1. all target cases compile and pass resource/memory audits;
2. timer-free executions pass host/device shape, status, ordered-SpMV, fresh
   residual, neutrality, KKT, energy, and observable checks;
3. all compared arms use the same scientific input bits and stopping policy;
4. timer APIs are validated against documented hardware semantics;
5. one non-retained calibration cohort fixes warmup count, repetition count,
   pairing window, and counterbalancing rule; and
6. the final source tree, datasets, binaries, contract, and schedule are
   hashed.

Any arm/case that fails qualification aborts that preregistered cohort. A
repaired campaign receives a new root and repeats the complete schedule.

## Independent unit and schedule

The independent hardware unit is a fresh loaded-program session or documented
equivalent, not an inner PCG iteration, gather event, PE, rectangle, or frame.

Provisional retained count is 30 sessions per arm/case. The minimum acceptable
count is 20 only if allocation constraints are documented and the change is
frozen before retained timing. Arms will be counterbalanced within short
blocks; the exact order and seed are `TBD`.

Warmups, failed-session handling, queue interruptions, thermal excursions, and
reruns are `TBD`. No result-based outlier removal is permitted.

## Endpoints

Primary hardware performance endpoint:

```text
geometric mean over preregistered larger workload/size pairs of
median_session(time_C / time_A)
```

Minimum flagship support rule:

```text
geometric-mean speedup >= 1.25
and A is faster than C on at least 80% of retained larger pairs
and every correctness guardrail passes
```

Target result: at least 1.5x geometric-mean speedup.

Primary model endpoints:

```text
median absolute percentage error <= 15%
Spearman rank correlation >= 0.90
```

Hardware cycle count, loaded-kernel wall time, total application wall time, and
energy/power are distinct endpoints. A claim for one cannot be substituted by
another.

## Correctness guardrails

Thresholds will be frozen per precision and solver tolerance using independent
FP64 KKT and source-software references. Required guardrails include:

- no nonfinite value or invalid solver status;
- both right-hand sides meet fresh-residual criteria;
- total-charge conservation;
- scaled KKT backward error;
- charge-vector agreement with the appropriate rounded reference;
- electrostatic energy and selected observable agreement; and
- matching input, binary, route, and schedule provenance.

## Simulator-to-hardware fidelity

For semantically matched cases, report:

- arm-order sign concordance;
- rank correlation;
- per-arm and per-case relative error where timer semantics are comparable;
- crossover-location agreement; and
- any target-specific deviation.

The simulator will not be calibrated after retained hardware results are
inspected. A revised model is a separate, clearly labeled post hoc analysis or
new preregistered campaign.

## Stop and pivot

- If graph-selective exchange does not beat `C` by at least 10% in hardware
  microkernel qualification after two focused implementation rounds, stop the
  speedup thesis.
- If complete-solver speedup is below 1.25x, do not claim a flagship
  acceleration result.
- A model-centered paper remains eligible only if held-out simulator and
  hardware error gates pass and the insight generalizes across graph/mapping
  families.
- Without physical WSE-3 evidence, no hardware-performance claim is eligible.

## Artifact sealing

The final archive must contain the preregistration, contract, schedule, source
and dataset hashes, compile receipts, resource reports, binaries where
redistributable, qualification evidence, every retained record, analysis
source, result JSON, verification JSON, and a complete SHA-256 manifest.
