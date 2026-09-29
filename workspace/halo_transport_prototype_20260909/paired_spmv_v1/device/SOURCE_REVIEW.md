# Paired SpMV source review

Source status: prepared and locally checked. This note does not claim compiler acceptance or device execution.

## Scope of the change

Only the new `paired_spmv_v1/device` tree was authored. The starting pe_halo.csl and layout_halo.csl were copied byte-for-byte from transport v1 before modification. All four third-party collective/license files remain byte-identical to v1.

The new PE source adds 119 lines and removes three relative to transport v1; the layout adds eight export declarations. The removed lines are the introductory comment, the initial local-configuration error accumulator, and the final-phase capture hook. Changes are limited to:

- CSR and arithmetic-output globals/aliases/exports.
- Three two-element FP32 scratch arrays and memory DSDs.
- CSR validation added to the existing configuration gate.
- Local, remote, full-order and combined arithmetic functions.
- A local-pass hook before source0 traffic and a remote/full/combined hook after final-phase delivery.
- Initialization of new output histories and counts.

Text-level function-body checks confirm these original bodies are unchanged: record_error, epoch_errors, capture_epoch, send_next_destination, send_done, recv_done, begin_source_phase and barrier_done. Colors, queues, task IDs, message encoding, poison values, send/receive callbacks, phase order and collective arguments are unchanged. The transport's global configuration barrier now also rejects malformed CSR data.

## Numerical contract

Each row starts two FP32 accumulators at positive zero. Active CSR entries are visited in their original supplied order. The local pass selects combined slots below three; the remote pass selects slots at or above three. The diagnostic full pass selects every active entry in original order.

For each selected entry, its coefficient and both vector words are bitcast from u32 to FP32. The implementation issues:

`@fmuls(arith_product_dsd, coefficient, arith_vector_dsd)`

followed by:

`@fadds(arith_accumulator_dsd, arith_accumulator_dsd, arith_product_dsd)`.

These are separate synchronous operations on two-element memory DSDs. Each lane contains one RHS; there is no reduction across lanes. The combined pass uses a separate FADDS on the saved local and remote contributions. No FMACS or high-level multiply-add expression is used. The chosen forms are documented in the [Cerebras builtin reference](https://sdk.cerebras.ai/csl/language/builtins#fmuls).

The local pass runs after owned values are loaded and before begin_source_phase. Remote, original-order and combined passes run after that PE's last-phase message operation completes, before final capture and its scalar barrier. This establishes a split computation; it does not overlap computation with communication.

The split sum and original-order sum have different FP32 accumulation orders. Each must match its own frozen reference. Equality between those two outputs is not an acceptance gate. With the unchanged fixture, exactly one output bit pattern differs between these orders in host replay.

## CSR validation and counts

H2D uses csr_rowptr[4], csr_slots[14], csr_value_bits[14], all u32. Before arithmetic, the existing coordinated configuration gate verifies:

- First row pointer zero; all four pointers at most14 and nondecreasing.
- Every active combined slot below 3+halo_count.
- Every active coefficient has an exponent other than255, excluding NaN/Inf.
- Every padded entry beyond rowptr[3] has slot65535 and coefficient bits0.

The fixed authenticated fixture uses at most14 entries per owner, so i16 loop conversions follow checked bounds. Negative values cannot be represented in these u32 fields; wrapped invalid values fail the bounds checks. Cross-PE consistency and fixture identity remain host launch gates.

spmv_counts is epoch-major [local,remote,full], counting one selected matrix entry once for the RHS pair. Expected counts per epoch are:

| Owner | Local | Remote | Full |
|---|---:|---:|---:|
| 0 | 5 | 9 | 14 |
| 1 | 5 | 6 | 11 |
| 2 | 5 | 9 | 14 |
| 3 | 5 | 6 | 11 |

All four numeric histories have18 FP32 entries in [epoch,row,RHS] order. SpMV output checks supplement all original bitwise transport and collective gates.

## Local checks and resource implications

A separate host replay of the source's filter/order rules matched all four frozen FP32 history arrays and all nine per-owner counts. It also reproduced the single split-versus-original-order difference. No solver or device runtime was used for this check.

The new source adds476 logical array bytes:128 CSR input bytes,288 numeric history bytes,36 count bytes and24 scratch bytes. The application array total becomes2,356 bytes. This excludes imported state, descriptor storage, scalars, code, alignment and stack. New compilation and ELF inspection are required; previous transport fit does not establish paired SpMV fit.

The new scratch DSD operations are synchronous and run outside local MP activity. No new fabric color, queue or task is allocated by the application. Compiler-assigned DSRs and code resources still require the planned compiler/resource gate.

## Identities at handoff

- New pe_halo.csl: `db735e766d716171967b720b5a3c0e23003ea6e5a54c098ab6e3c48de6f243e8`.
- New layout_halo.csl: `a921d2a24848b23975319fd2561a0c1658c5a8ac33a6efb8ffe279041330ab9d`.
- Preserved v1 pe_halo.csl: `40a6f246ba912b6d4150c88ee7fae7daacfc2df62628e6263e57080800b187c0`.
- Preserved v1 layout_halo.csl: `d8a0bf3f121a7d0cf45a1b4fd9070f3610c5e2f20196194a180909b94538db0e`.
- Extended fixture: `88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db`.

The new compile/simulator attempt belongs to the parent task's bounded launch workflow. This source work performed no SSH, compiler invocation or simulator run and authorizes no retry.

