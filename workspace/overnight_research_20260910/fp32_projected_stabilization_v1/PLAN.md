# Prospective minimal projected-PCG stabilization screen

2026-09-10. **Plan only. No new source solver case, SDK operation, SSH connection or device execution is authorized by this document. Parent review is required before implementation and source cases.**

## Recommendation

Run one fixed twelve-case host screen after approval. Keep the same rounded H32, chi32, inverse blocks, source ordering and FP32 recurrence. Add explicit neutral-subspace maintenance, then compare it with two simple residual-replacement-and-restart controls. The latter differ only in the precision used to form the replacement residual.

All three policies use the same canonical postprojection charge-stationarity and neutrality checks when they test a candidate. These checks require a separately counted FP64 H32 matrix product on the host. Consequently, **even the FP32 replacement policy is an FP32 inner iteration with a high-precision host certification step, not a fully device-native solver**. The FP64 replacement arm also feeds that high-precision residual back into the recurrence. No availability, low cost or native Cerebras support is assumed for either operation.

The aim is to determine whether straightforward standard corrections remove the observed failures, and what extra work they require. This is baseline repair and diagnosis, not a proposed new algorithm or a publishability claim. A successful correction would make later solver comparisons more credible; it would not supply their novelty.

## Evidence motivating this screen

Read and preserve the preceding actual reports and independent audits:

- [Projected FP32 report](../fp32_projected_stability_v1/REPORT.md) and [independent audit](../fp32_projected_stability_v1/review-v1/result.json): four true-stationarity successes at 1e-4; four recursive stops with true eta above 1e-6; at 1e-8, three numerical breakdowns and one 500-update cap. Large neutral-subspace drift occurred in the tight all-FP32 cases. All saved recurrences and failure points were independently verified.
- [Ordinary dual FP32 control](../fp32_dual_control_v1/REPORT.md) and [independent audit](../fp32_dual_control_v1/review-v1/result.json): all 24 auxiliary recurrences stopped, with twelve true-RHS successes and twelve false recursive stops; no breakdown or cap. Its tight reconstructed charge eta remained around 2.1e-6. Thus residual gaps are not unique to the projected method, while its large-drift failures require additional attention.

These single-frame observations motivated the fixed policies below. They do not prove that a specific correction must succeed, that FP32 cannot meet any tighter target, or that the corresponding device arithmetic behaves identically.

## Relevant established methods

1. **Gould, Hribar and Nocedal, SISC 23(4), 1376–1395 (2001), _On the Solution of Equality Constrained Quadratic Programming Problems Arising in Optimization_.** Sections 5–6 analyze projection-related cancellation and constraint drift and give refinement and residual-update remedies. Their general-preconditioner algorithms are more specific than simply subtracting a mean; we do not claim to reproduce those algorithms exactly. Our rank-one orthogonal reprojections use the elementary neutral projector and leave the underlying constrained block inverse unchanged. [Author-hosted primary paper](https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf).

