# Saved comparison auditor

The root-authored PLAN.md is pinned. `audit.py` accepts explicit actual SHA-256 identities for all three canonical final audits. It does not launch SDK, import solver code, replay a trajectory, or change canonical qualification flags. The three candidates and readback contracts are fixed in source; the earlier QFP-instrumented ABI6 is excluded.

```text
python -B audit.py --uncentered-final-sha256 ACTUAL_SHA --centered-final-sha256 ACTUAL_SHA --projected-final-sha256 ACTUAL_SHA --output result-v1.json
```

Use the existing local watchdog with a 120-second bound. Parent review is required before the first three-arm evaluation. No result exists yet. The tests only replay the already-available uncentered arm and synthetic mutations.

## Evidence joins

For each arm, the auditor authenticates every file in the closed compile and runtime receipts, candidate/source inventory, original matrix archive, geometry, 35-image memory/CSR initialization proof and compile ACK. This binds the prior canonical ELF/initializer verification; it does not claim to implement a new ELF parser.

It rechecks the exact runtime preparation and detached intent, original packaged identities, no-retry single session, normal process termination and exact runtime receipt ACK/timer cancellation. The pinned closed readback checker independently joins every raw MEMCPY32/MEMCPY16 wire record to the merged capture and metadata. All original chi/B words and all CAP196 values/columns plus four row pointers on all35 PEs must match at initial and final reads. No matrix upload is allowed. Persistence covers the two observed boundaries, not continuous detection of corruption.

The root(6,4) clock is independently decoded from the joined raw 16-bit words. Non-root clocks must be zero, the interval positive without observed wrap, and the final-H interval contained. The source checks bind the start immediately before the startup collective and the end after terminal consensus, before command-stream unblock. The centered/uncentered operators, collectives and timer functions match. Cold local initialization, SDK work, host transfer and unblock tail are excluded.

## Counts and comparisons

There is no fixed expected iteration count. Accepted raw terminal counters and phase multiplicities must agree with the canonical clean ledger.

- ABI8: useful H products and physical traversals are separate; paired/inactive lanes are reflected in the raw census. Mathematical SUM phases equal guarded solver ADD calls minus the startup guard. Executed mathematical SUM values are `3 + 2*PCG_invocations + 2*ordinary_useful_H + (accurate_useful_H - checks) + 9*checks`. The terms cover initial normalization, per-RHS initial dots, two dots per update, fresh-residual dots, reconstruction and seven scalar values per charge check. The phase31 changed-flag lane is control information and excluded from mathematical values. Centering reuses the existing phase0 mean and adds no collective.
- ABI6: `1 + updates + 2*checks` ADD calls are validation-only: startup phase100, phase30 before each Hp, and phases31/28 at each checkpoint. Executed mathematical values and phases equal actual pilot SUMs minus this validation-only count. Initial/restart phase13 residual norms are executed mathematical work, but their results are unused for the residual trigger; their `checks`-sized subset is reported separately, not called useful work. For the earlier 49-update/four-check grammar, 298 pilot ADDs split into 240 mathematical and58 validation-only calls; four of the240 are initial/restart residual norms. That earlier instrumented result is only a count regression, never a timing-comparison arm.
- Each H traversal includes two guard ADD calls and one guard MAX; one final MAX performs terminal consensus. These are reported separately from mathematical SUM values/phases. Guard payload and inactive data lanes are not useful mathematical values.

The original online scalar metrics and the independent original-problem FP64 endpoint metrics are both retained. A scientific nonacceptance remains visible and disables the complete three-arm ranking and all ratios. Custody or input mismatches fail closed. Conditional terminal arithmetic replay is not whole native Krylov trajectory proof.

For three accepted outcomes, the result names the lowest observed resident cycle count and gives pairwise descriptive ratios only. One run per arm provides no variance estimate, hardware speedup, scaling result or universal algorithm ranking. Last-H clocks are retained but explicitly excluded as a matched-vector operator benchmark.

## Tests

The final source tests use the exact already-accepted uncentered result and all its evidence. Synthetic checks reject non-root/wrapped clocks, altered terminal work/phase counts, changed full-CSR padding and input words, mismatched comparison inputs, invalid ACKs and timer cancellation. A failed scientific arm produces no ranking/ratio. Earlier tests-v1 is preserved: its failure identified a local schema assumption (`job` lives in the retained detached launch-intent, not in the package manifest), before any comparison evaluation.
