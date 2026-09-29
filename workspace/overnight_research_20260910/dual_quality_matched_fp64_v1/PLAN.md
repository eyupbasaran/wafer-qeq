# Quality-matched ordinary dual-PCG control

The parent has approved implementation and local tiny tests only. Actual source preparation and the two source solver cases require a later independent review and parent execution decision. The originally reviewed plan is preserved as `PLAN_V1_PRESERVED.md`; no numerical parameter or case selection has changed.

## Why this control is still needed

The audited projected-CG cases reach the joint primary/sensitivity gates in 44/58 updates with Jacobi and 38/46 with independently grown strength-3. Earlier dual-auxiliary counts used separate RHS residual thresholds and reached different charge errors. Those counts cannot settle whether projected CG uses less work to the same QEq accuracy.

Run exactly two conventional dual controls: Jacobi, then the same saved strength-greedy-r3 membership. This tests a standard formulation, not a new algorithm. It can falsify an apparent projected-solver advantage; it cannot establish device latency from host iteration counts.

## Fixed data and arithmetic

Reuse the authenticated H64 source matrix, actual chi, same-H64 KKT charge reference, strength-3 groups and common placement from `saved_control_accuracy_screen_v1/preparation-v1`. That preparation has SHA-256 `6e4e50db01c1fb771634d9059b1488b369ea2efe64a575c5b5cdc925a9a90452`. Its source H pin remains `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`.

Use the identical numerical Cholesky block action for strength-3 and identical diagonal action for Jacobi. The dual method uses B directly; it does not apply the projected method's constrained correction C. Factor construction and all actual B calls must be counted, including the absence of a separate B1 setup when it is not executed.

Solve `Hs=-chi` and `Ht=-ones`, both starting at zero, by two independent ordinary FP64 PCG recurrences. Keep the canonical CSR and row summation order. Host scalar/vector precision and single-thread settings match the projected controls. Dot products/norms use the same FP64 NumPy convention; charge sums use `math.fsum`.

Advance each active RHS once per pair round, in fixed s-then-t order. This is lockstep bookkeeping for two scalar recurrences, not block CG, a paired device implementation, pipelining or reduction fusion.

## Joint accuracy and early auxiliary completion

After every fully completed pair round, form `u=fsum(s)/fsum(t)` and `q=s-u*t` in the declared FP64 scalar/vector path. Here u is the reconstruction scalar; under `Ht=-ones`, the KKT multiplier in `Hq+chi+lambda*ones=0` is `lambda=-u`. Require a finite, strictly negative denominator before division; the raw negative-ones convention is preserved. Initial q is recorded as zero without dividing zero by zero or executing H*0.

Compute a fresh canonical `Hq`, then exactly the same metrics as the projected screen. Record the first entire primary gate: `eta<=1e-6`, max reference charge error `<=1e-6 e`, absolute neutrality `<=1e-10 e`. Record sensitivity at `eta<=1e-8`, max charge error `<=1e-8 e`, and the same neutrality bound. Here `eta=norm(P(Hq+chi))/norm(Pchi)`. Primary does not stop or restart the trajectory. Sensitivity terminates successfully.

Freeze the following auxiliary policy before any source result:

- Auxiliary freeze threshold is relative true Euclidean residual `1e-12`, four orders tighter than the tighter stationarity target. This is an engineering stopping safeguard, not a bound on reconstructed charge error.
- After an active RHS update, if its recursive residual ratio is at most `1e-12`, compute one fresh Hx and test that RHS's true residual. Freeze that RHS only when this certificate also passes. Its x remains unchanged in later pair rounds; no further H/B/dot recurrence work is executed for it.
- A false recursive freeze candidate remains recorded and the ordinary recurrence continues. Another candidate at a later round may receive another explicitly counted true check. No residual replacement, restart, tightening or unfreezing occurs.
- If both RHSs freeze before the joint sensitivity gate, stop as `AUXILIARIES_FROZEN_WITHOUT_JOINT_TARGET`. Preserve the endpoint; do not change the freeze threshold.
- Nonfinite or nonpositive curvature/preconditioned-residual products are failures, with no recovery. Preserve a partial pair round if s progressed before t failed. Do not mark a joint milestone from a partially completed pair.

Maximum 500 pair rounds, at most 500 updates per RHS. This fixed safeguard avoids continuing an already certified auxiliary solve into a zero-residual breakdown. Its extra checks remain visible. Charge-reference checking is an offline oracle, not a deployment stopping method or physical acceptance criterion.

## Counts and comparison

Save both complete recurrences, active/frozen masks, failed partial steps, all scalars, reconstructed q and every certificate. Distinguish pair rounds, s/t completed updates, s/t Krylov H applications, auxiliary freeze-certificate H calls, and joint charge-certificate H calls. The projected baseline has one Krylov and one charge-certificate H per completed update; the dual control normally has two Krylov and one charge-certificate H per complete active pair round. Do not omit the additional freeze checks or pretend certification is free.

Count all actual B actions, dot/norm/sum reductions, reconstruction divisions and vector operations. Report both total scalar H work and pair rounds at common joint accuracy, including frozen tails. Pair rounds do not prove a device critical path, and scalar counts do not prove a speedup. Independent audits must recompute first joint crossings and label their own extra H work separately.

## Budget and interpretation gates

The audited saved-control batch consumed 9.639868300000671 seconds after 126.38024930197571 seconds of partition work. The original shared 900-second ledger has **763.9798823980236 seconds** remaining. Pin the prior batch (`8c72c6b9555158b17f53b1b41ba28430a53669654f9be2110c5de40f9e410344`) and independent audit (`8b76b91b9e2fc141b2bbb77c8a5d0e49d04fe25bc3ca1ef4ffd210d611aba0ef`). Charge new durations to this balance; grant no fresh 900-second budget.

After parent approval: tiny recurrence, exact-solution freeze, false-candidate, partial-breakdown, charge-sign and counter tests; code freeze; then exactly two 120-second-bounded child cases, at most 240 seconds additional, with existing sampled 2 GiB limits. A failure stops the later case. No parameter/seed search, retries, new partitions or device runs.

If ordinary dual PCG matches or beats projected CG at common charge quality, withdraw any host-work advantage that does not survive this comparison. If projected CG retains lower scalar work but needs similar pair rounds or more reductions, retain both facts. Neither outcome establishes novelty. Strength-3's dominance among saved maps already removed the earlier limited convergence/locality conflict; this experiment must not restore that narrative by changing solver thresholds. The six adverse METIS states and incomplete standard-partition comparison remain explicit.
