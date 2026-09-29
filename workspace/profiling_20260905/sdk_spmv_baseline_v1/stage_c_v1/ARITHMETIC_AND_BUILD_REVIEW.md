# Stage-C arithmetic and WSE3 build review

The explicit WSE3 correctness port is ready for the bounded compile-and-output qualification. It has passed source-only checks; compilation, allocation and device output have not been observed in this review. This is an SDK-derived baseline with a disclosed bounds correction and WSE3 resource port, not the unmodified official example or a measured performance baseline.

## Source identity and resource correction

The official `rel-sdk-2.10.0` branch is pinned at commit `06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1`. Stage A and the Stage-B one-past-count correction remain preserved. The new `port_wse3.generate_port()` authenticates the frozen Stage-B generator and the complete vendor inventory, returns a new in-memory 11-file source tree, and changes only `src/kernel.csl` and `src/layout.csl` relative to Stage B. All 16 replacements have per-step byte offsets and before/after hashes; reversing the ledger reconstructs their exact Stage-B bytes. No preserved file is written.

The original kernel assigns SpMV input queues `[4,1,6,7]`. Queue 1 conflicts with the documented WSE3 memcpy command input; memcpy also reserves input/output queue 0. The new kernel removes the unused allreduce synchronization module, its temporary scalar and reference-clock RPC/export state, and moves the south receiver from input 1 to the now-free input 5. SpMV input queues are `[4,5,6,7]`; output queues remain `[2,3]`. These queue reservations are stated in the official [debugging guide, memcpy section](https://sdk.cerebras.ai/debug/debugging#interpret-logs-for-programs-with-memcpy) and the [earlier SDK documentation](https://cerebras-sdk-docs-140.netlify.app/debug/debugging#interpreting-logs-for-programs-with-memcpy).

Input and output queue namespaces are distinct, but implicit microthread IDs follow the highest-priority fabric operand's queue ID. Keeping these six SpMV queue IDs disjoint therefore also avoids introducing an implicit microthread collision between concurrently active directions. The relevant rule is documented in [WSE3 microthread IDs](https://sdk.cerebras.ai/csl/language/microthreads_wse3#relationship-between-microthread-ids-and-queue-ids). The port retains SpMV colors 1–6 and local task IDs 10–20 and 24–26; none overlaps the documented memcpy colors 21–23 or local tasks 27, 28, 30. No task or DSR assignment in the SpMV PE is changed.

The numerical buffer exports and `f_spmv` are unchanged. `f_enable_tsc` is retained because the original PE records internal timestamps. The standalone `f_tic`, `f_toc`, `f_memcpy_timestamps` and `time_buf_u16` remain for minimal source scope, but Stage C must not call/read them for performance evidence. `f_sync`, `f_reference_timestamps` and `time_ref_u16` are removed. The allreduce source files remain archived but are no longer imported by the compiled kernel/layout. Legacy comments naming the original queue or removed color map remain nonbinding comments; actual queue parameters and task declarations are covered by tests.

The PE's original output DSDs specify both `fabric_color` and output queue, and reuse queues 2/3 for different algorithm phases. This port leaves that mechanism unchanged. Its compatibility with the pinned SDK2.10 WSE3 compiler remains a compile gate; this review does not infer that a successful source scan establishes output-queue lowering or runtime liveness. Any compiler failure should be preserved and diagnosed before considering a separately reviewed correction.

## FP32 acceptance and its limit

The reviewed official [type documentation](https://sdk.cerebras.ai/csl/language/types), [arithmetic builtins](https://sdk.cerebras.ai/csl/language/builtins) and [compiler options](https://sdk.cerebras.ai/csl/csl-compiler) describe FP32 operations and target selection. I did not find an explicit guarantee for the default scalar FP32 round-to-nearest-even behavior of the exact SDK2.10 compiler/image. Floating-to-integer conversion rules do not establish that guarantee. Current online documentation is supporting context, not a substitute for the pinned image's behavior.

The frozen Stage-B numerical policy remains unchanged. Its forward-error derivation assumes rounding to nearest (or tighter errors), one consumption of each term, and the inspected arithmetic graph: one product, at most 7 local additions, one north/south merge and at most 15 owner additions. The conservative per-term depth is 24. The exact dyadic-grid certificates for the three selected vectors have minimum product-grid exponents −96, −109 and −118. Together with the frozen overflow bound these exclude underflow/overflow under the stated arithmetic model, including cancellation. The inactive column is checked separately as zero. The queue port changes none of these arithmetic operations or model inputs.

A completed Stage-C run can establish that these selected device outputs satisfy a prespecified exact-reference error criterion and the zero/repeated-call checks. It cannot prove universal RNE behavior, validate every possible matrix, or establish end-to-end QEq accuracy. The evidence should say “the selected outputs pass the frozen criterion,” while retaining the arithmetic assumption for the formal bound. A new FPU microcampaign is unnecessary for that limited empirical claim. No tolerance relaxation or post-output threshold selection is justified.

## Minimal compile and allocation gates

The reviewed worker compiles the new source once from `source/benchmarks/spmv-hypersparse/src` with the pinned SDK launcher/image and this argument structure:

```text
cslc ./layout.csl --arch=wse3 --fabric-dims=22,9 --fabric-offsets=4,1
  --params=nrows:105,ncols:105,pcols:15,prows:7,max_local_nnz:105,max_local_nnz_cols:7,max_local_nnz_rows:15,local_vec_sz:1,local_out_vec_sz:1,y_pad_start_row_idx:15
  --memcpy --channels=1 --width-west-buf=0 --width-east-buf=0
  -o <fresh-build-root> --out-routes
```

The [official compiler reference](https://sdk.cerebras.ai/csl/csl-compiler) requires explicit `--arch=wse3` to avoid its WSE2 default and documents these fabric, parameter and memcpy options. The 15×7 compute rectangle fits within 22×9 at offset (4,1), including the standard unbuffered memcpy border. `--out-routes` adds diagnostic output, not an arithmetic change. No physical endpoint is supplied.

After successful compilation, require the exact parameter echo and 105 compute ELFs with the expected coordinate set, a complete hash/size build inventory, and nonempty allocated low-address sections on every PE. Reuse the authenticated historical `memory_inspection.sections()` function, not its old hardcoded campaign CLI. Every low-address allocated section must end at or below 48 KiB, and sorted nonempty intervals must not overlap. Preserve per-PE section reports, `.text`/`.bss` sizes where present, maximum high-water, and all build hashes. Higher-address configuration sections are excluded by this established classifier; this is an allocated-section check, not a dynamic stack bound or complete DSR-liveness proof. Subsequent bounded runtime completion and input/output checks remain necessary.

## Local verification and pins

All 11 `test_port_wse3.py` tests passed locally: deterministic generation, complete inventory, exact reversible edit ledger, source and generator corruption rejection, queue/microthread disjointness, compiled-module removal, unchanged numerical ABI, and task/color census. These tests import no SDK and run no compiler or simulator. The validation skill guided the separation of source, build and numerical claims.

| Artifact | SHA-256 |
|---|---|
| `port_wse3.py` | `7da1a76f5a45cc2411c4d3fbdfcbce02a996ef40a9bfc89e68130e1c86dfadf4` |
| `test_port_wse3.py` | `f937b4d3b017198fc19cde91feb53106a06d0fbd7dc759a5272fe88067a6b553` |
| Generated `src/kernel.csl` (6369 bytes) | `2a4a8abb6b4662c02975cc728bc3fe1d8dab5a2e62e7f3b11c8910682c8ac61b` |
| Generated `src/layout.csl` (5629 bytes) | `643635ed9466da29d8678c4c0190bd58b4a026f49feae557eb9f7f312c99ed50` |
| Unchanged Stage-B `hypersparse_spmv/pe.csl` (80261 bytes) | `906f802694dc6e7000a2d72b83406a964401edc426da59f83a8603ad4ccdbf3a` |

Source review: passed for the explicitly derived correctness port. Compiler/resource and empirical numerical qualification: pending, with no remote action performed by this reviewer.
