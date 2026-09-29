# Current multirow backend: code and memory audit

## Decision

The unchanged custom backend cannot accept water3000. Its compiled layout explicitly fixes N=105, maximum offdiagonal degree=66, 128 trace records, and either one row on 15×7 PEs or three rows on 7×5 PEs. Its host qualification enforces the same values.

Even if those guards were generalized without changing storage, six and twelve rows per PE are excluded by three retained bulk buffers alone: global-padded ELL, the replicated two-RHS vector, and permanent solve traces exceed 49,152 bytes. Three rows leave 6,304 bytes after those buffers and only 5,766 bytes after the declared array inventory. The historical unroll2 executable's text alone is 23,396–23,712 bytes. That is strong engineering evidence against a direct port; historical text is **not** a proved lower bound on a differently parameterized future image.

Reordering the exact same matrix cannot reduce this backend's global ELL allocation or full-vector gather. The current implementation has no sparse-halo transport or block-preconditioner storage. Counts for those designs must be labeled proposed, independently from this backend.

## Scope and source identities

This was a local, read-only inspection of preserved source, hashes, source-qualified CSR, and existing ELF bytes. No SSH, compilation, simulator, SDK runtime, or scientific solve was performed. Only this audit and its JSON companion were created. No applicable AGENTS.md was found in the checked workspace/ancestor and task directories.

The JSON companion contains all 86 top-level global declarations with source line numbers, 20 allreduce-module global declarations, authenticated file identities, per-PE ELF hashes/section ends, and formulas.

Source references below use these exact workspace-relative paths:

- **S:** `profiling_20260905/multirow_v1/unroll2_v1/evidence-v1/generated/pe_unroll2.csl`
- **L:** `profiling_20260905/multirow_v1/unroll2_v1/evidence-v1/generated/layout_unroll2.csl`
- **A:** `profiling_20260905/multirow_v1/unroll2_v1/evidence-v1/generated/third_party/cerebras_allreduce/pe.csl`
- **P:** `profiling_20260905/multirow_v1/packing.py`
- **D:** `profiling_20260905/multirow_v1/unroll2_v1/run_unroll2.py`

S and L hashes match their source manifest and retrieval manifest. All 70 fresh control/unroll2 compute-PE ELFs plus seven generated-source/support files were reauthenticated against the preserved retrieval manifest. The original parent R3 ELFs were independently parsed and hashed; their section sizes match fresh control, but their file hashes differ, so byte identity is not claimed.

The exact source CSR hash is `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`; the source-vectors hash is `48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49`. Both match `water3000_source_qualification_20260909/v1/validation-v1/validation.json`. Qualification concerns one timestep-zero source frame and does not establish chemical generality or device execution.

## Exact storage contract

Let R be rows per PE, D the single globally compiled maximum **offdiagonal** row length, N the row count, and G the maximum gather records. FP32 and u32 elements each occupy four logical bytes; u16 elements occupy two.

| Allocation | Element count / logical payload | Source |
|---|---:|---|
| ELL columns and values | R×D u32 + R×D FP32 = 8RD bytes | S:64–65 |
| diag, row_length, q_local, inverse_diagonal, row_ids | 5R four-byte elements = 20R bytes | S:62–77 |
| rhs_local, x_local, r_local, z_local, p_local, ap_local, fresh_r_local | Seven two-RHS arrays = 56R bytes | S:66–75,139 |
| global_vector | 2N FP32 = 8N bytes | S:86 |
| p_trace and ap_trace | Each 2RG FP32; together 16RG bytes | S:142–143 |
| gather_trace_words and active_trace | 6G u16 + G u32 = 16G bytes | S:141,144 |
| sync_value, collective, diagnostics, metrics, stats, status, probe_dot, path_audit | 64 four-byte elements = 256 bytes | S:59,78,87,105,118,123,126,140 |
| Seven timestamp arrays | 27 u16 elements = 54 bytes | S:128–134 |

The declared array-payload sum is:

`8RD + 8N + 76R + 16(R+1)G + 310 bytes.`

This is a logical source inventory, not a prediction of compiled BSS. Some timestamp temporaries are optimized or scalarized. Conversely, real allocation also contains padding, scalars, descriptors, library globals, code and task tables.

Additional top-level declarations are four i16 state/counter globals, thirteen FP32 solver-state globals, seven bool globals, and 28 pointer aliases. Two source DSD constants fill the global and collective vectors. Pointer aliases do not duplicate their target arrays: `gathered_p_ptr` and `global_vector_ptr` both refer to `global_vector` (S:180–183). Compiler allocation must determine which scalars/pointers/descriptors survive and their alignment. A historical bool object occupies two bytes and many such objects have four-byte address spacing; an ABI-wide one-byte-bool assumption would be wrong.

All trace capacity is allocated and initialized before the solve (S:1295–1316). Stopping after fewer iterations does not shrink the arrays. Trace overflow and max-iteration guards remain active (S:346–349,1350–1351). Removing traces, shortening capacity, or reusing their storage is a separately changed backend and validation contract.

The imported allreduce module adds a timestamp buffer, pointer, ten-i16 state sequence, scalar state/counters, receive/send DSDs and control-wavelet words (A:180–227,255–282,353–428,576–577). It operates directly on the caller's vector; it does **not** allocate another N-vector (A:255–263,531–537). SDK memcpy globals and a resident command-stack array are visible in the compiled symbol table. They are included in ELF section totals, not separately added again.

## Water3000 substitution, without a new backend

The exact CSR has 1,259,866 entries, including 3,000 diagonal entries. Its maximum row length is 445; the separate diagonal therefore leaves D=444. Minimum offdiagonal degree is 385. Zero-based rows 1431, 1781 and 1886 attain D.