2. **Van der Vorst and Ye, SISC 22(3), 835–852, _Residual Replacement Strategies for Krylov Subspace Iterative Methods for the Convergence of True Residuals_, DOI 10.1137/S1064827599353865.** The primary abstract describes monitoring residual gaps with error bounds and selective replacement while controlling perturbations to recurrence relations. Our fixed-period restart is a simpler diagnostic control, not their error-bound-triggered strategy. The publisher labels the issue January 2000; some indexes list 2001, so volume/pages/DOI identify the source unambiguously. [Publisher primary source](https://epubs.siam.org/doi/10.1137/S1064827599353865).

3. **Sleijpen and van der Vorst, Computing 56, 141–163 (1996), _Reliable Updated Residuals in Hybrid Bi-CG Methods_.** Their reliable/groupwise updates are designed to improve residual/solution accuracy while avoiding restarts. We therefore call our policy “checkpoint residual replacement with restart,” not an implementation of that nonrestarting method. [Author-hosted primary paper](https://www.staff.science.uu.nl/~sleij101/Reprints/SVo96d_Computing_ReliableUpdated.pdf).

4. **Clark et al., Computer Physics Communications 181, 1517–1528 (2010), _Solving Lattice QCD Systems of Equations Using Mixed Precision Solvers on GPUs_.** Sections 5.2–5.3 distinguish defect correction and reliable updates, including high-precision residual calculations and solution accumulation. These are established mixed-precision ideas on a different operator/platform. Our charge vector remains FP32 and we add no high-precision solution accumulator, so their accuracy/performance results do not transfer to this screen. [Primary author manuscript](https://arxiv.org/pdf/0911.3191), [published DOI](https://doi.org/10.1016/j.cpc.2010.05.002).

Periodic restarts discard conjugacy and can increase iteration counts. Fixed-precision residual formation still incurs matvec and cancellation error. Reprojection alone does not repair the recursive residual gap. These limitations are part of the experiment, not implementation details to hide if results disappoint.

## Immutable inputs and reference

Reuse `../fp32_projected_stability_v1/preparation-v1` unchanged:

| Artifact | SHA-256 |
|---|---|
| Preparation metadata | `97ef3d3e3b2031d24da677e7a76dd144f0f84a9c6c7a67b23726b108f901c9c1` |
| H32 CSR | `824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7` |
| Prepared arrays | `fedcad89360869545834ecddb446490e1d069d6984b32f96868bbaa918b56c36` |
| Exact source H64 ancestor | `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236` |

Use the existing arithmetic helper `../fp32_projected_stability_v1/fp32_screen.py`, SHA-256 `5a114af6b3ab8922e0e63828dd06308b507e2db0a267a3f75a57c69fbdeb3f2c`, only through authenticated definitions. Do not run its entrypoints or rebuild its preparation. Authenticate all ancestry/input hashes before and after the batch.

The full source has 3,000 rows and 1,259,866 stored nonzeros. Use canonical sorted CSR matvec, actual chi32, neutral q0=0, and the preserved Jacobi or strength-6 B32/w32. Reference charges are the already-cross-checked sparse H32 KKT solution; H64-reference differences remain a separate quantization diagnostic. No new partition, new source frame, dense global matrix, or reference-based initial guess is allowed.

## Arithmetic contract

All Krylov vectors and solution q are FP32. All recurrence products, sums, norms, scalar divisions, alpha and beta are FP32, using the same explicit NumPy contiguous-product/sum order and separate FP32 vector multiply/add as the prior all-FP32 screen. SciPy CSR arithmetic and these reductions are host operations, not a CSL emulator.

Define `P32(v) = subtract32(v, float32(sum32(v)/float32(N)))` and `P2(v)=P32(P32(v))`. Exactly two passes are used, never “repeat until neutral.” The second pass is a fixed refinement of the elementary rank-one orthogonal projection. It does not imply exact zero sum in finite precision.

Keep the constrained inverse action unchanged:

`y32 = B32(r32)`; `c32 = sum32(y32)/d32`; `z32 = y32 - w32*c32`, with `d32=sum32(w32)` computed once per case.

The stored block inverse action retains its exact existing separate-multiply/add order. No switch to `P B P`, fresh factors or variable preconditioner is included. In exact arithmetic, P acts as the identity on the original constrained directions; the additional finite-precision projections below are the intervention being tested.

### Shared maintained inner recurrence

1. Set q=0 and `r=-P2(chi32)`. Freeze `den32=norm32(r)` for recursive candidate tests. Apply C to r and form `rho=dot32(r,z)`; set the candidate direction p=z.
2. Before **every** H product, replace p by `P2(p)`. Use this same projected p in Hp, curvature, q update and the later beta update. Save preprojection and postprojection p. A separate z projection is unnecessary for this first policy because p is projected immediately before use; do not add an uncounted one.
3. Form `Hp=H32*p`, then `v=P32(Hp)` as in the preceding screen. Require finite, positive `dot32(p,Hp)` and `dot32(p,v)`; the first is a separately counted diagnostic curvature reduction, the second forms alpha.
4. `alpha=rho/dot32(p,v)`; update q with a separate FP32 multiply/add. Update `r=P2(subtract32(r, multiply32(alpha,v)))`. **Do not project q here**: changing q without a corresponding residual recomputation would create a new inconsistency.
5. Compute `eta_rec=norm32(r)/den32`. If no checkpoint or terminal event is due, apply the unchanged C to r, require finite positive `rho_new=dot32(r,z)`, set `beta=rho_new/rho`, and form the next candidate p with separate FP32 multiply/add. Its P2 occurs at the next iteration start.

Both curvature and preconditioned-residual failure gates remain strict. No clipping, absolute-value substitution, fallback preconditioner or on-failure restart is allowed. Numerical failure ends that case and preserves its unmodified last iterate and failed intermediate. Report a canonical residual of that raw endpoint without repairing it after failure.

## Exactly three policies

### M: maintenance only

Use the recurrence above. At the first recursive candidate (`eta_rec <= target`) or the fixed update cap, perform one terminal checkpoint as defined below. If the canonical joint gate fails, preserve failure and return. No continued solve or residual replacement is allowed in this arm. This retains the earlier false-stop behavior as an explicit endpoint rather than silently repairing it.

### R32: maintenance plus FP32 checkpoint residual/restart

A checkpoint occurs when the **global completed-update number is divisible by 16**, at a recursive candidate, or at the cap. If more than one condition holds, execute exactly one checkpoint and record all reasons. The absolute periodic schedule is not reset by a restart. Sixteen is a prospective fixed control parameter, chosen for a small bounded screen; it is neither fitted nor claimed optimal. Do not try other intervals in this batch.

If the checkpoint's common canonical gate fails and the update cap has not been reached, form a fresh residual at the actual corrected q:

`g32 = add32(H32*q32, chi32)`; `r32 = negative32(P2(g32))`.

This is one **additional FP32 Hq product**, distinct from the canonical FP64 check. Replace the old recursive r, discard p/conjugacy, recompute z/rho and set p=z. Do not apply a beta update across the replacement. Resume the same fixed recurrence; all restarts count toward the one 500-update case, with no new run or retry.

### R64: maintenance plus FP64 residual diagnostic

Use exactly R32's trigger and restart policy. After a failed canonical check, reuse its centered FP64 gradient to set `r32=P2(float32(-g64_centered))`. No second H product is needed at that checkpoint. Everything after this cast, including C, scalar recurrences, q and vector updates, remains FP32.

This arm changes the precision of residual formation and feeds host-certified residual information into the next segment. It is an intentionally diagnostic mixed-precision control. It does not implement full mixed-precision iterative refinement, retain q in FP64, or promise attainable 1e-8 accuracy for an FP32 q representation.

## Checkpoint, acceptance and reporting

At any ordinary checkpoint, save q_before and r_before, replace q by `P2(q)`, and save q_after. Compute the following from **q_after**:

- One canonical sparse product `H32_as64 @ q32_as64`, add chi32_as64, center using the existing compensated FP64 mean helper, then compute `eta_true=||g_centered||2/||P64 chi32||2`.
- `charge_sum=fsum(q32_as64)`, `charge_l1=fsum(abs(q32_as64))`, and `xi=abs(charge_sum)/charge_l1`. If q is exactly zero, define xi=0; check the zero projected-RHS case separately.

The joint numerical gate is **eta_true <= the case target and xi <= 2^-24**. The second threshold is a fixed unit-roundoff-scaled neutrality diagnostic; it is not a chemically established acceptance threshold. Report absolute charge drift in e as well, so scaling cannot conceal it. Report stationarity and neutrality passes separately and jointly. Never replace the target or the neutrality threshold based on observed source results.

All policies use this same postprojection canonical gate. If it passes, return a numerically verified endpoint. If it fails, M returns its preserved failed-candidate/cap endpoint; R32/R64 follow the explicitly specified replacement/restart policy while budget remains. A failed gate at the cap ends the case. A recursive candidate cannot itself declare success. A return caused by breakdown remains a breakdown even if an independent endpoint metric is small.

During continued R32/R64 computation, **the precheckpoint residual must never be reused after q changes**. Even if q_before and q_after happen to have identical bits, execute the specified replacement policy and count it. No best-iterate selection is used; preserve the full sequence and report the actual terminal iterate.

At every checkpoint, also report charge max/RMS error versus the fixed H32 KKT reference, max error versus H64 reference, and r/p neutrality. The independent post-run audit must reconstruct the precheckpoint recursive/true gap at saved q_before with its own separately counted H product; it must not compare r_before to the gradient at changed q_after. Reference-charge error is for reporting only and never controls flow. A deterministic once-only diagnostic will evaluate rounded `float32(q_reference_h32)` with these same metrics; it is not an initial guess, alternative solver endpoint or proof of the best achievable FP32 accuracy.

## Fixed cases, budgets and evidence

Order: Jacobi then strength-6; within each, M then R32 then R64; within each, eta targets 1e-6 then 1e-8. Exactly twelve source cases, each once, at most 500 completed updates and 120 wall-clock seconds; total batch 900 seconds. One BLAS/OpenMP thread. No additional 1e-4 cases, scalar-path factorial, interval search, tuned correction threshold, adaptive precision, fallback or rerun in this batch. Previous 1e-4 cases remain contextual controls, not newly matched cases.

Save a prospective intent with case sequence and plan/source hashes before the first source process. Preserve all old evidence. Save every q/r iterate, pre/postprojection search direction, Hp/PHp, z, native scalar rho/alpha/beta/curvatures/norm, checkpoint q_before/q_after, both replacement forms when applicable, restart event and terminal cause. Retain failed/partial traces and captures; freeze a fresh exclusive output directory per case.

Before source cases, run synthetic tests for: P2 mean-removal behavior and native dtypes; unchanged C action and small constrained KKT agreement; post-q-projection residual consistency; fixed16 and candidate-trigger coalescing; no beta across restart; identical canonical gates across arms; R32 additional H versus R64 reuse; false-candidate preservation in M; zero projected RHS; nonfinite/negative-curvature termination; cap/no-retry behavior. Recheck the stored numerical block-SPD preparation, but do not claim a global SPD certificate.

## Count every actual operation

Use instrumented primitive counters and an event ledger, not a count estimated solely from iteration number. Separate recurrence, repair/certification and independent audit work.

| Operation | Required accounting |
|---|---|
| Krylov Hp | One FP32 H per attempted step, including a failed curvature step |
| Search maintenance | Two FP32 sum-reductions and two mean subtractions per attempted P2(p) |
| Projected operator | One FP32 sum-reduction/mean subtraction per P32(Hp) |
| Residual maintenance | Two FP32 sum-reductions/mean subtractions per completed update |
| Constrained inverse | One B action, one FP32 sum(y) and scalar division; setup sum(w) separately |
| Scalar diagnostics/recurrence | Each pHp, pPHp, rC r and residual-norm dot recorded individually; alpha/beta divisions and norm square roots separately |
| q checkpoint projection | Two FP32 sums/mean subtractions, with actual before/after bits |
| Canonical check | One FP64 H32 product; gradient mean sum and norm dot; charge sum and absolute-value sum; canonical denominator setup separately |
| R32 replacement | One further FP32 Hq, two FP32 projection sums, sign/vector operations, one fresh C/rho; restart event |
| R64 replacement | Reuse canonical centered gradient; cast, two FP32 projection sums, one fresh C/rho; restart event |
| Endpoint/reference diagnostics | Every extra H, projection, sum, norm/max reduction and reference comparison outside flow labeled audit-only |

Do not call every host sum a measured device allreduce, assume reduction fusion, or infer the number of network phases from dot counts. If a later dependency sketch suggests fusion, label it hypothetical. The conservative explicit maintenance adds several reductions per step and may erase a work-count advantage even when it fixes stability.

## Interpretation and stopping the research branch

- If maintenance prevents large drift but true residuals still fail, conclude that feasibility maintenance alone is insufficient.
- If R32 meets the common joint target, report all repair/checkpoint H products and scalar reductions before comparing work. Extra canonical FP64 checks remain a deployment obligation, not free validation.
- If only R64 succeeds, conclude that this host high-precision residual intervention helped under the fixed contract. Do not advertise a device-feasible remedy until its cost/implementation is demonstrated.
- If tight targets fail or repairs substantially increase work, preserve that outcome and avoid continuing parameter search within this batch. Success at 1e-6 and failure at 1e-8 are both possible useful results.
- Compare final eta, neutrality and charge errors with prior projected/dual endpoints; label unequal accuracy and different stopping/certification policies. No physical QEq acceptance, trajectory accuracy, communication speedup or new-method claim follows from twelve cases on one frame.

An independent saved-trace and checkpoint audit is required before relying on the outcomes. The validation checklist requires these separate error measures, literal operation counts and adverse-case preservation; it is also why this document stops at a reviewed prospective plan rather than launching an improvised repair.
