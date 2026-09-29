# Scalar custom SpMV timing qualification

## Scope

Exact `H32[0:192,0:192]`, 7,180 nonzeros, 64 PEs in an 8-by-8 rectangle,
three contiguous rows per PE, twelve fixed bit-cut phases. This principal
submatrix is a kernel fixture; it is not a standalone 192-atom QEq system.
Original full source SHA-256:
`7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`.

The preserved paired correctness kernel remains unchanged. This fresh
derivative computes one scalar `y=H32*x`, with explicit separate FP32
multiply/add instructions and retained protocol checks. It does not establish
production optimization, simulator speedup, complete QEq, or physical-chip
performance. The original full-matrix timing design is narrowed here to the
already qualified principal192 workload; no fullwater comparison is implied.

## ABI

Each array is per PE. Rank is `x+8*y`; the three owned global rows are
`3*rank+[0,1,2]`. Host transport is MEMCPY_32BIT, column-major, with uint32
staging for every uint32 field. Float arrays use exact FP32 staging bits.

| H2D field | uint32 words |
|---|---:|
| config | 5 |
| run_config | 2 |
| owned_bits | 3 |
| csr_rowptr | 4 |
| csr_split | 3 |
| csr_value_bits | 180 |
| csr_slot_packed | 90 |
| send_peer_packed | 20 |
| send_group_ptr | 41 |
| send_entry | 75 |
| send_phase_ptr | 13 |
| recv_group_owner_packed | 20 |
| recv_group_start_packed | 21 |
| recv_phase_batches | 12 |

`config=[nnz,halo,outgoing_groups,outgoing_entries,incoming_groups]`.
`run_config=[epoch,mode]`: epochs begin at one and increment; mode0 performs
reset only, mode1 performs scalar SpMV. `csr_split[row]` is an **absolute**
entry index: `csr_rowptr[row]+local_entry_count`. Each row is stably partitioned
into local slots `<3`, then halo slots `>=3`, preserving order within both
parts. Each coefficient and source-column identity is retained exactly.
All compact metadata, padding/sentinels and owner intervals otherwise match
the preserved generic192 fixture.

| D2H field | Type | Elements |
|---|---|---:|
| staged_bits | uint32 | 105 |
| halo_seen | uint32 | 4 |
| recv_group_seen | uint32 | 2 |
| phase_counters | uint32 | 48 |
| status | uint32 | 8 |
| error_history | uint32 | 8 |
| spmv_counts | uint32 | 2 |
| wrapper_status | uint32 | 12 |
| time_words | uint32 | 6 |
| cumulative_errors | uint32 | 1 |
| kernel_output | float32 | 3 |
| precheck_result | float32 | 3 |
| ready_result | float32 | 3 |
| init_result | float32 | 3 |
| done_result | float32 | 3 |
| final_collective | float32 | 3 |

`status=[complete,epoch,phase,sent_batches,received_batches,sent_entries,
accepted_entries,errors]`. A successful body uses `[1,epoch,12,O,I,D,H,0]`;
reset-only uses `[1,epoch,0,0,0,0,0,0]`.
`spmv_counts=[local_nnz_visits,remote_nnz_visits]`.
Each phase's four counters are role(0 idle,1 send,2 receive), sent batches,
physical received batches, accepted groups. Error bins retain epoch, slot,
inferred-source/group, duplicate, tail, coverage, collective and liveness/input
categories. These are protocol observations, not latency measurements.

`wrapper_status=[complete,epoch,phase,errors,start_hooks,stop_hooks,
ready_callbacks,done_callbacks,body_calls,mode,last_completed,total_completions]`.
Successful final phase is IDLE=2. Exactly one ready/done/body callback occurs;
only PE(7,7) records one start and stop hook. All sticky error counters saturate
at65,535 instead of wrapping. The 64-PE sum is below2^24, exactly representable
in FP32. Valid per-call traffic/count increments are bounded by fixed capacities;
unexpected idle callbacks record sticky errors and cannot unblock later calls.

Successful `precheck_result=[epoch,mode,0]`, `ready_result=init_result=done_result=
[64,64*epoch,0]`. `final_collective=[64,768,0]` after SpMV and zero after no-op;
it records the final protocol barrier, **not message totals**.

No-op resets buffers/counters, calls `mp.init`, stages three owned values and
leaves all102 halo-capacity words at `0xdeadbeef`, bitmaps/counters zero, and
output at `-12345.25`. It sends no MP payload and performs no SpMV arithmetic.

The fixed host sequence is `(epoch,mode,input)=(1,0,s),(2,1,s),(3,1,t),
(4,1,s),(5,1,t),(6,0,s)`, one runtime session and one `start` per epoch. All
outputs and protocol fields are checked every epoch. No warmup is discarded.

## Timing and liveness contract

`start` performs untimed immutable metadata/finite-input checks and a PRECHECK
MAX collective `[epoch,mode,local_bad]`. Each PE checks the maxima against its
local configuration; any disagreement enters a sticky error. Every PE then
joins READY SUM `[1,epoch,sticky_errors]`. A nonzero common error sum makes
all PEs take the same reset/INIT/failed-body/DONE path; there is no per-PE early
unblock that could strand other PEs in transport. Host checks still authenticate
cross-PE reciprocal schedules; locally valid but inconsistent traffic schedules
are not proven safe by a checksum or an error count.

