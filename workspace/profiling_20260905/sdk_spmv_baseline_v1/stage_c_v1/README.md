# SDK-derived native SpMV: first compiler qualification

## Outcome, 2026-09-08

The single planned compiler invocation failed with exit 250. The SDK compiler emitted 128 WSE3 `fabric_color` deprecation warnings and ended at an internal MLIR `Attribute::cast<StringAttr>` assertion. The worker stopped at that compile gate. It did not invoke `cs_python`, the simulator session, or any of the eight planned scalar SpMV calls. There is no accepted build, numerical result, timing result or new speedup from Stage C.

The output-queue/color API is the leading compatibility hypothesis, not a proven diagnosis of the internal assertion. The source still gives colors on output DSDs and shares output queues across algorithm phases. Removing those fields alone would not define the required queue-color behavior. See [the compiler log](evidence-v1/logs/compile-candidate.log), [the captured exit record](evidence-v1/logs/compile-candidate.json), and the source-backed [failure review and next-port design](COMPILER_FAILURE_REVIEW.md).

## Work completed

- Added a simulator-only SDK adapter, one-session lifecycle, blocking transfers, eleven-array/two-RPC allowlist and poisoned download buffers.
- Added exclusive durable capture of every completed download, grouped raw evidence, numerical pair reports, and failure records. Repeated event 001 has separate pair-indexed reports.
- Created an explicit WSE3 correctness port: remove unused synchronization and move the conflicting input queue from 1 to 5. The complete SpMV PE, including the Stage-B bounds correction and arithmetic, remains byte-identical to Stage B. This is a modified SDK-derived candidate, not an unmodified official SDK baseline.
- Passed 48 local source/adapter/runtime tests before freeze and an independent prelaunch review. A further 16 local mocked transport checks passed; those later tests are outside the frozen package and are not VM or simulator evidence.
- Revalidated unchanged Stage-A inputs and the Stage-B exact-rational numerical policy, packaged 74 files, and deployed once to a fresh namespace on the newly supplied host.
- Retrieved and hash-verified 81 evidence files. No prior source, dataset, campaign evidence or presentation version was overwritten or removed.

The validation workflow kept source tests, compiler acceptance and observed numerical acceptance as separate gates. A passing host test suite is not a passing device experiment.

The separate offline `analyze_evidence.py` reauthenticated this failed evidence and correctly rejected it without writing a success artifact. Its prepared successful-run numerical verification path remains unexercised because Stage C produced no runtime output. Captured source bytes are executed without import-loader cache writes so evidence stays read-only even when the analyzer is imported.

## Identities

| Item | Identity |
|---|---|
| Host used | `ubuntu@13.48.56.68` |
| Fresh namespace | `/home/ubuntu/qeq-sdk-native-correctness-20260908-v1` |
| Deployment intent UTC | `2026-09-08T17:56:33.376061+00:00` |
| Package manifest SHA-256 | `bca02be2a8ddb532ba1449eafe2999160858e901b7ad46c176820bcbf5e3b66a` |
| Package archive SHA-256 | `94afc29f1b6a435eaf1559c88863843271a8b04136f219473a72b708f27823f0` |
| Retrieved archive SHA-256 | `e53e33a16319314f328f8395c3be19324787fab1ba7d708a6f204dfe23a2b3fd` |
| Compiler log SHA-256 | `c6206e2afcadd8dd6ddf04da36ee377302db4bca41508a86a9aab03b8150b02b` |
| Compiler invocations / simulator calls | `1 / 0` |

The worker's 3.726-second command wall duration is a custody/timeout diagnostic, not a kernel performance measurement. The post-run status check found no worker process. The VM was left on; the user requested a shutdown reminder rather than automatic shutdown. A one-time local reminder is scheduled for 22:00 Europe/Istanbul on September 8, conditional on whether experiment work still needs the VM.

## Next decision

Complete a bounded output-queue/color API port review before another compile. Preserve this failed candidate/package/evidence unchanged and use a distinct version for any correction. Compare fixed per-direction output queues with explicit microthread allocation against safe queue-flush/color-change transitions. A DSD-completion callback alone does not prove the output queue has drained. Preserve arithmetic, packet order, control packets and repeated-call reset; keep every existing numerical threshold unchanged.

If the baseline requires a broad algorithm rewrite, reassess how faithfully it represents the official implementation. PCG-ready input redistribution, equal-work timing and genuine larger chemistry remain open. This compatibility work does not change the previous 6.3771% R3 engineering gain or establish publication-level novelty.
