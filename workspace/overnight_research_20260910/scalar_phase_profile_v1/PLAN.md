# Scalar SpMV phase profiling: proposed bounded operation

Status: PLAN ONLY. No source derivative, package, compiler invocation or runtime
is authorized by this file. The parent must review the design before any
implementation. All scalar v1/v2 sources and evidence remain preserved.

## Question and fixed control

Where does the observed release-to-completion interval go in the qualified
scalar custom192 kernel? Separate its collective phase windows and report local
arithmetic durations without equating local work with global critical-path cost.

Use the exact principal192 H32 matrix (7,180 nonzeros), fixed8x8/r3 mapping,
same scalar s/t vectors, compact metadata and twelve bit-cut phases from
`scalar_custom_timing_v2`. Keep one runtime and the same six calls:
reset-only, s, t, s, t, reset-only. No input, phase order, arithmetic ordering,
transport, validation, collective or clock-reset change is proposed.

Frozen control source PE:
`f5d6dabdb7f5b35bf8777ce36600aea833e87e8547ca3cab1cba5fdb8f79f5c5`.
Layout:
`90b817af3fbafe024d8abeef0159dfeb1d9aac076e7336cf0e4a9b31f379d4c6`.
Control package:
`d82cb85a89680bba51d44dc53e97b84bc7ad19ab28fa874f23feabe5b1e32b0b`.
Control intervals by call:7,621 /164,859 /161,770 /161,770 /161,770 /7,621
reference-PE simulator cycles. Retain all calls, including the first scalar call.
The observed first-call difference has no established cause.

## New readback ABI

Existing inputs are unchanged. Existing outputs must match the frozen successful
control bit for bit except `time_words`; the new instrumentation may change time.
Add three per-PE uint32 arrays, transferred using the existing32-bit ABI:

| Field | Words | Meaning |
|---|---:|---|
| root_phase_time_words | 45 | Fifteen48-bit endpoints, each three little-endian16-bit words in uint32 staging |
| arithmetic_time_words | 12 | Local start/end, remote start/end; each endpoint has three staged16-bit words |
| profile_status | 3 | Root event mask, arithmetic event mask, saturated profile error count |

Root is unchanged PE(7,7). Only it returns root phase times. Every PE may return
its own arithmetic durations. No root-clock offset is assigned to another PE.

Root endpoint indices:

| Index | Sample location |
|---|---|
| 0 | Existing READY sample, after gather and before release broadcast |
| 1 | INIT hook, after all resets/MP initialization have joined and before broadcast |
| 2..13 | Transport phase0..11 hooks, after each gather and before broadcast |
| 14 | Existing DONE sample, after completion gather and before broadcast |

Successful SpMV root mask is `0x7fff`; reset-only root mask is `0x4003`
(READY, INIT, DONE). Nonroots have root mask0 and all45 root words zero.
Missing transport endpoints remain zero in reset-only calls.

Arithmetic endpoint indices0..3 are compute_local entry/exit and compute_remote
entry/exit. The mask is `0x000f` on every PE for SpMV and0 for reset-only.
Reset-only arithmetic words remain zero. Record duplicate/out-of-range profile
events in a separate counter saturated at65,535. Do not skip communication or
alter the existing error/callback counters in response to a profiling error;
the host rejects the captured profile after the normal operation completes.

Clear all new outputs and scratch state at each `start`, before the existing
`timestamp.enable_tsc()`. Keep the original per-call clock reset location and
never reset a clock between the wrapper or arithmetic endpoints.

## Minimal instrumentation and resources

Reuse the existing qualified time module and one allreduce instance. Do not add
collectives, fabric colors, queues, tasks, DSR allocations or synchronization.
The measured INIT barrier and twelve protocol barriers remain unchanged.

READY and DONE reuse the existing t0/t1 snapshots. Copy them into root endpoint
slots0 and14 after DONE completion, outside the measured interval; derive their
event bits from the already validated one-shot wrapper hook counts. Do not add
another timestamp read at those two hooks.

At INIT and each transport root hook, read one three-u16 scratch timestamp,
copy the three words to its fixed output slot, and set the checked event bit.
The copy/event bookkeeping occurs after the timestamp and before broadcast.
PRECHECK continues to record no profile timestamp.

