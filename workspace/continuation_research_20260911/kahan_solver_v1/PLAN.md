# One full-solver Kahan checkpoint control

Date: 2026-09-11. Local CPU numerical experiment. No VM connection or device run.

## Question and fixed design

Does canonical-row FP32 Kahan evaluation of checkpoint Hq reduce full-solver work at the existing common charge/residual quality gates on the existing R1_1000 water3000 case?

Exactly one new arm, kahan_hq, starts from q=0. Only checkpoint Hq changes: separately rounded FP32 products followed in canonical CSR order by zero-seeded Kahan accumulation. Adding chi, projections, residual replacement, restart policy, ordinary CSR Krylov products, constrained Jacobi preconditioner, and recurrence remain unchanged. Kahan is an established numerical control, not a novelty claim.

Inputs are the existing closed solver-only bundle:
- manifest SHA256: 2075f20d2e319856d97a676a228f39acbf4c258348b06b97add1f5bd147683b5
- h32_csr.npz: 4c447576dd27d9e70f67880770ff960e7ba67f81a2be8e3bd66a8246bd8809bf
- solver-inputs.npz: 6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331

N=3000, nnz=1,259,602; H32, chi32, B32 and w32 are unchanged. No reference, old trajectory, or diagnostic endpoint is read by the candidate.

Online eta <= 5e-7 and scaled neutrality <= 2^-24; checkpoint every 16 updates or recursive candidate or cap; at most 200 updates. No threshold or schedule tuning after observing this arm. One bounded candidate process, 120-second CPU/wall allowance, single numerical thread, no retry. Fresh exclusive output, old evidence unchanged.

## Verification and comparison

Before the candidate: synthetic scalar Kahan equivalence, cancellation/empty-row cases, finite-input contracts, comparison of unchanged recurrence source, and shared-prefix control. Freeze code hashes in driver and plan hash in launch.

After termination: independent trace and arithmetic-ledger audit, independently reconstructed Kahan products, and offline represented-system reference evaluation. Audit may read authenticated reference vectors and prior saved controls; candidate may not.

Common offline gates: true projected relative residual <= 1e-6, maximum charge error <= 1e-6 e, scaled neutrality <= 2^-24. Report the old absolute neutrality threshold 1e-10 e separately. Count accepted termination, Krylov products, checkpoint products, restarts, global scalar reductions and checkpoint arithmetic.

Compare primarily to the already accepted pairwise (59 updates, 7 checkpoints) and blocked (58 updates, 7 checkpoints) controls. CSR reached its 200-update cap and is not an accepted-solve speedup denominator. The common prefix before the first checkpoint Hq should be bit-identical.

Kahan costs one multiply and four add/subtract operations per stored coefficient per checkpoint. Report all H products and checkpoint work, including no-cost-free setup caveat. CPU model construction and tracing are included in captured process wall/CPU time; these times are diagnostic, not Cerebras timings. Array-byte accounting does not establish a device per-PE memory footprint.

## Decision limits

One evolved geometry cannot establish generality. A reduction in accepted-solver work may justify a temporal warm-start control; equal or worse work narrows the opportunity. No device speedup, new algorithm, publishable result, or temporal benefit is inferred from this test alone. No extension to a new dataset, warm-start campaign, or native compensation run is part of this launch.

