# CMPS compiler evaluation protocol draft

Date: 2026-07-25

Status: design-stage protocol. It is not preregistered until the instance
generator, method configurations, cohort manifest, and this file are sealed by
SHA-256 before aggregate results are inspected.

Authority: `ACCEPTANCE_PLAN_2026-07-25.md`.

## Decision this experiment must support

Determine whether joint tree, packing, and causal-epoch optimization is a real
algorithmic contribution or whether a strong decoupled pipeline is sufficient.
This experiment measures abstract CMPS epochs and certificate validity. It is
not a CSL, Fabric Simulator, or WSE-3 performance experiment.

## Cohorts

Use three nonoverlapping cohorts, split at the parent workload-group level.
Frames, induced subgraphs, seeds, and parameter variants from one parent group
must never cross cohorts.

1. `tiny-exact`: at least 50 chemistry-derived and 50 adversarial instances
   within the completed exact-solver domain. Every included result has an exact
   optimum or is retained as a labeled timeout, cap, or infeasible instance.
2. `medium-development`: larger instances used only to tune the scalable
   compiler and equal-budget controls. No claim comes from this cohort.
3. `held-out`: complete chemistry groups, adversarial generator seeds, and the
   largest feasible sizes concealed until algorithms and budgets are frozen.

Chemistry-derived tiny cases use hash-selected anchors and deterministic
induced neighborhoods from provenance-reviewed sparse traces. Selection cannot
depend on a compiler score. Multiple cases from one trajectory remain one
statistical group; they are not independent chemistry replicates.

The adversarial generator freezes a balanced grammar before results are read:
bridge contention, crossing fans, shared branches, opposing flows, receiver
bottlenecks, near-payload-capacity packing, critical-path packing traps,
dilation-versus-congestion tradeoffs, and placement traps. Every grammar emits
both easy controls and hard cases, and failed cases remain in the manifest.

## Compared methods

The mechanism-only comparison fixes placement. It evaluates:

- exact CMPS optimum, when completed;
- exact unicast with no shared multicast edge;
- XY and YX path unions followed by deterministic tree pruning;
- shortest-path-union multicast;
- unbatched fixed-tree simultaneous-multicast scheduling using congestion and
  dilation as the primary priorities;
- Zhuang-style broadcast selection, sender load balancing, and task ordering;
- a Sun-style fixed-tree batching control that generates precedence-safe
  candidate batches, prices them with a Lagrangian relaxation, repairs the
  contracted batch DAG, and then uses the same CMPS epoch scheduler;
- congestion-priced trees with packing and scheduling performed afterward;
- word-hop-minimizing trees with packing and scheduling performed afterward;
- no-packing and maximum-compatible-packing controls;
- schedule-after-pack with the strongest frozen batch-order heuristic; and
- the proposed joint compiler with critical-path-aware tree, packing, and
  epoch moves.

The later end-to-end comparison crosses row-major, geometry, Morton, Hilbert,
Santos-style square, and graph-partition placements with every legal
communication control. It reports the strongest baseline per instance and a
predeclared global baseline; it never compares only against row-major.

The Sun-style control is an adaptation, not a claim to reproduce its FPGA
execution model. Report both the faithful globally sequential staged cost and
the stronger CMPS-compatible adaptation that permits concurrent link-local
batches. Charge candidate generation, pricing, repair, and scheduling to the
same host-time budget as the proposed compiler. The comparison isolates what
CMPS gains from network-aware tree moves and link/PE resource coupling beyond
precedence-aware batch partitioning itself.

Ablations disable exactly one proposed component: critical-cut tree moves,
precedence-aware packing, epoch rescheduling, and large-neighborhood reopening.

## Budget and failure policy

All scalable methods receive the same core count, wall-clock limit, restart
count, and deterministic seed list per size class. Preprocessing shared by all
methods is timed once; method-specific preprocessing is charged to that method.
The exact oracle is an evaluator and is not subject to the heuristic budget.

Only training/development groups may choose parameters. A crash, invalid
certificate, memory overflow, or timeout is a failure, not a missing value. A
method that cannot return a verifier-accepted incumbent receives no epoch
score and is included in failure-rate and coverage denominators. Exact
timeouts retain incumbent, valid lower bound, gap, log, and stop reason but do
not enter exact-gap summaries as optima.

## Primary endpoints

For every completed exact case, let `E*` be the exact minimum causal epoch
count and `E_m` the independently verified result from method `m`.

- exact gap: `(E_m - E*) / E*`;
- paired epoch ratio to the strongest decoupled control;
- fraction of the decoupled optimality gap recovered by joint optimization;
- verifier pass rate, incumbent coverage, and failure rate; and
- compile wall time and peak host memory.

Report median, p95, maximum, and a parent-group bootstrap interval. Also report
the complete empirical distribution and every instance record; adjacent frames
are never treated as independent samples.

Mechanism endpoints are fixed-tree dilation, maximum directed-link load,
source injection, receiver acceptance, batch-DAG critical path, number of
packing-induced precedence edges, launched batches, packed words, and the
active lower-bound component. Total word-hops is diagnostic, not a primary
objective.

## Advance and kill thresholds

The scalable compiler advances only if all conditions hold on held-out exact
cases:

1. median exact gap is at most `10%` and p95 is at most `20%`;
2. all returned schedules and certificates independently verify;
3. joint optimization has a paired geometric-mean epoch ratio at most `0.95`
   to the strongest decoupled control on chemistry-derived cases and at most
   `0.90` on adversarial cases with nonzero room for improvement;
4. it recovers at least one third of the decoupled-to-optimal gap at the
   median among cases where that gap is nonzero; and
5. the result persists after removing the single most favorable adversarial
   grammar and is not explained solely by reduced word-hops.

If ties make a threshold undefined, report that the cohort supplies no
evidence of advantage; do not silently drop tied cases. Failure of items 3-5
triggers a redesign of the core algorithm before generic chemistry-scale CSL
development. Passing does not imply device speedup.

## Required checks before unblinding

- Exhaustive and independent MILP optima agree on every shared completed case.
- Every analytical lower bound is no greater than every exact optimum.
- Corpus generation is byte deterministic under at least two hash seeds.
- Canonical manifests include input, profile, method configuration, solver,
  verifier, schedule, log, and result digests.
- Deliberate mutations of a tree, lane, epoch, profile hash, and completion
  status are rejected.
- The baseline author and a separate reviewer sign off that no obviously
  stronger legal decoupled configuration is omitted.

## Evidence boundary

The sealed output supports statements about abstract CMPS optimality gaps and
the value of joint optimization under the v1 resource profile. Device legality
requires IR v2 plus compiler artifacts; simulator timing requires a separate
execution receipt; physical speedup requires WSE-3 measurements.
