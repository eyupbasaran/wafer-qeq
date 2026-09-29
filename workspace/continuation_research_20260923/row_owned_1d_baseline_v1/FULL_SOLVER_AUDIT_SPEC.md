# Full resident P2 solve: terminal evidence contract

This is a prospective audit specification, not a native result. The reviewed ABI5 kernel SHA-256 is `27a2293de455b5f502927634ae516ecf531663f13f7d119caa3d2c1b717d4734`. Compiled fit, actual execution, returned-file custody and receipt acknowledgement remain separate requirements.

## Fixed policy and comparison limits

One external start consumes immutable chi[3]/B[3] per PE, with w=B, and starts from q=0. The 40x25 rectangle owns three consecutive permuted rows per PE. Hp and Hq both use complete-row FP32 Neumaier accumulation. Initial/search/recursive-residual/checkpoint-charge/checkpoint-gradient projections use two passes; the Hp operator projection retains its existing one pass.

Checkpoints occur every 16 completed updates, on a recursive candidate, or at the cap. The full source removes the forced first-update checkpoint and third-H reason5 exit. Limits are 200 updates, 400 H calls, and 8,192 pilot SUM launches. Online residual <=5e-7 and scaled neutrality <=2^-24 remain unchanged. Independent endpoint residual and maximum charge error remain <=1e-6, with the same neutrality threshold.

The existing CPU controls use one-pass inner search/residual projections and ordinary CSR Hp. Their checkpoint models and reduction association also differ. Their iteration counts are not native predictions. Relaxed-online ordinary CPU results already satisfying the unchanged offline gates mean that compensation is not established as necessary for acceptable charges. This native all-compensated P2 solve is a correctness baseline.

## Clean nonzero-RHS terminal outcomes

Let K be completed updates, C completed checkpoints, H completed products, and S pilot three-word SUM launches/completions. For reason1 (online candidate) or reason2 (iteration cap):

- 1 <= K <=200; ceil(K/16) <= C <= K.
- Hp=K; Hq=C; H=K+C<=400; restarts=C-1.
- S=11K+9C+5; square roots=1+K+C.
- D=9K+5C+2-Z divisions, where Z counts zero-L1 checkpoints. ABI5 does not retain Z, so enforce 9K+4C+2 <= D <=9K+5C+2 rather than claim an exact count.
- Last checkpoint step=K; checkpoint pending=0; final logical H mode=1; one terminal callback; zero local/cumulative errors; clean terminal consensus.
- Final trigger bits are periodic=1, recursive candidate=2 and cap=4. Periodic/cap bits follow K exactly. At a nonperiodic, noncap termination, bit2 must be present. There is no forced-update bit16.

These SUM counts exclude operator protocol/transport collectives. Each H additionally uses PRECHECK MAX, READY SUM, a 3,000-word gather SUM and DONE SUM; terminal pilot consensus is MAX.

Reason2 requires K=200 and a rejected online checkpoint. It is a completed scientific nonacceptance outcome, not an SDK or transport failure. Independent endpoint metrics may still satisfy some or all offline gates; retain both facts without promoting a capped solve to native online convergence.

## Zero-RHS and error outcomes

A completed zero-RHS checkpoint has K=0, C=1, H=1, S=15, D=6, two square roots and no restart. Trigger=8, zero-RHS flag=1, q=0. Reason1 still requires independent endpoint audit. Reason4 records a rejected zero-RHS checkpoint and remains scientific nonacceptance.

Reason3 records a detected numerical/protocol error. Validate terminal identity, immutable input, coarse bounds and returned-state custody, but do not apply clean-path formulas, require all snapshot words to have been filled, or infer endpoint acceptance. Partial per-PE error/counter state must be preserved. Missing terminal completion or transport timeout is an infrastructure/execution failure handled by the outer controller.

## Operator and terminal-vector checks

For clean completed outcomes, operator lifecycle is [H,H,H,0], run_config=[H,0], and every PE has status [1,1,0,5,H,0,1,1,1,3,local_nnz,1,root,root,3,1]. PRECHECK=[H,0,0]; READY/DONE=[1000,1000H,0]. The largest epoch sum is 400000, exactly representable in FP32. Per-product state must be reset; cumulative lifecycle errors must not be reset.

Full terminal readback includes q/r/p/v, scalar/status/snapshot words, all root time words, immutable chi/B echoes, final operator input/output/config/status/collective/lifecycle arrays, and CSR prefixes with all row pointers. Exact expected initializer prefixes and term counts come from the frozen matrix archive. Prefix evidence is not complete runtime-matrix persistence.

At clean termination, input_bits=q and output_bits=last raw Hq. The last raw Hq equals snapshot words6:9; vector v is P2(Hq+chi); r=-v. Vector p is the last search direction, not a newly restarted direction. Snapshot words0:3 retain first Hp only when K>0; zero-RHS leaves these words poisoned. Words3:6 retain q before the last checkpoint projection; they do not supply the missing division results needed for exact charge-projection replay.

Scalar slots3/8 retain final gradient-projection means. Replay Hq+chi and the two FP32 subtractions using these actual captured words. Check r/v and exact native-association q sum/L1 and Jacobi denominator. Division-equation and squared-norm discrepancies are diagnostics; captured division/sqrt values are not independently certified by reusing them. Slots9:11 have last-write semantics and must not be interpreted as a final restart.

## Independent endpoint audit and claim boundary

Unpermute final q and use the original represented H32 and chi32 promoted to FP64, the independently checked reference, and the unchanged residual/charge/neutrality gates. No saved q55 fixture or CPU trajectory is an input. Report raw and projected final Hq discrepancies separately; these descriptive metrics do not add a new endpoint gate. If the independent normalization is exactly zero, require an exactly zero projected gradient for the zero-RHS endpoint instead of inventing a relative residual.

Reason1 plus independent endpoint PASS can establish an accepted native solution only after actual source/build identity, completed SDK session, full returned-file custody, raw readbacks and exact ACK are joined. The source-level auditor alone does not prove native execution. It does not replay the complete trajectory, every division/sqrt, initial update, or all checkpoint charge projections. There are no per-step D2H transfers and no performance or speedup claim from endpoint acceptance alone.
