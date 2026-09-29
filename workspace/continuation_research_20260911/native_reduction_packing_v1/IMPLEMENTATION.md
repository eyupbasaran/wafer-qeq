# Fresh 8x8 reduction-packing source

This is a prepared CSL primitive, not a compiled or simulator-qualified result.
The source compares runtime mode 1 (three callback-chained scalar SUMs, lanes
0, 1, 2) with runtime mode 2 (one length-three SUM) in one binary. Mode 0 is the
separately reported wrapper control. No SpMV, transpose, checkpoint, or solver is
launched. Fixtures and exact run order are owned by the host preparation.

## Resident ABI and successful observations

All rectangular host arrays use PE order `[y,x,word]`. Each PE receives
`run_config: u32[2] = [epoch,mode]` and `input_bits: u32[3]`. The latter contains
prospectively frozen FP32 words; the kernel never writes it. Inputs are copied
bitwise to `input_echo_bits` and bitcast into the separate body working packet.

For successful epoch `e`, mode `m`, `w = int(m != 0)` and `c = [0,3,1][m]`:

- `output_bits: u32[3]`: independently replayed reduced bits when `w=1`, otherwise
  three `0xdeadbeef` poison words.
- `lane_status: u32[12]`: lane-major `[e,m,w,output_bits[lane]]`.
- `body_status: u32[8]`: `[1,m,c,c,3*w,1,0,1]`, representing preparation, mode,
  SUM calls, SUM callbacks, lane commits, reset count, body errors, finish count.
- `wrapper_status: u32[12]`: `[1,e,2,0,r,r,1,1,1,m,e,e]`, with `r=1` only at
  root `(x,y)=(7,7)`. This assumes epochs start at 1 and are consecutive.
- `precheck_result: f32[3]`: `[e,m,0]`; `ready_result` and `done_result`:
  `[64,64*e,0]`. `cumulative_errors: u32[1]` remains zero and is sticky across runs.
- `time_words: u32[6]`: zero off-root; on root, three 16-bit TSC words for t0
  followed by three for t1, each least-significant word first. No host time is
  substituted and no cross-PE timestamp subtraction is needed.

The host should poison mutable observations with a value distinct from the
device output poison before every epoch, retaining prelaunch/readback evidence.
It must not poison the device's sticky cumulative-error counter. Every mode
resets output/lane status and prepares the same input packet; the two work modes
commit exactly three lanes. Wrapper leaves the output poison observable.

## Exact call and clock semantics

Every run performs PRECHECK `MAX(3)` outside the timed span. Each PE compares its
epoch/mode against the common MAX, so any mismatch contributes an error to the
following READY `SUM(3)`. A common failed READY skips the body and drains DONE;
the host rejects the resulting status. Valid modes execute these exact calls:

| Mode | Source call sequence |
| --- | --- |
| 0 | PRECHECK MAX(3), READY SUM(3), DONE SUM(3) |
| 1 | PRECHECK MAX(3), READY SUM(3), body SUM(1) lane0, lane1, lane2, DONE SUM(3) |
| 2 | PRECHECK MAX(3), READY SUM(3), body SUM(3) lanes0..2, DONE SUM(3) |

The original root hook records t0 after READY's row/column reductions and before
issuing its broadcast; t1 is recorded at the analogous DONE point. Thus t0..t1
pays READY release/broadcast, local preparation, body dispatch/calls/observations
when present, and DONE reduction/protocol work up to that hook. It excludes
PRECHECK and the final DONE broadcast/callback completion. All PEs are still
required to return correct DONE callbacks, outputs and status. The mode-0
interval is reported separately; subtracting it does not establish pure SUM
kernel time. Body callbacks commit results before entering the DONE collective.

## Native FP32 association

The copied `third_party/cerebras_allreduce/pe.csl` initializes each row receiver
from its own PE x=7 word, then vector `@fadds` adds packets from x=0,1,...,6 in
that order, rounding each lane at each addition. The column stage similarly
seeds its y=7 word and adds y=0,1,...,6. At x=7 those words are complete row sums;
other columns also run a column stage but their results are overwritten by the
bottom-right broadcast. There is no zero seed, tree reduction, cross-lane SUM,
compensation, or complete-row Kahan operation. Changing length1 to length3 changes
vector extents, not this per-lane association. The independent host oracle must
still qualify the actual output words for every PE and mode; source reasoning
alone is not device arithmetic evidence.

## Retained source resource context and limits

The layout keeps the original 8x8 principal192 specialization and capacities:
nrows=ncols=192, local vectors3, max nnz200, max nnz columns/rows24. Original
native matrix/vector buffers remain exported but no scientific data need be
loaded into them. Prior native row ownership (24*y+3*x) and input ownership
(24*x+3*y) remain reference context, not an executed permutation in this gate.

The original hypersparse layout/PE, allreduce2R1E pair, and common allreduce
layout/PE are byte-identical copies. The common allreduce owns color7, task IDs
8/9/22/23, input queue3/output queue6, and destination/source0/source1 DSR1.
Native source retains colors1..6, task IDs10..20/24..26, input queues4..7,
output queues2..5 and its original DSR selections. The message-passing import
retains bank14/input queue2/output queue7; only `mp.init()` is called. The common
preparation also calls `spmv_mod.reset_diagnostics()`, which resets native observer
and correction state without activating SpMV or changing its route state.

Native diagnostic expectations after each successful primitive call are
`arithmetic_status = [0,1,0,0,0,0,0,0,0,0,0,0]`; `directional_history[120]`,
`owner_arrivals[48]`, and `owner_final_state[6]` all retain `0xdeadbeef`. No native
SpMV launch is exported. Its imported callback, if unexpectedly invoked, records
an error; no such callback is part of a successful run.

These are source assignments, not a claim of unchanged compiler allocation.
Unused portal functions, message-passing send/receive paths, the old transpose
wrapper/state, allreduce nrm2 helpers, or other unreachable native paths may be
eliminated. Exported buffers, imports, task binding and diagnostic-reset use do
not establish identical emitted code, spill allocation, data layout or image
fit. The fresh compiler resource output and static image must be inventoried
before any resource-fit conclusion; auxiliary ELFs require their separate
structural-inventory rules, not assumed loader semantics.

## Local checks

`python source/test_source_contract.py` checks seven static source contracts,
including byte-identical dependencies, sole public launch, absent SpMV/transpose
calls, matched exports, runtime modes, immutable input use, resource declarations,
and poison/clock placement. These checks do not validate CSL compiler syntax,
runtime scheduling, simulator completion, native FP32 bits, or performance.
