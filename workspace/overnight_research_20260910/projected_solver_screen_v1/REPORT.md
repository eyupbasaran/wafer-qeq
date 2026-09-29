# A standard constrained solve improves the host work baseline

2026-09-10. Exact source water3000 initial frame; FP64 CPU arithmetic only.

## Result and interpretation

All eight fixed projected-CG cases passed the recursive stopping test, independently recomputed true projected-stationarity target, and `|sum(q)| <= 1e-10 e`. Each ran once. Eight small correctness tests also passed. No SSH, SDK, compiler, simulator or new source calculation was invoked for this screen.

For each fixed preconditioner/tolerance-label pair, the direct solve used **39.7–46.3% fewer scalar Krylov matrix applications** than the two preserved auxiliary solves combined. Its final projected stationarity and maximum charge error were both lower at all eight corresponding endpoints.

This is a useful improvement to our comparison baseline. Projected/constrained CG is an established method; this result is not algorithmic novelty. The two formulations use different stopping criteria, so the table is an endpoint comparison, not an equal-tolerance or optimized equal-accuracy stopping-policy comparison. It also does not establish a runtime gain: a paired auxiliary implementation can process the two RHS together, while direct CG incurs mean projections and constraint-aware preconditioning.

The main preconditioner conclusion is largely unchanged. At the tighter projected target, strength-6 needs 45 updates versus 49 for identity-6, an 8.2% reduction, and its maximum charge error is higher. This remains a modest standard-control advantage, not evidence of a strong new partitioning contribution.

## Results

`eta = ||P(Hq+chi)||_2 / ||Pchi||_2`, where `P` subtracts the mean. Charge error is `max|q-q_KKT|` in elementary-charge units, against the independently audited sparse-LU/KKT reference to the same source matrix.

The row label is the direct `eta` target and the earlier auxiliary `||b-Hx||/||b||` target. These definitions differ. “Dual products” is the sum of separately executed auxiliary scalar-CG products; it is not a measured paired-kernel cost.

### Numeric target label 1e-8

| Fixed preconditioner | Direct H products | Dual H products (s+t) | Direct eta | Dual eta | Direct charge error | Dual charge error |
|---|---:|---:|---:|---:|---:|---:|
| Jacobi | 58 | 108 (58+50) | 8.65e-9 | 3.19e-8 | 6.10e-9 | 2.93e-8 |
| Identity, block 6 | 49 | 89 (48+41) | 8.93e-9 | 2.49e-8 | 1.37e-8 | 5.53e-8 |
| Atom Morton, block 6 | 57 | 100 (55+45) | 8.70e-9 | 3.23e-8 | 1.04e-8 | 4.27e-8 |
| Preserved strength-6 | 45 | 81 (44+37) | 9.04e-9 | 2.63e-8 | 1.85e-8 | 4.89e-8 |

### Numeric target label 1e-6

| Fixed preconditioner | Direct H products | Dual H products (s+t) | Direct eta | Dual eta | Direct charge error | Dual charge error |
|---|---:|---:|---:|---:|---:|---:|
| Jacobi | 44 | 78 (44+34) | 6.46e-7 | 2.86e-6 | 4.53e-7 | 2.12e-6 |
| Identity, block 6 | 37 | 64 (36+28) | 8.63e-7 | 3.00e-6 | 1.62e-6 | 7.18e-6 |
| Atom Morton, block 6 | 44 | 73 (42+31) | 8.49e-7 | 3.14e-6 | 8.08e-7 | 5.03e-6 |
| Preserved strength-6 | 34 | 58 (33+25) | 9.07e-7 | 2.92e-6 | 2.13e-6 | 1.04e-5 |

Among the direct cases, tighter stationarity does not prescribe identical charge error across preconditioners. At `eta <= 1e-8`, Jacobi's charge error is about three times smaller than strength-6's, while strength-6 uses fewer iterations. The charge-accuracy tradeoff still needs explicit treatment.

## Executed algorithm and accounting

The exact frozen source CSR, chi, and prior permutations are reused. Every case starts at `q=0`, with `r=-Pchi`. If `B` is the fixed Jacobi or cached block inverse, the constrained inverse is

