# Linear charge prediction: same-core temporal control

11 September 2026. One bounded local experiment following the user's continuation. This implements `../warm_start_v1/NEXT_EXPERIMENT.md`. No new source trajectory, reference solve, VM connection, native simulator or physical execution is needed.

## Fixed comparison

Use all twenty qualified water3000 R1 represented systems, MD steps 997–1016. Keep steps 997–1000 as paid bootstrap and evaluate every step 1001–1016. Reuse the existing isolated input sequence, SHA-256 `98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b`, and separately stored reference outputs. Do not regenerate or modify them.

The previous-charge comparison is the independently qualified warm-start result, SHA-256 `f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee`, with outer receipt `91ad2b729bb000fa7663109dcf1de0c18c4bd9285071afbaae7225bab5ef3f8c`. Its evaluation cost is 706 updates + 97 checkpoint H products = 803 H products. Do not compare against an unrelated single cold-start frame.

## Intervention and custody

Step 997 starts from FP32 zero. Step 998 uses this new sequence's preceding returned charge. Starting at step 999, form `FP32(FP32(2 * q_previous) - q_previous_previous)` with separate FP32 multiply and subtract, no fused operation or wider intermediate. Both historical charges must come from this new sequence's own returned endpoints. Never load the old candidate's charges, source histories, source charges or references into the candidate.

Use the unchanged projected Kahan-checkpoint core and unchanged H32/chi32/B32/w32 inputs. Every frame pays initial projection and a compensated Hq check, including the zero bootstrap. Preserve the fixed projected-chi denominator, online eta <= 5e-7, scaled neutrality <= 2^-24, period-16/recursive-candidate/cap checks, restart rules and 200-update cap.

Audit predictor bits, predecessor identities, every complete recurrence and check, counters and first-return decisions independently. Require represented-system true eta <= 1e-6, max charge error <= 1e-6 e and scaled neutrality <= 2^-24; report the old absolute neutrality <= 1e-10 e separately. Stop the sequence at cap/breakdown and preserve failures. The first false acceptance invalidates any dependent continuation for sequence-success claims. No outcome-dependent threshold or policy changes.

## Costs and interpretation

Report paired frame counts and bootstrap/evaluation/full-sequence totals. Include Krylov and checkpoint H products, logical FP32 scalar reductions, checkpoint coefficient arithmetic, preconditioner applications, projections and vector updates. Record predictor multiplies/subtracts and history copies separately from unchanged core counts. Two 3,000-element FP32 history vectors occupy 24,000 bytes; prediction temporaries, core working vectors and traces are additional storage. Input construction and reference/audit work remain separate and cannot be described as free.

Distinguishing measurements are initial fresh residual, first recursive-candidate update, additional updates/checks to accepted return and total accepted-solve work. A lower initial residual alone is insufficient. Lower work supports an ordinary predictor; similar first-candidate counts or a longer relative stopping tail motivates a separate convergence/restart investigation. Do not infer a causal mechanism from iteration counts alone.

This remains a short development trajectory. Linear-q prediction is a standard control, distinct from dual s/t-history extrapolation. Same-window cold starts, a competent own-history dual baseline, broader workloads, chemical accuracy and native costs remain outstanding. No device speedup or novelty claim follows from this test alone.

Matrices are prescribed by the saved source MD trajectory. The tested candidate's charges do not drive that trajectory. This experiment measures tracking and algebraic solution work on those systems, not coupled MD stability or force fidelity.

## Execution boundaries

Use fresh exclusive local output directories. Prepare minimal changes and bounded tiny synthetic tests, then root reviews and launches one candidate under the existing single-child, single-thread 120-second outer watchdog. The independent saved-data audit has a 170-second internal / 180-second outer bound and no candidate or reference invocations. Retain all old evidence and every new failure; no automatic retry. No old report, presentation, source result or candidate output is edited. Root closes the unit only after outer termination, complete results, fixed-quality checks and source identities are verified.
