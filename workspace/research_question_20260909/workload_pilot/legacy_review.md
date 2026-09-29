# CMPS / Experiment 017: research-direction review

9 September 2026. Read-only review; no sealed campaign executed. This is a
critical reading of the existing formal model, red-team audit, acceptance
scorecard, historical paper contract, strict-pair theorem, and source
checkpoints, not an independent proof verification or fresh literature survey.

**Verdict:** CMPS has a more specific candidate novelty than “QEq on Cerebras”
or ordinary warm starts/halo exchange. It is not currently the more feasible
route to a strong simulator-only paper. Preserve the formal work; do not resume
the entire flagship roadmap because it already consumed effort.

## What is substantive

The model exposes a genuine dependency: cross-value packing can merge causal
chains, and coordinated route changes can enable shared batches that unilateral
descent misses. Independent feasibility replay, tiny exact oracles, and
lower-bound-matching witnesses are useful assets. The fixed-tree M4 repacking
witness reduces 20 abstract epochs to the dilation bound of 19. These are
specific model results, not merely implementation cleanup.

## Why this is not yet a strong systems result

The NP-hardness proof reduces one-link heterogeneous bin packing from
3-PARTITION. It validates the formulation's complexity, but carries limited
new insight for QEq's equal, tiny payloads. The unbounded separation attacks a
batch-count-first grouping that ignores readiness; it does not beat competent
precedence-aware batching. The existing red-team audit explicitly identifies
precedence-constrained batching, fixed-tree multicast scheduling, sparse NoC
traffic compilation, and collective synthesis as prior art.

More importantly, the Experiment 017 strict-pair theorem **ties epochs and
maximum directed-link batches across the relevant capacity-2p states**. Its
advantage is lower total launched batches, a secondary lexicographic objective.
Concurrent links mean this is not automatically shorter execution. This is
exactly the objective-to-cycles gap our current profiling warns against.

Strict epoch barriers, monotone transit residency, and abstract resource names
also need justification against an efficient executable backend. A slow
barrier-heavy implementation cannot establish superiority over native streams.
Adding every real router, queue, buffer, task and descriptor restriction while
maintaining a useful cost model is substantial compiler work.

## Why it remained dormant

The records show rejected early corpus designs, source/provenance closure work,
and prospective rather than completed causal outcomes. Later source baselines
resolved some earlier custody defects; old “no Git identity” entries must not
be presented as current blockers. The scientific gaps remain: generic
executable transduction, real-workload occurrence, strong equal-budget controls,
and end-to-end benefit. The flagship scorecard additionally requires physical
hardware, now unavailable. These gaps exceed a routine unfinished experiment.

## Recommended role

Use CMPS as a narrowly bounded alternative, not the default commitment. Its
decisive test would compare a competent precedence-aware fixed-tree scheduler
against coordinated packing/routing on actual larger traffic, followed by one
executable simulator mechanism check with matched placement/resources. Stop if
batch savings leave cycles unchanged or occur only in planted motifs.

A convergence/locality question has lower implementation risk and now a real
water3000 feasibility input, but weaker novelty until it demonstrates a new
tradeoff or method. Ordinary Chebyshev likewise needs more than reduction
elimination. Simulator-only access can support either a scoped algorithm/model
paper; it does not make CMPS's existing flagship ambitions achievable as written.
