# Compensated q55 operator screen

## Question and fixed comparison

Can the distributed, two-stage compensated operator produce an Hq accurate
enough for the existing projected-residual screen without changing the matrix,
saved charge vector, ownership, routes, or numerical thresholds?

Use the exact 3000-row represented FP32 matrix and saved CPU q55 used by
`parallel_checkpoint_screen_v1`. The new candidate admits one epoch-1 mode-0
call in a fresh 40-by-25 SDK session. It has no ordered-carry runtime path.
The original native output and its rejected numerical outcome are preserved.

The prior ordinary runtime used 1319.09 host seconds. Before seeing any new
native output, set the compensated SDK runtime cap to 5400 seconds (90 minutes),
with bounded runner/transport margins. This allows for the additional scalar
arithmetic. It is an operational cap, not an accuracy threshold, and a timeout
does not establish numerical failure or deadlock. Do not extend a running cap.

## Admission and outcome

Before runtime, require a completed compile, all 1000 actual compute images,
the unchanged 1024-byte static-memory reserve, and complete matrix-initializer
ELF checks. A successful scalar microprobe does not substitute for these gates.

Reuse the prior single-input driver, protocol helpers and numerical audit.
Change only the compile receipt binding, operation namespace/job identities,
and the explanatory driver docstring. The independent numerical functions and
thresholds must be unchanged. Eight local derivation tests cover those limits.
No expected Hq outputs are included in the native package.

After runtime, retrieve and verify the complete capture, acknowledge its exact
receipt while cancelling the guard's shutdown countdown, independently replay
the raw protocol, and evaluate numerical accuracy. A successful transport or
protocol outcome is not numerical acceptance. Preserve failures and timeouts.

The projected product-error budget stays 5e-7. The host-FP64 residual proxy is
reported against 5e-7. Endpoint thresholds stay residual 1e-6, charge maximum
absolute error 1e-6, and scaled neutrality 2^-24. Input-quality values describe
the saved CPU charge, not a newly computed device solution. The host proxy omits
native residual/projection/norm arithmetic and cannot prove device stopping.

## Performance interpretation

Raw same-root wrapper start/end clocks already exist in the common readback.
Retain them, but treat a single interval as an exploratory instrumented operator
observation, not a performance distribution or full-solver time-to-solution.

The new source also specializes mode admission to one ordinary product. Thus a
timing comparison with the older multi-mode binary cannot isolate compensation
overhead. A causal overhead study needs a matched one-mode naive build, the same
measurement boundaries, and repeated fresh-session runs. Do not compare this
40-by-25 product directly with the differently instrumented 50-by-30 serialized
checkpoint trace as if they were controlled performance arms.

## Following decisions

- If compilation fails: diagnose the first compiler error or actual memory
  constraint. Preserve the attempt; do not simply extend limits or retry it.
- If native accuracy fails: compare captured Hq with the fixed local directional
  model and locate error structure before trying a new arithmetic policy.
- If native accuracy passes: prioritize repeated-call/reset qualification and
  full-solver integration. Compensation itself is established prior art; one
  passing product alone does not support a novelty or publication claim.

The VM remains on during the user's experiment window. This document creates
no scheduled shutdown and launches no remote work.
