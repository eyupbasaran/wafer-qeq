# SDK versus prevalidated row-owned implementations

This specification precedes the SDK runtime result. The comparison reader has no SDK outcome, predicted cycles or placeholder native evidence. It runs locally and never launches, acknowledges or modifies an experiment.

## Required evidence

1. The actual SDK `final` release from the reviewed native auditor, with an explicitly supplied SHA-256. A pre-ACK result, compile result or host-driver readback alone is insufficient.
2. The exact terminal SDK receipt and actual ACK, joined to the release. The reader rechecks captured ACK response/transport identities and receipt-bound raw clocks, inputs, metadata and aggregate capture.
3. The accepted and acknowledged prevalidated dense/sparse pair, pinned at `c53d7928e659153613aaab822867ed9f63910c5d1a5194b41eee884de9f4cd01`.
4. Exact q55 then q48 input words in original coordinates for all three arms. The SDK seed-0 and geometric permutations are inverted using the frozen coordinate oracle; all 6,000 words must agree. The represented matrix is the same frame-997 H32 matrix already established by the separate source/initializer proofs.
5. Existing primary gates: exact Neumaier-reference outputs for dense/sparse and exact gamma117 acceptance for SDK. The frozen fixture also establishes that the Neumaier outputs satisfy the common gamma117 rule.
6. A receipt-bound unchanged secondary QEq product-quality screen for every arm. The supplied SDK report hash must be explicit; its source, coordinate oracle, thresholds, inputs and capture must match. If it fails, this reader produces no quality-qualified ratio artifact. Its failure remains scientifically reportable; no tolerance is adjusted.

The reader consumes the native auditors' release authority; it is not an independent reimplementation of the complete compile/runtime custody audit or numerical-quality screen. Exact source identities and provided final-release identities make that dependency explicit.

## Admissible ratios

Primary: common-root BOOT-before-broadcast to second-DONE-before-broadcast cycles. For each row-owned arm, report `SDK cycles / arm cycles` and `(SDK cycles - arm cycles) / SDK cycles`, alongside the integer cycles. A ratio above one means that row-owned implementation took fewer cycles. Label it an **observed instrumented whole-implementation ratio on this fixed two-use workload**.

Secondary: SETUP-consensus-complete to second root DONE, or first-H entry to second root DONE. Both include the two complete H applications and their remaining protocol work. Keep the same common endpoint and same-root arithmetic. These intervals help separate startup from execution, but are not pure SpMV-kernel measurements.

All arms exclude the initial BOOT reduction, final DONE broadcast delivery tail, host prevalidation/transfers and compilation. SDK additionally records per-epoch histories: the first history copy is inside the primary interval and its final history copy is outside. Do not estimate and subtract that overhead. Compare the implementations actually measured.

Do not compare SDK's combined native communication/arithmetic interval to a row-owned distribution-only or row-only interval as though they represented the same work. Do not substitute simulator host seconds for device cycles, sum maxima from different PEs, or treat two different inputs as repeated trials.

## Interpretation constraints

| Difference | Permitted interpretation | Unsupported claim |
| --- | --- | --- |
| SDK seed-0 2D blocks versus geometric row ownership | Same original matrix and vectors; different complete implementations | Partitioning alone caused the difference |
| Ordinary SDK accumulation versus scalar Neumaier | Both meet their unchanged gates and the shared secondary quality screen, if passed | Equal arithmetic cost, bitwise arithmetic equivalence or equivalent solver behavior |
| Different collectives, lifecycle instrumentation and history retention | Software overhead stays in measured scopes | A pure network or hardware advantage |
| Prevalidated static-data assumptions | Each disclosed policy is respected | Equivalent arbitrary-corruption detection to the old checked/debug policy |
| Nearby q55/q48 vectors | Exact inputs and protocol sequencing are observed | Gamma117 independently proves epoch identity or general reset/liveness correctness |
| One matrix/frame and one observation per arm | A bounded engineering result | General scaling law, tuned-SDK superiority, full-QEq speedup or publishability |

The SDK seed-0 layout was an earlier memory/load-balance improvement over identity, not an established optimum. The comparison is against this SDK-derived implementation, including its bridge and bounds correction, not every possible Cerebras SDK optimization.

The secondary screen uses supplied CPU charge checkpoints and captured Hq. It does not run device residual projection, reduction, norm, stopping or a solver iteration. A screen pass does not establish an accepted QEq solve. `numerical_epoch_identity_proven=false` remains explicit because swapping the nearby epoch products can satisfy gamma117.

## Local invocation after actual release

```text
compare.py --sdk-release ACTUAL_FINAL_RELEASE.json --sdk-release-sha256 REVIEWED_SHA --sdk-runtime-root ACTUAL_RUNTIME_FOLDER --sdk-quality ACTUAL_SECONDARY_SCREEN.json --sdk-quality-sha256 REVIEWED_SHA --output sdk_comparison_readout_v1/FRESH_RESULT.json
```

The output must be a fresh direct child of this folder. Missing or mismatched evidence fails before output creation. The reader preserves all prior evidence. Tests use in-memory synthetic schema records only, plus read-only joins to the existing accepted dense/sparse pair; they do not fabricate an SDK release or ACK.