Global ELL padding allocates 3,000×444=1,332,000 offdiagonal slots for 1,256,866 actual offdiagonal entries: 75,134 padded slots. A simultaneous row/column permutation preserves this global maximum. Every PE receives the same R×D allocation even if its local rows are shorter.

| Hypothetical rows/PE with unchanged storage | 3 | 6 | 12 |
|---|---:|---:|---:|
| ELL columns + values | 10,656 B | 21,312 B | 42,624 B |
| Full two-RHS gather | 24,000 B | 24,000 B | 24,000 B |
| Permanent trace, G=128 | 8,192 B | 14,336 B | 26,624 B |
| **Three bulk buffers only** | **42,848 B** | **59,648 B** | **93,248 B** |
| Other declared local-row arrays | 228 B | 456 B | 912 B |
| Declared fixed arrays | 310 B | 310 B | 310 B |
| Declared array payload | 43,386 B | 60,414 B | 94,470 B |
| Remaining before code/other globals/stack | 5,766 B | −11,262 B | −45,318 B |

These are uniform per-PE allocations under the stated global ELL contract, not a sum of maxima from different owners. R=6 and R=12 bulk-buffer exclusions do not depend on estimates of compiler overhead. For R=12, ELL plus full gather already needs 66,624 bytes even if all traces were removed.

A u16 column array would be a code/ABI change. It is not the implemented u32 representation and cannot be credited here. Likewise CSR's per-owner nonzero count, unique halo inputs, compressed routes and block factors cannot replace current arrays in an accounting table without an explicit new design.

## Compiled code and static evidence

All values below are read from SHF_ALLOC sections whose address is below 49,152 bytes. Every nonempty low-address section was checked for in-range end and pairwise nonoverlap. SDK routing/configuration ELFs and high-address hardware configuration sections are not charged as compute-PE SRAM.

| Existing CHO105 R3 image, 35 compute PEs | Original parent | Fresh control | Unroll2 |
|---|---:|---:|---:|
| .text range | 24,456–24,772 B | 24,456–24,772 B | 23,396–23,712 B |
| .bss range | 11,560–11,572 B | 11,560–11,572 B | 11,560–11,572 B |
| .data range | 120–124 B | 120–124 B | 120–124 B |
| .data.lo range | 96–104 B | 96–104 B | 96–104 B |
| .task_table | 1,024 B | 1,024 B | 1,024 B |
| Maximum allocated section end | 37,600 B | 37,600 B | 36,544 B |
| Budget minus maximum section end | 11,552 B | 11,552 B | 12,608 B |

Worst observed sections belong to `out_6_0.elf`. For unroll2 they are: .data.lo [0,104), .text [104,23816), .data [23816,23940), .bss [23940,35512), an eight-byte gap, then .task_table [35520,36544). .data.hi has zero size. These sections demonstrate why separate maxima must not be naively summed; the JSON preserves actual per-PE section ends.

Representative symbols confirm the source's CHO105 allocations: each ELL array 792 B, global vector 840 B, each direction/product trace 3,072 B, gather timestamps 1,536 B, and active trace 512 B. The symbol `sys_mod.sys_mod.sys_mod.stack_u32` has 128 bytes and `stack_last` two bytes. This is a static SDK command stack, not a bound on all task/function call-stack demand. ELF section-end headroom cannot certify a future water image's complete fit.

## Ownership, communication and integer limits

- L:36–48 fixes N=105, D=66, G=128, replacement interval eight, color eight, and the two supported R1/R3 rectangles. D:162–165 and P:71–73 also freeze or reject incompatible parameters/ownership. Changing only dataset files cannot launch water3000 through this driver.
- Ownership is contiguous canonical rows: row=R×(py×width+px)+local_row (S:55,218–223). P:48–50 and P:61–74 enforce identity ownership. Geometry or strength ordering requires explicit data permutation/packing and inverse interpretation, not an existing device ownership mode.
- Every gather clears 2N words, inserts the PE's two-RHS owner values, and performs ADD allreduce over all 2N words (S:296–312,345–366). The resulting vector is replicated everywhere. SpMV indexes it directly and shares each column/value load across RHSs (S:255–291).
- The imported collective reduces rows west→east, then the last column north→south, then broadcasts north and west (A:16–36 and routing configuration at A:827–835,878–886,939–955). L:12–16 assigns color 8 and local task IDs 17–20; memcpy owns 21–23. S:1267–1273 assigns queue 2 and destination/src0/src1 DSR IDs 1. No matrix-dependent sparse route table exists.
- N, R, D, loop indices, row indices, ELL base and casted column/row length are i16 (S:9–15,255–291). Columns are stored u32 but converted to i16 for lookup. Signed arithmetic must remain in range, including R×rank+local_row, R×D, 2R×G and N+column. Water3000 at R≤12, D=444, G=128 satisfies these integer ranges; that does not resolve source guards or SRAM.
- Allreduce accepts an i16 positive length (A:255–263), and the vendored DSD notes reserve length 0x7fff for infinity (A:337–345). A conservative finite-length generalization requires 2N<32767. Water's 6,000-word vector is below that limit. Larger N needs renewed range/descriptor checks.

## Next implication

Do not spend a compiler attempt on the unchanged frozen driver: its assertions make failure certain. A useful subsequent compile gate needs a newly specified, minimally generalized backend and an explicit SRAM ledger, including its actual data representation, retained validation outputs, communication mechanism, compiler footprint and stack assumptions. The current audit supports rejecting direct R6/R12 global-gather/trace storage. It does not certify any proposed sparse-halo implementation or predict speedup.

