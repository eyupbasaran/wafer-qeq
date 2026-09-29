# Full 3,000-row resident solver: compile-only fit test

This is a prospective, bounded engineering test. It does not execute a solver,
qualify a runtime, predict convergence or claim a publishable result.

## Question and fixed candidate

Can the already prepared dense resident candidate link across the complete
40-by-25 compute rectangle with the existing 1,024-byte static-memory reserve?
The source manifest is `candidate-v2/dense/manifest.json`, SHA-256
`885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609`.
No source change, smaller matrix, reduced grid, relaxed tolerance, shortened
solver or deleted validation is part of this compile test.

The candidate is a cold frame-997 QEq solve on all 3,000 rows, with three rows
per PE, constrained Jacobi, two-pass projections, period-16 explicit-residual
checks and Neumaier arithmetic for both Hp and Hq. Runtime inputs would be chi
and B, starting q at zero. No saved q55/q48 solution is a solver input. The
existing strict online and independent endpoint criteria remain unchanged.

This source still uses the earlier checked natural operator and its cold CSR
scan. It is not today's prevalidated operator. Dense is selected because the
accepted matched two-H comparison gave it fewer cycles than sparse, not because
that operator result proves a solver-level advantage or global optimality.

## Execution boundary

Reuse the unchanged `experiment_control_v2/control.py`, remote compiler and
bootstrap. Their reviewed hashes are respectively `0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0`,
`c23a577ad702e1fe783ac156cb1a1d9f2fa46842308d60a994aa384161844386` and
`3f8bcc8b9627eab2575bad711a46e8b6e7c649bee59d3dfbb6bd4cfad417d246`.
This generic compile-only controller authenticates all source bytes and geometry;
it does not interpret ABI27 or grant native-runtime admission.

Prepare locally into `dense_compile_v1`, using fresh remote version `v4`:
`/home/ubuntu/qeq-operator3000-20260926-dense-compile-v4`.
Preparation has no network effects. Launch at most once, only after the current
SDK runtime has terminated, all its evidence has been retrieved and its receipt
actually acknowledged, with no other compiler or simulator present. Both local
and remote controls require the complete 1,680-second compile/publication bound
to fit before 19:00 UTC today; therefore do not launch at or after 18:32 UTC.
If those conditions are absent, preserve the prepared candidate unlaunched.

The compiler has a 1,200-second bound, two workers and no automatic retry.
No simulator, runtime, physical hardware, cleanup, VM resize or VM shutdown is
part of this operation. Preserve success, failure and partial linked evidence
exactly and acknowledge only after complete local retrieval.

## Decision

A compiler or memory failure is evidence against this exact source composition.
Attribute actual section/symbol growth before proposing a source change. Do not
infer all-grid memory from one owner or from declarations alone.

A successful compile is only a static stored-image milestone. Require complete
all-owner initializer attribution, unchanged inputs/source, and reserve checks
before reporting that result. Native ABI27 lifecycle, scalar arithmetic,
stack/runtime behavior, endpoint validation and an appropriately budgeted full
solve remain separate work. No current two-H runtime adapter may launch it.
