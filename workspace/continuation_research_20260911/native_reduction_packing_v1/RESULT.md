# Reduction packing: exact outputs, lower instrumented interval

11 September 2026. One fresh compile and one trace-suppressed simulator session
completed successfully. Independent saved-output replay passed. No process from
this operation remains active, and no retry or additional remote cleanup occurred.

## Measured result

| Mode | Body SUM calls | READY-to-DONE cycles | Observations |
|---|---:|---:|---:|
| Three sequential scalar sums | 3 | 10,654 | 4 |
| One three-lane sum | 1 | 7,665 | 4 |
| Wrapper control | 0 | 6,113 | 2 |

Packing reduced the instrumented interval by **2,989 cycles (28.0552%)**, a
1.38995 ratio of scalar to packed intervals. Every observation of each mode had
the same cycle count. All observations came from **one session and one binary**;
these are not independent repetitions or a confidence interval. Wrapper time is
reported separately and was not subtracted.

The root clock starts before READY broadcast and stops before DONE broadcast,
after the DONE gather. The interval includes common preparation, module and
diagnostic resets, body callbacks and completion work. It excludes host movement,
PRECHECK and the final DONE broadcast. This is an instrumented simulator metric,
not pure allreduce latency or physical-chip time.

## What was verified

Three fixed cases covered charge-derived/synthetic checkpoint-like contributions,
association-sensitive cancellation and all-zero reset. The charge entries are a
preserved 192-entry slice; the residual-like vector is explicitly synthetic.
Neither constitutes a complete chemical checkpoint.

- All **1,536 numerical output words** across eight work calls and 64 PEs
  matched independent integer-based binary32 replay exactly.
- Scalar, packed and repeated input calls returned identical per-lane bits.
- Two wrapper calls retained 384 device-poison output words after distinct
  host-poison initialization. Inputs, epochs, lane completions, native-diagnostic
  reset state and sticky errors passed.
- Full capture closure: 20 raw records, 230 operation receipts and 161,920 staging
  words. All 10 root-clock intervals were independently reconstructed.
- The 78 pre-runtime ELF images, including 64 compute images, passed the stored
  static-image gate; maximum low-address end was **35,952 bytes** under the
  49,152-byte bound. All 78 remained unchanged after runtime. Three additional
  generated auxiliaries were structurally inventoried separately; their loader,
  placement and SRAM semantics remain unverified. No full dynamic-stack or
  full-3000-atom fit claim follows.
- No simulator trace streams were created. Compile23.63s/runtime143.21s and
  total172.05s are orchestration durations, not scientific performance metrics.

## Critical interpretation

This confirms a useful implementation detail: the existing SDK-derived
allreduce supports batching these independent sums with the same FP32 association
on the fixed 8x8 mapping. It is **standard collective packing**, not a new
allreduce algorithm or an independently publishable contribution.

It does not establish hybrid-QEq superiority. Both the linear-q and auxiliary
controls must receive equivalent packing. The earlier hybrid has more total H
work including startup and fewer logical reductions; those tradeoffs remain
unpriced at accepted-solve level. No SpMV, canonical-row Kahan checkpoint, full
QEq solve, coupled-MD validation or physical hardware ran in this experiment.

## Next bounded step

Prepare the source-conditioned dependency ledger for both controls, then specify
one complete accurate native checkpoint on the same frozen 192-row mapping.
The checkpoint needs two charge projections, canonical-row Kahan Hq, two
fresh-gradient projections, and the final packed statistics. Export and replay
all intermediate vectors and the acceptance decision. Native global sums use a
different association from the host reduction, so this is a fresh arithmetic
candidate requiring later endpoint requalification.

Stop preparation if canonical complete-row accumulation, ownership and buffer
requirements cannot be specified within the supported resource bounds. Do not
substitute directional Neumaier for Kahan or expand the fixture to pass the gate.
Stop any execution on intermediate, callback/reset or resource failure. A reliable
pure auxiliary baseline and held-out workloads remain necessary before a broader
research claim. No further native gate has been implemented or launched here.

## Evidence identities

- Package63537B: `f0bf99986358df912d12fa80c9d160279c9e93a48224cd10a0f96f8f03fd8a1f`.
- Returned-operation outer receipt `launch-v1/status.json`:
  `3ca222d41d68cc2b3d6c8191ad708a9584c447d4bfe6334e1ab7e758590d912c`.
- Independent audit `review/evidence-v1/result.json`:
  `b82a2fbbf5f08690e80b3e08ec457ac8075b023eef9e28125cd8f4e1f4b78be0`.
- Audit outer receipt `review/launch-v1/result.json`:
  `bf116db7878ad192f02e1b2c209b5647434ebdacc083b8d4b483aba91499d32f`.
- Frozen audit code: `c42d97983265d04f714ff1a16c70a6ec2295dd033a1cb3a383c14d57e123dfea`.

Audit outer wall0.2409845s/CPU0.234375s, one normally terminated child. All source,
fixture and operation details remain in PLAN.md, LAUNCH_GATE.md, package-v1,
device-evidence-v1 and review. Old results and user documents were not edited.
