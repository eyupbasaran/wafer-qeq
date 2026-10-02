# Guarded exit and projected alpha in the exposed gauge cases

The guarded-exit diagnostic reaches a native-tolerance-valid result in all
four exposed fixtures. It needs four charge updates for either shifted case,
versus one when the projected-alpha numerator is added. Both unshifted cases
need one update in either arm. This is a local source-order diagnostic using
the existing native PME derivative reader, not an executed patched OpenMM
charge solver or a production repair qualification.

| Fixture | Guarded exit updates | Guarded exit final RMS / tau | With projected alpha updates | With projected alpha final RMS / tau |
|---|---:|---:|---:|---:|
| Positive bias, no common shift | 1 | 2.52867e-7 | 1 | 2.52153e-7 |
| Negative bias, no common shift | 1 | 2.45186e-7 | 1 | 1.58935e-7 |
| Positive bias, common 10 V shift | 4 | 0.746174 | 1 | 3.15238e-7 |
| Negative bias, common 10 V shift | 4 | 0.700911 | 1 | 3.49200e-7 |

All eight final charge comparisons to the preserved official cold CG control
pass the unchanged `1e-7 e` maximum absolute difference gate. All initial,
zero and first-direction gradient words match the previous replay; each
guarded-exit first update matches the original replay and each projected-alpha
first update matches the preserved one-step counterfactual exactly.

The driver made 38 native derivative evaluations in 80.829 seconds; the outer
guard completed in 82.063 seconds with about 584 MB peak committed job memory.
No Context, official charge solver, integration step or new native compilation
was involved. These eight final diagnostic states are **not added** to the
504-endpoint response cohort.

## What this changes in the interpretation

For these recorded states, fixing the common-mode-sensitive numerator is not
necessary to attain the residual contract after removing the erroneous
secondary successful exit. It prevents the poor first step and subsequent
extra iterations. This is an iteration-count observation, not a runtime
speedup, production robustness result or proof that the numerator change is
always beneficial.

The guarded-exit arm encounters very small positive curvature in each shifted
case, then large alpha and beta values, before recovering. Its success here
does not refute the upstream motivation to guard rare breakdowns, especially
in lower precision. A safe maintained-platform implementation still needs a
residual-qualified return and explicit failure/restart policy.

The positive shifted original replay still misses its earlier correspondence
gate. Both new arms inherit that limitation; the new diagnostic does not
retroactively qualify an official execution trace. All fixtures and mechanism
were exposed before this test. The only preregistration claim is that these
eight diagnostic arms and their fixed gates were written before execution.
The blocked water-response program was not involved, rerun or substituted.

The complete source, protocol, admission, raw inputs, all gradient components,
per-process receipts and terminal states remain in this directory. The
separate `AUDIT.json` verifies all 38 raw identities and uses exact integer
arithmetic to classify the eight final computed-gradient vectors. It does
not certify exact electrostatics or the native derivative implementation.
