# Native repeated-call correctness harness: source review

Reviewed locally on 2026-09-06 against the Stage-A pinned official sources at commit `06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1`. This document proposes a future correctness harness. No compiler, wrapper, SDK runtime, SSH connection, new chemical solve or performance measurement was executed. The unsigned reverse-index concern remains unresolved and prevents a device-ready conclusion.

## Recommendation

Use the existing official `src/layout.csl` and `src/kernel.csl` with a new, separately identified host driver. The existing `f_spmv()` entrypoint already accepts the exported input buffer and writes the exported output buffer. A generated CSL wrapper adds no necessary function for this first correctness test and would introduce another source/resource change.

Preserve `vendor-v1` byte-for-byte. If resolving the index concern later requires a source correction, retain the original and place the reviewed derivative, exact diff and qualification in a separate namespace. Call that result an explicitly corrected SDK variant; do not silently describe it as the untouched baseline.

The stock `run.py` is reference material only. Do not import or execute its module body: it imports SDK/runtime code, can compile, creates its own x, can randomize matrix values, prints numerical failure without raising and performs timing analysis. Reuse only the six authenticated host helper definitions already isolated in Stage A.

## Exact ABI for the current fixture

The compile-time values below come from the authenticated retained-slot payload, not from estimates of mathematical nonzeros:

| Parameter | Value |
|---|---:|
| `nrows`, `ncols` | 105, 105 |
| `pcols`, `prows` | 15, 7 |
| `max_local_nnz` | 105 |
| `max_local_nnz_cols`, `max_local_nnz_rows` | 7, 15 |
| `local_vec_sz`, `local_out_vec_sz` | 1, 1 |
| `y_pad_start_row_idx` | 15 |

The layout requires `prows >= 4`. With zero west/east buffer columns, the stock driver's geometry formula gives compute offset `(4,1)` and minimum total fabric `(22,9)`. Those formulas do not qualify an architecture/compiler combination, I/O channel choice or compiled image. Pin and inspect those separately before a future launch.

| Export | Per-PE extent/type | Host transfer |
|---|---|---|
| `mat_vals_buf` | 105 FP32 | 105 FP32 words, MEMCPY_32BIT |
| `mat_rows_buf` | 105 uint16 | 105 uint32 staging words, MEMCPY_16BIT |
| `mat_col_idx_buf`, `mat_col_loc_buf`, `mat_col_len_buf` | 7 uint16 each | 7 uint32 staging words each, MEMCPY_16BIT |
| `y_rows_init_buf` | 15 uint16 | 15 uint32 staging words, MEMCPY_16BIT |
| `local_nnz`, `local_nnz_cols`, `local_nnz_rows` | 1 uint16 each | 1 uint32 staging word each, MEMCPY_16BIT |
| `x_tx_buf`, `y_local_buf` | 1 FP32 each | 1 FP32 word each, MEMCPY_32BIT |

All transfers cover `(x,y,width,height)=(0,0,15,7)` in the compute rectangle, use non-streaming `COL_MAJOR`, and retain physical shape `[7,15,extent]`. One uint16 scalar occupies the low 16 bits of one uint32 host staging word; it is not a pair packed into a word. Canonical x/y ownership differs despite equal local lengths. Apply the authenticated Stage-A maps separately for each RHS.

`f_spmv()` and `f_enable_tsc()` are no-argument entrypoints. `f_spmv()` passes `&x_tx_buf` and `&y_local_buf` to the module; its completion callback is `sys_mod.unblock_cmd_stream`. Use blocking launch/transfer operations in the correctness harness so a later command never serves as an undocumented fence.

The other exported entrypoints are `f_tic()`, `f_toc()`, `f_memcpy_timestamps()`, `f_reference_timestamps()` and `f_sync(i16)`. They are unnecessary for the proposed correctness scope. Do not resolve/read `time_buf_u16` or `time_ref_u16` or call the timing/reference entrypoints. The internal SpMV module samples two reduction timestamps regardless; enable TSC once as the stock driver does, but never retrieve or interpret those internal clocks. Timestamp acquisition is not a data dependency found in the arithmetic path. No new barrier or synchronization collective is needed by this source-level design; omission still requires future runtime qualification.

## Proposed fixed sequence in one runtime

Before SDK import, authenticate Stage-A inputs, vendor/derived source identity, numerical policy, call sequence, build parameters/inventory, full resource qualification and execution authorization. An unresolved gate must stop locally without importing SDK or creating a simulator process. The design may be tested with a fake runtime while these gates remain closed.

After all gates are independently satisfied in a future operation:

