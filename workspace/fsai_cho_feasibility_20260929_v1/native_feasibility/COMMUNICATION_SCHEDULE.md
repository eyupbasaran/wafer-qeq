# G/GT communication design map — existing resources and unresolved schedule

Source-only E2 dossier. No factor transport is implemented, no CSL compiled,
and no native communication is executed. Parent is ABI30 policy1, width5×height7.

## 1. Existing route/resource assignments (not vacant resources)

Taken from actual source declarations in `kernel.csl`, `layout.csl`,
`hypersparse_spmv/{layout,pe}.csl`, and `third_party/cerebras_allreduce/pe.csl`.
Old comments describing reserved tasks or queues are not allocation authority.

| Subsystem | Assigned resources | Completion / exclusion |
| --- | --- | --- |
| SDK N/S H trains |colors1 north,2 south; input queues4/5; output2/3| Double-buffer train/compute/send flags, then N/S reset/drain. |
| SDK W/E H reduction |colors3..6, parity-dependent; input6/7; output4/5| TX_W/E UT2/3; train drain and native once-only callback. |
| H local tasks |10 init,11 compute-N,12 compute-S,13 tx-N,14 tx-S,15 rx-N,16 rx-S,17 rx-E,18 rx-W,19 tx-W,20 tx-E,24 compute-local,25/26 RX-done| Task table is already populated; no assumed spare entries. |
| SUM allreduce |color7; input3/output6; tasks8 send-control,9 send-data,22 state-entry,23 lock| Row-reduce, column-reduce, root broadcast, teardown, STATE_DONE callback. |
| Row-to-column MP permutation |SDK message_passing bank14, input2/output7; completion task22| Existing wrapper TRANSPOSE_PAYLOAD and allreduce STATE_DONE dispatch hook. |
| H DSR allocation |dest IDs1,4,5,6,2,3; src1 IDs4,1,6,7,2,3| Already time-multiplexed inside trains/reductions. |
| SUM DSR allocation |dest1,src0-1,src1-1| Overlaps H classes/IDs; safe only under reviewed temporal separation. |
| Explicit H arithmetic helpers |dest2,src0-1,src1-3| Also overlaps old H/SUM resource IDs. Not a free factor engine. |
| Host memcpy and SDK MP internals |Imported libraries, partly compiler-owned| Full internal route/task footprint not established by this source-only read. |

W/E color lookup, after expanding layout's color parameters:

| PE x parity |rx-west-train|rx-east-train|tx-west-train|tx-east-train|
| --- | ---: | ---: | ---: | ---: |
| even |4|5|6|3|
| odd |6|3|4|5|

Input queues are bound by the actual queue initialization, including crossing
train names: RX_WEST uses rx_east_train and RX_EAST uses rx_west_train. The
table records source names, not an invented new routing convention.

## 2. What the current transpose actually communicates

For row owner o=5*y+x, the old H source owner is `7*x+y`; destination owner is
`5*(o%7)+floor(o/7)`. It moves each three-word owner block to the one owner
needed by the H block-column trains. Owners0,17,34 copy locally. The other32
owners each send once and receive once, in two nonempty phases:16 sends and16
receives per phase; third phase has0/0 and performs final join checks.

Packet is four u32 words:tag plus the entire three-word input block. Tag layout
is `(epoch<<16)|(kind<<10)|source_owner`; existing permutation kind=3. The
source protocol bounds owner<35, nonzero epoch<=65535 and kind1..63. Each phase
uses a common SUM of send count, receive count and error count; errors are
recorded while predetermined remaining traffic drains, not by one PE skipping
the other half of the protocol.

This permutation cannot satisfy arbitrary factor remote dependencies. H's
column train sees a particular21-entry column slice; G row ownership is a
different access pattern. Neither cached H input nor the first G gather may
be assumed to provide GT's **new intermediate operand**.

## 3. Exact factor demand to be filled from saved G

