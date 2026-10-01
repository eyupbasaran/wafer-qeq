# Strong library controls narrow the FSAI performance claim

All **900 endpoints passed** the unchanged independent original-equation, charge-error and neutrality gates. Nevertheless, the frozen FP32 FSAI implementation does not have a general host advantage against the new standard library controls. On water3000, MINRES and projected CG have lower setup-inclusive median times than FSAI. On CHO105, direct Cholesky is fastest and both library iterative controls are also faster than FSAI. This is a useful negative control, not a publication-ready new method or a native speedup.

## Paid whole sequence times

These are medians over five serial, balanced cyclic rotations, in seconds for a complete 20-frame water or 16-frame CHO sequence. They include input loading, permutation, inverse setup, factor construction where applicable, operator conversion, once-per-sequence solver preparation, prediction, solve and history commit. Evidence serialization is separately recorded. They are not per-frame times or device cycles.

| Method | Water3000 seconds | CHO105 seconds |
|---|---:|---:|
| Frozen FP32 Jacobi PCG | 20.213502 | 0.177094 |
| Frozen FP32 FSAI PCG | 8.522338 | 0.097655 |
| Standard FP64 KKT MINRES | 6.774000 | 0.073652 |
| Standard FP64 projected CG | 6.940026 | 0.076811 |
| FP64 dense Cholesky | 16.080525 | 0.059538 |

The full [summary](SUMMARY.json) retains every repeat, component, operation count and comparison. FSAI still saves 57.84% versus the matched instrumented Jacobi PCG on water and 44.86% on CHO; both registered timing-consistency gates pass. Those are not strongest-CPU comparisons.

Water MINRES uses 20.51% less median time than FSAI, but it loses one paired repeat and the ranges overlap: the registered all-pairs/range/10% gate **fails**. Do not turn the median ordering into uniform superiority or an inferential confidence statement. FSAI is 25.81% slower than MINRES and 22.80% slower than projected CG when each control is the denominator of the median comparison. On CHO, direct Cholesky saves 39.03% against FSAI and passes the registered consistency gate; MINRES and projected CG each also beat FSAI in every paired repeat.

## What changed and what stayed fixed

PCG adapter source parsing and compilation now occur once per method sequence and are charged in `solver_prepare`. No time is estimated or subtracted from old records. All **360 new Jacobi/FSAI traces**, including saved histories and final charges, match their corresponding preserved repetition-zero traces bit for bit. The original FP32 recurrence, degree32 FSAI coefficients, factor reuse, checkpoint arithmetic and numerical thresholds remain unchanged. The old per-frame-preparation measurements remain preserved; cross-campaign clock differences are not a randomized estimate of the isolated hoisting effect.

The practical library controls have a different, explicitly registered stopping policy. MINRES runs the KKT system to SciPy `rtol=1e-10`, while CG runs the neutral projected system with the same relative tolerance and `atol=0`. Both then cast to FP32, apply the existing two-pass charge projection, and buy a true original-H32 Kahan residual check. They also check the initial prediction. Callbacks save every completed iterate but do not stop early at the looser FP32 gate. Library nonconvergence is rejected. FSAI and Jacobi retain their every-update FP32 opportunities.

Thus this experiment compares accepted, fully paid **implementations**, not equal precision, equal stopping opportunities or an isolated preconditioner effect. It must not replace the earlier every-update experiment or erase its eight genuine CHO MINRES charge-error failures. The present library-return policy accepts all CHO endpoints under the same charge gate; it is a different policy on already exposed data, not held-out validation of a tuned tolerance.

CG uses the classical full-space SPD extension `A = P H P + J` and `M = P diag(H)^(-1) P + J`, with `P = I - J` and `J = 11^T/n`. These are ordinary projection/preconditioning formulas, not a novelty claim. The implementation uses installed SciPy 1.17.1 sources pinned in the freeze. Current official [CG documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.cg.html) describes its SPD requirement, residual stopping and callback; the [MINRES documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.minres.html) describes symmetric indefinite support and its library interface. The frozen installed source, rather than the newer online documentation version, controls actual behavior.

## Numerical evidence and limits

The [water audit](audit-water-v2/result.json) accepts 500 endpoints and the [CHO audit](audit-cho-v1/result.json) accepts 400. Together they independently recompute 7,000 saved checkpoint projection/scalar calculations, original-equation final residuals, reference charge errors, neutrality, history provenance and paid ledgers. All new PCG arrays are compared to preserved evidence. Library return vectors, starts, callback counts and successful status are checked. Worst final charge errors are below `6.02e-7` across the whole study; the bound remains `1e-6`.

This is an independent calculation using separate audit routines, not a review by an external researcher. All checkpoint H products and the complete CG/MINRES recurrences are **not** replayed here. Library FP64 and frozen FP32 traces have different instrumentation costs. The host, Python environment, serial execution and two already-known trajectories limit generalization; no best-CPU or native performance claim follows.

All ten scientific shards completed once, without retries, in 378.382 seconds of aggregate driver wall time; the largest outer shard took 75.299 seconds, below its 180-second limit. The original monolithic water audit exceeded its 150-second internal bound at the final guard and is retained as failed, with a 162.168-second outer receipt. No solver was rerun. Two disjoint ten-frame validators then completed in 55.719 and 55.686 seconds, and the 2.045-second reconciliation established the complete 500-endpoint union. Numerical gates and each validator's internal bound were unchanged.

## Research decision

Do not launch another long native full solve based on these host results. The promising question is narrower and still unproved: **under what measured reuse horizon and matrix regime can a paid FSAI beat a strong, matched implementation?** The next comparison should put diagonal and FSAI constrained inverse operators inside the same FP64 projected-CG engine, with identical stopping and instrumentation, and retain full construction/application costs. This is a diagnostic before any new architecture claim.

New-system evaluation is also still pending. Read-only source metadata identifies AuO960, FeOH3-105 and ZnOH2-105 as prospectively selected cases; it does not establish valid exported matrices or chemical accuracy. [Preparation requirements](../noon_source_inventory_20261001_v1/COHORT_PREPARATION.json) preserve source qualification, exact element mapping, references, custody and distribution boundaries before new science. No new remote simulation was launched in this phase; the VM observation remained idle and shutdown-unarmed, apart from the explicitly accounted read-only observer.

Publication readiness remains unestablished: a distinct contribution, unseen-system evidence, fair same-engine cost regimes, reproducibility beyond this host, and native feasibility are unresolved. The accepted ABI27 cold solve and historical SDK/native controls are unchanged; no custom full-size speedup is established.

## Evidence access

The [access guide](README.md) links source, protocol, audits, previous dependencies and the complete raw-trace Release. The private archive contains positive and negative operational outcomes, including the failed monolithic audit and the read-only metadata command's known parse failure. The archive verifier checks custody and all 900 cost ledgers; it is not numerical recurrence replay. No historical source, result, branch or Release is replaced.
