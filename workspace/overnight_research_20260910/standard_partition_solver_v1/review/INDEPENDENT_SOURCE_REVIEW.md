# Independent source review before source trajectories

Scope: complete reads of `solver_core.py`, `placement.py`, `inputs.py`, `screen.py`, `test_core.py`, and the implementation contract. No METIS call, source trajectory, SDK operation or remote action was performed in this review.

## Numerical and comparison contract

The constrained action is algebraically consistent. With symmetric positive-definite block inverse B, w=B1 and d=1ᵀB1, the implemented action is C r=B r−w(1ᵀB r)/d. This equals (B−wwᵀ/d)r and has zero charge sum in exact arithmetic. It is positive definite on the feasible zero-sum subspace. The code checks the positive denominator, the small principal Cholesky factors, and encountered curvatures; these checks do not certify global SPD.

The projected recurrence uses the canonical source CSR for every family. Sorted group-internal rows and the same forward/backward Cholesky action make membership the block-method variable; owner labels do not change sparse arithmetic order. Jacobi is an explicit diagonal baseline. The operator is P(Hp), with both pᵀHp and pᵀP(Hp) preserved and checked. q, r and p are not silently projected or refreshed after updates.

Primary and sensitivity milestones require all three same-H64 numerical conditions: true projected stationarity, error against the authenticated KKT charge reference, and neutrality. Each completed update is tested. A recursive residual crossing cannot stop a case. The first primary crossing is retained while the same trajectory continues to the sensitivity gate or the fixed cap. This is a quality-matched CPU comparison; charge-reference access is an offline oracle, not a deployable stopping policy or proof of chemical accuracy.

Krylov H products and certification H products are counted separately. Milestone snapshots precede any next-direction work, so the snapshot represents the work needed to reach that iterate. The initial q=0 certificate uses the known gradient chi without an H*0 call. The one reference-preparation H product is explicitly outside per-case ledgers. Logical counts are not device collectives or instruction counts.

## Ownership and traffic

Every group family receives the same periodic-centroid Morton placement. Group rows are sorted; the minimum original row is the unwrap anchor and tie-break. The implementation explicitly handles a wrapped centroid rounding to the upper box boundary. No label-dependent placement advantage is introduced.

Halo entries are unique remote source columns needed by an owner, while remote nnz counts repeated matrix dependencies. Source-owner peer batches contain at most three scalar values. The per-phase directed-bit-cut assignments have disjoint sender/receiver roles; inbound/outbound value and packet conservation are checked. Manhattan word-hops assume one independent delivery per source-value/destination-owner pair. They cannot establish network cycles, multicast efficiency, contention or critical-path overlap. The storage fields are visibly partial and do not assert resident fit.

## Custody and observed local tests

The adapter requires a separately hash-sealed parent custody record, reauthenticates source H/vectors/KKT reference and saved native controls, and recomputes captured graph objectives and exact-three cardinality before using METIS memberships. The parent must derive that custody record from a complete independently authenticated retrieval; the status string alone is not independent provenance.

The existing `tests-v3/result.json` records 14 passing synthetic tests, maximum dimension 12, zero source trajectories and zero METIS calls. Their source was reviewed. They exercise Cholesky actions, KKT agreement, trace recurrences/counts, gates, cap/exception preservation, periodic placement and traffic conservation. This review does not convert those tests into source-case results.

## One requested harness correction

The reviewed `screen.run_batch` initially used return code zero alone to continue. A zero-code child with missing `result.json`, an unsupported result status or a mismatched case identity could therefore advance to the next case. The fixed child normally writes a valid result, but this is an avoidable fail-open orchestration path. The parent and implementation agent were asked to require a captured matching result with status `PASS_TIGHT_JOINT_GATE` or `CAP_WITHOUT_TIGHT_GATE` as well as return code zero. No source numerical or placement blocker was found. The correction requires its own final source pin and negative-path tests before batch execution.

Reviewed numerical source identities:

- `solver_core.py`: `b6b1045b814cc94ba8f29324f4dbda71074e6a2087e8c02bd836c2d0141897cf`.
- `placement.py`: `91dae9a491bf0ccd533896180c1947b4a3fdd9c7dfd45e8fafd0b0b5877adde5`.
- `inputs.py`: `2d66537444b9bab2253618a2b9746c1df99601319a1db3dbc135ee79a46f622a`.
- Initial reviewed `screen.py`: `151e8df9793dc2bbad6eda0ad0928a2e079b7f2999083b3aa7d7440e3b1c1268` (harness correction pending).

## Follow-up: harness correction reviewed

The final corrected `screen.py` has SHA-256 `7285d9b40707262581959d0d8e9a8500bd9e4dbc0e39a6c6e1eca8d0bb14a039`. The original source and failing-test evidence were preserved by the implementation agent. The corrected batch gate requires a parsed result object, an accepted status, exact case and preparation identities, and return code zero before continuation. Launch errors, missing/malformed results, timeout, capture errors and output-guard failures retain a stopped batch ledger. This resolves the concrete continuation gap identified above.

Both new fake orchestration test sources were read:22 main tests and5 additional preflight/output-guard tests passed against that final source pin. The original14 tiny numerical tests also passed again. All report zero actual source preparation, METIS calls and source trajectories. No further concrete source blocker was found in this bounded review.

The later captured METIS operation stopped after two cardinality-ineligible CUT outputs and one VOL timeout. It does not satisfy this adapter's completed-six-case custody contract. The corrected local harness therefore remains unlaunched and must not be presented as a completed standard-partition convergence comparison.
