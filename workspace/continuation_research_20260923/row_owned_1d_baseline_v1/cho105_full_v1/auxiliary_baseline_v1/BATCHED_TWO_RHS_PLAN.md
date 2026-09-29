# Trajectory-preserving batched auxiliary baseline

This is a source-level design and phase-accounting plan, not a new solver run or native qualification. The reference is the matched optimized sequential kernel `candidate-v1/kernel.py`, SHA256 `9d08a243cec694b8a520a2d8fdcd93d7dbabbe15d12a75dfb7f05b88d9316531`. Keep its positive-zero initial-H and unused-terminal-direction elisions. Its faithful control, policy, final charge checks and independently audited endpoint remain separate records.

## Legal batching boundary

The s and t solves have independent x, r, d, rho, norm, targets and update budgets. They share only immutable H/B, the immutable final-check denominator, and the reconstruction barrier. Within a refinement round the t residual does not depend on the preceding s correction. Both residuals and correction solves may therefore progress together, provided reconstruction waits for both lanes and the round-ending policy is unchanged.

Do not turn the two right-hand sides into block CG. Each lane retains its own alpha/beta and stopping predicate. Do not form cross-lane dot products, change row coefficient order, share a stopping norm, introduce an averaged tolerance, or substitute a different reduction tree.

| Stage | Batchable work | Dependencies that remain |
|---|---|---|
| Cold setup | None required | Preserve two chi projections and denominator norm; zero histories and both RHSs are unchanged. |
| Pair initialization | Pair b-norm sums; separately pair initial r-z sums | Finish each non-elided Hx before its residual; preserve each lane's norm/division and target check. Cold and correction x=+0 skip H exactly as the optimized reference does. |
| Paired PCG iteration | One two-vector gather and shared matrix traversal for both active d vectors; paired d-Hd sum, then paired new-rho sum | Both H products finish before curvature; each alpha precedes its x/r update; each z precedes its new rho; terminal beta/d elision remains lane-specific. |
| Charge reconstruction | Pair SUM(s), SUM(t) | Reconstruct only after both initial/correction solves finish. Preserve s-u*t FP32 operation order. |
| Charge check | Leave all existing seven scalar sums and Hq unchanged in the first baseline | Two q projections, accurate Hq, two fresh-gradient projections, residual norm, charge sum and L1 sum. Preserve online5e-7, neutrality2^-24 and independent1e-6 gates. |
| Rejected-check replacement | Pair accurate H(s), H(t) for non-exhausted lanes and pair their fresh-rho sums | Exact-zero and budget-exhausted lanes skip correction. The 0.01*rho_fresh targets are individual. |
| Round end | Wait for both corrections; preserve individual FP32 additions to s/t | Pay the next charge check before acceptance/cap/round/stagnation predicates, exactly as in the reference. |

### Unequal convergence and failures

At each paired iteration, freeze the lane that has reached its target or own remaining budget. It keeps its last x/r/d/scalars and does no further coefficient arithmetic. Its collective contribution can be +0 in an explicitly inactive slot, but that slot must never overwrite frozen scientific state. Count useful lanes separately from padded transmitted lanes. A single active lane may use a one-RHS transport only if that specialization preserves its per-lane associations and protocol; otherwise report fixed two-lane traffic honestly.

All PEs must agree on the active mask. Retain error and participant census checks. Two mathematical values plus existing participant/error fields require a **four-word collective**, not the current three-word value/census/error call. This new width and lane association need source and native verification; the existing 1/2/3-word SUM measurements do not establish four-word correctness.

An error in either active lane aborts acceptance. Interleaving can perform more work before noticing an error than the old s-then-t sequence. Successful per-lane trajectories can be bitwise identical; failure-event ordering and failure-work counts must not be represented as identical without separate evidence.

## Prospective phase ledger

For initial pair and each correction group g, let A_g be the number of invoked lanes and k_s,g/k_t,g their completed updates (zero for uninvoked lanes). Let F_r be the number of non-exhausted fresh-residual lanes after rejected check r, including a lane later found exact-zero. Let C be the number of paid charge checks. These are measured from saved events, not guessed from CHO projected-solver counts.

The optimized sequential implementation pays the following **mathematical scalar sums**:

`S_seq = 3 + 2*sum(A_g) + 2*sum(k_s,g+k_t,g) + sum(F_r) + 9*C`.