The root hook timestamps after READY gather and immediately before release
broadcast. Each PE runs `reset_body` only from READY completion. Its mutable
halo/output/packet/bitmap/counter state, owned staging and `mp.init` are timed.
Every PE then joins INIT SUM `[1,epoch,sticky_errors]`. This measured collective
ensures all compute and transit PEs have completed their route/bank initialization
before any routed message can be sent. The INIT callback records `init_result`
and checks the common result before dispatch. It runs for both modes and after
a failed READY, and does not increment body_calls again. A common error sends
all PEs directly to failed-body/DONE without MP traffic.
Mode1 then evaluates local nonzeros, completes twelve MP/barrier phases, verifies
coverage and evaluates remote nonzeros. One final addition combines the two
partial sums. The last phase barrier still completes before wrapper DONE.

The same root timestamps after the DONE gather, before its broadcast. The
host is unblocked only after DONE broadcast completes locally. Root reads are
suppressed during PRECHECK, INIT and all twelve transport barriers. TSC is enabled
and reset once before PRECHECK in each epoch, with no reset between that
epoch's two endpoints. It is not a persistent clock across calls. Preserve all three
little-endian uint16 words per endpoint in uint32 staging; other PEs return
zero timestamps. Reject malformed/missing/decreasing timestamps. The metric
is **reference-PE release-to-completion-gather simulator cycles**. It includes
release, reset, initialization barrier, checked kernel work, protocol barriers and completion gather;
excludes initial preparation/READY gather/final acknowledgement/host transfers.

Reset-only epochs measure this compiled arm's reset-only wrapper interval.
Publish them separately; subtraction does not produce exact pure SpMV cycles.
No calibrated cross-PE clock or physical frequency is assumed. The copied
allreduce retains its existing internal timestamp read after every collective;
those reads are part of the implementation and are not exported as kernel timing.

## Resources and arithmetic

The timing-wrapper-v2 allreduce PE/layout files are copied byte-for-byte,
including their upstream Apache2 license. Route7, input queue3, output queue6,
local tasks17–20 and explicit destination/src0/src1 DSR1 serve PRECHECK, READY,
INIT, each phase and DONE sequentially. MP retains bank14/colors14–18, input4/output5,
callback tasks9/10. Memcpy keeps its installed resources. There is no second
allreduce instance and no concurrent MP/reduction instruction on a given PE:
the MP callback precedes that PE's phase join. Local arithmetic is synchronous
one-element DSD FMULS followed by FADDS. Wrapper functions only reuse DSR1
after local completion; compiler-managed MP/arithmetic DSRs and task activations
still require actual compile/runtime qualification. Remote route congestion and
header-blocking liveness are not proven by this source ledger.

Messages contain one or two or three `(epoch|destination_slot,value_bits)`
pairs: 2,4 or6 payload words. There is no self/zero-length send. Receive buffer
capacity is6words. Source is inferred from the authenticated receive interval;
the MP API does not independently attest physical sender identity. The whole
expected interval/tags/padding is validated before commit. Invalid data still
counts toward the predetermined physical receive count. Unexpected packet
lengths larger than capacity are outside the authenticated send contract;
there is no claim that the receive API protects arbitrary oversize messages.

For n row nonzeros, a conservative scalar split bound is
`gamma_(2*n+1)*sum_j(abs(H32_ij*x32_j))`: at most n separate rounded products,
n additions across two partial sums, and one final combination. A common
comparison bound can use `k=max(34,2*n+1)` to also cover the independently
derived native depth34. Neither coefficient quantization nor physical-model
error belongs in this kernel arithmetic bound. The exact dyadic product-grid
and no-overflow assumptions must be checked on the frozen inputs; bit equality
with the preserved separate-FP32 split oracle is an additional diagnostic.

The source-level array inventory is recorded by `test_scalar_model.py` in its
result. It excludes imported code/state, pointers, scalar registers, DSDs,
stack/ABI padding and generated routes. It is not a48KiB fit certificate.
All actual stored ELF static extents and runtime output remain launch gates.

## Source delta ledger

- Fresh `pe_halo.csl` derives from preserved generic192 paired source.
- H2D replaces epoch with run_config, removes second owned lane, adds csr_split.
- Stable split loops replace filtered duplicate scans; no full-CSR oracle pass.
- Payloads change from tag+two values to tag+one value; source inference,
  full-interval validation, bitmaps, poison/tail and completion checks remain.
- Four numerical histories become one scalar output; spmv_counts has two bins.
- Added persistent timing wrapper, PRECHECK/READY/INIT/DONE, strict epoch sequence,
  sticky saturated errors, one-clock hook and mode0 reset-only path.
- Mutable body reset and the following INIT collective are inside the measured
  release-to-completion interval. INIT fixes a prelaunch route-initialization race
  identified in scalar v1; v1 is preserved and has never been launched.
- Layout is fixed8x8; route8/commonqueue2 becomes qualified route7/in3/out6.
  Custom allreduce task IDs17–20 and MP task IDs9/10 remain distinct.
- Existing paired/native sources, evidence, and the earlier incorrect
  scalar fixtures v1/v2 remain preserved. Fresh fixture v3 includes init_result
  and is the launch input for this corrected device v2.
