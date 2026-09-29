# Measurement and baseline critique

The current experiment can establish a simulator result for two checked, complete H applications on one fixed frame. It cannot isolate network speed or establish that either implementation is a competitive production SpMV baseline.

## Source-level overhead is substantial

The natural-CSL kernel removes the explicit scalar DSR reload/scratch implementation. It retains every primitive-result `regular` check, the Neumaier branch and correction, and a per-term status increment. One nonzero executes one multiplication and four additions/subtractions, each followed by a regular-number check; each row adds a final checked correction. Across two H applications, this is **12,602,700 source-level primitive-result checks and 2,519,340 term-counter increments**. These are source work counts, not measured instruction counts or cycle estimates. The compiler can inline or otherwise change their cost.

This common checked row code may dominate both arms and hide a communication improvement. Conversely, it may make a weak row implementation look like a communication bottleneck after a local arithmetic change. Native row-phase timings should decide which is happening. Passing the fixed bitwise oracle establishes agreement for the two inputs; it does not establish universal floating-point equivalence of plain CSL expressions. The official documentation distinguishes FP32 add, multiply, and multiply-add builtins, while its `noinline` description concerns call inlining. Neither alone establishes the emitted arithmetic sequence of this candidate. [Cerebras builtins](https://sdk.cerebras.ai/csl/language/builtins), [CSL functions](https://sdk.cerebras.ai/csl/language/syntax#noinline).

Dense and sparse also pay different validation work:

- Dense clears and scans 3,000 vector words per PE per H: 6,000,000 poison stores and 6,000,000 replicated-word regular checks across the two applications.
- Sparse compact extents are 456–681 words (median 519; total 523,380 across owners). Two applications clear 1,046,760 compact words. Sparse additionally clears row and validity buffers, checks every compact store, updates validity bits and counters, scans completed compact storage, and processes packet headers/descriptors.
- Sparse cold setup scans 3,120 mask positions per PE for table consistency and another 6,120 positions per PE in descriptor validation, plus descriptor bookkeeping. Both arms validate all CSR terms once. A two-use benchmark legitimately charges this setup, but is a demanding short-reuse case for sparse metadata.

Therefore, fewer dense replica checks and poison stores can contribute to a sparse win. That is an end-to-end checked-implementation advantage; it is not evidence that the network itself delivered the same speedup. Sparse's extra validation can also erase a genuine communication reduction. Neither direction is predetermined.

## What the existing clocks separate

| Observation | Included work | Main interpretation limit |
| --- | --- | --- |
| `t1−t0` | Local CSR and transport setup validation | No global setup waiting |
| `t2−t0` | Setup through its global admission | Local start skew remains |
| `t4−t3`, `t7−t6` | Input validation, vector reset, READY agreement, transport/packing, receive validation | The label “distribution” does not mean network-only time |
| `t5−t4`, `t8−t7` | Checked Neumaier row evaluation and term counters | Cannot separate arithmetic from its checks/counters |
| `t6−t3`, `t9−t6` | Each H interval including its completion agreement | Includes protocol costs |
| `root_time` | Common initial broadcast, setup, two H applications, intermediate agreements, final reduction | Excludes initial BOOT reduction, final broadcast tail, host uploads/readbacks, and compilation |

The root bracket is the main paired cost. Report row and distribution intervals to explain it. Do not sum different PEs' phase maxima and call that an observed total. Timestamp calls and stores perturb execution too, although their source count and locations are matched; their cost has not been separately measured. Prefix-only host reads lie outside the bracket and do not generate a device-cycle improvement.

## Honest interpretation and one bounded follow-on

If both arms pass, a defensible statement is: “For this frozen 3,000-row geometric mapping and two fixed input vectors, the sparse/dense checked implementation required X/Y simulated cycles including cold setup.” Attribute the difference to the whole checked operator. If sparse loses, the result rejects this implementation for this two-use regime; it does not reject sparse communication in general. Neither outcome yet demonstrates a full QEq solve, scaling, hardware performance, general chemistry, or a publication-level novelty claim.

Finish the present matched pair before changing it. If row time dominates, the smallest useful follow-on is a separately named **counter-hoisting ablation** in both arms: replace the per-term `status[10]` increment with an update after each successfully completed row, while keeping the same arithmetic operations, regular checks, output oracle, final counter values, transport, and clocks. This tests instrumentation sensitivity without removing arithmetic validation. It will provide no gain if the compiler already performs the equivalent optimization. A large reduction would expose a measurement/baseline-quality issue; it would not be an algorithmic contribution.

If distribution dominates instead, the current clocks already show that row optimization is the wrong immediate target. Keep the bounded claim about checked end-to-end cost. Do not silently remove poison/coverage/regular checks merely to improve the sparse/dense ranking.

## Source anchors

Reviewed natural dense `kernel.csl`: `regular`/`checked` and arithmetic helpers lines 44–63; dense reset/scan lines 71–86; complete rows lines 103–123; clock/phase transitions lines 419–468. Natural sparse `kernel.csl`: descriptor validator lines 146–180; checked copy path lines 190–218; reset/final scan lines 258–290. Fixture counts come from the authenticated `operator_harness_v1/fixture-v1/initialization.npz` (`a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b`). No source, protocol, oracle, or VM state was changed for this review.
