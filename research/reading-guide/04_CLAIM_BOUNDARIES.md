# Claim and comparison boundaries

1. Simulator != physical WSE. Do not turn orchestration wall time or modeled
   cycle-to-frequency conversion into measured hardware performance.
2. Operator timings != complete accepted solutions. q55/q48 inputs are not
   cold-start iterates. Do not extrapolate two-H results into measured solves.
3. Cold and warm solves require distinct histories and fully paid setup.
   Same-frame reference charges or future frames must not seed a candidate.
4. Frozen original-order residual/charge/neutrality gates remain unchanged.
   Faster failed or indeterminate-quality arms are not accepted baselines.
5. Compensated FP32 != FP64 or exact arithmetic. Selective compensation does
   not make every iteration mathematically exact.
6. Equal endpoint metrics do not prove identical complete trajectories.
   First-Hp/final-Hq replay and captured-word conditional checks have explicit
   scope; arbitrary intermediate H, division/sqrt and dynamic ELF mappings
   are not certified by those checks.
7. Full initializer admission != full runtime CSR readback. The large solve's
   fixed readback is prefix/full-rowptr/tag; retain that limitation.
8. A failed integration compile is not proof of a fundamental SDK lower bound.
   A fitted custom executable does not alone establish optimality or speedup.
9. All costs relevant to the declared comparison must be charged: arithmetic,
   collectives, setup, history, preconditioner construction/apply/reuse,
   selectors, checks, restarts and timing boundaries. Lower traffic != fewer
   cycles; fewer iterations != less time; faster Hp != faster accepted solve.
10. The strongest preserved accurate control matters, not a deliberately slower
    common-scaffold denominator. Report both where they differ.
11. Two identical small-case repeats establish limited repeatability, not
    statistical confidence, chemical breadth or large-system scaling.
12. Keep original hash-bound artifacts unchanged. New summaries, interpretations
    and separate custody joins must not rewrite old failed/pending flags.
13. Hypotheses, abstract proofs, host screens, source-only candidates, compiled
    binaries, native runs and released numerical results need separate labels.
14. Unknown != failure, and known counterevidence != mere missing validation.
    Accurate SDK beating custom operators is actual counterevidence to those
    operator speedup claims. Missing SDK full solve leaves full performance unknown.

The complete audit trail is a valuable artifact, but its existence does not
prove algorithmic novelty or replace a strong scientific comparison.