For each factor A∈{G,GT}, destination owner d owns rows3d..3d+2. Demand is the
union of columns in those rows. Entries with floor(column/3)=d are local;
remaining distinct columns are grouped by source owner. Root-released factor
data will determine separate per-owner lists, pairs, payload volumes, maximum
fanout and row coefficient counts. Transpose shares coefficients but has its
own row/owner demand map. No cycle estimate follows from these counts.

`inspect_saved_factor.py` (if supplied) is strictly a sparse-array inspector:
it verifies the supplied SHA and exact n105 identity ordering, derives the GT
index view without numerical solves/factor construction, and prints bounded
JSON. It never imports candidate/solver code. Its output can describe an
unoptimized **serial pair schedule**:lexicographic (source,destination), one
directed owner pair per phase, tag+three source-owned values. That schedule is
a design upper-volume census, not compiled communication or latency evidence.
It may be so synchronization-heavy that the variant is not worth implementing.

The serial schedule uses existing MP point-to-point functionality rather than
designing a new router. It still needs new per-phase metadata/dispatcher code,
exact SDK MP reinitialization/lifetime proof and routing-library review. It is
not an admitted transport, and a more concurrent optimization is outside this
phase. Masked subsets/minimal payload and full-owner three-word payload must be
reported separately; only the latter matches the old four-word packet width.

## 4. Required future state flow and completion discriminator

Design sequence for each inverse action, **no overlap**:

1. Enter a new factor dispatch state only after H wrapper IDLE, no pilot SUM
   armed, no transpose MP pending and no factor epoch pending. Preserve H epoch;
   factor has its own bounded epoch and setup/iteration purpose.
2. Initialize G receive cache/poison and immutable owner operand. Execute every
   required G phase, validate kind/epoch/source/counts, consume callback once.
3. After all G traffic drains, compute local rows in ascending-column order;
   keep the resulting three-word middle buffer alive until all GT consumers
   finish. Join common error state before changing operand/kind.
4. Fresh GT cache/phase state; execute the GT schedule with different operand
   and tag kind; after drain, compute y. Do not reuse G packets as GT values.
5. For setup copy y to persistent w; otherwise enter existing SUM(y) phase4.
   Preserve r for rho. Common arithmetic/control resumes only after factor
   completion census succeeds. Any data error prevents numerical acceptance.

Task22 already dispatches MP completion through allreduce's
`f_state_entry -> if STATE_DONE -> f_external_completion`. The existing hook
returns true only for TRANSPOSE_PAYLOAD and changes phase before launching the
next collective. New factor dispatch must preserve this invariant and prevent
late/duplicate callbacks from reaching stale STATE_DONE logic. New phase/kind
numbers are deliberately **not assigned** here; the future ABI/source review
must reserve a collision-free domain. Merely binding task22 again is invalid.

Root timestamp callbacks must distinguish factor joins from BOOT/READY/DONE/
terminal events so factor traffic cannot overwrite root or per-H stamps.
Parent `before_root_broadcast` currently rejects unknown active wrapper phases;
therefore adding factor joins without updating its common matched dispatch is
not source-compatible.

## 5. Specific pre-implementation checks and stop conditions

- Saved G/GT needs, coefficients and original row ownership exactly bound to
  future fixture; first/last factor identity and actual w observable.
- Factor-tag/epoch/phase grammar, per-phase expected counts, local copies,
  zero-demand owners and cache write-once bits specified prospectively.
- Shared task22, queue2/7 and library bank14 complete/drain behavior proved;
  no new overlap with H queues or SUM DSR state.
- Exact send lifetime:do not reset TX/middle while an async send still reads it.
  Exact receive lifetime:do not reuse RX slot/cache before validation and copy.
- Missing/duplicate/wrong-owner/wrong-kind/stale-epoch packets invalidate
  acceptance; all predetermined traffic drains or bounded outer timeout records
  failure. A one-PE early return cannot strand peers while reporting success.
- Source arithmetic, counters, setup products and readbacks are qualified with
  synthetic cancellation/zero-row/transition cases before real native launch.

Unresolvable existing-transport/lifetime conflict gives STOP_NATIVE_VARIANT;
unquantified library/resource/code costs give UNRESOLVED, not a native GO.
