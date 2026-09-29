# Fully paid auxiliary-seeded projected correction

Prospective specification, frozen before the actual run. This is a conventional baseline-strengthening experiment, not a claimed new solver or native performance result. The policy was chosen after inspecting this sequence in earlier experiments; this is an informed comparison on an existing trajectory, not a held-out generalization test.

## Question and fixed inputs

Can the source-derived s/t history predictor, followed by the unchanged reliable projected correction, meet the same final charge gates at lower total work than the qualified linear-q control?

Reuse the exact twenty isolated water3000 R1 H32/chi/B/w bundles, steps 997–1016, solver sequence SHA256 98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b. Steps 997–1000 are paid bootstrap; 1001–1016 are evaluation. The candidate receives no references, source histories, prior candidate endpoints or timing outcomes.

## Frozen algorithm and handoff

Start both four-slot s/t histories at zero at 997. Use the unchanged source-derived kernel (SHA256 43baf050c591daf14b062f3fdb605f833f0c50039decdcfe018ed7ca828e54f8): source cubic s/quadratic t extrapolation, sequential negative-RHS auxiliary solves, Jacobi B, weighted recursive tolerance 1e-6, source maxiter 400 and cap precedence. Every frame recomputes both auxiliaries and pays both initial H products; no cached saved endpoints are free inputs.

Form raw q=s-u*t with the same separate FP32 operations. Pass raw q directly to the unchanged qualified projected core (SHA256 0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a), arm kahan_hq, maxiter 200, period 16, online eta 5e-7 and scaled neutrality 2^-24. Retain all projections, restart rules and operations. Its initial two-pass charge projection and Kahan Hq replace the standalone final check in the prior source-derived screen. Do not execute that standalone check or another pre-handoff projection.

Commit the raw solved s/t values with literal four-slot descending copies only after an online correction endpoint is returned. Corrected q never enters those auxiliary histories. Do not carry corrected q between frames or alter predictors based on online error. Stop the sequence after auxiliary cap/breakdown or correction cap/breakdown. Preserve partial evidence and all attempted costs; never convert a failed endpoint to a successful history anchor. Offline quality failure invalidates the dependent sequence claim without rerunning it.

## Quality, evidence and costs

Retain complete auxiliary histories/predictors/traces, the raw reconstructed seed and all correction traces/checkpoints/counters. The independent saved-output audit must verify the exact seed-to-core handoff, every recurrence/first stop, raw s/t history commits, absence of a duplicate paid check and code/input/output custody. It must read no candidate implementation into its verification arithmetic. It may reuse the pinned independent source-auxiliary and projected-trace audit helpers; it must not execute a solver or regenerate references.

Common offline gates: represented-system projected eta <=1e-6, maximum charge error <=1e-6 e, scaled neutrality <=2^-24; online criteria above remain additional. Report raw-seed/initial-checkpoint and final quality separately, plus old absolute neutrality <=1e-10 e. Saved references remain the existing independently checked FP64 represented-system references. A successful algebraic gate is not a force, chemistry, SPD or coupled-MD certificate.

Count s and t separately, both initial products, every auxiliary update, every projected correction update, every paid checkpoint, all logical reductions, vector/preconditioner work, reconstruction, predictors and copies. Keep immutable history capacity separate from summed copy traffic. Explicitly count the extra raw-seed-to-core copy and auxiliary endpoint copies. Model/trace allocations are host overhead, not native per-PE memory. Kahan and ordinary CSR products have different arithmetic costs; aggregate H counts are not elapsed time.

## Bounded operations

One fresh exclusive local candidate operation after tiny synthetic tests and root review: outer 240 seconds, inclusive inner CPU/wall 230 seconds, sampled RSS/output at most 2 GiB, single-thread numerical libraries, per-update guards and a forced final resource sample. No child processes from the candidate, automatic retry, network, source export, compiler, simulator, physical hardware, cleanup or old-artifact changes. Reuse the existing local_once.py watchdog. At most 40 auxiliary solves and 20 correction solves, with their existing caps.

One independent saved-output audit after candidate termination, fresh exclusive output, outer 240 seconds, inner 230 seconds, RSS <=2 GiB and output <=128 MiB. Record audit-only H products separately. Tiny synthetic tests can run before these actual operations. Freeze reviewed code and plan identities before launch. Preserve any failures; no parameter changes within an operation.

## Decision

Compare only accepted-quality evaluation and complete-sequence costs with linear-q (745 evaluation H products; 948 including bootstrap). Bootstrap can reverse a scored-window result, so report both. A win establishes a useful standard-control benefit on this one prescribed trajectory; it does not establish novelty, projected-formulation superiority or Cerebras speedup. A loss does not exclude a reliable pure auxiliary method. Do not enlarge the workload or start another science arm within this operation.