Pair corresponding lane sums, but leave the seven charge-check sums unchanged. The resulting dependency-respecting **mathematical collective phases** are:

`P_pair = 3 + 2*sum(1[A_g>0]) + 2*sum(max(k_s,g,k_t,g)) + sum(1[F_r>0]) + 8*C`.

The two initialization sums remain two phases; curvature and new-rho remain two ordered phases per paired update. Reconstruction falls from two phases to one. The count of useful scalar values is still S_seq. Metadata/census/error words, H precheck/READY/DONE phases, final consensus and any mask agreement are additional native costs. These formulas are neither a native cycle prediction nor the ABI5/ABI6 source-native collective count.

For the cold optimized case there are no paid initialization H products. Useful ordinary products remain `sum(k_s,g+k_t,g)`; ideal paired ordinary traversals are `sum(max(k_s,g,k_t,g))`. Useful accurate products remain `sum(F_r)+C`; ideal paired fresh traversals are `sum(1[F_r>0])`, plus C single-vector charge checks. Every active lane still multiplies every coefficient. Shared traversal reduces repeated coefficient/index loading, not the number of useful coefficient multiplications.

## Memory and liveness

Two-vector full replication adds exactly `4*N` declared bytes per PE over the existing single replica: **420 bytes for CHO105; 12,000 bytes for N3000**. It also increases row-segment and message buffering where both vectors coexist. It does not halve vector payload volume; the opportunity is shared routing/setup and shared coefficient/index traversal.

At L=3, a conservative auditable workspace holds x/r/d and one Hd-or-z scratch per lane: eight local vectors,96 bytes. In correction mode keep the base s/t while x holds the correction delta: ten vectors,120 bytes. RHS residuals can be reused after initial r and bnorm are formed; Hd can be overwritten by z only after both x/r updates have consumed it. Keep independent scalar rho/bnorm/target/budget/mask state. Final q/Hq/gradient may reuse work arrays after both corrections finish, but must not destroy s/t before a rejected check. These totals exclude immutable chi/B, shared replica, gather buffers, DSDs, task tables and code.

The compiled strict3000 progress image reaches46048 bytes, leaving2080 bytes under the48128 reserve ceiling. A naive second12KB replica cannot fit into that image. Removing an unrelated scientific state array does not resolve this gap. A chunk-streamed or partial-replication design would be a separate communication implementation requiring its own ordering/protocol qualification. CHO has a much smaller additional payload, but compilation still determines fit.

A useful intermediate baseline pairs scalar reductions while serializing H(s)/H(t) through the existing replica. It preserves the trajectories and avoids a second full replica; label it **paired-reduction auxiliary**, not batched SpMV. It cannot stand in for the strongest two-RHS implementation in a performance claim.

## What can be established without another numerical case

After the sequential matched case is independently audited, its per-solve arrays and scalar traces already determine each lane's initialization, active iterations, targets and terminal states. A read-only scheduler can interleave the same recorded operations, construct the above phase ledger, and show identical per-lane input/output hashes at all dependency boundaries. Fresh residual and correction events can be paired by refinement round. This needs no new trajectory, matrix solve or reference solve.

That ledger proves dependency compatibility and prospective work counts only. It does not prove that a new vectorized host reducer or native batched gather reproduces the same words. A host implementation can preserve arithmetic using separate existing per-lane FP32 primitives; changing to a generic matrix-matrix multiply or axis reduction is not equivalent evidence. Small synthetic tests should cover unequal convergence, exact-zero residual, one exhausted budget, correction restart, rejected final check and lane failure before attempting a native implementation.

## Decision for today's19:00UTC deadline

Finish and independently audit the already prepared sequential optimized control first. Its saved trace can immediately give paired phase counts and a liveness-informed baseline assessment. A genuine native two-RHS implementation adds an active-mask state machine, four-word SUM validation, paired gather/storage, shared two-output arithmetic, per-lane protocol counters and terminal capture; it is a moderate port, not a mode-bit change. Do not displace the current two-arm native CHO convergence milestone with an unqualified rushed port. Its absence must remain an explicit baseline limitation rather than be hidden by comparing only against sequential auxiliary work.

Concurrent auxiliary processing is established practice; this is a stronger conventional baseline, not a novelty claim. The official LAMMPS QEq documentation provides parallel S/T processing and states that its Kokkos implementation always uses it: https://docs.lammps.org/fix_qeq_reaxff.html
