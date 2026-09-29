# Exact-source solver screen: the standard control still matters

The earlier strength-grouping iteration advantage survives the authenticated water3000 source matrix. All 36 prescribed FP64 host solves passed their independently recomputed true-residual gates. All 16 available earlier results at the matching `1e-8` tolerance reproduced the same iteration counts. This confirms the earlier baseline finding for this source frame; it establishes no device speedup or novel solver method.

The most important qualification is charge accuracy: at `1e-6`, strength block-6 requires the fewest iterations but has about 4.9 times the maximum charge error of identity Jacobi. Iteration counts at a shared auxiliary residual threshold do not establish equivalent QEq accuracy.

## Source fidelity

The reconstructed and exact exported matrices have identical sparsity patterns and 1,259,866 stored entries. Their maximum FP64 coefficient difference is `3.1974e-14`, relative Frobenius difference `1.3314e-15`, and induced infinity-norm difference `1.2522e-12`. Although 372,628 FP64 stored values differ, all tested identity, atom-Morton and strength6 permutations are identical across the two versions. Source `b_s=-chi` exactly matches the old RHS; raw source `b_t=-1` is the negative of the old normalized `+1` RHS.

FP32 rounding produces 8,642 differing coefficient bit patterns. The largest resulting FP32 coefficient difference is `2.9104e-11`; the affected source coefficients have median absolute magnitude `1.3321e-8` and maximum `2.9483e-4`. This screen uses the exact **FP64** source throughout; it does not qualify FP32 solver behavior.

## Fixed experiment and results

Three permutations, three preconditioners and two tolerances were fixed before execution. Each RHS starts at zero and is solved separately by SciPy FP64 CG with `atol=0`, `maxiter=500`. The block-3 strength case splits the earlier six-row groups into two contiguous triples: **strength6_split_r3**. It is different from independently growing three-row strength groups. No new grouping search was performed.

### Why the older headline counts were smaller

The older headline used `rtol=5e-6`, not `1e-4` or `1e-8`. The current primary threshold is five times stricter, `1e-6`. The existing old `1e-8` sensitivity is the directly matched comparison:

| Block-6 ordering | Old reconstructed H, `5e-6` | New exact H, `1e-6` | Old reconstructed H, `1e-8` | New exact H, `1e-8` |
|---|---|---|---|---|
| Identity | (31,24) | (36,28) | (48,41) | (48,41) |
| Atom Morton | (37,27) | (42,31) | (55,45) | (55,45) |
| Strength6 seed order | (28,21) | (33,25) | (44,37) | (44,37) |

The old code explicitly sets `cg(...,rtol=5e-6,atol=0,maxiter=500,callback=...)` in `research_question_20260909/block_pilot/run_block_pilot.py:141`; its metadata repeats `rtol=5e-6` at line172. The strength script fixes `[5e-6,1e-8]` at `run_strength_control.py:86`, invokes the same CG interface at line92, and independently requires `norm(B@x-b)/norm(b)<=tolerance` at lines94–95. Old sensitivity evidence is `independent_check_v1.json` and `strength_control_results_v1.json`.

Both old and new host protocols stop on SciPy's recursive **unpreconditioned Euclidean** residual norm and separately require the final recomputed Euclidean relative residual to pass. The denominator is the norm of that RHS, with zero absolute tolerance. Callback counts are completed CG updates; this zero-start SciPy path uses one Krylov matrix product per update and skips an initial `H*0`. Explicit final residual products are excluded from those iteration counts. Old `b_t=+ones` is sign-normalized; new `b_t_raw=-ones` preserves the source export. Sign reversal preserves the norm and exact-arithmetic linear-solve problem. Native LAMMPS's reported matvec totals and preconditioned residual convention are a different contract.

Each table entry gives the separate `(s,t_raw)` iteration counts. Charge errors are maximum absolute differences from the independently audited sparse-LU/augmented-KKT numerical reference, in elementary-charge units.

| Ordering | Preconditioner | Iterations at `1e-6` | Iterations at `1e-8` | Max charge error at `1e-6` | Max charge error at `1e-8` |
|---|---|---|---|---:|---:|
| Identity | Jacobi | (44,34) | (58,50) | 2.12e-6 | 2.93e-8 |
| Identity | Block-3 | (36,28) | (47,39) | 8.98e-6 | 1.11e-7 |
| Identity | Block-6 | (36,28) | (48,41) | 7.18e-6 | 5.53e-8 |
| Atom Morton | Jacobi | (44,34) | (58,50) | 2.12e-6 | 2.93e-8 |
| Atom Morton | Block-3 | (45,33) | (60,48) | 7.52e-6 | 7.05e-8 |
| Atom Morton | Block-6 | (42,31) | (55,45) | 5.03e-6 | 4.27e-8 |
| Strength6 seed order | Jacobi | (44,34) | (58,50) | 2.18e-6 | 2.93e-8 |
| Strength6 split triples | Block-3 | (37,28) | (49,41) | 8.51e-6 | 5.78e-8 |
| Strength6 seed order | Block-6 | (33,25) | (44,37) | 1.04e-5 | 4.89e-8 |

