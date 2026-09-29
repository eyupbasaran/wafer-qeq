# Four saved controls after the incomplete partition screen

Prospective plan only. No new partition, source preparation or solver execution is authorized by this document. Parent review is required.

## Recommendation

Complete the four already specified saved-control comparisons at joint charge/stationarity accuracy. This can establish whether independently grown strength-3 is a useful conventional baseline under the current exact-three ownership contract. It cannot complete the missing METIS comparison or justify a new overlap method.

Keep the existing completed-capture gate in `standard_partition_solver_v1/inputs.py` unchanged. The actual partial capture correctly fails that gate. A fresh, explicitly named saved-controls-only preparation adapter would authenticate the partial record solely for its outcome and budget ledger; it would load no returned METIS memberships into a solve.

## Adverse partition evidence that must accompany every result

The authenticated v2 operation started three of six source cases:

| Fixed case | Observed outcome | Solver eligibility |
|---|---|---|
| Unweighted CUT, seed 0 | Completed; 65 empty, 740 three-row and 195 four-row parts | Ineligible under exact-three rule |
| Unweighted CUT, seed 1 | Completed with bit-identical labels to seed 0 | Ineligible under exact-three rule |
| Unweighted VOL, seed 0 | 120-second process timeout; no returned labels/objective | Unknown; no solve |
| Unweighted VOL, seed 1 | Unrun after timeout | Missing evidence |
| Strength CUT, seed 0 | Unrun after timeout | Missing evidence |
| Strength CUT, seed 1 | Unrun after timeout | Missing evidence |

The two CUT results are valid graph partitions. They are not numerical failures. The timeout does not establish that VOL is generally unsuitable. No label repair, seed replacement, further METIS call or relaxation of exact-three is part of this continuation.

Source process time already spent is **126.38024930197571 seconds**; the original shared ledger has **773.6197506980243 seconds** remaining. Preserve the independently audited failure and all six case states, with `standard_partition_comparison_complete=false`.

Evidence pins, relative to `standard_partition_screen_v2`:

- `device-evidence-v1/operation.json`: `5a2a53644c13a5665d00d2bd2c4b1779bceaebab492a12ab7a1fa69fe1f23055`.
- `device-evidence-v1/retrieval_manifest.json`: `0bcaf885ed485f905d1cafdb7036de66cd4621c3f3def65dfb71f0267d60c7d1`.
- `review/actual-partial-audit-v1/result.json`: `1eb5b6697b1668e90cd4124af70f3f0385950e2cff3142961532387bf15243f2`.

The parent must bind these files through its authenticated retrieval custody record. A self-declared audit status is insufficient by itself.

## Exactly four unchanged numerical cases

Run in this order: Jacobi, saved identity-r3, saved atom-Morton-r3, saved independently grown strength-greedy-r3. Use the same source H64, actual chi, audited H64 KKT reference and membership hashes already pinned in `standard_partition_solver_v1/inputs.py`. These are not the old strength-6 groups split into triples.

Reuse the reviewed solver core and common placement without changing arithmetic: canonical H64 CSR row order, neutral zero start, FP64 projected CG, numerical Cholesky checks for each three-row block, and constrained inverse `C=B-(B1)(B1)^T/(1^T B1)`. Jacobi uses its diagonal inverse. No overlap, restart, replacement or projection repair is added.

At each completed update compute true `eta=norm(P(Hq+chi))/norm(Pchi)`, absolute neutrality and max charge error against the same-H64 reference. The primary joint gate is `(1e-6, 1e-10 e, 1e-6 e)` respectively; sensitivity is `(1e-8, 1e-10 e, 1e-8 e)`. Record first joint crossings from one continuous trajectory; stop only at sensitivity, breakdown or 500 updates. Reference-charge checking is an offline oracle, not a deployable stopping method or a physical acceptance criterion.

Preserve full traces, endpoints, curvature checks and all extra certification H/projection/reduction work. Count common periodic-centroid Morton placement, per-owner nnz/halo/peer loads and unicast word-hops exactly as already planned. Keep unresolved compiled code/stack/protocol memory and device latency explicitly unresolved.

## Execution and interpretation gates

First review the new saved-only custody/preparation adapter and run small fake tests. Then the parent may approve one fresh preparation and exactly four child cases. Maximum 120 seconds per case and at most 480 seconds for this continuation, always deducted from the existing shared balance. Keep sampled 2 GiB RSS/output checks, no retries, and the corrected fail-closed batch behavior. An error or timeout stops later cases. Preparation cost is reported separately; it does not reset the shared ledger.

If strength-3 removes the apparent convergence/structural-cost conflict among the saved controls, withdraw that limited conflict as an overlap motivation. A surviving tradeoff remains provisional because the competent graph-partition comparison is incomplete. These results can improve the report's baseline quality; they cannot establish publication-level novelty, physical accuracy or lower solver cycles.

## Variable ownership belongs in a separate future comparison

Exact-three is a current implementation constraint, not a scientific law or a general METIS quality criterion. The returned CUT map uses 935 nonempty owners, with at most four rows each, in the same 1,000-owner footprint. It would be reasonable to investigate that map under a separately frozen variable-row contract before claiming that standard partitioning cannot compete.

That follow-up would retain empty owners, support three- and four-row numerical blocks, and account for uniform maximum-row padding, factors, vectors, halo and protocol storage. It would compare the same physical owner footprint and common quality gates. It must not silently split quadruples, redistribute rows to empty owners, or relabel today's exact-three failures as passes. No such follow-up is included in these four cases.
