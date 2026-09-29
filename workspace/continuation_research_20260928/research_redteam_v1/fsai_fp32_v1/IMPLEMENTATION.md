# FP32 pair readiness: source preparation only

Real-water execution is HELD for root source/test review. No20-frame experiment,
native work or network operation is part of this preparation.

Prospective policy: `../fsai_screen_v1/NEXT_FP32_PLAN.md`. This implementation
uses the original qualified `core.py` byte-for-byte, with no recurrence edit.
`ops.run_with_operator` temporarily supplies exactly one preconstructed operator
through the existing constructor call and passes its actual w to the original
function. A finally block restores the constructor. Synthetic tests compare
direct and hooked Jacobi states, counts and every saved array bit-for-bit.

`FSAIOps` inherits the existing matrix/scalar/vector primitives. Its parent
constructor validates the frozen original B/w and constructs the common Kahan
row model. It does not compute a Jacobi inverse or w. The subclass then changes
only the inverse and w: exact stored G32, exact transpose coefficients, separated
FP32 serial CSR operations, and w computed by the same two factor products.
Their counts exist before iterate starts, so startup is included in totals.
Existing denominator, checkpoint, restart, cap and FP32 endpoint logic is intact.

The constructor hook is single-thread/nonreentrant. It makes no claim that the
new inverse is bitwise linear or symmetric under rounded arithmetic; observed
rho/curvature guards and independent endpoint quality remain required. An exact
real G^T G argument is not a global SPD certificate for H or native convergence.

Synthetic regression covers fixed row rounding, exact transpose, negative w
components with positive d, constrained action,2P+2, Jacobi bitwise equivalence,
failed PERIOD16 checkpoint/restart and cap, FSAI restart counts, and an accepted
small solve. These tests never load the water fixture, frozen factor or reference.

The single future candidate command is intended to use `local_once.py` with
180seconds outer /150seconds internal, a fresh `capture-v1`, explicit
`--execute-water`, and the exact FREEZE.json SHA256. Its output is exclusively
fresh `evidence-v1`. Both candidate endpoints are saved before original-order
posthoc reference access. No success is assumed; capped/breakdown candidates and
the earlier FP64 failed21H gate remain evidence.

The >=50% H reduction and accepted<=12TOTAL-H gates are necessary host follow-on
conditions, not native admission. Every FSAI product, required checkpoint and
restart is charged. The earlier0.5486second pattern/factor setup is reported as
already paid, not erased by loading the frozen factor. No native memory/time or
amortization claim is made.
