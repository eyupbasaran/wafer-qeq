# Lower-cost exact decision: complete component qualification

The exponent-span guard agrees with independent exact arithmetic on all1828 vectors:420 exposed real,640 exposed synthetic and768 prospectively generated synthetic vectors. There are zero false accepts or false rejects. This is a qualified host component, not a new solver result, chemical generalization, native speedup or new summation theorem.

## Complete correctness census

| Population | Vectors | Unique vectors | Exact FP64 accept | Exact FP64 reject | Original interval path | Zero |
|---|---:|---:|---:|---:|---:|---:|
| Exposed real | 420 | 171 | 420 | 0 | 0 | 0 |
| Exposed synthetic | 640 | 619 | 54 | 156 | 422 | 8 |
| Prospective synthetic | 768 | 747 | 54 | 207 | 499 | 8 |

All420 real vectors take the provably exact FP64 path. Real vectors contain no exact-negative examples and many duplicates; synthetic positives/negatives are kept separate. The new population includes all five previous families with a new prescribed seed plus128 exponent-guard transition cases. A guard miss dispatches to the original interval/exact-integer algorithm; it is not a rejected charge or failed correctness case. Every fallback's full interval trace is independently checked by the preserved rational checker. Fast paths are checked through independent frexp bounds, rational lattice membership and exact Fraction signed/L1 sums.

Development qualification preceded source/corpus freeze:21 named/extreme fixtures,5 transition probes,7 invalid-domain refusals and5 corrupted-certificate refusals. Four457-vector workers and four independent audits all terminated successfully. All unchanged charge bytes, emitted certificates, branch decisions and terminal captures are preserved.

## Five-repeat component measurements

The following ratio is new complete predicate-call wall time divided by the original interval predicate-call time, aggregated over each complete group. Lower is shorter. Every real group is shorter in all five observed pairs.

| Real group | Vectors | Median ratio | Observed ratio range |
|---|---:|---:|---|
| water3000 | 100 | 0.089518 | 0.085612–0.102346 |
| CHO105 | 80 | 0.199239 | 0.188591–0.209115 |
| AuO960 | 80 | 0.149376 | 0.144119–0.158962 |
| FeOH3-105 | 80 | 0.201382 | 0.185851–0.218298 |
| ZnOH2-105 | 80 | 0.200525 | 0.196022–0.203516 |

All synthetic group medians are retained below; these demonstrate the overhead when the conservative guard usually cannot certify exact FP64 summation.

| Synthetic family | Exposed median ratio | Prospective median ratio |
|---|---:|---:|
| Arbitrary finite bits | 1.134165 | 1.125448 |
| Cancellation pairs | 1.109072 | 1.087736 |
| Nonnegative wide range | 1.136442 | 1.138304 |
| Subnormal | 0.197167 | 0.192290 |
| Exact-threshold boundary | 0.991991 | 0.999000 |
| Exponent-span transition | not in old corpus | 0.775926 |

Arbitrary/cancellation/nonnegative groups are slower in every observed pair, in both populations. Boundary pairs have mixed signs. The prospective transition group also has mixed signs (ratio0.767381–1.083036), despite a median below1. All80 pairs and18,280 function calls are recorded; no fastest repetition or favorable group is selected.

The measured boundary includes scans, conversion, arithmetic, allocation and the candidate's full emitted certificate construction, but excludes input loading, checking after the call, serialization and destruction of returned trace. Both candidates use the same boundary; their returned certificate sizes differ. This matters for application extrapolation. Measurements are same-process, shared-host, instrumented component timings, not whole-solver or deployed-system latency. No multiplication of these ratios into a solver-speed claim is permitted.

## Meaning and remaining gap

The conservative bound is sufficient but intentionally not necessary. It preserves the exact predicate and makes the common observed real-input path much cheaper than writing four outward-rounded trees. Its numerical reasoning uses established exact-representability/wider-accumulator principles; see CORRECTNESS.md and its primary-source references. A publication contribution would have to be application-specific and supported beyond these exposed real vectors. Generalization, independent application evidence, best-method end-to-end benefit and native feasibility remain separate questions. The complete solver-level integration is a distinct experiment, not part of this component outcome.
