# Next fixed FP32 falsifier: proposal only, no execution

28 September2026. This proposes ONE cold frame997 two-arm host operation, not a
20-frame campaign or native launch. The completed FP64 screen remains a failed
<=12TOTAL-H admission: its21H and22factor products are preserved unchanged.

## Fixed candidate and matched control

Load only the frozen `evidence-v1/factors.npz` (SHA256
be0b1a6060a02be0d4116ddf27e786997d0ab65cbb0ffdc356c0288836afc1c0).
Use its exact stored FP32 G coefficients and CSR indices. Construct G^T by exact
coefficient/index transpose, with no recomputation, additional cast, dropping,
fill, reordered pattern, diagonal shift or retuning. Use the same geometric
permutation and exact represented H32/chi32 as the completed screen.

Compare cold q=0 with (a) the frozen original FP32 Jacobi B, permuted bit-for-bit,
and (b) this one frozen G32^T G32 preconditioner. Use the SAME FP32 recurrence,
H product policies, scalar reductions and checkpoint policy in both arms.
The original core's B=w positivity assertion is Jacobi-specific; preserve it
for Jacobi, replace it for FSAI with factor finiteness, positive G diagonal,
finite w and positive finite d. Do not require each component of w to be positive.

Apply G and G^T with one declared ordinary FP32 row routine: ascending geometric
column order, separately rounded coefficient multiplication followed by a
left-to-right FP32 sum starting at +0. No fused multiply-add or compensator.
There is no choice between serial/pairwise/Kahan after seeing results.
Actually compute w=G^T(G1) with this SAME routine; never upload/cast FP64 w.
Compute y=G^T(Gr), z=y−w*(sum32(y)/d), d=sum32(w), all FP32 operations in the
current core's separated arithmetic order. Use fixed w throughout the solve.

## Preserve the existing FP32 numerical contract

Use the semantics of
`continuation_research_20260911/linear_q_v1/candidate/core.py`
(SHA2560da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a),
changing only the preconditioner operator hook and its charged startup.
Keep its two-pass projections where specified, numerator/denominator operations,
curvature/rho guards, norm calculation and beta/restart transitions.

Hp is ordinary FP32 CSR; Hq at checkpoints uses its full-row FP32 Kahan operator,
in the now-shared geometric row order. Keep every initial checkpoint, PERIOD16,
recursive-residual candidate and cap checkpoint. At a failed explicit checkpoint,
replace the residual with the computed fresh residual and restart as in that
core. No every-iteration true residual in this NEW policy; no deletion of any
required or measured checkpoint. Online eta<=5e-7 and scaled neutrality<=2^-24;
posthoc original-order eta/max-charge-error<=1e-6 and neutrality<=2^-24.

Cap each arm at200updates/400totalH and the complete operation at150internal /
180outer seconds with pinned single-thread libraries. Withhold reference values
until both terminal states/traces are saved. Before water execution test the
operator hook, exact transpose coefficients, per-row rounding, w construction,
charge constraint and unchanged restart/cap behavior on small synthetic cases.
Independent source review and source/input hashes precede the one operation.

## Decision and costs

Record every Hp and Hq, completed update, checkpoint, restart, preconditioner
action P, factor product2P+2, scalar reduction and factor coefficient operation.
P includes restart actions. Preserve preconditioner intermediates (Gr, y, w),
full recurrence/checkpoint trace and independent endpoint audit. Report the
already-paid0.5486s factor/pattern construction separately; do not turn reloading
a saved factor into free setup. Also account conversion, factor upload/storage,
the two w-setup products and any host/native setup needed later.

The new policy's prospective necessary feasibility gate is accepted<=12TOTAL-H,
with all actually required checkpoints included. Also require >=50% fewer H than
the MATCHED FP32 Jacobi arm to justify any follow-on cost study. These conditions
are insufficient for native admission: factor communication and linked memory
must fit the remaining budget, and the strongest selective-accuracy SDK remains
the final timing baseline. This screen supplies no native cycle speedup.

Under a deliberately cautious reused-dense-exchange scenario, two extra factor
distributions cost roughly370,952root cycles per preconditioner action before
factor math. Use this as a cost sensitivity, never as measured factor latency.
If the operator/rounding check fails or the paid-count advantage disappears,
stop this fixed candidate; do not sweep precision/order/fill to rescue it.

## Difference from native and the future sequence baseline

This is a host arithmetic model. SciPy's ordinary CSR accumulation, NumPy FP32
global sums and serial full-row Kahan Hq differ from SDK partitioned SpMV,
parallel Neumaier, router reductions, potential FMA and physical dataflow.
Geometric order also differs from the earlier original-order cubic experiment.
Passing cannot predict native acceptance; failing cannot prove all FSAI variants
impossible. No global SPD proof is inferred from positive observed curvatures.

Only after a strong pass may a SEPARATELY authorized fixed-G reuse experiment
cover the20real chronological frames997--1016. Build G only from997 and freeze
it; no future matrices inform setup. Compare FSAI and Jacobi under the SAME
own-history cubic charge prediction, with both arms paying their own four-frame
bootstrap and all setup/checkpoints. The completed cubic Jacobi result (566evalH,
760totalH in original order) is a strong contextual baseline, not a matched
geometric-order denominator. No20-frame solve is authorized by this plan.

Novelty remains unresolved. FSAI, QEq approximate-inverse preconditioning and
architecture-aware sparse factors are established. A useful eventual question
is whether factor reuse and strictly bounded mesh/PE costs reduce accepted full
QEq work against the best implementation on real trajectories and more than one
size/system. This one screen does not answer that question.
