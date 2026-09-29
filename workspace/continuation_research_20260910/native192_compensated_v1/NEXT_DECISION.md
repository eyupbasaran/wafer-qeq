# Next decision: does temporal reuse reduce the cost of accurate QEq?

10 September 2026. Prospective successor to this native arithmetic experiment.
This file starts no process and does not extend its one-compile/one-session
operation. The five pending samples in the separate six-snapshot study remain
pending, with their original identities and rules unchanged.

## Why this is the next useful test

The native standard-compensation implementation has an observed instrumented
cost of 113,574 cycles against 58,371 for ordinary arithmetic on the same small
matrix and transport. The accuracy benefit alone does not establish useful
QEq work reduction. The decisive question is whether a sequence solver reaches
acceptable charges with less total paid work than competent warm starts with
uniform accurate checkpoints. A further tiny SpMV variation cannot answer it.

## A small development sequence before a larger implementation

Proposed fixed source window: the existing R1 seed and stock-MD lineage, with
history frames 997--1000 and evaluation frames 1001--1016. This is a development
window from the same water3000 family, not an independent chemistry or a final
held-out result. It must be sealed, with source/export and resource limits,
before any new window or candidate outcomes are produced.

The existing state dump contains positions, charges and velocities at steps
0 and 1000. It does not contain the full thermostat state or the auxiliary s/t
history. A fresh integration initialized from that dump must not be described
as an exact continuation. Prepare a replay from the pinned initial inputs that
captures the full consecutive window, checks equality at the preserved
checkpoints, and retains the source's genuine history. Equality at the saved
checkpoints does not demonstrate an unobserved complete prefix. If exporter instrumentation changes
stock outcomes, stop source qualification before candidate comparisons.

Every exported operator needs its own geometry, coefficient, RHS and source
history checks. Capture auxiliary history before prediction and after update;
align H, chi, q and history to the same fix timestep. Do not copy the initial-frame edge set or numerical reference
into later frames. Added and removed cutoff edges belong in the difference
operator and its accounting.

## Comparisons and order

1. Qualify the fixed consecutive source window, including the four history
   frames. Record the actual stock prediction equations from pinned source.
2. At identical saved charges, compare the direct compensated gradient and
   anchored-increment gradient. Anchors must be computed with the proposed
   paid arithmetic; FP64 references are assessment tools, never free anchors.
   This first test can reject the numerical mechanism before any solver port.
3. Only if the matched-state test is promising, run the actual sequence arms:
   source-compatible history-predicted dual CG; warm-started projected solving
   with uniformly accurate checkpoints; and that same projected method with
   anchored increments. Each arm maintains its own computed history.

Before sealing, choose one common initialization condition: equally charged
per-arm history construction, or identical source-derived history supplied to
all arms as an explicitly conditional initial state. Do not give the dual
baseline free genuine history while charging the other arms for reconstructing
equivalent information. Later histories must remain arm-specific. A dual
baseline with source-compatible prediction, represented H32 and common
charge-quality stopping is not the unchanged stock H64 solver; label it so.

Freeze arithmetic, initialization, tolerances, refresh/restart rules, work caps
and source/output hashes before candidate trajectories. Preserve the current
true residual, maximum charge-error and scaled-neutrality criteria; do not tune
them after seeing this window. Check the represented returned charge vector,
not only a small internal increment or recursively updated residual.

## Account for the complete work

Count initial history construction, anchor initialization and refreshes,
operator differences, all matrix applications, scalar reductions, projections
and restart work. Report per-frame outcomes and the window total, including
failures. Saving one accurate refresh can be outweighed by an additional full
matrix application. Small coefficient changes usually still require storing,
reading and communicating values; numerical smallness is not sparse support.

The CPU screen reports correctness and operation counts, not Cerebras speedup.
The present tiny, instrumented timing ratio cannot calibrate a full3000-atom
solver. A surviving candidate still needs a complete native checkpoint and
solver, paid data layout/setup, peak-PE memory and accepted-solve cycle timing.

## Continue or stop

The phrases "promising" and "plausible" above are planning placeholders, not
executable acceptance gates. Before evaluating the new window, replace them
with a measurable matched-state error test and a fixed total-work comparison,
including how incomparable work categories will be handled. Do not choose
weights using the outcomes or price full3000 work using this tiny timing ratio.

Continue toward a native sequence implementation only if the incremental arm
passes every common quality gate and shows a plausible total-work advantage
over the uniform accurate projected control. Report the dual-CG comparator
separately; outperforming only a weak cold start is insufficient.

Stop this candidate direction if ordinary prediction already removes the
opportunity, anchor error leads to false acceptance, or difference/refresh work
eliminates the savings. Do not salvage it by relaxing accuracy or selecting a
friendlier frame. The increment identity alone is not a novelty claim.

A successful development window would justify further experiments. It would
not yet establish force accuracy, MD fidelity, cross-model generality, physical
hardware performance or a publication-ready contribution.
