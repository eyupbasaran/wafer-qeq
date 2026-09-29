# Native principal192 row-scratch qualification

Status: prospective plan only; no source patch or remote operation is created by this file.

## Purpose and evidence

Qualify a minimal workaround for the SDK-derived WSE3 port's horizontal u16 row transfers. The isolated two-PE control now reproduces corruption with original source offsets and passes all 736 captured words with the same semantic rows copied to an offset-zero scratch prefix. Both arms execute common scratch preparation, and f32 value transfers are unchanged. This evidence supports the intervention, not an underlying toolchain diagnosis or general correctness claim.

The next operation should test the complete native SpMV on the exact 192-row principal slice, including concurrent bidirectional forwarding and repeated calls. No PCG, fullwater run, timing comparison or optimization claim belongs to this gate.

## Starting point

Use the **uninstrumented** frozen source tree `sdk_principal192_v1/source`, not either diagnostic observer tree. Its compute module is:

`benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl`

SHA256: `1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472`.

Preserve all eleven old files. A fresh tree may change only this compute module; the other ten files must remain byte-identical. Retain the existing reviewed WSE3 port's queue choices, north-index bounds correction, reset-completion guard, vector ownership, numerical operations and callback order. The new source remains a locally adapted SDK-derived baseline, not untouched official code.

Retain the exact native principal192 fixture/array bundle and existing four-call driver contract. Matrix H32 is the same 7,180-nonzero `H[:192,:192]` used by the custom64-PE test. Geometry is 8 by 8, three input/output values per PE, with the already authenticated native block distribution. The slice is a matrix qualification case, not an independent 192-atom physical system.

## Minimal device change

Add two distinct `[max_local_nnz_rows]u16` arrays and their memory DSDs:

- westbound row scratch, used only by `tx_west_task`;
- eastbound row scratch, used only by `tx_east_task`.

At this geometry, each holds 24 u16 values: 48 bytes per direction, 96 declared bytes per PE total, before descriptors, code, alignment or spills. No alignment guarantee is inferred from the declaration.

In each task's state 1, after the unchanged header-completion callback and existing zero-length check, copy the active original row subrange into that direction's scratch prefix. Use scalar u16 loads/stores. Set the scratch DSD length to the existing active length and send it at offset zero using the exact existing fabric DSD, explicit DSRs, UT, asynchronous callback and priority.

The source mapping must remain exact:

| Direction / selected buffer | Original row source for scalar copy | f32 value source remains unchanged |
|---|---|---|
| West / 0 | `y_rows_west_buf[offset:offset+length]` | west value buffer at original offset |
| West / 1 | `y_rows_north_buf[offset:offset+length]` | north value buffer at original offset |
| East / 0 | `y_rows_east_buf[offset:offset+length]` | east value buffer at original offset |
| East / 1 | `y_rows_south_buf[offset:offset+length]` | south value buffer at original offset |

Send no scratch padding. Do not alter original row buffers, row order, lengths, offsets, f32 transfers, receivers, reductions, queues, routes, UTs, explicit DSR IDs, task IDs or counters. The zero-length coach continues through the original skip/reactivation path. Do not add allreduce, trace logging, profiling or exports for this minimal numerical gate.

Both zero and nonzero source offsets use the same scratch path. Restricting the change to odd offsets would claim an unsupported condition and leave insufficiently tested descriptor cases.

## Bounds and lifetime proof

For every copy, validate the selected buffer is 0 or 1, `0 <= offset`, `length <= max_local_nnz_rows` and a widened `offset + length <= max_local_nnz_rows` before any indexing. Invalid metadata must not issue an oversized transfer or read out of bounds: a guarded failure path may assert and return without dispatch, leaving the existing bounded watchdog to end a non-completing operation. A guard failure is a failed qualification, never a skipped successful coach. Avoid i16 addition overflow by widening before the sum.

The preserved source establishes valid ranges in two cases:

1. `start_reduce` builds each initial coach inside the existing row-array capacity and sets offset zero.
2. `reduce_local_west/east` consumes a prefix `i` of a received coach, then sets the forwarded length to `received_length-i` and offset to `i`. For a valid received length at most capacity, their sum equals that original length.

This derivation does not assume a corrupted received header is safe. The new copy guards protect its own accesses; the unchanged receiver still requires the protocol to be correct and the operation remains bounded.

Each direction has at most one row send active: state 1 starts it, its callback advances to state 2, the value-transfer callback reaches state 4, and only then does the existing code release the original receive buffer, toggle it and start the next coach. Therefore, a single scratch per direction remains unchanged through its row send and is not reused until local completion. Opposite directions may overlap, which requires separate scratch arrays. RX tasks never access either scratch. No new progress dependency or global barrier is introduced.

The scalar copy executes after header completion while the receiver can be waiting for rows. Its loop is bounded by 24 elements. It needs no message from the waiting receiver, so it does not add an application wait cycle.

## First and repeated qualification

Prefer one compile and one bounded simulator session using the existing `s, t, s, t` call sequence. Load/echo the matrix once. Keep each input echo before/after its call, sentinel initialization, final matrix echoes and the exact dyadic error criterion. Each next call is conditional on the previous call's completion and numerical PASS; there is no retry of a failed call.

- Call 0 establishes first-use correctness for s.
- Call 1 establishes a different input after reuse.
- Calls 2 and 3 establish subsequent reuse with s and t again.

The independent numerical gate remains all 192 output scalars per call, 768 total, with absolute error bounded by the predeclared `34/16777182` times the exact absolute-product sum. Copying rows does not change operation count or this existing depth bound. Numerical acceptance remains prospective; this plan does not assume the workaround solves every issue.

Compare repeated s and repeated t raw outputs and report any differences. Require each call to meet its independent numerical bound; do not invent a new bitwise-repeat requirement if the existing asynchronous native reduction order permits small differences. Do not relax the frozen numerical bound or alter vectors after seeing an outcome.

## Gates and bounded operation

Before any launch, review the precise source diff and test:

1. The preserved old source hash and the ten unchanged source files.
2. Four buffer/source-copy mappings; all valid capacity-24 length/offset pairs, including zero length and full prefix; rejection of negative, oversized and overflow-prone inputs before indexing.
3. Removal/reversal of only the new declarations, helpers and state-1 row-transfer blocks recovers the pinned original. Both f32 state-2 paths, receiver tasks, routing and all numerical code remain text-identical.
4. Source/resource inventory, compile parameters and the usual stored-ELF static-memory gate. Count the new 96 declared bytes but do not substitute that arithmetic for actual compiled-image inspection.
5. Reused host fixture hashes and existing driver negative tests. Readback remains in the native layout, with host logical row mapping unchanged.

The parent chooses fresh namespace and existing one-SSH bounded harness after reviewing this plan. A reasonable initial bound is the prior 180-second compile and 480-second runtime envelope, with its existing deadline, trace/log, termination and retrieval guards; the compiler and actual runtime may finish much sooner. Do not extend a failing runtime or retry unchanged. The earlier 480-second native run had completed matrix/input upload and then stalled during the first SpMV, so this is a new source-intervention test, not a longer copy attempt.

After retrieval, independently authenticate package/source/build/fixture/manifest/raw receipts. Require the compiler/static gate, all four numerical calls and input/matrix custody checks. Any incomplete call leaves the baseline unqualified; preserve the evidence and classify it rather than proceeding to timing.

If all four calls pass, the next decision can be a separately reviewed resident timing wrapper with the row-copy cost included. No fullwater extrapolation, speedup, novelty or publishability claim follows from correctness alone.
