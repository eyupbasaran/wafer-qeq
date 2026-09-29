# Terminal recovery and scientific assessment, 28 September 2026

The 26 September window ended at 21:00 UTC (27 September 00:00 Istanbul).
No new scientific work was launched on 28 September. This recovery observed,
retrieved and verified the already-launched compensated two-H simulator run.
All older evidence, source files and thresholds remain unchanged.

## Actual outcome

The runtime completed with exit 0, no timeout, fatal error or surviving
descendants. Its orchestration wall time was 2542.933958657 seconds; this is
not a device-performance measurement. Retrieval preserved 1161 receipt-listed
files. Local pre-ACK audit passed, then the actual receipt ACK completed, and
the final audit passed with native simulator execution and custody joined.

All 6000 output elements passed the unchanged empirical gamma117 criterion.
The unchanged secondary QEq product screen passed for both supplied q55/q48
checkpoint vectors. Their projected-product errors were
2.6518547795819566e-7 and 2.636279058601444e-7 (budget 5e-7).
The q55 host proxy meets the 5e-7 online residual threshold; q48 does not.
Screen PASS must not be described as two accepted native solutions.

| Instrumented implementation | Common-root cycles |
| --- | ---: |
| SDK-derived parallel Neumaier | 715586 |
| Our dense variant | 792997 |
| Our sparse variant | 887739 |

The SDK-derived accurate control uses 9.76% fewer observed cycles than dense
and 19.39% fewer than sparse. The comparison passes its prospective evidence
and numerical gates. It compares entire implementations with different
partitions, arithmetic associations and instrumentation. It does not isolate
a partitioning advantage. There is one observation per implementation; the
two input vectors are not repetitions. The common-root interval excludes the
initial BOOT reduction, final DONE broadcast tail, final SDK history copy,
host prevalidation/transfers and compilation. The first SDK history copy is
inside the interval.

## Scientific interpretation and next decision

This establishes a stronger, accuracy-screened control and removes an
important ambiguity from the previous comparison. It does not establish
performance superiority of our dense/sparse variants. Neither an accepted
complete native QEq solve nor a publication-quality end-to-end improvement
has been demonstrated. The fixed gamma117 inequality is empirical here;
the ordinary accumulation-depth argument does not prove the Neumaier tree.
The nearby checkpoints also cannot numerically establish arbitrary epoch
identity or general repeated-call correctness.

Do not spend another window optimizing the current sparse variant without
a concrete hypothesis that can beat this accurate control. If a new window
is authorized, the first scientific decision should concern complete-solver
feasibility and cycles to an independently accepted QEq solution, with the
accurate SDK-derived implementation retained as the control. New experiments
need explicit renewed time-window authority; this note grants none.

## Preserved evidence

- `sdk_compensated_runtime_v1/retrieval-v1/retrieved/retrieval-manifest.json`:
  `866ab3093fc50448a581100697aaa4377c93530e73d22d97a9245d8a9b0f4e29`
- `sdk_compensated_runtime_v1/acknowledgement-v1/result.json`:
  `71eeb56d0c2e34e8789be908b6f2e52049b1713c22bb5823eb5ed884c81dcd01`
- `sdk_compensated_native_audit_v1/release-v1.json`:
  `abaecb5cc5b0cb8074b7b37ff52bb580ae01f45d05b445fc916b2a1e59aadfbf`
- `qeq_operator_quality_v1/sdk-compensated-v1.json`:
  `2e83f67ff50c575ec5d34fda950614c2e3e0a201015776d4407daacc507fe66d`
- `sdk_compensated_comparison_v1/comparison-v1.json`:
  `8f23f9648b598bf7ab35f5d3daedd2632a146ee986953b3a8ff2bfe7c16098f1`

Fresh read-only VM observation at 28 September 14:11 UTC confirms the same
instance and boot, no scientific processes, all 114 guard jobs received,
idle guard phase, shutdown_requested=false, and no shutdown deadline.
The observation itself appears as a temporary python3 busy process.
Evidence: `vm-observation-recovery-20260928-v1/result.json`.
The VM remains running and may be stopped when the user chooses.

The expired heartbeat is PAUSED. A subsequent deletion request through the
automation tool was rejected by its safety reviewer because only pausing
was authorized. No workaround or further deletion attempt was made.
