# Interpreting the ordered Kahan-Hq gate

Prepared from existing local JSON/source evidence before inspecting this gate's device outcomes. This note performs no H product, solver, network or device operation and proposes no additional remote run.

## First decide what passed

Timing is interpretable only after independent input/prefix/output/packet replay, reset/repeat checks, process disposition and the separate static-image/resource audit pass. A protocol-only PASS is not numerical qualification. A timeout or failed prefix is not evidence that canonical Kahan is intrinsically slow or inaccurate.

A successful gate establishes the exact canonical-row FP32 Hq recurrence for three fixed vectors on one source-derived192-by-192 principal matrix. Report all six root intervals, with the two observations for each input retained. They are same-session repeat checks, not independent performance trials. There is no full checkpoint, stopping decision, accepted solver or coupled-MD result.

For every call report T = DONE minus READY, F = Q_READY minus READY, and B = DONE minus Q_READY. F includes reset, transpose, column gather and Q_READY gather. B includes Q_READY release, ordered state processing, return and DONE gather. F+B=T is an endpoint identity, not a decomposition into pure communication and arithmetic. No wrapper subtraction or cross-PE clock comparison is valid.

## Existing measurements and valid comparisons

| Preserved measurement | Cycles | Proper interpretation |
|---|---:|---|
| Native ordinary mode | 58,371 | Instrumented row-owned native SpMV with paid transpose and diagnostic writes |
| Native Neumaier mode | 113,574 | Same-binary ordinary/compensated comparison; different arithmetic association from canonical Kahan |
| That binary's wrapper | 8,191 | Separate control, not a deductible pure overhead |
| Three scalar SUM calls | 10,654 | Reduction-only gate, one binary/session |
| One packed three-lane SUM | 7,665 | Same native lane association; fixed three independent inputs |
| Reduction wrapper | 6,113 | Separate control, not a deductible latency calibration |

The ordinary/Neumaier ratio and scalar/packed difference are matched observations within their respective binaries. The latter difference is 2,989 cycles. New Kahan T/58,371 or T/113,574 can be reported only as descriptive cross-implementation ratios with all differences named. The new ordered eight-block state chain, copy-only q gather, intermediate logging and scalar implementation are not the former native SpMV schedule. Do not select an older resident-input timing that excludes the row-owned transpose as a supposedly matched baseline.

In particular, current Kahan arithmetic pays scalar memory snapshots/DSR loads, range checks and operation counters, in addition to its one multiply and four add/subtract operations per coefficient. A large T is a result for this observable derivative, not a lower bound on all canonical Kahan implementations. Neither its prefix writes nor those scalar overheads can be removed from the measured number by arithmetic subtraction.

Canonical Kahan differs from Neumaier and ordinary block/owner sums. Native ordinary SpMV also does not have the host SciPy CSR association. The native SUM order is not the CPU contiguous reduction order. Thus none of these primitive timings licenses reusing host iteration counts as if a numerically unchanged native solver had run.

## Relating the result to the already audited host work ledger

The twenty-frame hybrid-versus-linear-q comparison is quality-qualified under its existing host arithmetic, on source-prescribed water3000 matrices. Both pass the current scaled-neutrality gate; both fail the separate historical absolute1e-10 neutrality criterion. It is not held-out or coupled-MD evidence.

| Window | Hybrid minus linear ordinary H | Kahan H | Logical scalar reductions |
|---|---:|---:|---:|
| Evaluation1001-1016 | +16 | -27 | -3,093 |
| Entire997-1016 sequence | +181 | -33 | -3,653 |

These differences include paid auxiliary initial products, projected updates and checkpoints. Startup must not disappear from a headline result. Let K and C denote hypothetical ordinary-H and canonical-Hq costs on one common future implementation, and let deltaV include vector/setup/history differences. A deliberately crude full-window sensitivity expression is:

`delta cost = 181*K - 33*C - 3653*R + deltaV`.

With reductions and deltaV artificially set to zero, the full-window crossover is C/K = 181/33, approximately5.485; the evaluation-only crossover is16/27, approximately0.593. These are algebraic sensitivity landmarks, **not predicted cycle counts or acceptance thresholds**. The important direction is that expensive accurate checks can favor the hybrid relatively because it performs fewer of them, even while making both methods expensive absolutely. A slow Hq alone does not reject that relative tradeoff.

Do not multiply192-row cycles by the3000-row operation counts to claim an end-to-end runtime. Matrix degrees, grid dimensions, state-chain depth, resident setup and observation overhead differ. Do not price every logical scalar reduction at a constant R inferred by subtracting either wrapper. Only sums with simultaneously available operands and identical lifetimes may share a packed call. Consecutive projection means and dependent alpha/beta/rho stages are not freely packable. Give both controls the same legal packing opportunities.

## Smallest useful follow-up, conditional on the result

