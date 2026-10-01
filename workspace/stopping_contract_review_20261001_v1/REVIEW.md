# Contribution boundary after the exact-filter integration

Assessment: **share with caveats as an engineering research result; not yet publication-ready as a general QEq or Cerebras speedup.** This post-terminal review changes claim scope, not any numerical threshold, source, result or registered success criterion.

## The upstream and project contracts are different

At the exporter's pinned LAMMPS revision `c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`, serial REAXFF CG operates on doubles and tests a normalized preconditioned residual. Final charges are assembled from two solved vectors and their global sums. Initialization separately warns about nonzero net charge above an absolute threshold. These are not our represented-FP32 scaled-neutrality acceptance predicate. The reviewed code therefore does not support calling our observed false rejections a LAMMPS bug or an upstream production stopping failure. This is a source comparison, not an execution test of every LAMMPS variant.

Primary evidence: [pinned source](https://github.com/lammps/lammps/blob/c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf/src/REAXFF/fix_qeq_reaxff.cpp), preserved with its license under `upstream/`. `SOURCE_CHECK.json` records hashes and the exact reviewed function ranges. The current [command documentation](https://docs.lammps.org/fix_qeq_reaxff.html) describes the user tolerance; the pinned code, not current documentation, is the version-specific basis here.

Our five library/control methods instead return represented FP32 charges, apply a common true-residual gate, and adjudicate the project neutrality target. The certified arm changes only the latter arithmetic. It does not make SciPy's internal recurrence a newly certified solver, prove physical charge accuracy by neutrality alone, or certify all matrix products. Source-matrix provenance from LAMMPS does not make the downstream stopping policy native LAMMPS behavior.

## What the evidence does establish

1. **A real implementation-level mismatch:** on 420 exposed saved charge vectors, the original FP32 reduction rejects 20 exact-positive endpoints. These are nine unique vectors from four AuO frames, not twenty independent chemical events. The represented neutrality predicate can be decided without changing those charges.
2. **A qualified exact decision implementation:** all 1,828 retained vectors agree with independent rational arithmetic. The exponent-span sufficient condition makes ordinary FP64 sums exact in its admitted subdomain; outside it, the preserved certified fallback decides. The mathematics is established exact-representability/filtered-predicate reasoning, not a new general summation theorem.
3. **An application consequence under our contract:** the complete own-history integration accepts all 840 endpoints and matches all 4,536 noncertificate certified arrays to the prior interval-certified run. AuO avoids 20 corrections and 21 H products; the other four cases avoid none. Fixed source matrices do not provide closed-loop MD validation.
4. **A cheaper implementation path with limited performance evidence:** five paired component repetitions favor the new path on all real groups, but broad-exponent synthetic populations pay extra guard work. The comparison includes certificate construction against a trace-rich prior implementation; it is not an optimized production exact-summation tournament. One full application pair per case cannot establish a reliable speedup. All 25 method pairs remain visible in `SOURCE_CHECK.json` and the original `METHOD_COSTS.json`; no post-hoc fastest row is promoted into a success rule.

The large component improvement, the 21 avoided H products and the single AuO case-time difference are **three different observations**, not interchangeable measures of a single speedup. Previous fixed-start repeated timings use different code/starts and are not repetitions of the new integration.

## Claims that remain unsupported

| Proposed claim | Present status | Missing decisive evidence |
|---|---|---|
| New summation mathematics | Do not claim | Exact representability, wider accumulators and adaptive exact predicates already exist |
| Fixes LAMMPS production failures | Do not claim | Same stopping policy, upstream deployment and reproduced failures are absent |
| Generally faster QEq solver | Do not claim | Repeated matched complete cost against strong accurate methods on unseen sequences |
| Improves physical MD accuracy or stability | Do not claim | Coupled trajectory/force/energy evidence under a scientifically justified tolerance contract |
| Improves Cerebras full-size performance | Do not claim | Native qualified implementation and matched cycles-to-accepted-solution comparison |
| Reproducible useful engineering mechanism | Supported within the exposed cohort | Independent external reproduction and prospective scope expansion remain desirable |

## Most defensible research question

Can certified, low-overhead evaluation of a *predeclared represented-charge neutrality contract* remove consequential unnecessary work in mixed-precision QEq implementations, without sacrificing accepted accuracy or increasing complete cost on the broader workload?

This is an engineering hypothesis with a demonstrated mechanism, not an achieved publication contribution. A focused numerical-software/workshop paper is a possible direction **if** practical benefit and independent generalization survive the next gates. Venue acceptance and novelty are not established.

## Next gate — conditional, not launched

1. Freeze the full contract and use case before new outcomes. Explain why represented-FP32 scaled neutrality is needed; do not replace physical validation with it or adjust the tolerance to manufacture benefit.
2. Use fresh, complete trajectories with candidate-owned histories. Keep all proposed cases and failures. The previous new-seed source attempt is still an operational failure under the unchanged disk floor; no retry, deletion, resize or lowered floor is inferred.
3. Freeze an order-balanced repeated complete-cost protocol for every case and all five accurate methods. Use the same candidate code, histories, output/certificate obligation, paid setup, evidence and cleanup boundary in every repetition. Report per-method and whole-case results separately. Any best-method selector must be defined on separate training data, or the per-case minimum explicitly labeled a descriptive oracle—not a preregistered winner.
4. Add practical exact controls under the same predicate and required output contract, including the existing always-exact integer reference and an optimized certified/reproducible implementation where feasible. Ordinary FP64 or compensated summation is a useful noncertified diagnostic, not a universally exact control: the preserved synthetic boundary witness must remain in qualification.
5. Require either useful complete-cost benefit or an independently demonstrated correctness/reproducibility need whose overhead is acceptable. Do not add more exposed-case microbenchmarks just to increase the result count. If these gates fail, preserve the engineering note and negative results rather than relabeling them a general advance.
6. Native work follows only a demonstrated application benefit and resource fit. No new 15-hour simulator run is justified by the present evidence or remaining window.

At this review, the existing full-integration reservation of 3,960 seconds already exceeds the remaining window. A three-repeat campaign requires more, not less. Measured short execution times are not a replacement for a complete prospective bound. No additional solve campaign is admitted; source review, custody and closure continue only until 09:00 UTC / 12:00 Istanbul.

## Verification scope

The one-attempt capture completed and preserved both public upstream files. Fourteen source/table consistency assertions passed, all 25 method pairs were retained, and their saved H reduction sums to 21. These lexical and saved-table checks are not formal verification, fresh numerical replay, an external replication or a binary-to-source equivalence test. The existing component/integration audits remain the numerical evidence. All original source failure and post-processing repair records remain preserved.
