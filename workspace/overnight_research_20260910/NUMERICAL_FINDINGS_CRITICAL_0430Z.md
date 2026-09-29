# Critical interpretation of the FP32 checkpoint findings

10 September2026. Read-only interpretation of preserved audits; no new numerical evaluation or literature search. **Share with caveats.** The blocked-checkpoint trajectory was deferred at the04:25 review deadline and has no source result.

## What the evidence supports

On one source-qualified water3000 matrix and its represented H32 QEq problem, changing checkpoint accumulation from canonical FP32 CSR to a fixed complete-row pairwise tree changed the outcome of the same maintained/restarted FP32 Jacobi solve. The audited CSR case reached its200-update cap without an online return and failed the final charge-error gate; the complete-row case returned its first online candidate at58 and passed the prespecified external numerical gate. This is a controlled, implementation-specific numerical finding. Later trajectories differ because their fresh checkpoint residuals feed restarts; the result cannot be attributed solely to a more accurate final stopping test.

| Audited source case | Updates/checkpoints | True projected stationarity | Maximum H32-reference charge error | Disposition |
|---|---:|---:|---:|---|
| CSR checkpoint |200/45|8.6485864e-7|2.3741856e-6 e|Cap; charge-error gate fails|
| Complete-row pairwise checkpoint |58/7|3.7107879e-7|3.5666572e-7 e|First online return; joint numerical gate passes|

Source: [independent resident trace audit](resident_fp32_stopping_v1/review/actual-audit-v1/result.json). The complete-row case used58 Krylov and7 checkpoint H actions, with633 logical FP32 global scalar reductions. The failed CSR case used200+45 H actions and2319 such reductions. These are literal work counts. A capped, unsuccessful control does not provide an accepted-solve latency denominator, and the two H implementations have different arithmetic costs. Do not turn200/58 or245/65 into a speedup.

The separate [saved-state association audit](native_checkpoint_association_v1/review/bounded-audit-v1/evidence/result.json) reconstructed all40-block partials for all seven fixed q states. Its deterministic two-level model preserved all seven online decisions. At the already returned58-state, blocked online eta was4.5380403e-7, below the frozen5e-7 threshold; the complete-row value was3.9049257e-7. The blocked computation's residual gap was nonzero, and individual error components differed. This is evidence that one explicit block-shaped association does not immediately destroy this fixed-state stopping behavior. It is not a robustness probability or a native-kernel result.

## What remains unproved

- Seven checkpoints are correlated states from one successful trajectory, selected by its fixed schedule. They are not seven independent problems. Agreement does not establish a distribution-wide false-acceptance rate.
- The blocked model was evaluated at unchanged q. It cannot improve those charges or their true residuals. It has not yet generated a new trajectory;58 iterations cannot be transferred to it.
- CSR failure is specific to this recurrence, representation,200-cap and fixed policy. It does not establish that ordinary PCG, every CSR implementation or FP32 QEq is incapable of the target.
- The complete-row trajectory already had a checkpoint passing the external joint gate at48. Its online test deliberately continued because of the tighter fixed5e-7 margin. Do not report48 as an operational stopping result or retrospectively loosen the margin.
- The proposed block tree differs from the existing native kernel's directional accumulators and arrival-ordered partial sums. Its source matrices, local row access, retained x values, merge protocol and global scalar association need device qualification. The observed12060-byte maximum simultaneous local-tree component and256-byte maximum one-row scratch are not a complete fit proof.
- No result establishes a new algorithm, a faster accepted solve on the simulator, physical WSE behavior or performance on an evolving molecular trajectory.

## Numerical accuracy versus chemistry

The external gate is true H32 stationarity<=1e-6, maximum error relative to the independently checked H32 charge reference<=1e-6 e, and scaled neutrality<=2^-24. These are prespecified numerical comparison targets. A small charge error does not, by itself, establish acceptable force errors, energy conservation, reactive events or trajectory fidelity. The H32 reference also represents a quantized problem; its difference from the source H64 reference must stay separate from iterative error.

