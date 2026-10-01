# Matched projected CG controls and an AuO neutrality rejection

The matched host experiment completed all 900 water and CHO endpoints, and every one passed independent numerical acceptance. The five-case campaign nevertheless **failed at AuO frame 6** and stopped as prescribed: 907 of 2,100 planned endpoints were recorded, 906 passed the online gate, one was rejected, and 1,193 were not run. FeOH3 and ZnOH2 have qualified source data but no candidate performance results in this campaign. This is a partial study, not a successful five-case comparison.

The strongest supported performance result is case-specific: constrained FSAI beats the matched Jacobi and MINRES controls on CHO under the registered descriptive consistency criterion, but direct Cholesky is faster. On water, FSAI has lower medians than the iterative controls but fails their consistency criterion. No best-general-CPU, native Cerebras speedup, or publication-ready contribution is established.

## Matched implementation and measured cost

The three CG arms share the same preserved FP64 SciPy projected-CG recurrence, matrix operator, tolerance, callbacks and initial/library-return FP32 checks. Projected Jacobi uses the existing projected diagonal inverse. Constrained Jacobi and constrained FSAI share

`C(B) = B - (B1)(B1)^T / (1^T B1)`

with the same full-space extension. Jacobi uses the current diagonal inverse. FSAI uses the first-frame degree-32 factor, quantized to FP32, promoted once to FP64 and reused across the sequence. Constraint initialization and all actual B, C, G and G-transpose calls are counted. Each arm maintains its own accepted four-frame history. Reference charges are kept out of solver inputs.

Five cyclic arm-order rotations use fresh serial processes. The setup-inclusive method cost sums 12 disjoint components: input reads, permutation, Jacobi setup, factor conversion, pattern, factor build, operator setup, history prediction, solve, history commit, inverse conversion and constraint setup. Evidence serialization is separate. All cases use the same lossless CSR input container; common offline conversion, manifest hashing and geometry metadata reads are outside every arm's timing. Absolute timings must not be compared against earlier studies as isolated algorithm gains because input-container overhead changed.

The fixed online gate uses the preserved FP32 Kahan H product, projected residual at most FP32(5e-7), and scaled neutrality at most 2^-24. Independent acceptance requires residual at most 1e-6, maximum charge error at most 1e-6, and scaled neutrality at most 2^-24. Library nonconvergence also rejects. None of these thresholds was relaxed.

Source: [frozen protocol](PROTOCOL.json), [source and input identities](FREEZE.json), [campaign implementation](campaign.py), [constraint implementation](engines.py).

## Completed sequence comparisons

Median setup-inclusive method seconds over five repeats:

| Arm | Water3000, 20 frames | CHO105, 16 frames |
|---|---:|---:|
| Projected Jacobi | 7.476041 | 0.060292 |
| Constrained Jacobi | 7.478241 | 0.057804 |
| Constrained FSAI | 5.971314 | 0.051051 |
| MINRES KKT | 6.323669 | 0.057767 |
| Direct Cholesky | 15.170595 | 0.043769 |

The registered consistency criterion requires full independent acceptance, at least 10% median savings, every paired repeat faster, and nonoverlapping observed time ranges. It is descriptive, not a confidence interval or significance test.

| FSAI compared with | Water median saving | Water criterion | CHO median saving | CHO criterion |
|---|---:|---|---:|---|
| Projected Jacobi | 20.1273% | Fail | 15.3259% | Pass |
| Constrained Jacobi | 20.1508% | Fail | 11.6819% | Pass |
| MINRES KKT | 5.5720% | Fail | 11.6249% | Pass |
| Direct Cholesky | 60.6389% | Pass | -16.6393% | Fail |

On water, each iterative comparison has a slower paired FSAI repeat and overlapping ranges. Against projected Jacobi, paired savings range from -13.7506% to 42.5053%; against constrained Jacobi, -12.5664% to 41.9864%; against MINRES, -24.5356% to 31.3943%. Thus the favorable medians are not robust under the registered rule. CHO direct Cholesky is 14.2656% faster than FSAI at the median and passes the rule against all four controls. The inverse comparison makes FSAI 16.6393% slower; these percentages have different denominators.

All 500 water and 400 CHO endpoints pass independent checks. Maximum observed independent residual, charge error and neutrality are respectively 1.96443e-7, 3.98398e-8 and 8.53015e-10 on water; 7.89494e-8, 1.84301e-8 and 5.17264e-9 on CHO. Repeated endpoints are not independent physical samples. Both trajectories were already exposed in development.

Source: [complete case summary with every repeat, component and comparison](COMPLETED_CASE_SUMMARY.json). Exploratory prefixes there are post-hoc descriptions only, not longer-trajectory extrapolations or selected break-even claims.

## Why AuO stopped

The first AuO arm, projected Jacobi, returned library success at frame 6 after 35 updates. Its online residual was 4.194027667381306e-7, inside the unchanged residual threshold. Its reported FP32 scaled neutrality was 7.208134178426917e-8, above 2^-24 (approximately 5.96046e-8), so the online contract rejected it and the driver stopped all later science. There were 36 FP64 H products and two FP32 H checkpoints for this endpoint.

