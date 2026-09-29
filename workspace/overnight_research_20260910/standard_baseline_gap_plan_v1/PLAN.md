# Missing standard baseline: balanced graph partitions at three rows per owner

**Prospective plan, 10 September 2026. No partitioner, solver, installer or remote operation has been executed for this plan. Parent review is required before implementation/execution.**

## Recommendation and question

Test ordinary balanced METIS partitions before implementing selective overlap. Include its **communication-volume objective**, alongside unweighted and coefficient-weighted edge cuts. With one scalar per vertex, METIS volume counts one delivery to each neighboring partition. On our symmetric complete-row ownership graph this equals aggregate unique halo inputs by send/receive conservation. Edge cut counts repeated dependencies instead. Volume is therefore an especially relevant missing control, although it minimizes neither the worst-owner footprint nor routed latency. [METIS manual, Sections 3.2 and 5.7](https://papers.karypis.org/glaros/files/sw/metis/manual.pdf).

Question: **Can a standard balanced no-overlap partition remove the apparent conflict between convergence and per-owner communication/storage at the actual three-row-per-PE target?** This is a falsification screen, not a proposed new method. Normalized coefficient weights and convergence-aware block-Jacobi partitions are established prior work. Our simple weighted-cut arm is not a reproduction of the paper's different averaged-cut spectral algorithm. [Vecharynski, Saad and Sosonkina](https://arxiv.org/html/1110.5709v4).

The earlier strength-6 control already weakened the naive motivation. Its exact-source projected FP64 count is 45 versus identity-6's 49 at the numerical target `1e-8`, with different charge errors. Three-row ownership needs its own competent controls: independently grown strength-3 is different from splitting strength-6 into triples. Current custom192 scalar cycle measurements cannot price a full-water solver, and the native baseline is not yet working. None of this plan converts host counts to cycles.

## Frozen data and partition arms

Use source-qualified `water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz`, SHA-256 `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`, and `source_vectors.npz`, SHA-256 `48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49`. Use the audited H64 KKT reference from `reference-audit-v1/reference_vectors.npz`, SHA-256 `2752b5f70a18ee55aeed15096abf47f8050326cdc5d1a8b8e561f7207c8093ed`. Recheck all hashes, exact symmetry, positive diagonal, source chi and reference residual before cases. This is one initial source configuration, not a trajectory.

The graph has the 3,000 canonical rows as vertices; remove only the diagonal from graph adjacency, retaining every nonzero off-diagonal coordinate in both directions. Do not sparsify or threshold the numerical matrix. Target 1,000 equal parts at the 40-by-25 owner footprint.

| Family | Frozen rule | Independent cases |
|---|---|---:|
| Existing controls | Saved identity-3, atom-Morton-3, independently grown strength-greedy-3 memberships | 3 |
| METIS unweighted CUT | Unit vertex weights; unweighted edge cut | Seeds 0 and 1 |
| METIS unweighted VOL | Unit vertex weights and sizes; communication volume | Seeds 0 and 1 |
| METIS strength-weighted CUT | Unit vertex weights; positive integer normalized-strength weights | Seeds 0 and 1 |

Six new partition calls, not a seed search. Set k-way mode, `ncuts=1`, `niter=10`, `ufactor=1`, `numbering=0`, `contig=0`, `minconn=0`; preserve and report the complete resolved option array and software/binary identities. Equal target fractions are used. No outcome-based rerun, seed replacement, rebalancing, chunking or cardinality repair.

For weighted CUT, compute once per undirected edge `s_ij=abs(H_ij)/sqrt(H_ii*H_jj)` in FP64, then `w_ij=1+floor(1023*s_ij/s_max)`, mirror that exact integer to both directions, and save it. Weights lie in 1..1024; the total directed weight is below 2^31 for this graph even at its worst case. Report quantization collisions and independently recompute both integer cut and continuous normalized cut. This one fixed quantization is an implementation choice, not a tuned parameter. PyMETIS requires positive integer edge weights and both adjacency directions. [PyMETIS API](https://documen.tician.de/pymetis/functionality.html).

**Cardinality gate:** require every returned part to contain exactly three vertices. A balance parameter alone is not proof. Preserve any other result as `CARDINALITY_INELIGIBLE`; do not quietly turn it into a new triple partition. Such failure means this attempted baseline was not qualified under the fixed contract, not that standard partitioning cannot help. No large-overlap campaign is justified while all standard controls remain ineligible.

Reuse memberships from `water3000_memory_feasibility_20260909/v1/counts-v1/{identity_r3,atom_morton_r3,strength_greedy_r3}.npz`. Their SHA-256 values are respectively `45233defad7f944cb2e2fe55ed24937a7a24cb0d2468ab57402476751da802da`, `026f28091f29d97c64933b5b98fbacb539f952da1135a5565a5f40a211a4273b`, and `e254fafed5e2f8e1f6225f2ac1d1ccfda4d1ff48ffc2b107193fa1d9324ec86b`.

Canonicalize each group internally by original row ID. For **every** group family, use the same existing periodic-centroid Morton placement: unwrap about the lowest-ID member, average, wrap, quantize to the existing 10-bit-per-axis grid, sort by Morton key then minimum row ID, and assign owner `x+40*y`. Preserve original memberships separately. This removes arbitrary METIS-label placement as a confounder. It is a new common placement contract; old saved halo/word-hop numbers cannot be substituted for freshly counted ones.

## One common numerical and quality contract

At most **ten FP64 host solves**: one per eligible membership case (at most nine), plus one Jacobi control. Each starts at neutral `q=0` and uses the established projected-CG recurrence on canonical H64, not H32 or an ownership-permuted arithmetic order. For each block, use a numerical SPD-checked Cholesky solve for the base inverse action B; define `w=B1`, `d=1^T w`, and the same constrained inverse `C=B-ww^T/d`. Jacobi uses the same constrained construction. No overlap, restart, precision switch, residual replacement or reprojection is added.

Each solve proceeds once until the tighter joint gate, breakdown or 500 updates. After every completed update independently compute `Hq`, project its stationarity residual, evaluate charge neutrality and compare with the audited same-H64 reference. Freeze two diagnostic milestones:

| Milestone | True eta | Maximum reference charge error | Absolute neutrality |
|---|---:|---:|---:|
| Primary | <=1e-6 | <=1e-6 e | <=1e-10 e |
| Sensitivity | <=1e-8 | <=1e-8 e | <=1e-10 e |

Here `eta=norm(P(Hq+chi))/norm(Pchi)`. Record the first update that satisfies each entire gate. Passing eta alone is insufficient. The primary milestone does not restart or terminate the one trajectory; the sensitivity milestone terminates it. These are numerical engineering thresholds, not chemical acceptance criteria. **Reference-charge checking is an offline oracle**, not an implementable stopping rule. This screen estimates work to common known accuracy; it cannot establish a production solver's certification cost or stopping latency.

Count all actual H calls separately: one Krylov H per attempted update and one certification Hq per completed update; zero initial H*0. Count B/C actions, mean projections, scalar reductions, vector operations, Cholesky setup and all later independent-audit H products separately. Retain full q/r/p/Hp/z and scalar traces, failed cases and first-crossing indices. Use the preserved FP64 mean/dot conventions explicitly, and retain positive-curvature/rCr gates. Small SPD-block checks and observed positive curvature do not certify the whole matrix globally. No factor-of-two speed claim from scalar H counts is allowed.

## Resource comparison and decision rule

For each eligible partition count exact local/remote nnz, unique input halos, send deliveries, source/destination peers, maximum-owner loads and bit-cut phase loads. Use actual per-owner combined byte sums and also the common-capacity padding required by the existing backend. Include coefficients/indices, both-RHS vector storage when comparing the baseline memory contract, factors, source maps, peer descriptors, seen masks, phase arrays, scratch, code and unresolved stack allowance. The host FP64 solver is a numerical screen; a prospective FP32 factor/data count is separately labeled. Do not transplant custom192 code size or timings as full-water fit proof.

Report all fixed seeds and the full Pareto table, without selecting a seed by solver outcome. A method for choosing a deployment seed using only graph/setup information is outside this screen. For adversarial assessment, the best observed standard seed can still be shown as a clearly labeled oracle lower baseline, not an unbiased performance estimate.

- If a standard no-overlap case removes the old convergence/footprint conflict, withdraw that conflict as the motivation for selective overlap. Promote the stronger standard baseline; this would be useful engineering progress, not novelty.
- If a standard control dominates in accuracy-matched H work and all relevant structural bottlenecks, do not start a large overlap campaign merely to beat identity or Morton.
- A surviving tradeoff only permits the next bounded cost-calibration step. Novel overlap still needs feasible compiled storage and lower full-solve cycles than competent no-overlap and standard overlap methods on held-out source frames. These host proxies cannot give the positive go decision by themselves.
- Cardinality, dependency or time failures are unresolved tests, never evidence favoring our idea. A cardinality-ineligible map is preserved and receives no solve; the remaining predeclared maps may still be tested. Dependency failure or a global time/resource bound stops the batch. Do not broaden the search.

## Dependency and execution gates

Read-only local discovery found NumPy, SciPy and NetworkX; **PyMETIS, metis and KaHIP are absent** in the Python311 environment. No package was installed. Preferred dependency is an approved isolated, pinned PyMETIS binary distribution; verify its availability/platform and all installed file identities before execution. Do not silently replace METIS with a home-grown heuristic or build a large NetworkX graph. If obtaining that dependency is not approved/available, stop at this plan.

After approval: small graph/objective/conservation/cardinality tests first, then freeze code, package/version, input hashes and exact case ledger before source cases. Use direct CSR arrays, no dense 3,000-by-3,000 matrix and no broad dependency installation. Proposed budgets are 120 seconds per partition or solve, 900 seconds for the whole batch, sampled 2 GiB process-memory and 2 GiB fresh-output limits, preserving partial results on failure. An expected 1–5 minute batch after preparation is a planning estimate based on earlier small source solves, not a promise; new partitioner runtime is unmeasured. Installation/preparation time is separate. Run each declared case at most once; no VM is needed.

The validation skill guided the common-quality, full-cost and adverse-result requirements. Existing reports, numerical evidence, native diagnostics and presentation versions remain unchanged.
