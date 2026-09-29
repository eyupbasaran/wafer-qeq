# Prospective temporal robustness comparison

Status: design only. No new plan is frozen and no source case, reference solve, compiler, SDK or remote operation is executed.

## Fixed cohort and question

Use frames **998, 1004, 1010 and 1016**, the exact stride-six set selected earlier for the inner-projection cohort. Run all three checkpoint arithmetic policies on every frame: **12 new cold solves**. Fix the order by ascending frame, then ordinary, pairwise, Neumaier. Do not select frames after examining outcomes, substitute failed cases, or stop after a favorable subset.

The question is whether the frame997 ranking of checkpoint arithmetic at online tolerance1e-6 persists across these nearby represented QEq matrices. These frames are already used development data: all appeared in the September11 warm-start sequence, and each later received a cold P2/P1 comparison. They are correlated snapshots from one water trajectory, not unseen inputs, four independent workloads, or a held-out validation set. This experiment can falsify local robustness; it cannot establish broad chemical or matrix generality.

Four frames cost at most24 minutes under12 sequential120-second case bounds. If a smaller experiment is required before preparation, use only the fixed endpoint frames998 and1016, six cases/12 minutes maximum. Do not decide whether to add the middle frames from observed outcomes. The recommended design is all four.

## Matched policies

| Property | Fixed across all12 cases |
| --- | --- |
| Initial state | Fresh q=0; no previous solution, source charge or history |
| Hp | Increasing-column full-row naive FP32; separate product and addition rounding |
| Hq arms | Ordinary forward naive; adjacent balanced pair tree with positive-zero power-of-two padding; forward Neumaier with final sum+correction |
| Matrix and coordinates | Frame-specific represented canonical H32; shared frozen seed0 permutation; sorted H[p,:][:,p], chi/B/w[p] |
| Recurrence | Original P2 search/residual, P2 initial and checkpoint projections; constrained Jacobi unchanged |
| Checkpoints | Period16, recursive-candidate trigger and cap; online residual1e-6 for both triggers and acceptance |
| Independent endpoint | Promoted represented H32/chi FP64 residual<=1e-6; charge max error<=1e-6; scaled neutrality<=2^-24 |
| Bounds | At most200 updates; one process/attempt per case;110-second cooperative and120-second outer limits; no retry |

The three completed frame997 online1e-6 results remain separate supporting evidence and are not rerun. The older four-frame P2/P1 outputs cannot substitute for any new arm: they used SciPy ordinary products, full-row Kahan checkpoints and online5e-7. Warm-start outputs also cannot substitute for these cold solves.

No additional product-error threshold is introduced. Saved Hq errors may be reported descriptively; the unchanged full-solver endpoint and online gates determine acceptance. This is separate from the earlier saved-q55 single-product screen's error budget.

## Qualified inputs and references

The existing cohort plan is `continuation_research_20260923/single_pass_cohort_v1/plan.json`, SHA256 `361bf22d1c1d582cc51126feb819ad404b20ce2ccae33d8f2630309a8b737198`. Audit-only reference bindings are in its `audit-inputs.json`, SHA256 `ff5489e995320ce37664fb55ac62dfb7cac6a8fdcf0a68ff0b749d2ea2c99c4f`.

Each frame directory below is under `continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-F/`. Solver files are `solver-only/h32_csr.npz` and `solver-only/solver-inputs.npz`. Audit-only files are `reference/reference-vectors.npz` and `result.json`.

| Frame | Rows | H32 nonzeros | Maximum row terms | Preserved reference KKT relative residual |
| --- | ---: | ---: | ---: | ---: |
| 998 | 3000 | 1,259,622 | 448 | 2.326e-15 |
| 1004 | 3000 | 1,259,758 | 447 | 2.437e-15 |
| 1010 | 3000 | 1,259,834 | 450 | 2.421e-15 |
| 1016 | 3000 | 1,259,746 | 451 | 2.377e-15 |

All four preserved preparations report `PASS_REPRESENTED_H32_REFERENCE`, with no failed gates. Current file bytes and hashes were checked against the prior cohort bindings during this read-only design review. The stored KKT residuals above are prior reference evidence, not new computations.