Capture local arithmetic entry immediately before its existing row loops and
exit immediately after them. Copy both snapshots to the output only after the
exit read. Apply the same scheme around compute_remote, including its final
local/remote combination. Keep verify_complete outside that arithmetic window.
All original FMULS/FADDS instructions and loop order remain unchanged.

Use separate three-u16 phase scratch and two three-u16 arithmetic scratch arrays
to avoid clobbering t0/t1 or relying on register liveness across tasks. This adds
240 output bytes and18 scratch bytes per PE before alignment/pointer/scalar costs.
The declared-array subtotal would rise from2,896 to3,154 bytes/PE. This is not a
compiled code/stack/memory fit certificate. The extra code, pointers, spills and
profiling instructions require a fresh static gate and actual correctness check.

There are13 new root-hook timestamp reads per full call (INIT plus12 barriers),
four arithmetic reads per PE, and one new root-hook read in reset-only calls.
The allreduce's existing internal timestamp reads remain unchanged and are not
exported or interpreted as new profile endpoints.

## Interpretation

For a full call, the14 adjacent root-clock differences sum exactly to the
instrumented total. Their labels must describe the included work:

| Root window | Included work; important qualifications |
|---|---|
| READY to INIT | READY release, timed mutable reset/owned staging/MP init, INIT gather |
| INIT to phase0 | INIT hook/broadcast, local arithmetic and its instrumentation, phase0 communication/protocol and gather |
| Phase k-1 to k, k=1..10 | Previous hook/broadcast, next phase's checked communication/protocol, next gather |
| Phase10 to phase11 | Previous hook/broadcast, final phase communication/protocol, coverage checks, remote arithmetic/combine and next gather |
| Phase11 to DONE | Last hook/broadcast, body completion bookkeeping and DONE gather |

These are root-referenced **stage windows**, not pure communication costs.
The exact interval sum is only a partition of the instrumented arm's total.
For reset-only calls, report READY-to-INIT and INIT-to-DONE separately.

For local and remote arithmetic, report every PE's duration, and descriptive
minimum/median/maximum (optionally quartiles). Within-PE duration subtraction
uses one clock and needs no cross-PE clock calibration. Do not align absolute
timestamps across PEs or claim that their maxima, sums or sum-of-maxima equal
the critical-path arithmetic contribution. Do not subtract those summaries
from a root stage window to manufacture a communication-only percentage.

Compare each instrumented total to the same ordinal control call, showing
absolute and relative changes. If the total changes, the magnitude includes
instrumentation and possible schedule effects; it is not an arithmetic-cost
estimate. Never subtract reset-only intervals to claim exact kernel-only time.
No performance claim transfers to fullwater, PCG/QEq, another mapping or physical
hardware. A valid profile can identify the next bottleneck test without itself
being an optimization or publishable result.

## Prelaunch and actual gates

Before packaging, authenticate the control pins and require an exact source diff
limited to profiling fields/helpers/hooks and their readback declarations. Strip
those additions to recover the control algorithm. Keep all old host fixture
fields unchanged and append only the new expected masks/zero regions. Build
independent tests for duplicate/missing/wrong-index events, bad masks/word bounds,
nonroot root-clock writes, reset-only residue, invalid ordering and stale epochs.

After one parent-approved bounded operation, independently verify:

1. Package and complete retrieval custody; no retries and no trace streams.
2. All original six-call outputs against the control, except changed time_words;
   exact source numerical bounds and bitwise split diagnostic retained.
3. Root endpoint0/14 exactly equal the old time_words fields. Valid endpoints
   strictly increase; inactive slots are zero; adjacent deltas telescope exactly.
4. Every PE has exactly the required arithmetic endpoints and positive local
   durations in mode1; no-op timing arrays/masks remain absent/zero as specified.
5. Source-order audit confirms no timer reset within an epoch and no altered
   arithmetic, transport, resources or synchronization.
6. Pre-runtime compute/support ELF inventory and final generated ELF inventory
   are reported separately. Audit generated initialization/configuration records;
   do not equate the pre-runtime count with the final count or claim stack safety.
7. Compare all six measured totals to the retained control without discarding
   the first call. Clearly label instrumentation perturbation and interpretation.

Any numerical/protocol/custody/profile-consistency failure blocks use of phase
shares. Preserve the failed evidence; a failure is not a new timing result.
No further run or automatic retry follows from this plan.
