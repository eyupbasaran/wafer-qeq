# Independent local fixture, driver and runner review

2026-09-10. No SDK, compiler, simulator, SSH or physical device was invoked.

## Verdict

The scoped **host fixture, readback driver and mocked runner checks pass**. This does not clear the complete launch: the separate architecture review identified that `reset_body` calls `mp.init` after READY without an all-PE initialization barrier before a sender can enter transport. Parent has paused scalar-v1 launch and preserved its package pending a fresh source correction. These host results must not be interpreted as a protocol-liveness proof.

## Independent input and numerical checks

The reviewer reconstructed the principal `H32[0:192,0:192]` directly from authenticated full source CSR SHA-256 `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`.

- All 7,180 coefficient bits and global columns matched; stable local-first partitioning, row pointers, split indices and inactive padding matched independently.
- Both global vectors and owned scalar placement were checked by explicit `owner=x+8*y`, `row=3*owner+lane` indexing. Retained compact owner/schedule arrays matched the authenticated parent fixture.
- All 384 exact dyadic row references and absolute-product sums were rebuilt from source coefficient/vector values. The common product quantum, absence of subnormal cancellation intermediates under that quantum, and conservative no-overflow bounds passed.
- The exact common bound uses `k=max(34,2*row_nnz+1)`; maximum k was 131. The saved separate multiply/add local-then-remote oracle passed, with maximum error/bound approximately 0.04454.
- All six epoch/mode/input configurations, cumulative completion state, no-op sentinel/staging reset, and collective expected arrays matched their stated contracts.

This is a 192-row principal-submatrix SpMV fixture, not a physically standalone 192-atom QEq system or a full-water solver.

## Driver tests

[Seven test methods](evidence-v1/result.json), with multiple negative subcases, passed. The fake runtime independently used explicit column-major coordinate loops rather than the driver's reshape helper. It checked all-u32 staging, fresh poisoned receive destinations, six dynamic input epochs, 138 raw records, 168 operations, 344 stage markers and **146,816 returned words**.

Negative controls covered partial D2H preservation and final stop; load/run/launch/stop exceptions; skipped writes; initial/final static echoes; postcall dynamic input changes; stale cumulative completions; an incorrect last no-op reset; each exact output field; invalid numeric values and exact-bound violations; malformed/nonroot/nonpositive timestamp intervals. A one-ULP alternate arithmetic result inside the exact bound was correctly accepted while recorded as a split-reference bit difference.

The initial review suggestion to enforce cross-epoch timestamp monotonicity was withdrawn after reading `pe_halo.csl:630`: `enable_tsc()` executes at each entrypoint before PRECHECK/READY. Its contract forbids resets **between an epoch's endpoints**, not across epochs. Equal positive per-epoch intervals can be valid. A positive fake test now confirms this; no erroneous cross-epoch condition was added.

Reviewed driver SHA-256: `d6735b22450bf13747dfba4abaddd173059a1491dc76938557dfe721560de00a`. Fixture manifest SHA-256: `28a40b540611ad585286c59fddebfb899ba412eb1a482285d87d64fee2b0c986`; bundle SHA-256: `0c291438300ad21488e60f321a47d49319909f2d9ce3ca0e984f09ba8a479b2f`, 93,628 bytes.

## Runner/launcher checks

[Six mocked watchdog/process tests](runner-evidence-v1/result.json) passed: one successful process, nonzero exit without retry, no launch after deadline gate, sim.log size termination with evidence preservation, monitor-exception process-group termination, and successful no-trace inventory. All process calls were test doubles; actual process count was zero.

Read-only orchestration review found the intended one 180-second compile followed conditionally by one 600-second runtime, static memory and exact input gates, and bounded 870-second runner/1,020-second SSH envelopes with launch margins. Sampled trace/log thresholds are termination thresholds, not hard filesystem quotas. The unchanged ELF gate explicitly avoids claiming stack/runtime/routing coverage or authoritative destination decoding. Actual compile/runtime qualification is still required after the source liveness prerequisite is addressed.

The validation checklist separated exact host correctness from device scheduling and timing claims. No fixture regeneration or numerical rerun is needed solely for a source-only barrier fix; new source/driver identities and any changed expected collective fields still require their own review.
