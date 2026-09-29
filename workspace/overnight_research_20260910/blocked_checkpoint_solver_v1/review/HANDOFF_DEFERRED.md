# Independent review handoff: deferred source trajectory

The parent deferred the optional source trajectory at the fixed04:25 UTC review deadline. This is a scheduling/review deferral, not a scientific failure. No actual matrix was evaluated, no source trajectory was run and no actual saved-output audit was invoked by this reviewer. No further tests are pending execution tonight.

## Prepared and reviewed

The new core retains the old iterate, projection, preconditioning, candidate-trigger and restart logic. Its only new numerical action is the fixed40-block checkpoint product, with complete block partials and additional arithmetic counters. The independent trace adapter derives row/block segments directly from canonical full CSR positions, rather than reusing the producer's40 sparse column slices. It verifies each saved Krylov product, each block partial, each online field, first candidate, update transitions, restarts and count snapshot. Canonical H32-as-FP64 checkpoint quality is audit-only; no reference solve or extra reference multiplication is requested.

The prepared actual auditor authenticates source, bundle, preceding association gate, budget ledger, source process disposition and case closure. It checks all pre-checkpoint update fields through update16 against the preserved full-row trace. It reuses the already qualified H32 reference. Old reference-audit schema and old trace path were checked without loading or evaluating actual source arrays.

An RSS sampler and output-size guard enforce sampled2GiB limits, and the callback runs at each update and before/after checkpoints. These sampled limits cannot interrupt an individual stalled NumPy/file call; an outer one-child timeout/kill/reap wrapper is still required.

## Remaining gates before any source run

1. Finish and independently review the narrow bounded actual-audit wrapper, including remaining60-second aggregate allowance, fixed source cutoff, ten-second cleanup reserve, final write charge and full child CPU accounting. No such wrapper was launched or finalized here.
2. Read the final guard additions and test their RSS/output failure paths. The recurrence tests passed after adding the callback; those tests use its default no-op callback and therefore do not qualify the Windows sampler's failure paths.
3. Pin the final producer harness and fresh audit wrapper, bind source-result hashes after the sole authorized source case, and obtain the parent's explicit saved-audit authorization. Never execute this audit against incomplete output.

The complete-trace auditor accepts a captured candidate/cap/zero branch; numerical-breakdown evidence is preserved as an adverse disposition and is rejected by the complete-trace success path. It does not fabricate missing history. If a breakdown occurs, review the saved partial trace under a separate explicit scoped audit rather than claiming complete verification.

## Frozen reviewer files and completed synthetic tests

- `audit_actual.py`: `3ef06d5b88a6edc77e246181b0c7b99cdf5372b8c07ae15cce82dadca366c57f`
- `audit_trace.py`: `27babda1b50ba8bbb0d4c30b15b0f0e5ca0c4f60f7eaa96b70c37f06b4badd9c`
- `independent_association.py`: `7cdaacf1cfa5dbf5cb9f5d5203afb1d22cdad88369a815eb25f47480eacf828c`

`trace-tests-v1` passed four groups; `custody-tests-v1` passed two; `trace-tests-v2` passed four after the guard-hook addition. They used synthetic diagonal data or tiny fake metadata only. Across these three invocations:1.5 reported whole-process CPU seconds and2.0105954 measured outer-wall seconds. A conservative3-second charge covers these reviewer tests in the new inclusive allowance. Do not reset or silently reuse the unused source allocation.