**If exact Hq passes and its instrumented cost is acceptable for continued investigation:** the next smallest local experiment is a saved-trace dependency-ledger comparison. Count legally grouped native collective phases for both controls, retain startup/evaluation separately, and vary C/K and vector/history costs symbolically. This needs no new H products, trajectories or references. It tests whether the hypothesized reduction/checkpoint tradeoff survives competent packing before any larger implementation is contemplated.

The next arithmetic qualification, after that analysis and separate approval, would be a bounded local synthetic full-checkpoint association model: two charge projections, canonical Hq, chi addition, two gradient projections, then packed norm/charge/L1 statistics with the actual native SUM association. No current Hq result certifies that complete operation. In particular, one cannot project q after using the saved Hq and call the pair consistent: projected q has new bits and generally requires its own Hq. A future source-state check must be prospectively bounded and separately authorized.

**If this derivative appears prohibitively expensive:** first use F and B only to localize the dominant stage window, and make a bounded source/structural ledger of mandatory operations versus qualification instrumentation. Compare the already specified state-carry, raw-product-gather and row-owned-CSR/replicated-q alternatives by memory, payload and dependency depth. Do not run another device variant merely to chase a favorable number. A row-owned remapping or reduced-instrumentation variant would need an explicitly different comparison contract and fresh qualification; its performance cannot be inferred from a byte count. Without a predeclared accepted-solve budget there is no honest universal numerical cutoff for 'prohibitive'.

**If arithmetic, transport or resource qualification fails:** preserve the adverse evidence, identify the first supported failure stage, and stop the performance interpretation. No automatic retry, alternate input, weakened tolerance or solver comparison follows.

## Evidence read

- `native192_compensated_v1/device-evidence-v1/runtime-output/result.json` and independent `review/actual-v3/result.json`, audit SHA `d5b95534787589cf4dd50107af28c0a8fd7aac6485e9ec3cb83e515aa53cd182`.
- `native_reduction_packing_v1/review/evidence-v1/result.json`, SHA `b82a2fbbf5f08690e80b3e08ec457ac8075b023eef9e28125cd8f4e1f4b78be0`.
- `aux_seeded_projection_v1/comparison-v1/comparison.json`, SHA `51657463150bd09daeec467cf528f1af7e2bf52efe07439bce944e0e1b00ffab`.
- Frozen native Kahan scalar arithmetic and diagnostic source; no new device outcome was read for this note.

No previously frozen source or evidence was modified.

## Correction: the equal-packing ledger is already complete

The preceding recommendation to perform another saved-trace legal-packing ledger was stale. It is retained above as historical text, but **is superseded by this correction**. The existing `native_checkpoint_v1/phase_ledger/evidence-v2` already applies the same source-conditioned packing rules to both controls, reconciles saved per-frame counters and checkpoint/restart deltas, and is supported by12 passing source-bound tests. I have now read its LEDGER.md, cohort results, limitations and test receipt; I did not rerun it.

| Window | Linear-q packed SUM phases | Hybrid packed SUM phases | Hybrid minus linear |
|---|---:|---:|---:|
| Bootstrap997-1000 | 1,743 | 1,290 | -453 |
| Evaluation1001-1016 | 6,369 | 3,653 | -2,716 |
| Entire997-1016 sequence | 8,112 | 4,943 | -3,169 |

These remain prospective successful-path phases, not observed native collective calls. They exclude H transport, wrappers, error aggregation, copies and local vector work. Packing `pHp` with `sum(Hp)`, and auxiliary `bnorm` with `rho`, crosses intermediate numerical guards: validation may remain before result consumption, but failed-path work and failure-status precedence still require explicit native qualification. Native reassociation can also change the saved successful branches. The completed ledger is neither globally optimal nor a latency lower bound.

If a single phase-cost placeholder is used purely for sensitivity, the updated full-window expression is `181*K - 33*C - 3169*R_phase + deltaV`; evaluation is `16*K - 27*C - 2716*R_phase + deltaV`. This does not replace distinct payload/dependency costs with an established constant. The earlier -3653/-3093 coefficients describe logical scalar sums, not these packed phases; they must not be priced as if each were a native collective.

**Corrected next missing unit:** if the Hq gate qualifies, specify and independently test the complete native-association checkpoint model, then requalify endpoints under that arithmetic contract before reusing the host solver quality/count claims. This includes both two-pass projections, H on the actually projected q, rounded chi addition, native packed norm/charge/L1 sums and the acceptance decision. Its synthetic/source tests must cover guard/zero-denominator/failure semantics as well as successful arithmetic. The existing ledger is an input to this work, not a task to repeat. If this Hq gate fails or its implementation cost blocks further integration, the next action is structural cost/failure review, preserving the capture, rather than another identical ledger or an automatic remote retry.

This correction authorizes or proposes no additional remote operation and performs no scientific computation. Completed ledger result SHA: `a16838b7d023beab09185a57877f2767c91b7e5812c0aaf80251b931ca8bbabb`; ledger source SHA: `b36de4d55796ac032b3b826caab2295d7182d1ab841762b0256e8e6b10305261`.
