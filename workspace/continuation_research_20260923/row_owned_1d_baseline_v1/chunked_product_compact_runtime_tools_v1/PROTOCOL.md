# Compact one-product readback preview

This source-only adapter targets the frozen 40-by-25 chunked-product operator, manifest `cbc3c64b1a156761974d2a7e106a47296753a2a11e21b404c085317fb84b0208`. It does not prepare operational controls, select a wall limit, compile or launch anything.

## Fixed readback change

Keep the bottom-right PE `(39,24)` full 3,000-word gathered-vector sample. Omit the other seven samples: `(0,0)`, `(39,0)`, `(0,24)`, `(19,12)`, `(20,12)`, `(9,6)`, `(30,18)`. Every non-replica read stays in the same order, including the first post-launch `final_input_bits` read. The complete capture has **19 D2H records**, 552,000 widened wire bytes, three H2D calls totalling 32,000 bytes, one simulator session and one external `start`. Five simulator threads remain fixed.

All 3,000 output words, all-PE status/config/input echoes, collective words, all timestamp words and before/after matrix prefixes remain checked. Only **one of 1,000** gathered-vector replicas is sampled. Neither the old eight samples nor this one sample proves every replica or full runtime matrix persistence.

The independent FP64 q55 numerical screen is byte-identical to the parent helper. Acceptance additionally requires the prospective all-3,000-word output hash `8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60`, from baseline runtime receipt `e97664e914cf54fa16d130ad0e3401a274578cac61be70a9103272b1f112dacc`. This is an operator screen, not a full QEq solve. Local capture success never establishes native execution or custody.

## Timing and bound policy

The root interval remains before READY broadcast to before DONE broadcast, including gather, row arithmetic and finite-vector checks. Only that unchanged interval supports a matched cycle comparison after complete custody. Host session durations now have different diagnostic readback coverage and must be reported separately.

Saved exact-gather capture `exact_gather_runtime_control_v1/runtime-v1/retrieved/output/capture.json` (SHA-256 `69fec043f7461414c68106078523c794894b3fab57d6f8177b1ae784685deb88`) attributes 744.103395632017 seconds to the seven omitted calls, and 114.70138849700015 seconds to the retained sample. Exactly 84,000 wire bytes are omitted. These are historical observations, not guaranteed future savings or pure compute time. The parent first queued D2H included the kernel wait plus transfer.

`bounds.operation_bounds(runtime_seconds)` requires an explicit integer at most 2,400; there is no default. It returns the established margins: runner +180 seconds, outer +240, transport +480 and planning envelope +900. The last margin includes local retrieval/verification and a separate ACK reservation; it does not itself enforce an ACK deadline. Root must freeze a chosen limit before launch and check that the whole envelope fits the remaining 10:00 Istanbul horizon. No automatic launch, retry or extension is authorized by this preview.

## Deferred operational admission

`compile_admission.py` binds only a future actual successful `chunked_product_recovery_compile_v1` receipt and exact ACK, with the original CSR/ELF report gates and VM-on/no-live-workload checks. No receipt is fabricated or selected. Before any future operation, the outer preparation must additionally replay all ELF/matrix initializer checks against those authenticated files and bind the complete build, sources, inputs and this driver. After retrieval, exact runtime receipt + closed raw inventory + ACK must be joined before any native-qualified result. This directory intentionally has no operational controller or preparation entrypoint.

`derive.py --materialize-source-only` creates only the local derived source files and their diff/identity record. It is exclusive and preserves every parent file. Tests use synthetic SDK calls and exact immutable fixture loading, with no scientific product computation or simulator.

## Current blocker, recorded after source preparation

The 05:32 UTC read-only observation of the preceding full runtime found a terminated `FAIL_RUNTIME` operation with `BrokenPipeError(32)`, no returned output/result and no retrieval receipt. Consequently the existing recovery-aware successor compile gate cannot complete. This preview does not bypass that gate. A separately reviewed failure-closure and successor admission path is required before any operational use; changing that binding would require a new reviewed source version. No successful chunked compile is currently asserted.