\[
w=B\mathbf1,\qquad d=\mathbf1^Tw,\qquad C=B-ww^T/d.
\]

PCG uses `p=C r`, `a=Hp`, `v=P a`, `alpha=(r^TCr)/(p^Tv)`, followed by the ordinary charge/residual/search recurrences. Means use host FP64 `math.fsum`. The base inverse construction is identical to the previous fixed screen; no new grouping was searched. This is `C`, not the generally different `PBP` preconditioner.

For a successful case with `k` updates:

- `k` Krylov H applications and one canonical final true-stationarity H application; zero initial `H*0` calls.
- `k` explicit operator-output projections; one initial `Pchi`, one final stationarity projection and one independently recomputed final `Pchi` denominator.
- `k` constrained preconditioner actions plus one base-preconditioner setup action for `w=B1`; one setup constraint sum and one constraint sum per preconditioner application.
- No q/r/p reprojections, residual replacements, fallback, restart or retry.

The stored diagnostic traces additionally evaluate norms, dot products and neutrality sums. They are host audit overhead, not a proposed device reduction schedule. The endpoint-comparison analysis used 16 further audit H applications on saved direct/dual charges and ran no iterative solver.

The observed final `|sum(q)|` ranged from 3.22e-15 to 1.47e-14 e. Recursive-versus-true residual gaps, normalized by `||Pchi||`, were at most 3.33e-15. All recorded `p^THp`, `p^TPHp` and `r^TCr` were positive. These observations and positive small-block factorizations do not certify global SPD or FP32 stability.

The batch took 8.04 host wall seconds, including processes and compressed trace output, solely as a budget/custody record. It is not a performance comparison.

## What this changes next

1. Retain direct constrained CG as a competent solver baseline. Continue SDK/custom SpMV qualification separately; this screen does not resolve kernel correctness, timeout or throughput questions.
2. Before any performance comparison, use a common verified charge/stationarity acceptance rule and include preconditioning, projections, setup, final checks and all runtime storage. A paired dual kernel has approximately `max(k_s,k_t)` halo iterations; the direct counts here are equal to that number for Jacobi and one or two larger for block methods. Lower scalar work alone does not imply lower latency.
3. Treat FP32 projected-residual stability and compiled resource feasibility as open questions. These host block-6 tests are not an implementation of six-row preconditioning in the current three-row-per-PE device backend.

This is one initial configuration, not an equilibrated trajectory or a chemical validation. No claim about physical forces, energy conservation, hardware speed, energy efficiency or publication readiness follows from it. The prior-art assessment is in [the baseline review](../exact_source_solver_screen_v1/ALTERNATIVE_SOLVER_BASELINE.md).

## Evidence and validation status

The `validate-data` checklist was used to separate stopping metrics, recompute both endpoint sets against the canonical operator and reference, and restrict conclusions to observed work/accuracy.

- [Plan](PLAN.md), [solver and batch runner](projected_screen.py), [small tests](test_projected_screen.py).
- [Test result](tests-v1/result.json): 8/8 PASS; SHA-256 `f76f71d1db4d6a0e8c75e1f1663bf9c7f86bd2f1fe371971ebf09c3cac330f84`.
- [Batch](evidence-v1/batch.json): 8/8 PASS; SHA-256 `79e6b2bb0f08db0ef7cbbfebed4a67d7763cd2e41fc7843a38bafd4a75399ed8`.
- [Canonical endpoint comparison](analysis-v1/result.json): all checks PASS; SHA-256 `cc64b56ee8ee829b9a90359315ba308988a03bd760711a6dd7096e3bf382f5eb`.
- [Machine-readable summary](analysis-v1/summary.csv). Every case folder contains immutable endpoint and full recurrence vectors, scalar traces, capture and source hashes. The original H SHA-256 is `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`.
- [Independent raw-trace review](review-v1/result.json): all eight cases PASS. The separate reviewer recomputed every recorded H*p and every saved q's canonical residual, independently checked each small inverse/constrained-preconditioner action, verified alpha/beta/q/r/p recurrences and the first recursive stopping event, and reconciled the full counts and preserved hashes. No solver was rerun. No required case or numerical review remains pending.
