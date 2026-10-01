# Neutrality decisions depend on reduction arithmetic

All 420 preserved uncorrected FP32 charge vectors satisfy the exact rational
neutrality bound. With the vectors unchanged, the historical NumPy FP32 gate
rejects 20 endpoints and an increasing-index serial FP32 reduction rejects 51.
Kahan FP32, a fixed padded pairwise FP32 tree, and accurately accumulated FP64
sum and L1 classify all 420 correctly on this exposed population. This is an
acceptance-decision diagnostic, not a new solver or a speedup result.

## Complete real vector census

| Policy | Correct accepts | False rejections | False accepts | Invalid |
| --- | ---: | ---: | ---: | ---: |
| Historical NumPy FP32 | 400 | 20 | 0 | 0 |
| Serial FP32 | 369 | 51 | 0 | 0 |
| Kahan FP32 | 420 | 0 | 0 | 0 |
| Fixed pairwise FP32 | 420 | 0 | 0 | 0 |
| Accurately accumulated FP64 | 420 | 0 | 0 | 0 |
| Exact rational oracle | 420 | 0 | 0 | 0 |

There are **zero exact-negative real vectors**, so the real false-acceptance rate
is **not estimable**; zero observed false accepts is not a general safety claim.
The 420 method endpoints contain 171 distinct bytewise vectors. The 20 historical
false rejections contain nine distinct vectors from four AuO geometries, not
20 independent chemistry samples. Serial FP32 rejects 50 AuO endpoints and one
CHO endpoint, containing 23 distinct vectors. The remaining three cases have no
disagreement. All cases and methods remain in the denominator.

Every historical NumPy sum, L1 and ratio was reproduced bitwise from the stored
uncorrected vector. A separate integer IEEE arithmetic implementation reproduced
all serial, compensated and tree outcomes and checked all policy decisions.
The NumPy internal tree was not independently reconstructed. No q coordinate,
H product, recurrence, reference charge or original acceptance record was changed.
The prior independent residual and charge-error results were retained, not rerun.

Eight science shards and eight audit shards completed without failure. Their
driver wall times were 7.453 and 8.562 seconds respectively. These include evidence
work and are not solver latency or a throughput comparison. Qualification checked
19,979 finite scalar pairs for addition, subtraction and nonzero-denominator
division, plus 18 named synthetic vectors, of which three have nonfinite inputs.

## A boundary witness defeats even FP64 rounded decisions

Let u=2^-24 and d=2^-149. Each entry of q=[1,u,-(1-u),d] is exactly representable
in FP32. Its exact sum is 2u+d and its exact L1 is 2+d. Therefore

    S - u L1 = (1-u)d > 0

and the exact neutrality predicate must reject. All five rounded policies in
this test accept it. FP64 accumulation rounds S to 2u and L1 to 2, then returns
the ratio u. This is a constructed finite-precision boundary counterexample,
not a measured chemical error rate. Removing d gives an exact boundary accepted
by the oracle; replacing d with -d gives an exact-inside vector. Overflow and
nonfinite handling are recorded separately in QUALIFICATION.json.

## Research meaning and limits

The new evidence strengthens the diagnosis that earlier correction success was
compatibility with one reduction-dependent gate, not greater mathematical
accuracy of the charges. It also prevents a premature recommendation to replace
the gate with Kahan or FP64 and claim universally correct decisions.

A useful next implementation would certify the decision using outward error
bounds and fall back to exact arithmetic only when ambiguous. This is an
application of established numerical-predicate techniques, not demonstrated
algorithmic novelty. The next scientific requirement is a qualified conservative
predicate, then prospective unseen-vector and solver-level evaluation with all
decision, fallback and correction costs paid. Neither a new custom full-size
speedup nor publication readiness is established here.

The 3000-row native dense solve remains independently accepted historical
evidence, not a new run in this study. The accurate SDK-derived two-H control
still outperforms the custom dense and sparse controls; CHO105's 5.8279% saving
remains case-specific. This diagnostic does not change those conclusions.

## Evidence entry points

PROTOCOL.md and FREEZE.json identify the prospective definitions and all inputs.
SUMMARY.json includes the full case census and every disagreement. Each
evidence directory contains all six outcomes per endpoint, and each audit
directory contains its separate integer replay and exact decision. The bounded
captures retain terminal process receipts. All original files remain preserved.
RELATED_WORK.md records the limited primary-source novelty screen.
