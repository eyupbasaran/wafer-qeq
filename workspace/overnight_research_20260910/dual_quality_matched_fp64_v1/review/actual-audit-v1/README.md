# Independent quality-matched dual-control audit

The completed two-case capture passed the independent audit once, after four synthetic24-row audit-test groups passed. The auditor did not import the source solver or construct another iterative source trajectory.

| Preconditioner | Joint gate | Projected updates | Dual pair rounds | Projected scalar H, including certificates | Dual scalar H, including certificates |
|---|---|---:|---:|---:|---:|
| Jacobi | Primary | 44 | 45 | 88 | 135 |
| Jacobi | Sensitivity | 58 | 61 | 116 | 183 |
| Strength-three | Primary | 38 | 39 | 76 | 117 |
| Strength-three | Sensitivity | 46 | 47 | 92 | 141 |

Primary requires true projected stationarity and maximum same-H reference charge error at most `1e-6`, with absolute neutrality at most `1e-10`. Sensitivity tightens the first two thresholds to `1e-8`. All first crossings were recomputed from the stored charge vectors and original source H/chi/reference. No tolerance was added to these gate predicates.

The projected controls retain **34.75–36.61% fewer counted scalar H applications**, including all experiment charge certificates. Their round/update counts differ by only1–3. A dual pair round contains two independent scalar-PCG updates and could have a different paired implementation cost. These results establish a host-work difference at common numerical quality; they do not establish device latency or a new algorithmic contribution.

All110 checkpoints were checked:108 completed pairs and216 auxiliary updates. The audit independently checked both stored recurrences, canonical Hp products, diagonal/three-row B actions, source block factors, alpha/beta/rho, update bits and state links, `u=sum(s)/sum(t)`, `lambda=-u`, reconstructed q, fresh Hq certificates, endpoint consistency and every count category. The original92-file source/input closure, unchanged memberships/placement, case/preparation pins and six adverse METIS states also passed. The standard-partition comparison remains incomplete.

There were **no auxiliary freeze candidates or frozen tails**. The minimum recomputed recursive ratios were3.288e-9/2.389e-10 for Jacobi s/t and2.957e-9/1.264e-10 for strength-three s/t, all above the fixed1e-12 trigger. Thus no auxiliary Hx certificates or frozen-RHS transport work were omitted. The audit is explicitly scoped to these observed complete no-freeze traces; synthetic tests verify that failed/partial or frozen records cannot be silently promoted through this audit path.

Logical scalar-reduction counts, including monitoring and oracle diagnostics, were projected490/644 versus dual637/861 for Jacobi primary/sensitivity, and424/512 versus553/665 for strength-three. Dual p-norm diagnostic counts were90/122 and78/94; projected extra curvature plus p-norm diagnostics were88/116 and76/92. The detailed raw counter breakdown remains in `result.json`; logical host reductions are not measured device collectives, word counts or a transport model.

New child durations summed to6.977739900001325 seconds. Including prior partition126.38024930197571 seconds and saved-control9.639868300000671 seconds leaves757.0021424980223 seconds from the original900-second budget. No replacement budget or retry was introduced. The independent audit performed324 additional H-vector checks against saved vectors; these are audit-only work and are not included in the experiment totals above. The same-H reference was reused without a reference solve.

Arithmetic cross-checks use the declared `3e-12*max(1,abs(a),abs(b))` comparison tolerance; custody and linked update-array checks are exact. This tolerance does not relax the independently recomputed joint gates or establish a global SPD certificate. All evidence concerns one source matrix in host FP64 and a numerical reference, not independent chemistry validation, FP32 device robustness, complete-solver speed or publication novelty.

Result SHA-256: `ab59fb7a2e2b6329864cd84007f9e6070b2562b0cb4eb4b2ba2ce6c533a70780`.
Auditor SHA-256: `9dfab577b892ba4059d3d7070a8f4c72df16f29a37382d335da2a87c1d2a98f1`.