Independent original-equation evaluation of the saved final charge gives residual 2.7790593188652786e-7, maximum charge error 4.468796405143749e-8, and scaled neutrality 4.068653733844465e-8: all independent gates pass. This does **not** change the original online rejection.

Exact rational arithmetic on the stored FP32 values establishes the neutrality discrepancy without relying only on another floating-point sum:

| Saved state | Exact total charge | Exact scaled neutrality | Reported FP32 scaled neutrality |
|---|---:|---:|---:|
| Raw FP32 cast before two-pass projection | 1 / 16777216 | 1.40784e-10 | 7.20813e-8 |
| After first projection pass | approximately 3.99947e-5 | 9.44660e-8 | diagnostic in linked record |
| Final two-pass output | -289 / 16777216 | 4.06865e-8 | 7.20813e-8 |

The FP32 mean-based correction worsened actual neutrality relative to the raw cast, while the final FP32 sum overestimated the remaining error enough to reject. Summing the *same final vector* in reverse, ascending-absolute or sign-interleaved order gives reported neutrality 3.60407e-8 and passes that scalar gate; the exact total is invariant. This is a host reduction-order counterexample, not proof about native Cerebras reduction behavior.

A post-hoc saved-vector probe retained all nine states obtained by zero through eight additional two-pass projections. One additional application passes the scalar neutrality check and the independent numerical checks; after two additional applications the observed projection reaches a bitwise fixed point. **The full original online H gate was not recomputed for those extra states**, so these are not accepted repaired solver outputs. No best state was installed, no original output was replaced, and no failed campaign was resumed.

Sources: [original rejected endpoint](evidence-v1/AuO-r0/projected-jacobi/frame-6/result.json), [all seven AuO saved-endpoint diagnoses](auo-rejection-diagnosis-v1/RESULT.json), [exact rational and permutation probe](saved-neutrality-probe-v1/RESULT.json).

## Validation and retained failures

All 11 requested timing processes are known terminated. The first ten completed and the eleventh returned a known rejection; driver wall time was 247.170062 seconds. [The terminal driver record](campaign-driver-v1/result.json) remains FAILED_OR_PARTIAL. No FeOH3, ZnOH2 or later AuO timing was launched.

The planned whole-campaign auditor and reconciler were not run as though 2,100 results existed. A new completed-case-only auditor retained the original numerical conditions. Its first attempt stopped on a missing zero-valued `H32_krylov` dictionary key before endpoint checking. A new wrapper interprets an omitted Counter key as zero; it does not change arithmetic, gates or solver evidence. Both the failed capture and repair are preserved.

The successful disjoint audits cover water frames in two parts and all CHO frames in one part. They verify the exact 900-endpoint union, original equations and references, own-history custody, 1,800 checkpoint scalar/projection checks, factor and constrained-inverse construction, callback endpoints, actual application counts, and all 12 paid cost components. They do not replay every H checkpoint bitwise or the complete CG/MINRES recurrence. Verification is same-author independent calculation, not external replication or formal proof.

Sources: [failed audit](audit-capture-water-p0-v2/result.json), [scope-only auditor](audit_completed_v2.py), [zero-key repair](audit_completed_v3.py), [completed audit driver](completed-audit-driver-v3/result.json), [summary reconciliation](completed-reconcile-capture-v2/result.json).

## Research decision and publication gaps

The matched engine removes one important precision/recurrence confound from the earlier preconditioner comparison, but it has not produced a robust strongest-control win on water or a fastest accepted method on CHO. The new-chemistry comparison remains censored by the prescribed stop policy. The AuO counterexample is concrete and reproducible, but floating-point summation sensitivity alone is not a novelty claim.

The next bounded hypothesis is a common reference-free endpoint correction policy with the **same original online and independent gates**, applied to every control with every correction and extra H checkpoint paid. It must be qualified and frozen in a fresh campaign, not retrofitted into this failed one. Robustness on the other prescribed chemistries, accepted total cost, primary-literature positioning and native implementation feasibility remain open. A publication-quality contribution is a goal, not a certified outcome.

The earlier native facts are unchanged: one complete ABI27 3000-row cold solve is accepted, but no matched complete strongest-control speedup exists; the accurate SDK two-H control is faster than custom dense/sparse controls. The historical CHO 5.8279% cycle saving is case-specific and does not establish a meaningful gain over the later ordinary FP32 control. Native FSAI remains unqualified after compile/link failures.

## Evidence access

The [access guide](README.md) links the incremental complete private archive. It contains every file from this matched campaign, including prepared but unrun case inputs, separate references, callbacks, factors, rejected output, failed audit, diagnoses, frozen source dependencies and all local captures. Earlier large source-generation and historical run evidence remains in its original immutable Releases. No old evidence is deleted or reclassified.
