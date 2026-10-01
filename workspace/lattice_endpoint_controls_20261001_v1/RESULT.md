# Complete five case QEq comparison passes accuracy but not general FSAI superiority

All **2,100 prescribed endpoints** pass the unchanged online gate and independent original-equation acceptance. The common monotone FP32 endpoint correction resolves the earlier AuO coverage barrier. Nevertheless, **FSAI satisfies the registered superiority criterion against the fastest-median alternative in none of the five cases**. This is a complete host comparison and a demonstrated numerical robustness repair, not a general speedup, native result or publication-ready new method.

The separate precursor qualified all 420 endpoints in one repetition. The balanced study then ran all 25 prescribed case/repetition shards, with no exclusions, failed endpoints or unrun records. Actual driver wall time was 303.935269 seconds. Every process is known terminated. See [SUMMARY.json](SUMMARY.json), [protocol](PROTOCOL.json) and [frozen source and reference identities](FREEZE.json).

## Complete paid sequence costs

Median total method seconds over five balanced cyclic-order repeats, with all twelve components and correction work included:

| Case | Projected Jacobi | Constrained Jacobi | Constrained FSAI | MINRES KKT | Direct Cholesky |
|---|---:|---:|---:|---:|---:|
| Water3000 | 7.475483 | 7.421300 | 6.670983 | 7.313237 | 16.720483 |
| CHO105 | 0.059671 | 0.057764 | 0.052573 | 0.057098 | 0.042378 |
| AuO960 | 0.715067 | 0.721950 | 0.705718 | 0.717257 | 0.762247 |
| FeOH3-105 | 0.049782 | 0.048985 | 0.048008 | 0.049410 | 0.041083 |
| ZnOH2-105 | 0.045590 | 0.045413 | 0.045989 | 0.046378 | 0.038873 |

The registered condition requires every endpoint independently accepted, at least 10% median savings, a faster candidate in every paired repeat, and nonoverlapping observed ranges. It is a descriptive consistency rule, not a statistical significance test. The strongest alternative below is identified by its observed median only; the full matrix of all pairwise comparisons remains in the summary.

| Case | Fastest median alternative to FSAI | FSAI median saving | Registered condition |
|---|---|---:|---|
| Water3000 | MINRES KKT | 8.7821% | Fail |
| CHO105 | Direct Cholesky | -24.0557% | Fail |
| AuO960 | Projected Jacobi | 1.3074% | Fail |
| FeOH3-105 | Direct Cholesky | -16.8541% | Fail |
| ZnOH2-105 | Direct Cholesky | -18.3041% | Fail |

FSAI passes against projected Jacobi on CHO (11.8962%) and against direct Cholesky on water (60.1029%). Neither is superiority over the strongest alternative on that case. Water median savings of 10.7618% and 10.1103% against the two Jacobi controls fail the paired/range conditions. CHO savings against constrained Jacobi and MINRES are 8.9868% and 7.9256%, below 10%, even though all their paired comparisons favor FSAI. These failed criteria remain failures.

The AuO sequences have substantial variation across order positions and processes: FSAI ranges from 0.642352 to 1.461178 seconds, while projected Jacobi ranges from 0.636367 to 1.381706. Water also has conspicuously faster first-position measurements. This is observed variability, not a measured diagnosis of thermal, cache, scheduler or allocator causes. Balanced order does not justify removing unfavorable repeats, changing the frozen criterion or calling the median causal. The small-case totals are tens of milliseconds and are limited to this implementation and host.

## What the numerical correction establishes

Each method still uses the same original stopping opportunities, FP64 library tolerances, represented H32/chi32 problem, own-history predictor and independent quality thresholds. At a residual-passing but neutrality-failing final return, the common correction visits coordinates once in storage order. It keeps only a one-adjacent-FP32 step that reduces accurate total charge. The first prefix satisfying both accurate neutrality and the original FP32 neutrality gate receives exactly one complete original Kahan-H check. No reference enters this search. The corrected charge is not subjected to another uniform P2 projection, while the original residual projection and all gate formulas remain unchanged.

There are **100 corrected returns**, all on AuO, including 20 per repetition across its five controls. Each additional H and every scan/reduction is counted and charged inside solve. Water, CHO, FeOH3 and ZnOH2 require no correction. The previous repeated-projection fixed point and failed single-coordinate repair remain preserved negative results, not retrospectively accepted solvers.

The correction is a bounded host implementation with a potentially quadratic sequential scan. Its narrow observed success is not a guarantee for arbitrary inputs or a qualified parallel/native design. The five-case inputs had all been exposed by correctness qualification before the cost study; these repeats are neither unseen cases nor independent physical samples.

## Verification and limits

The disjoint six-part audit checks the exact 2,100-endpoint union, unchanged independent residual/charge/neutrality gates, saved history provenance, scalar checkpoint arithmetic, factor/inverse calls and all paid costs. Every selected prefix is separately reconstructed with exact rational totals rather than the candidate's `math.fsum` implementation. No accuracy threshold is relaxed. The worst independent charge error across all cases is 8.92433025256878e-8; the worst projected residual is 3.7159357882080337e-7 and worst scaled neutrality is 4.035713466957974e-8, each within its unchanged requirement.

An additional [post-timing audit](REPAIRED_H_AUDIT.json) verifies that every one of the 2,100 raw trace files is byte-identical to its corresponding correctness-qualification trace and that all numerical record fields agree. It independently replays the 40 before/after Kahan H products at the 20 qualifying corrected returns, matching bit-for-bit. Actual trace identity carries this evidence to the 100 balanced corrected returns. This is not replay of all other checkpoint H products or the entire library recurrence, nor an external-author replication.

Common lossless input-container conversion and manifest checks stay outside every arm's timings; per-arm loading, permutation, setup, factor work, prediction, solve and history are paid. Evidence serialization is separate. No components are subtracted to manufacture a speedup and no longer-trajectory timing is extrapolated. The compact [qualification report](../lattice_endpoint_qualification_20261001_v1/RESULT.md) preserves its preparation failures and separate one-repeat scope.

## Publication implication

The strongest supported addition is a complete acceptance-aware comparison with an exact finite-arithmetic failure witness and an auditable repair, not an FSAI speedup paper. Approximate-inverse preconditioning and combined construction/solve cost in charge models are already prior work: [O'Hearn, Alperen and Aktulga, Fast Solvers for Charge Distribution Models on Shared Memory Platforms](https://epubs.siam.org/doi/10.1137/18M1224684). Floating-point summation accuracy and ordering are also established topics: [Higham, The Accuracy of Floating Point Summation](https://epubs.siam.org/doi/abs/10.1137/0914050). Implementation-order diagnostics have a recent explicit predecessor in [Xie et al., Revealing Floating-Point Accumulation Orders in Software/Hardware Implementations](https://arxiv.org/abs/2411.00442). These publisher/arXiv abstracts were checked on 1 October; this is a bounded claim boundary, not an exhaustive novelty review or a full-paper methods comparison.

A defensible next research decision must address a new mechanism, predictive cost/robustness model or deployment constraint and then test it prospectively. Repeating this comparison until it yields favorable times, elevating a weaker baseline, or calling the repair novel without a dedicated prior-work review would not supply that contribution. Native FSAI integrated-fit/runtime qualification and a matched native cycles-to-accepted-solution result remain missing. The historical accepted ABI27 full solve and case-specific CHO native saving are unchanged and are not conflated with these host seconds.

All raw evidence, both preceding saved-vector probes, the 420-endpoint qualification, the 2,100-endpoint comparison, failed preparation checks and frozen dependencies are preserved through the [complete access guide](README.md).