| Frame | H32 SHA256 | Reference SHA256 |
| --- | --- | --- |
| 998 | `b7e73992b401c14a9f08980f0fac902ba4549e4acd68155c599ee330058f73bb` | `def62ccbf9731764bb7f9327783798411a95f665da3331e4f84cab7ebb36fe9a` |
| 1004 | `d6e8ccea96f1d583f7ef9e94b1a6500b9d2b4d20aa2f495bca73cb282932da32` | `2c0ff078b51aff3ddcc30de338ae12b43fc9c7c695e22639a9ebb1dd52e97952` |
| 1010 | `395d14e2fd673fa0682cd4babbde9d187a13ce8ee422904a0a18ce19efc2863b` | `da3066baf2d567b40e659bc0d73127adf264ebf4130dae157b778f5737423c36` |
| 1016 | `f1439e5342f4a04b6c013e470615d94e614af167f2256cca61c19f130aae3e7a` | `5c3978a15a31155b834b72910de660749bceb5ec23b4298d72a98c4c077ea9b6` |

Per-frame preparation-result hashes, respectively:

- 998: `f1b759e46bfe4db1118507489360f335995e000e2aa2bb3ed88ceaf31cdcb1b8`
- 1004: `7967d3c164d04cd26cd0ff8251b27f31cea1d459cc6551fe10dbaed2638c0ef7`
- 1010: `021b8f769b2924cbb9df5f3f84b9b2e2b423b897f3e9c51cdc9743323f5819f5`
- 1016: `77879567938dd6a0c57b47b45b1e8a1873a4ec3d7c8435f0794fa7d6e81a73a0`

All four chi/B/w archives share SHA256 `6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331`. The permutation is `C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1/inputs/permutation.npz`, SHA256 `0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182`.

Reuse each frame's q_kkt/lambda_kkt reference for **its own represented H32**, with an independent saved KKT equation check before evaluating the terminal vector. Never use the frame997 reference or H32 to audit another frame. The solver receives no reference vectors. Maximum row lengths are below512, but that does not prove the current compiled three-row owner capacity, routing or native memory footprint for these different matrices.

## Minimal implementation path after review

Reuse the immutable P2 core `b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f`. Authenticate its original5e-7 constant, then set the newly loaded module's ONLINE_TOL to FP32(1e-6) before each fresh solve, as in the qualified stop-policy controls. A common runner needs only explicit per-case frame/input records and model/adapter selection; it must not alter the recurrence.

Use the current ordinary/Neumaier adapter and full-row model for those two arms, and the pinned pairwise adapter/model for the third. Freeze all12 case/input/source identities before execution. Preserve every intent, result, trace, timeout or cap in exclusive per-case paths. A case hitting its cap is a scientific nonacceptance, not an infrastructure failure or permission to retry.

Reuse the terminal-aware P2 stop-policy replay, including updating both the replay object and copied function globals to1e-6. Reuse `single_pass_cohort_v1/audit_saved.py:frame_data` semantics to bind each frame's matrix, reference and inverse permutation. Avoid importing the solver core into the independent auditor. Conditional recurrence replay must use saved products, never silently recompute a different association. Keep all-floating-replay and native-reduction-order claims false.

For completed nonzero host paths, verify the existing P2 ledger: H=K+C and logical scalar reductions=10K+4+7C. These are host control counts, not the native ABI5 pilot formula or measured cycles. Retain accepted, capped, endpoint-failed and incomplete outcomes separately; no best-iterate selection.

## Decision criteria and limitations

Report the full four-by-three table: status, independent endpoint metrics, updates K, checkpoint products C, total H and logical sums. Show paired differences only for qualified cases, and include failures in every aggregate denominator. Runtime durations are host operational diagnostics, not native cost estimates.

- If pairwise passes every frame with work comparable to Neumaier, the local case for requiring compensation weakens; pairwise remains a credible lower-cost baseline to test natively.
- If pairwise or ordinary fails while Neumaier passes on the same fixed frame, that is a concrete robustness distinction at this policy. It does not establish universal necessity.
- If ordinary matches both accuracy and work, numerical sophistication has no demonstrated advantage in this cohort.
- If rankings vary, report the variation; do not summarize one favorable frame as the general result.

Even all12 successes would establish only robustness across this already studied temporal neighborhood and fixed permutation. A later generality study needs another system/trajectory or genuinely held-out frames selected before outcomes, plus association/partition sensitivity. None of these host outcomes qualifies a native solver or establishes an end-to-end speedup.
