# Caller-side local-SpMV profiling for the adviser report

The user's 9 September instruction authorizes additional profiling now and
prioritizes the unsent adviser report. The separate 48-hour research effort is
deferred. Existing source, data, evidence and report versions remain preserved.

## Motivation and hypothesis

The completed spmv_profile_v2 has correct science and exact repetitions, but
its cross-geometry slowdown changes by 2.465433 percentage points, above the
predeclared two-point limit. It remains diagnostic-limited. Read-only inspection
of the preserved ELFs finds no standalone fused_spmv symbol in any OFF PE image,
but finds that function in every ON PE image. This is evidence of changed code
organization consistent with an inlining change. It does not prove spills or
quantify the cause of the extra cycles.

The new design moves entry/exit instrumentation to the four full-solve call
sites, leaving the original fused_spmv function body unchanged. It keeps the
existing scratch timestamp API, record stores and raw ABI. This isolates the
placement change instead of also introducing unverified direct-pointer writes
or sampled-call extrapolation. Lower perturbation is a hypothesis to test.

## Fixed experiment

- Frozen CHO105 frame zero; identity row ownership; two FP32 Jacobi-PCG streams.
- R1: 105 PEs on 15x7, one row per PE. R3: 35 PEs on 7x5, three rows per PE.
- Same 210-word full-vector ADD-AllReduce, rtol 5e-6, atol 1e-7, maximum 128
  updates, replacement interval eight, total charge zero, and accepted 46-update
  path. All 22 non-timing fields must match each same-geometry historical parent.
- Four fresh OFF/ON builds; eight captures in order R1 OFF, R3 OFF, R3 ON,
  R1 ON, R1 ON, R3 ON, R3 OFF, R1 OFF. Both first OFF captures precede all ON runs.
- A fresh namespace /home/ubuntu/qeq-spmv-profile-20260909-v3 on the authorized
  ubuntu@13.48.56.68 host, using crbrs.pem, strict known-host checks and one
  connection attempt per transport. No overwrite, cleanup or automatic retry.
- Preserve the exact parent/science validators and the primary/independent
  raw-number validation approach. Verify allocated ELF section fit before
  runtime and retain the existing exact SDK support-file materialization check.
- No unrolled candidate, new dataset, sparse exchange, SDK baseline campaign,
  changed solver mathematics, physical execution or 48-hour campaign.

## Measurement contract

Record all 55 positive ordered local SpMV intervals: initial, 46 P products,
seven refreshes and final. The four call sites are prepare_initial_scalars,
prepare_php_scalars, prepare_refresh_scalars and prepare_final_scalars. The
separate probe call remains uninstrumented. Activation excludes diagnostics.
The row-loop source, operation ordering, numerical guards, original timing
boundaries and original communication are unchanged.

The preserved raw ABI is uint16[55,6] plus uint32[4] per physical PE, 676 exported
bytes. ON metadata is [1,1,55,0], OFF metadata [1,0,0,0] with zero traces. Overflow
flags the profile without changing science or overwriting records. Decode U48
timestamps on the host and validate geometry, all 55 intervals, all 46 disjoint
P-gathers, whole-time containment and exact normalized repeated measurements.

Call-site boundaries include call dispatch/return and timestamp-boundary work.
They are not instruction-only arithmetic time. No constant timer cost is
subtracted. Detailed boundary placement will be bound by the generated schema.

## Unchanged acceptance gates

1. OFF/original whole-envelope absolute shift <=1% for each geometry.
2. ON/OFF whole-envelope absolute shift <=5% for each geometry.
3. Change in R3/R1 slowdown with ON versus OFF <=2 percentage points.
4. All unchanged science checks and exact paired timing/profile repetitions.

Use inclusive exact integer/rational threshold comparisons. A failed gate is
reported and retained, not relaxed after seeing data. Compilation/simulation
failure stops this campaign; it does not trigger another automatic attempt.

## Report and closure

Inspect the resulting compiler function inventory as descriptive evidence,
without treating it as an additional outcome-selected acceptance gate. A passing
campaign supports a caveated matched local-SpMV readout alongside the separate
validated macro profile. Never combine durations from different profiler images
into one additive stack, label all remaining time communication, or infer a
causal critical path from PE-local means.

Update a fresh LaTeX/PDF report version with the actual outcome, measurement
scope and limitations. Retain 2-3 main pages with appendices as needed and all
user edits. No external sending is authorized. VM shutdown remains the user's
choice; notify when the completed work no longer needs it.