1. Create one fresh output namespace and one simulator runtime with no physical endpoint. Load/start once and resolve the eleven non-timing array symbols. Ensure `stop()` is attempted exactly once in `finally` after runtime creation, including transfer or validation failure.
2. Launch `f_enable_tsc()` once. Upload the nine immutable matrix arrays once, retrieve their full echoes, and require bitwise equality before any SpMV launch. Retain the 14 explicit zero entries and all five empty blocks.
3. Optionally initialize `y_local_buf` once to a prespecified finite nonzero sentinel and verify that upload. This exercises first-call clearing. Freeze whether this diagnostic is included; do not improvise sentinels during a run. Subsequent calls must leave the previous y resident rather than host-clearing it.
4. For every declared call, upload that one RHS into native `x_tx_buf`, read it back and validate its bits. Launch `f_spmv()` with no arguments and blocking completion. Retrieve y, x and all nine immutable matrix arrays; preserve raw words before numerical acceptance checks. A transfer, mutation, nonfinite result or numerical failure stops the sequence without retry.
5. Stop after the last accepted call, preserve the completed sequence/outputs and compare repeated identical inputs. Do not reload the image or reset via a new runtime between calls: that would hide persistent-state failures.

Suggested eight-call sequence using only Stage-A selected vectors:

`event_001/rhs0, event_001/rhs1, event_023/rhs0, event_023/rhs1, event_046/rhs0, event_046/rhs1, event_001/rhs0, event_001/rhs1`.

This covers both RHSs at all three positions, the actual positive-zero inactive column after prior nonzero work, another nonzero result after zero, and two repeated initial inputs after intervening calls. The sequence is a proposal for the root-owned gate; its accepted version must be frozen before any execution. Every output must meet the same predeclared independent numerical criterion. Record exact repeat equality separately; do not invent a tolerance or demand historical ELL bitwise equality merely to select an acceptance rule.

## What the reset source establishes

- `spmv()` rebinds x/y pointers and x DSD base, obtains current PE coordinates, sets `iter_count=1` and `iter_counter=1`, then activates `init` (module lines 1835-1857). No iteration-count RPC argument is required.
- `zero_out_flags_and_data()` clears task/buffer flags, copies immutable sparse row indices into a working buffer, clears dense y, and clears active north/south partial values (1668-1724).
- `init_task()` resets train counts, local output ranges, reverse/forward column indices, ping-pong buffer availability and receive-buffer selection (1726-1830). The reverse initializer is also where the unresolved zero-column underflow concern arises.
- Directional completion paths issue switch-reset commands; receive/transmit task state machines reset their states at completion. `post_processing()` decrements the iteration counter and invokes the host-command callback when complete (657-673).

These are intended reset paths, not proof of completion ordering or safe repeated calls. Partial buffers that are not explicitly cleared rely on counts/state preventing stale values from becoming active; the changed-input/repeat sequence tests that behavior once the source hazard is resolved.

## Open gates and evidence requirements

The stock reverse loop has `u16 i`, condition `i >= 0` followed by indexing, decrement `i -= 1`, and initializer `local_nnz_cols[0]-1` (613-615, 1788). The fixture has empty blocks `(y,x)=(0,3),(0,6),(0,10),(0,11),(2,1)`. Do not remove those blocks, add fake matrix entries or change geometry to bypass the concern. Compiler semantics/source repair and targeted empty/exhaustion cases require a separately reviewed resolution before a correctness launch; no actual SDK defect has been observed in this review.

The existing kernel reserves six SpMV colors, fourteen local tasks, input queues `[4,1,6,7]`, output queues `[2,3]`, destination DSRs `[1,4,5,6,2,3]` and source1 DSRs `[4,1,6,7,2,3]`. The compiled synchronization module additionally uses colors 7/8, local task 9 and queue 5 with DSRs 7/7/5. Preserve these assignments; an eventual PCG/redistribution integration needs its own collision audit. The 1,086-byte listed-array model is not an ELF, stack or complete resource-fit result.

Require exact image/source/input bindings, bounded timeout, no automatic retry, exclusive per-call raw evidence and a final sequence record. Include full matrix/x echoes, decoded y, numerical report, input event/RHS, repeat mapping, completion/failure position and image inventory checks. Preserve partial evidence on failure and make no success claim for unexecuted later calls. No cycle counts, bandwidth, frequency-derived time or scientific performance outcome belongs in this stage.

The output is a native SDK SpMV correctness result only. Host-uploading native x does not implement device-resident PCG redistribution. No full solver, two-RHS fused kernel, new chemistry or performance advantage follows from passing this harness.

## Host test checklist

Mock tests should enforce closed-gate rejection before SDK import; exact one-runtime/eight-no-argument-SpMV sequence; correct matrix/vector dtypes and COL_MAJOR wire order; immutable-input echo failures before launch; exact zero case; changed inputs and repeat bookkeeping; no timing-symbol access or timing RPCs; raw preservation and stop-on-failure; one `stop()` on every runtime path; and exclusive no-clobber output. Test interruption/timeout as failure evidence, never as a retry trigger.

Sources: [official kernel](../vendor-v1/benchmarks/spmv-hypersparse/src/kernel.csl), [official layout](../vendor-v1/benchmarks/spmv-hypersparse/src/layout.csl), [SpMV module](../vendor-v1/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl), [stock driver](../vendor-v1/benchmarks/spmv-hypersparse/run.py), and [Stage-A contract](../CONTRACT.md).
