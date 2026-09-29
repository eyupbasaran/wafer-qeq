# Interpretation and prospective complete-frame check

## What the accepted frame0 control adds

The reliable two-auxiliary-RHS host case passed the unchanged residual, maximum charge error and neutrality gates. Its independent saved audit replayed all113 H products and the complete event arithmetic and work ledger. The final represented-system residual is4.1384960e-7 and maximum charge error2.1185340e-7. The separate source-H64 diagnostic also passes; it does not replace represented-H32 acceptance.

| Cold frame0 host method | Ordinary H | Accurate H | Useful total H | Logical scalar SUM values |
|---|---:|---:|---:|---:|
| Retained projected P2 |49|4|53|522|
| Established residual-update constrained CG |49|4|53|240|
| Reliable auxiliary, positive-zero H and unused terminal beta/d removed |106|7|113|258|

These are independently accepted host work counts, not simulator cycles. The auxiliary result is51 s-updates and55 t-updates across six PCG invocations, two refinement rounds and three charge checks. It uses a400-update per-RHS budget and eight-refinement limit, whereas the projected methods have a200-update limit; those different predeclared limits must remain visible.

On this case, the projected formulations use60 fewer useful H applications than the reliable auxiliary formulation. Their different formulations and stopping policies produced these trajectories, so this difference does not isolate one optimization. It does **not** establish a native advantage over the strongest conventional auxiliary implementation. S/T batching can share traversal and communication phases without reducing useful coefficient multiplications. The sibling auxiliary `BATCHED_TWO_RHS_PLAN.md` specifies that comparator; its future phase ledger and any measured implementation must be reported separately from258 scalar values. A sequential auxiliary time cannot be presented as the best achievable auxiliary time.

The reduced-projection algorithm and batched auxiliary processing are established methods. A small CHO native speedup would be an implementation result. A substantial paper would need an independently accepted full-solver cost crossover against a competently batched auxiliary baseline, with an explanation tied to actual H and synchronization costs across complete systems of different sizes. Additional105-atom frames alone do not supply size scaling or diverse chemistry.

Sources: `host_tools/plan.json`, `audit_tools/audit_saved.py`, `auxiliary_baseline_v1/plan.json` (SHA5a08b335afcfa65870411d0d10478641f682f8b960c2697c69656d29814b511d), `auxiliary_baseline_v1/audit-result-v1.json`. The auxiliary candidate and its result remain frozen.

## Fixed next three frames, before inspecting solver outcomes

Use complete CHO105 source frames **1,7,15**, in that order. Run all three existing fixed host policies on every frame: strict P2, residual-update constrained CG and the optimized reliable auxiliary. This is nine prospective cold cases, each one attempt under110-second cooperative and120-second outer limits. Retain all failures, caps and nonaccepted endpoints. Do not select a successful subset or change thresholds after results.

These are additional **development-trajectory checks**, not held-out chemistry or an independent validation dataset. They are consecutive frames from the same16-frame trajectory that was already used for union-graph scheduling and prior analysis. Selection spans early, middle and final points without consulting new convergence outcomes, but the frames remain strongly related. A later genuinely held-out trajectory/system should be specified before tuning for it.

For each frame, reuse the input loader's complete-source reconstruction and FP32 representation rules with an explicit frame argument:

1. Bind the same dataset manifest, arrays and source-evidence archive. Require matching frame index/source timestep and neutral charge.
2. Read only `hessian[f]`, `electronegativity[f]`, original atom identities/types and source `eta/chi` plus edge interval `edge_offsets[f:f+2]`. Reconstruct every periodic edge and verify exact H64/chi identity. Never read source converged charges or S/T solutions.
3. Cast once to H32/chi32; preserve sparsity and symmetry, construct B=w from the FP64 reciprocal of the represented diagonal, and use identity ownership on7×5 PEs with three rows per PE. Recompute each frame's row/owner NNZ; do not assume frame0's4239NNZ or196 capacity. If later compiling multiple frames, freeze one common capacity from their input censuses before observing solve outcomes.
4. Create and independently cross-check the represented and original-source auxiliary/KKT references in a separate audit-only contract. Solver plans contain no reference paths or values. Freeze all nine case IDs, all inputs and all policies before the first case.
5. Keep online5e-7, offline residual1e-6, charge error1e-6 and neutrality2^-24. Preserve200 projected updates versus400/RHS and eight auxiliary refinement rounds. All cases start from zero with no history transfer.
6. Report each case's acceptance, endpoint metrics, ordinary/accurate H, logical SUM values and prospective batched phases where independently qualified. Do not convert those counts to native speedup. A later chronological warm-start sequence is a separate experiment requiring method-owned history and equally strong predictors.

Exact additional source-frame hashes from the authenticated dataset manifest:

| Frame/timestep | Original export SHA256 |
|---|---|
|1|05a764946ea84754535e5a86ce091fb46882b80f18f195132fdfde1b0dd5da52|
|7|1445b49a1ffe786033f97b11e6f8b8b6ba46d9a7b2e7034a4be94a766a45e815|
|15|800f73cf5650bea674a6dede514403a3b2e64cb69672a9b37530a01c26cc0a56|

This document specifies prospective work only. It creates no fixture, reference, scientific case, native candidate or operational control. The dataset remains local-only pending redistribution review; the algebraic gates do not establish force/energy accuracy.
