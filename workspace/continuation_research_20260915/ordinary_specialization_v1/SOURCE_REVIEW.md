# Ordinary-only resident specialization: independent source review

Preparation only, 2026-09-15. No candidate implementation, compiler, network,
simulator, runtime, or evidence promotion was performed by this review.

## Decision

The proposed four-anchor specialization preserves the source-level behavior of
legal resident mode-0 executions and makes the private variant's supported
capability explicit. It intentionally changes the unsupported mode-1 entry and
unexpected Q_READY paths. It is not equivalent to the preserved dual-mode module
for every possible call or corrupted state. Memory saving and bitwise/runtime
equivalence require subsequent compile and numerical/protocol evidence.

## Exact inspected baseline and anchors

Baseline directory:
`continuation_research_20260914/resident_pcg_v1/outline_inspect_v1/candidate-v1/source`.

| File | SHA-256 |
| --- | --- |
| kernel.csl | b15469775a2416d2b61ebaaf1c26607dd7d8cfd2af7556e4c218981a968d62fa |
| hypersparse_spmv/pe.csl | cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b |

Use byte-exact source pins, require each anchor exactly once, and verify reversal
reconstructs both original files. The baseline retains only the accepted
`pilot_inspect` noinline change; do not import the additional add/mul annotations.

1. Native line 22: change `var h_mode: u32 = 0;` to `const h_mode: u32 = 0;`.
2. Native line 2355: change `mode > 1` to `mode != 0` in the existing `start_h`
   admission condition. Preserve every epoch/status/reset condition.
3. Native line 2358: remove the sole `h_mode = mode;` assignment.
4. Kernel line 519: replace the sole `spmv_mod.begin_carry();` with
   `record_wrapper_error();` followed by `finish_body();`. Preserve the preceding
   Q_READY snapshot, common-packet checks, BODY assignments, and following return.

All other native function bodies, matrix modules, ordinary arithmetic, task/queue
bindings, DSR declarations, exports, and collective implementation stay intact.
In particular, retain `reset_hq` including its 241-word packet-poison loop.

## Legal mode-0 execution

`pilot_launch_h` sets mode 0 at kernel line 747. `local_wrapper_errors` rejects any
nonzero mode at line 217. PRECHECK propagates this error through MAX; READY checks
the common error lane and exits through DONE before transpose/native launch.
The sole native entry is kernel line 507. No host transfer occurs during the
resident launch. Thus legal entry reaches `start_h` with mode 0 on every PE.

The original native mode starts at 0 and its only assignment writes this supplied
mode. Replacing it by constant 0 selects the same ordinary branches. Native epoch,
reset, completion, finite-value and route-drain checks remain unchanged. Invalid
wrapper modes retain their original rejection path before native computation.
An independent direct mode 1 call to the new private native module is rejected;
this capability narrowing must remain explicit in provenance and reporting.

## Q_READY and callback behavior

The sole native `f_q_ready()` call is line 784 inside `if (h_mode == 1)` in
`compute_done`. It is unreachable on legal ordinary execution. However, keeping
kernel `barrier_done`'s direct `begin_carry` call would retain a possible root for
HQ compute/carry code despite constant mode 0. The proposed replacement removes
that root without deleting exported Q_READY evidence.

On a completed, coherent unexpected Q_READY callback, the new path records a
wrapper/cumulative error and calls the existing common DONE collective. It never
starts HQ traffic. DONE validation retains the missing-native-completion error;
`pilot_h_done` captures the evidence and records a pilot error (lines758-791).
The next mathematical reduction transmits a zero data lane plus the error lane,
and `pilot_barrier_done` selects terminal reason 3 before any q/r update is
committed from that failed H. Some local diagnostic arithmetic may still execute
before the common error reduction; this is not a claim of zero computation.

This is fail-closed rejection of an unsupported branch, not general recovery
from arbitrary asynchronous corruption. If PE phases diverge or native transfers
are still live due to an impossible state, the source does not prove safe global
completion. Existing external process bounds remain necessary.

## Expected compiler opportunity and limits

There are nine native `h_mode == 1` branches. Constant mode 0 exposes these
branches to elimination; replacing the wrapper carry root also disconnects HQ
`begin_carry`/`compute_block` and their arithmetic/transport chain from normal
roots. Actual removal and savings remain compiler observations, not promises.
`hq_error`, `hq_regular`, reset/status data and exported Q_READY/poison evidence
still serve ordinary checks. The always-executed packet reset can retain packet
storage; do not claim that 964 B is reclaimed or delete that loop opportunistically.

The full-grid source gate currently requires all six supporting CSL files to
match the old baseline. This private native edit therefore requires a new,
explicitly pinned lineage exception for this one reviewed file. Do not relax
matrix identity, the other five support files, the 48,128 B endpoint limit, ABI,
process custody, or numerical/protocol qualification to admit the variant.