The successful endpoint has absolute total-charge error1.4007092e-6 e. It fails the earlier FP64 absolute-neutrality requirement1e-10 even though scaled neutrality passes. We must either justify the scaled criterion scientifically in future work or improve the representation/constraint treatment in a separately reviewed experiment; we cannot silently call the criteria equivalent.

The [iQEq work](https://arxiv.org/html/2502.07907v2) discussed in [the targeted related-work recheck](RELATED_WORK_RECHECK_0401Z.md) evaluates charge accuracy together with forces and molecular-dynamics energy behavior. Its model differs from ours, so its tolerance values are not transferable. Its validation levels clarify what a chemistry-facing claim would require.

## Next-session decision, with explicit rejection conditions

**First gate:** finish review of the already frozen one-case [blocked trajectory plan](blocked_checkpoint_solver_plan_v1/PLAN.md), authenticate the completed saved-state audit and updated custody/budget ledger, then run exactly that new zero-start case once. Preserve the old controls; no reruns or retuning. Independently verify every recurrence, blocked partial, first online return and true endpoint, including the unchanged prefix through the first checkpoint. A false online return, cap or breakdown ends the present fixed-policy branch. Do not salvage it by reporting a different checkpoint. A source/harness failure is a technical failure, not evidence about convergence, and does not authorize an automatic retry.

**Second gate, only if the new case passes:** preregister a small held-out evaluation before viewing solver outcomes. A concrete minimum is six source-qualified snapshots: two fixed post-equilibration steps from each of three independently initialized trajectories using the same physical model. Freeze exact source input/force-field hashes, initialization seeds, timestep, the two step IDs, matrix/chi/charge conventions and case order before exporting solver outcomes. This is a proposal, not a completed preregistration: those trajectory inputs have not yet been qualified. Treat the trajectory as the sampling cluster; six correlated snapshots do not mean six independent molecular systems.

Run the unchanged CSR, complete-row and blocked policies on every frozen snapshot, with the same200-cap and first-return audit. No snapshot exclusions for condition number, convergence or unfavorable outcome. Reserve at most18 source cases and publish the complete pass/false-return/cap/breakdown ledger. Freeze the numerical gate unchanged; force/energy acceptance requires a separate teacher-reviewed chemistry protocol. If a different species mix or size is later claimed, add a separately registered source family rather than extrapolating from these water snapshots.

Reject a claim of reliable stopping if any returned held-out candidate fails its external joint gate. Reject the need for a more expensive checkpoint policy if the simpler, competently stabilized baseline qualifies the same cases at lower accepted-solve cost. If the current CSR policy succeeds broadly and the intervention only repairs this one development case, retain it as a diagnostic finding rather than a general optimization result. One-to-three saved iterations, a better proxy metric, or lower scalar H count with unpaid communication costs is not sufficient evidence of an important gain.

Before a paper claim, add a suitable standard stable control and measure the full accepted-solve cost with equivalent input/output ownership and accuracy. A reference-free higher-accuracy host checkpoint can be a diagnostic control, but FP64 arithmetic must not be assumed native or cheap. A device-oriented claim should compare against an appropriate resident-capable stable strategy, including its extra storage, synchronization and arithmetic.

## Novelty assessment

Residual replacement and residual-gap-aware stabilization are established: the preserved recheck links [Cools et al.'s rounding-error/replacement study](https://arxiv.org/abs/1601.07068) and [stabilized pipelined CG variants](https://arxiv.org/abs/1706.05988). Those papers concern particular Krylov recurrences and do not prove our policy; they do rule out presenting the general stability/performance tradeoff as new. Pairwise summation is also standard. QEq and a different chip are insufficient novelty by themselves.

The falsifiable research question remains: **Can an ownership-compatible FP32 checkpoint policy lower the complete cost of a charge-accurate resident solve against competent stable controls, while preserving independently checked stopping reliability on held-out source problems?** Tonight establishes a promising development-case observation and a narrow block-association feasibility result. It does not yet answer that research question or justify a strong-paper claim.

The analysis-validation workflow was used to separate observations, causal scope, correlated samples, numerical versus chemical acceptance, and unrun handoff prerequisites. No new source-array calculations were used for this note.
