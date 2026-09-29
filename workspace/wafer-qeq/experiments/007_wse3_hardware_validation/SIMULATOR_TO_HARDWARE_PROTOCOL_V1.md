# Simulator-to-hardware protocol v1

## Purpose

This protocol defines what must remain equivalent when a Fabric Simulator
experiment is ported to physical WSE-3 and what may change for documented
target compatibility. It does not claim simulator/hardware equivalence before
measurement.

## Simulator evidence anchor

The initial anchor is the sealed Gate E-A archive:

```text
evidence/gate-e/campaign-v4/
  m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz
SHA-256:
  d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f
```

Later graph-selective simulator evidence must be bound through a new sealed
archive before its hardware port begins.

## Equivalence axes

The following must match bit-for-bit or by exact semantic identity:

- chemistry dataset, frame, atom ordering, total charge, and source hashes;
- sparse operator and coefficient-construction policy;
- two right-hand sides and initial auxiliary vectors;
- precision, solver tolerance, iteration cap, replacement policy, and
  preconditioner;
- arm semantics and stopping/convergence definitions;
- atom-to-PE mapping and route-selection inputs for a matched case;
- included/excluded timed operations; and
- correctness and failure policy.

## Permitted target-specific differences

Only documented portability changes are allowed:

- SDK or firmware syntax changes;
- fabric dimensions, offsets, or reserved tiles required by the site;
- runtime launch and data-movement API changes;
- timer/reference-clock API changes;
- queue, allocation, or executable-packaging requirements; and
- resource-safe implementation changes that preserve arm semantics.

Each difference requires a deviation record containing rationale, affected
files, before/after hashes, semantic-equivalence test, and approval date.
Performance tuning that changes an arm's algorithm creates a new arm and
requires a new simulator baseline.

## Portability gates

### P0: environment capture

Record system/site, SDK, firmware, clocks, fabric availability, host, queue
policy, power-counter semantics, and all relevant environment identifiers.

### P1: compile and resource

Compile every target case. Record exact argv, compiler output, memory and router
resources, binary/tree hashes, warnings, and fabric placement. No timing is
eligible at this gate.

### P2: timer-free numerical qualification

Run every compared arm without enabling or copying timing symbols. Require
matching scientific inputs, successful statuses, ordered-f32 sparse-product
reconstruction, fresh residuals, charge conservation, KKT checks, and
observable gates.

### P3: non-retained calibration

Use cases explicitly excluded from retained inference to determine documented
warmup behavior, session duration, timer conversion, pairing window, and
feasible repetition count. Freeze those choices before P4.

### P4: retained hardware cohort

Run only the frozen binaries and counterbalanced schedule. Every session
receives a unique ID and immutable record. A source, binary, environment, or
schedule mismatch invalidates the complete affected cohort.

### P5: sealing and independent regeneration

Generate the result in one process and independently regenerate it in a fresh
process. Require byte equality, build a complete SHA-256 manifest, and retain
the original records plus any validator correction separately.

## Timing domains

Keep these domains separate:

1. device cycle-counter interval around the defined kernel region;
2. loaded-kernel wall time including documented runtime overhead;
3. end-to-end host/application time;
4. energy integrated over a documented interval; and
5. sampled power.

The paper must identify the domain in every figure, table, and speedup.
Simulator host wall time is never a WSE runtime endpoint.

## Fidelity tests

On matched cases:

- report sign concordance for every pairwise arm contrast;
- compute rank correlation over arm/case medians;
- compute relative error only for endpoints with equivalent timer semantics;
- compare observed and predicted crossovers;
- report simulator-only and hardware-only effects; and
- disclose every target deviation.

Provisional flagship gates are median model error at most 15% and rank
correlation at least 0.90. They must be frozen in the final hardware
preregistration.

## Statistical policy

Fabric Simulator repetitions establish deterministic provenance; they are not
physical samples. Hardware inference uses fresh sessions or a documented
independent equivalent. Inner events, PEs, atoms, frames, or rectangles must
not be substituted for sessions.

Report all retained sessions, median and distributional summaries, and a
confidence interval method frozen before retained timing. No result-based
outlier removal is allowed. Environmental invalidation rules must be objective
and applied without inspecting performance direction.

## No post-hardware calibration

Model parameters, feature definitions, and selector thresholds are frozen
before retained hardware results. A model changed after hardware inspection
is post hoc and must be evaluated on a new held-out campaign before it can
support a confirmatory claim.
