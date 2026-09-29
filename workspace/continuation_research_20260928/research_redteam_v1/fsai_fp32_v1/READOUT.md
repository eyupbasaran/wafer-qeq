# FP32 FSAI: accepted host endpoints; short-native gate failed

28 September2026. Root executed exactly one bounded FP32 pair after source and
synthetic-test review. It completed in approximately1.94s, exit0, with termination
confirmed. This is a new FP32/checkpoint-policy experiment; the earlier FP64
21H gate failure remains unchanged.

| Matched cold frame997 arm | Updates / Hp | Checkpoint Hq | Total H | Restarts | Factor products | Scalar SUMs |
|---|---:|---:|---:|---:|---:|---:|
| Jacobi |55|7|62|5|0|603|
| Fixed G32 FSAI |11|3|14|1|24|135|

Both endpoints pass the unchanged represented-problem requirements. Jacobi:
eta3.83778e-7, max charge error3.13153e-7, scaled neutrality9.41556e-9.
FSAI: eta3.64100e-7, max charge error3.97313e-7, scaled neutrality7.50810e-10.
An independent saved-output audit is being arranged by root; these values are
the recorded posthoc checks, not a claim of completed independent replay.

FSAI cuts updates80% and total H applications77.4% in this matched host pair.
It also requires24factor products, including two for actual FP32 w construction.
The step10 recursive candidate failed the explicit checkpoint (eta9.51968e-7),
so the unchanged policy restarted. Step11 passed. The extra checkpoint/restart
must not be removed to manufacture a12H result.

The accepted<=12TOTAL-H gate FAILED (14H); the>=50% reduction gate passed.
No20-frame campaign, precision/fill retry or native promotion follows from this
result. G remains the one frozen mutual31 pattern; the recurrence, period16,
explicit threshold and correctness criteria were unchanged.

Local arithmetic/setup timings are diagnostics, not benchmarks. Jacobi setup
plus solve took0.1601s; FSAI factor-load/operator setup plus solve took0.0873s,
before its already-paid0.5486s pattern/factor construction. Charging that original
construction makes the first FSAI host solve slower. No reuse was demonstrated.

This is a substantial fixed-preconditioner mechanism signal, not native speed,
new algorithm, chemical accuracy, scaling evidence or a publishable result.
The SDK-derived accurate two-H operator control remains715,586cycles against
792,997dense and887,739sparse. It must not be replaced by a weaker denominator;
the final target is an accepted complete solver with equally strong selective
accuracy/history controls. Current SDK3000 full-controller linking failure is
an implementation limitation, not a fundamental proof of SDK inferiority.

Next permitted step: offline factor graph/memory accounting only. No new solve.
Result SHA256:6e9310490d12f6109da1a8287bb8e04619e704598f73e594e6d41035e9a662d8.
