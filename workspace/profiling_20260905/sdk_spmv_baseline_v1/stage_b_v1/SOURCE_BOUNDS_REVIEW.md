# SDK reverse-cursor bounds review

Reviewed 2026-09-06. **The original source fails the bounds obligation for the actual R1 fixture under ordinary unsigned arithmetic. Empty blocks are not skipped by the task logic. A separate one-past-count derivative removes this specific source-level failure and passes the host path tests. The compiled behavior of either source remains unobserved.**

This is a bounded source/path review, not a compiler experiment, SDK simulation or new scientific solve. Stage-A sources, vendor files and qualification evidence remain unchanged.

## Authenticated inputs

| Input | SHA-256 |
|---|---|
| Official `hypersparse_spmv/pe.csl`, 80,186 bytes | `f9a78343009e8056303fd05fde65002b7400b69408b17d1959c87fde0d9f7491` |
| Stage-A `qualification-v1/qualification.json` | `ba7e046000b83a5794f32d99542d599fde8cb7b78db45a5cd478fa0e07ea20b0` |
| Stage-A `qualification-v1/sdk_input_payload.npz` | `e1cd89771b354921f5c135369d6e8b833cddb7f879d707323f73ec8a051cb787` |

`bounds_model.load_actual_payload()` verifies these bytes before reading the actual 7-by-15-by-7 column buffers and 7-by-15-by-1 column counts. The source belongs to the pinned [official commit 06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1](https://github.com/Cerebras/sdk-examples/blob/06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl).

## Reachable source path

1. `spmv()` activates `init_task` for every call (lines 1835-1858).
2. `init_task` computes `rx_south_count = prows - prow_id - 1` and assigns the same count to `compute_north_count` (1740-1741). These counts depend on physical geometry, not matrix occupancy. It sets the reverse cursor to `local_nnz_cols[0] - 1` (1788), initializes the double-buffer flags, and activates `rx_south` (1820).
3. `rx_south_task` receives a vector segment whenever its geometry count is positive and a buffer is free (1013-1038). Completion enters `curr_rx_south_done_task`, which marks that buffer ready and activates `compute_north` (971-982).
4. `compute_north_task` checks its receive/compute count and buffer-ready flag, then calls `compute_north_fn` (1587-1607). There is no local-nonzero or local-column-count guard on this path.
5. `compute_north_fn` copies the cursor into `u16 i`, tests `i >= 0`, and subsequently dereferences `mat_col_idx_buf[i]` (613-615). Its continuation decrements `i`. Therefore the nominal negative-sentinel guard cannot exclude any representable unsigned value.

All five empty blocks are above the bottom row, so their north receive count is positive. Their `(y,x)` coordinates are **(0,3), (0,6), (0,10), (0,11), (2,1)**. For example, PE(3,0) has zero local columns but six north-bound incoming segments. With modulo-16-bit arithmetic, initialization produces cursor 65,535, and the first interval `[6,7)` attempts to read column-buffer index 65,535 from an allocated capacity of seven.

The issue also occurs without an empty block: PE(4,0) has one active local column, index 6. Its first incoming interval `[6,7)` processes position zero, then the loop continuation decrements zero. Under modulo arithmetic, its next guard reads position 65,535. No later task completion or numerical tolerance can make that source access in bounds.

Local input computation can be assigned to the north or south path by `compute_local_task` (1542-1563). The remote-only witnesses above do not depend on that choice. The host model covers both intended local assignments after the ordered remote segments; it does **not** reproduce asynchronous scheduling, prove receive/compute interleaving, or establish that the comments' intended ordering is guaranteed by the SDK.

## What the primary language documentation establishes

The current official [CSL type reference](https://sdk.cerebras.ai/csl/language/types.md) defines unsigned integer types and distinguishes them from signed types. It explains conversion of integer literals to fixed-precision operands and prohibits array accesses outside the original bounds. The [CSL syntax reference, Operators](https://sdk.cerebras.ai/csl/language/syntax.md) specifies left-to-right short-circuit behavior for logical `and`; thus `i >= 0` must be false to prevent the first indexed read, and an unsigned nonnegative value cannot provide that protection.

The inspected current type, syntax and [cumulative release notes](https://sdk.cerebras.ai/sdk-release-notes/sdk-rel-notes-cumulative.md) do **not** provide a sufficiently explicit rule identifying the runtime behavior of `u16(0) - 1` for SDK 2.10.0 as wrapping, trapping, saturating or undefined. Their compile-time overflow examples do not prove a runtime rule. The older official [SDK 1.4 type documentation](https://cerebras-sdk-docs-140.netlify.app/csl/language/types) and [operator documentation](https://cerebras-sdk-docs-140.netlify.app/csl/language/syntax#operators) agree on unsigned types and short-circuiting. They do not close the SDK-2.10 runtime-semantics gap either.

Accordingly, the finding is precise: the source reaches subtraction outside the unsigned range and supplies no valid lower-bound guard. A wrapping implementation reaches an invalid index; a checked implementation rejects the arithmetic. A hypothetical signed interpretation of the guard can recover the intended negative sentinel for these small counts, but that interpretation is **not** justified by the declared `u16` type or the reviewed documentation. No successful runtime, crash, compiler warning or miscompilation is claimed here.

## Upstream history check

Public `git ls-remote` resolved current `master`/HEAD to **d19f2ca3e51285fc5904c78643b38819a2f26c44**. The [same source at that commit](https://github.com/Cerebras/sdk-examples/blob/d19f2ca3e51285fc5904c78643b38819a2f26c44/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl) has exactly the same 80,186 bytes and SHA-256 as the pinned baseline. No correction is present there.

A bounded [GitHub file-history query](https://api.github.com/repos/Cerebras/sdk-examples/commits?path=benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl&per_page=10) returned three versions. Their source bodies were inspected:

| File-changing commit | Date | Reverse `u16`/`i >= 0`/minus-one pattern |
|---|---|---|
| `4866cf330333446cb5e529e10f36be4600d1df29` | 2026-04-20 | Present; current pinned bytes |
| `162e0f32b16412ad427e23c3442fc64201525dcd` | 2025-05-23 | Present; 79,103 bytes, SHA `5736767502687ef4bdf93742bb32a3423eab27a5a9ba67b3a8499ff23147f99d` |
| `a77a5bc5142b6b919c9c6ec1faae32dd807b91c0` | 2024-12-10 | Present; 79,424 bytes, SHA `40a1c2edef67468f04930e89bd338c1c5bcf3975bbf9ab462b86cc9328fedfb1` |

This establishes no correction in the checked public source path and history. It does not establish that no private fix, alternate implementation or compiler-specific treatment exists. No branch or source replacement was performed.

## Conditional model results and derivative

`bounds_model.py` is a pure host index-path model. It reports attempted reads and consumed column positions; it does not execute matrix arithmetic or emulate the fabric. Its three original-source modes are explicit assumptions, not measurements:

| Model assumption | Local input assigned south | Local input assigned north |
|---|---:|---:|
| Unsigned 16-bit wrap and unsigned guard | 17 out-of-bounds witnesses / 105 | 25 / 105 |
| Checked subtraction | 17 arithmetic failures / 105 | 25 / 105 |
| Wrapped counter with hypothetical signed guard | 105 complete | 105 complete |

The 17 remote witnesses comprise five empty and twelve nonempty blocks. Eight additional blocks exhaust position zero when their own local segment is assigned north. These counts describe conditional host paths; they are not observed failed PEs or timing data.

The proposed derivative stores the **count of unprocessed columns**, initialized to `local_nnz_cols[0]`. Its loop checks `i > 0` before reading `mat_col_idx_buf[i-1]`; a nonmatching vector interval exits without consuming a column. On a match it decrements `i`, and the existing arithmetic body uses that valid index. Terminal count zero is representable and requires no negative sentinel. The invariant is `0 <= remaining <= local_nnz_cols <= allocated_capacity`; the guard makes both subtraction and subsequent access valid.

`candidate_source.generate_candidate()` authenticates all Stage-A vendor bytes and returns an **in-memory** eleven-file source dictionary and manifest. It performs exactly two reversible replacements in the PE file: reverse-cursor initialization and the loop guard/decrement structure. The original product/accumulation body is byte-preserved. All other files, including LICENSE, remain identical. The manifest explicitly calls this an **SDK-derived one-past-count bounds-fix candidate**, not an unmodified official SDK baseline. It writes no source files and invokes no compiler.

The candidate model passes **210 actual block/branch checks** (105 blocks times both local assignments) and an additional **1,792 exhaustive checks** over all subsets of seven local columns, seven physical rows and both assignments. It consumes each active column exactly once across the intended north/south division, preserves descending north column order and within-column source arithmetic, and never reads column storage for an empty block. Tests also cover a local vector length of three, missing and duplicate patch anchors, full-source byte reversal, tampered pins and repeated candidate generation. All **17 tests pass**.

## Decision and next bounded step

Source-bounds review: **original source cannot be approved as bounds-safe for this fixture; derivative passes the specific host bounds/order obligation**.

Preserve the original as the official source control and the derivative under its own identity. The next useful device qualification can distinguish the actual compiler behavior and test the derivative's transfers, empty blocks, changed-input repeat calls, inactive zero column and order-aware numerical gate. It must be separately authorized and bounded. A compiler-free model cannot close those checks or claim an SDK speedup. Further searching for a hidden guard in this same source is unlikely to change this conclusion.
