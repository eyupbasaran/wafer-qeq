# E1: bounded host reuse decision, preregistration v1

Authorization: user requested completion of the first four-hour phase only.
T0 = 2026-09-29 18:24:07 UTC; hard boundary = 22:24:07 UTC (01:24:07 Istanbul).
This is local host preparation and measurement, not a renewed remote/native window.
No VM action, physical WSE, purchase, resize, long native run or later phase is authorized here.

## Frozen question and population

On the already-used Water frames 997..1016, does fixed first-frame mutual-31 FSAI
retain an all-cost benefit over matched Jacobi when its construction is charged?
Fresh-per-frame FSAI distinguishes reuse from general preconditioning. Six arms:
jacobi-cold, jacobi-cubic, fixed-cold, fixed-cubic, fresh-cold, fresh-cubic.
Every arm processes the entire ordered 20-frame sequence. Each cubic arm owns its
own history; 997..1000 bootstrap, 1001..1016 evaluation. These are not independent
holdout data, independent chemistries, or closed-loop candidate-charge MD.

Three repetitions reset factor and history at frame997. Sequence orders are
[Jc,Jw,Fc,Fw,Rc,Rw], [Fc,Fw,Rc,Rw,Jc,Jw], [Rc,Rw,Jc,Jw,Fc,Fw].
No real-data warmup, tuning, parameter sweep, selected best repeat or drop of failures.
Synthetic tests precede the one campaign. All 360 intended endpoints are retained.

## Numerical contract

Use immutable qualified FP32 recurrence and FSAI operator via the existing one-call
constructor hook. Same geometric permutation and H32, ordinary CSR Krylov Hp,
Kahan checkpoint Hq, FP32 reductions, two-pass projections, period16, maxiter200,
initial paid checkpoint, online residual5e-7 and neutrality2^-24, actual H cap400.
Jacobi B/w is recomputed as FP32 reciprocal diagonal and must bit-match frozen input.
Factor construction uses the unchanged FP64 local Cholesky mutual-top31 rule,
original atom IDs for score ties, and casts once to FP32; transpose uses exact same
stored coefficients. Fixed G is constructed once PER arm PER repeat on frame997.
Fresh G uses the same rule on each frame; graph and values may change. No H shift.
First-frame factors must bit-match the prior frozen FP32 factor.

Cold q=0 each frame. Cubic history uses coefficients [1], [2,-1], [3,-3,1],
[4,-6,4,-1] on newest-to-oldest outputs with separately rounded FP32 multiply and
left-to-right adds. No history means zero. Keep at most four chronological outputs.
Only an online-returned candidate is provisionally committed; no reference enters
prediction, factors, stopping, or model selection. All sequences become terminal
and durable before the separate auditor opens any q-reference. A failed independent
endpoint taints all later history-dependent endpoints of that arm/repetition.
Online cap/breakdown stops that sequence; no substitute q and no blind retries.

Independent original-H32 gates: projected relative residual<=1e-6, max charge
error<=1e-6, scaled neutrality<=2^-24. Authenticated FP64 reference itself must
have residual and neutrality<=1e-11. G^T G algebra does not prove floating-point
operator symmetry/linearity or global H SPD.

## Bounds and measurement

One local candidate process, no child processes/network. Outer envelope1200s;
internal admission stops at1140s, leaving60s for terminal evidence. All candidate
work, including I/O, is inside that stricter20-minute campaign envelope. Per-process
sampled RSS cap2GiB; evidence cap4GiB; free-space floor4GiB. Audit outer960s/internal900s.
The supervisor is invoked with an active-child timeout1170s, plus at most15s owned
termination wait and15s wrapper/publication reserve, inside the1200s envelope.
The owned-process supervisor checks termination before recording closure and never
automatically relaunches. Any cap yields partial/UNRESOLVED, not reduced coverage.

Disjoint per-frame components: input_load, permutation, jacobi_inverse_setup,
factor_conversion, pattern, factor_build, operator_setup, history_predict,
solve, history_commit. Their sum is `method_seconds`, a **host instrumented model
cost**, not optimized CPU timing or native cycles. The separate solve-only sum is
not used as all-cost superiority. Input load includes integrity checks; loading
cost is charged for each arm. Factor reload=0 only because actual fixed coefficients
remain in this same process; operator/transpose/row-group/w setup is rebuilt and
charged every frame. This is not a device-resident reuse claim. Original fixture
generation/reference construction is common upstream and excluded.

Nested diagnostic times (Hkrylov/Hcheckpoint/factor/setup-w/precondition/reduction/
online) may overlap each other and are INCLUDED in operator_setup or solve; NEVER
add them again. History incoming-copy + predictor and outgoing-copy costs count.
Factor/trace serialization+hashing is separately charged as evidence_seconds;
JSON serialization, imports, guard sampling and other glue appear in orchestration
residual. All wall/CPU/runtime/library versions retained. Different instrumentation
and Python implementations prevent interpreting these as production CPU benchmarks.

Report total20, bootstrap4 and evaluation16 (evaluation excludes first-frame setup,
so cannot alone establish amortization). Show all three repetitions, min/median/max,
per-frame counts, all-cost cumulative differences and observed crossover only.
No two-H extrapolation, no native full-solve forecast, no CI from three repeats.
An observed stable benefit requires ALL paired total20 repeats faster, the slowest
candidate total below fastest baseline total, and median reduction>=10%; otherwise
host performance is inconclusive/unfavorable, even if H falls. This prospective
diagnostic gate is not the old<=12H gate and does not retroactively rescue it.

## Independent validation and decision

Verify source/input/factor/trace custody; all360 independent original-order endpoint
gates; history bindings and first passing online checkpoint; step/checkpoint/restart
counts and2P+2 factor accounting. Independently replay all factor/constrained actions
in repetition0. Repetitions1/2 require arraywise bit-equivalence to repetition0 AND
independent endpoint checks. Preserve explicit limits: no full PCG recurrence replay,
no all-H-product bitwise replay, no complete global SPD certificate.

GO here means only 'justify reviewing the next phase' if every endpoint is accepted
and observed reuse amortizes with stable benefit, or a specific measurable native
cost hypothesis remains. It does not authorize native launch. STOP/UNRESOLVED are
legitimate. Deliver protocol/freeze, all records, cost ledger, audit, decision and
publication gaps. Do not continue into phase4–6h without new user authorization.

Prior closure: fsai-fp32-review-v1 PASS (62H vs14H+24factor products), not a new run.
Prior first-frame construction made FSAI slower overall; reuse benefit is unmeasured
before this campaign. Existing full3000 native run and CHO gain remain untouched.
Prior-literature distinction remains the reviewed sources in pro_review_20260929_v1;
full-method novelty review is still incomplete, and FSAI/reuse alone is not novel.