Strength block-6 reduces the total separate-RHS Krylov products from identity block-6's 89 to 81 at `1e-8`, about 9%. Compared with Jacobi the reduction is from 108 to 81. Preconditioner work, metadata, synchronization, ownership conversion and device latency have not been measured here. Summing the two scalar iteration counts does not measure a paired device schedule.

## Charge accuracy changes the interpretation

Equal auxiliary relative-residual thresholds do not guarantee equal charge errors. At `1e-6`, strength block-6 gives the fewest iterations in this screen, but its maximum charge error is about 4.9 times the identity-Jacobi error. Both auxiliary solves pass the same prescribed residual rule. The preconditioner changes the remaining error directions and stopping iterate, so an iteration-only ranking does not settle time to a required charge accuracy.

At `1e-8`, strength block-6 has a smaller charge error than identity block-6 and a larger charge error than Morton block-6 or Jacobi. The fixed two-tolerance screen does not locate each method's time to a common charge-error target. That would require a separately specified accuracy-matched experiment. No threshold was adjusted to improve the ranking in this batch.

Charge reconstruction retains the raw source convention: `u=sum(s)/sum(t_raw)`, `q=s-u*t_raw`, `lambda=-u`. Every pair passes neutrality and the stationarity identity relating the combined charge residual to the two auxiliary residuals. Full norms, charge errors and scaled backward errors are saved in `analysis-v1/result.json` and `summary.csv`.

## Locality is still a separate cost

For six-row ownership, the previous structural findings also reproduce:

| Ordering | Total unique remote inputs per scalar exchange | Worst-owner unique remote inputs |
|---|---:|---:|
| Identity | 484,112 | 1,616 |
| Atom Morton | 344,507 | 1,072 |
| Strength6 seed order | 293,046 | 1,288 |

The standard strength control reduces aggregate unique inputs and iteration counts relative to both naive orderings. Morton retains the lower maximum owner halo. This is a real distinction for a memory-constrained backend, but these counts omit routing, packetization, contention and collective costs. They provide no latency ranking or fit proof.

At three-row ownership, identity, Morton and strength6_split_r3 have respectively `(total,max)` halos of `(548660,1101)`, `(560925,927)` and `(483473,896)`. The split-strength grouping does not also win iteration counts over identity block-3. These values must not be substituted for the independently grown strength_r3 mapping used in other memory records.

## Validation and limits

All local preconditioner blocks passed numerical eigenvalue and Cholesky checks; cached inverse symmetry and inverse residuals were recorded. Every encountered Krylov curvature `pᵀHp` and preconditioned residual product `rᵀM⁻¹r` was positive. These are observed finite-precision properties, not a formal global SPD certificate. The saved LU reference was independently rechecked against the exact source before this batch.

The batch executed exactly 36 scalar cases in 26.79 host wall seconds. Each case had a 120-second cap and the batch a 900-second cap. There were no failed or retried cases. Six small host protocol tests passed. Operator counts distinguish Krylov products from one explicit final true-residual product per solve and one charge-stationarity product per pair. Host durations are preparation/execution provenance only, never WSE timing.

The old main pilot used `5e-6`; comparisons to those primary counts are not tolerance-matched. Its `1e-8` sensitivity has 16 directly comparable scalar cases and all match the new iteration counts. The prior identity/Morton sensitivity used direct Cholesky actions while the present screen retains the original cached inverse; their numerical equivalence is checked, not assumed bit-identical. Native LAMMPS uses a different preconditioned stopping quantity. Its source iteration counts therefore must not be compared as if it used the Euclidean rule here.

This is one source initial frame, with no equilibrated trajectory, force/energy validation, full device solver or chemistry-accuracy claim. The result strengthens the baseline requirement: any proposed mapping/solver method needs to beat this ordinary strength-grouping control under an explicit accuracy and resource contract. It does not supply a new research contribution by itself.

Evidence: `preflight-v1/result.json`, `evidence-v1/batch.json`, all 36 exclusive scalar-case directories, `analysis-v1/result.json`, `analysis-v1/pair_vectors.npz`, and `tests-v1/result.json`. Batch SHA-256: `73957701b0efe5a5e76fb23c11e4082378c7c1036e375e3bd96a4cf4bba4c867`; analysis SHA-256: `68066e2994f3fb5cd9909861092571e516e8a7f511f227fa16da46f15802c385`.

The validation and data-quality checklists guided the source reconciliation, fixed comparison contract, numerical cross-checks and explicit limits. No remote, SDK, compiler or simulator action was performed.
