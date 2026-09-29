# Three additional complete CHO105 frames

Freeze frames **1, 7 and 15**, in that order, and all three cold policies per
frame before any reference factorization or solver execution: strict P2,
residual-update constrained CG, and reliable two-auxiliary-RHS QEq. These are
development frames from the already used 16-frame trajectory, not held-out
chemistry or a scaling study. No source converged charge or S/T vectors enter
the solver inputs.

The frame loader changes only frame selectors in the authenticated frame-0
loader. It reconstructs each complete symmetric Hessian from its own exported
edges and diagonal, verifies exact equality to the stored original H64, then
casts to H32. The atom order remains the original identity ordering. Every
frame receives its own NNZ count and three-row capacity; frame-0 constants are
not reused. B and w remain the rounded reciprocal H32 diagonal.

All arithmetic policies, 7-by-5/L3 SUM association, strict online 5e-7 gate,
offline 1e-6 residual and charge gates, and 2^-24 scaled-neutrality gate stay
unchanged. Projected arms keep period16 and 200 updates; auxiliary retains
400 updates per RHS, eight refinement rounds, source-PCG 1e-6 and correction
rho fraction .01. The optimized cold H(0) and unused terminal-beta elisions
remain exactly those qualified for frame0. The sequential auxiliary work
ledger is not presented as the strongest possible batched native latency.

`prepare.py` materializes inputs and freezes all nine case IDs, every source
hash and a separate reference-only contract. It executes no numerical solve.
Only after review, `reference_prepare.py --plan-sha256 SHA` performs six
reference preparations (represented/source for each frame), retaining all
vectors, twelve sparse factorizations, twelve solve calls and eighteen RHS
solutions. Auxiliary and KKT cross-checks use separate formulations with the
same SuperLU backend. Original H64 is never downcast for its own reference.
The solver runner never reads this reference contract or its outputs.

Each explicit `run_case.py --plan-sha256 SHA --case-id ID` gets one 120-second
outer limit and 110-second cooperative limit, no retry, exclusive output and
all raw events/vectors. The watchdog directory is `capture-ID-v1`; reference
preparation uses `reference-capture-v1`. All failures, caps and nonacceptances
remain in the denominator of nine. There is no warm start or best-iterate
selection. Late errors reset status to failure.

The saved auditor performs no factorization or new trajectory. It revalidates
all six saved references and frame/input joins. Projected cases reuse the
independent checkpoint arithmetic and complete source-work ledger conditional
on saved H products; they do not claim full recurrence replay. Auxiliary cases
replay every saved H product and event arithmetic with independent FP32
primitives. Acceptance always uses represented H32/chi32; source-H64 metrics
are a separate sensitivity report and cannot redefine prior acceptances.
There is no native correctness, runtime or performance claim here.
