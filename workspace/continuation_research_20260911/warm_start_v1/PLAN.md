# Previous-charge warm-start control

11 September 2026. New local numerical experiment following full qualification of the twenty water3000 R1 frames. This is an established control, intended to assess the work remaining for a temporal solver improvement. No VM or Cerebras execution is needed.

## Fixed question

How many accepted-solve operations does the existing FP32 projected solver with compensated checkpoints require when each frame starts from its own previous returned charge?

Use every step 997–1016 in order. Step 997 starts from zero. Steps 997–1000 are paid bootstrap; report steps 1001–1016 separately and also report the full twenty-frame cost. Do not use the earlier single-geometry cold-start result as a whole-sequence denominator.

## Data and references

The controlling source is `../temporal_source_v1/validation_v2/evidence-v1/result.json`, SHA256 `ba2530d8436dcaa8667af3264bca8ec47c49b00c3f10a17dd311c84a9a24fc32`, with passing whole-child receipt SHA256 `302b6124090ef9b5d8b829932bf24781a7a452a29d8084d182b2b9250e8c90f5`. All source coefficients remain intact.

Cast each source H and chi once to FP32. Construct the unchanged stored Jacobi reciprocal and w=B. Cross-check two FP64 references of this represented system through separate auxiliary and augmented-KKT factorizations, using the existing residual, neutrality and agreement gates. Independently verify their saved equations and exact input construction without additional solves. Successful LU is not an SPD certificate or rigorous forward-error bound.

Keep source charges, histories and reference arrays outside the closed candidate input bundles. The candidate may read only each frame's H32, chi32, B32 and w32, plus reference-free file identities and its own preceding returned charge.

## Solver intervention

Only initialization changes: project the supplied previous charge, pay an initial Kahan Hq/checkpoint, allow immediate return, and otherwise start the old recurrence from that freshly computed residual. Pay the initial checkpoint even for the first zero start. The denominator remains ||P chi||. Preserve the 5e-7 online projected residual threshold, scaled neutrality <=2^-24, period-16/recurrent-candidate checkpoint schedule, restart rules, arithmetic ordering and 200-update cap.

Stop the sequence on a cap or numerical breakdown. Preserve all attempted frames. An offline false acceptance invalidates its dependent continuation; such results must not be reported as an accepted sequence. No post-outcome threshold or checkpoint tuning.

## Verification and accounting

Check every saved update, initial and later checkpoint, first-return decision, history handoff and arithmetic ledger independently of candidate code. At each returned charge require represented-system true projected residual <=1e-6, maximum charge error <=1e-6 e and scaled neutrality <=2^-24. Report the old absolute neutrality <=1e-10 e separately. These algebraic gates do not establish molecular-force accuracy.

Count initialization/checkpoint and Krylov H applications, reductions, projections, preconditioner setup/application, restarts, coefficient arithmetic, bootstrap and history storage. Report immediate acceptances and median/worst correction counts. Source production, reference factorizations, audit recomputation and CPU tracing resources are separate from candidate work. CPU wall time is not a Cerebras speed measurement.

## Bounded execution

Prepare and review small tests before each actual stage. Reuse the existing local one-child watchdog; use exclusive new output directories and preserve failures. Reference preparation has a 540-second inner /600-second whole-child bound and sampled 2GiB RSS /1GiB output limits. Candidate sequence has a 120-second whole-child bound. The independent saved-evidence audit has a separately declared bound before launch. Run each actual stage once after root review, with single-thread numerical libraries. No automatic campaign, remote connection, old-evidence overwrite, cleanup or presentation/report edit.

## Decision limits

If ordinary warm starts require very few corrections, an anchor/difference method has little remaining work to save after paying its own setup and refreshes. If substantial work remains, proceed to the stronger ordinary two-auxiliary-solve s/t predictor with candidate-owned history and quality-matched stopping. A q extrapolator is a different method. Neither outcome alone establishes novelty, scalability or publishability; this is a short development trajectory from one water model.
