# Auxiliary-seeded projected correction: accuracy restored, mixed cost result

The fully paid source-derived s/t predictor plus unchanged projected correction passes all twenty common endpoint gates. It does not produce a substantial H-application saving against the qualified linear-q control. Its lower logical reduction count is a separate potentially relevant cost tradeoff; device latency is unmeasured.

## Matched-quality result

Both methods use the same twenty prescribed water3000 R1 represented-H32 systems, steps 997–1016, and existing independent represented-system references. The hybrid starts its own four-slot s/t histories from zero, solves both auxiliaries every frame, reconstructs raw q, and passes it directly to the unchanged projected core. Its initial Kahan check replaces the previous standalone charge check. Raw auxiliary histories commit only after online correction return; corrected q never becomes auxiliary history.

| Window | Linear-q H | Hybrid H | H change | Linear-q logical reductions | Hybrid logical reductions | Reduction change |
|---|---:|---:|---:|---:|---:|---:|
| Bootstrap, 997–1000 | 203 | 362 | +78.33% | 1,974 | 1,414 | −28.37% |
| Evaluation, 1001–1016 | 745 | 734 | −1.48% | 7,226 | 4,133 | −42.80% |
| Complete sequence, 997–1016 | 948 | 1,096 | +15.61% | 9,200 | 5,547 | −39.71% |

The four startup frames add 159 H applications versus linear-q. The following sixteen recover only 11. The complete-sequence deficit is therefore 148 H applications. These are measured counts on this sequence, not an extrapolated amortization estimate.

Evaluation hybrid cost is 355 auxiliary updates + 32 auxiliary initial products + 278 projected correction updates + 69 paid Kahan checks = 734 H applications. Complete cost is 619 + 40 + 350 + 87 = 1,096. Linear-q has 649 + 96 = 745 in evaluation and 828 + 120 = 948 in the complete sequence. Hybrid correction requires 16–19 updates per evaluation frame, so the raw auxiliary seed does not make the final correction negligible. No initial checkpoint accepts immediately.

All logical reductions are counted: evaluation 774 auxiliary + 3,327 correction/setup/check + 32 reconstruction = 4,133. Full sequence is 1,318 + 4,189 + 40 = 5,547. These are logical scalar reductions, not measured network collective invocations; fusion, overlap and implementation costs have not been established.

## Quality and accounting limits

| Worst value across twenty frames | Hybrid | Linear-q | Current gate |
|---|---:|---:|---:|
| True represented-system projected residual | 4.37134e−7 | 4.16508e−7 | ≤1e−6 |
| Maximum absolute charge error (e) | 4.17230e−7 | 4.02636e−7 | ≤1e−6 |
| Scaled neutrality | 8.66475e−9 | 2.95763e−8 | ≤2^-24 |

All twenty hybrid endpoints and all dependent sequence links pass. All raw auxiliary seeds fail the common joint gate before correction. The old absolute-neutrality ≤1e−10 e criterion fails at every endpoint of both methods; that stricter historical criterion is separate from the current scaled criterion.

The s/t histories occupy 96,000 bytes versus 24,000 bytes for linear-q history. Hybrid evaluation also pays 144,000 prediction multiplies, 240,000 prediction additions/subtractions, 48,000 reconstruction multiplies and subtractions each, 1,536,000 bytes of history copy traffic, and 192,000 bytes of seed-to-core copy traffic. The complete extra ledger includes RHS preparation, auxiliary initial/endpoint copies and first-frame zero initialization. These figures are not a full native per-PE footprint. Core operation counters remain in the audit evidence.

CSR H applications and Kahan H checks have different arithmetic costs. The hybrid has fewer Kahan checks (69 versus 96 evaluation; 87 versus 120 overall), but more ordinary H products overall. Neither aggregate H count nor logical reduction count is an elapsed-time measurement. Host script wall times include trace generation and model overhead and are not solver performance benchmarks.

The exact count difference is +16 ordinary H, −27 Kahan H and −3,093 logical reductions in evaluation; +181 ordinary H, −33 Kahan H and −3,653 logical reductions overall. A constant-unit-cost screening expression would be 181K − 33C − 3653R + the change in vector/setup/history costs for the full window. K, C and R are unmeasured placeholders, and grouping/fusing legal reductions can change the native cost model. This expression is not a runtime prediction.

## What this changes

The previous low-work auxiliary screen failed final charge accuracy. This experiment supplies a fully paid, accuracy-qualified version and shows that its apparent H advantage mostly disappears after correction. The substantial reduction-count difference motivates a cost-mechanism check; it does not by itself establish an algorithmic contribution or a Cerebras speedup.

This conventional hybrid was chosen after inspecting the same sequence. It is not held-out generalization evidence. Candidate charges do not drive the source MD trajectory. Force accuracy, coupled-MD stability, broader chemistry/workloads, native performance and a reliable pure auxiliary comparator remain untested here. A reliable pure auxiliary comparator is particularly important before claiming an advantage from projected correction.

## Execution and provenance

Candidate: one terminated child, exit 0, outer PASS, 8.41784129998996 wall / 7.28125 CPU seconds. No final resource-failure sidecar. Candidate result SHA-256 `1051ec7f5cd96f9015d6cf14beece02240e0f3f8bdcd9aa5114a30827ba6de29`; outer receipt `f3b3dd2432f5d638bf7e44ac5e89d40ebe39d5e48209c923ba1df7baf8c6b756`.

Independent saved-output audit: one terminated child, exit 0, outer PASS, 7.201323000015691 wall / 6.984375 CPU seconds. Status PASS_INDEPENDENT_AUXILIARY_SEEDED_PROJECTION_AUDIT; scientific_sequence_quality_pass=true; no final resource-failure sidecar. Audit result `235a73ab2b973797e30fd3d70aea56fc7072c841a426b7d897886cbaee9b4368`; outer receipt `7617dfb6955a027d1a2c5fa4769453f27bdaf5977d46566df7807c568854b51c`.

The audit independently verified every saved auxiliary/correction recurrence, first stopping event, raw-seed handoff, owned history, reference equations and complete ledger. It used 1,283 audit-only H applications: 659 auxiliary CSR + 350 correction CSR + 87 Kahan checkpoint + 87 FP64 checkpoint quality + 80 saved-reference equations + 20 raw-seed quality. It invoked no candidate or reference solver and performed no new factorization.

JSON-only comparison completed once under a ten-second watchdog. Comparison SHA-256 `51657463150bd09daeec467cf528f1af7e2bf52efe07439bce944e0e1b00ffab`. Source/code/test identities are recorded in ROOT_REVIEW.md, launch receipts and independent audit custody. All prior evidence, reports and presentation versions remain unchanged.

Root subsequently rechecked sixteen current code/plan identities against the returned audit custody and independently reconciled all four normalized chart rows with the saved comparison. The inline chart plots hybrid/linear-q operation counts with linear-q=100, separately for the sixteen evaluation frames and the twenty-frame complete sequence. It is a normalized operation-count comparison, not a percentage speedup chart.

No VM connection, network operation, source/reference generation, compiler/simulator run, physical execution, remote cleanup or shutdown occurred. No process from this experiment remains active.
