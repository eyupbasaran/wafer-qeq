# Fixed FSAI screen: substantial iteration reduction, no native admission

28 September2026. Exactly one bounded local operation completed successfully:
one process, no retry, 1.6743seconds elapsed, 1.53125CPU seconds. Six synthetic
algebra/test groups passed before the water candidates. Both candidates finished
and their charges/traces were saved before reference values were loaded.

| Matched FP64 cold frame997 arm | Updates / Hp | True-Hq checks | Total H | Factor products | Endpoint |
|---|---:|---:|---:|---:|---|
| Constrained Jacobi |45|46|91|0|Pass|
| Fixed mutual31 FSAI |10|11|21|22|Pass|

The fixed FSAI reduces updates by77.8%. Its eta is1.25419e-7, maximum charge
error3.54865e-8 and scaled neutrality2.26783e-19. Jacobi's corresponding values
are4.64110e-7,3.83220e-7 and4.95142e-18. All satisfy the unchanged independent
endpoint thresholds. These checks are posthoc; an independent audit is pending.

The prospective <=12 TOTAL-H gate fails: FSAI used21H including every measured
true-residual diagnostic. Hp-only is10 and was explicitly reported as an
optimistic separate metric. It cannot replace the failed gate after seeing the
result. No native implementation is admitted by this screen.

## Factor and actual charged work

The one fixed pattern has43,397undirected edges. G and G^T each have46,397stored
coefficients, maximum32per row. The combined factor storage count reaches99pairs
per three-row PE: prospective610bytes for f32 values/u16indices/pointers. This
excludes code, buffers, w, stack and transport metadata; no compiled fit was tested.

Ten preconditioner actions plus w=G^T(G1) startup cost22factor products, totaling
1,020,734factor-coefficient multiplies. G and its exact transpose coefficients,
the FP32 factor cast, graph, permutation, local solve errors and full recurrence
traces are saved. Global/projected SPD certification for H remains absent.

Pattern construction took0.1496s and factorization0.3989s locally. The host solve
times were0.0743s for Jacobi and0.0191s for FSAI. With its0.5486s extra setup, the
first fully charged host FSAI solve is slower. These tiny timings are diagnostic,
not benchmark speedups. Reusing the fixed factor on real subsequent frames must
be measured before any amortized claim. No future-frame reuse was tested here.

Two factor products per iteration may incur substantial mesh communication even
though their coefficient count is small. Current dense-distribution costs cannot
be scaled by factor NNZ. A fair final claim must compare accepted complete solves
against an equally optimized selective-accuracy SDK baseline.

## Interpretation and next boundary

This is the strongest fixed preconditioner iteration reduction among the reviewed
block/spectral screens, and merits a separately declared FP32 feasibility study.
It does not establish a new preconditioner, native speedup, generality, chemical
accuracy or a publication-quality contribution. FSAI and QEq+SAI have prior art.
No further factor pattern, fill parameter, rerun or native launch is authorized
by this one-operation screen. Preserve the failed strict feasibility gate.

Source SHA256: c02ab377884446a655e0c3f90cc478c5ddac5e2c211417b90b3dbba813850cfe

Result SHA256: 4dd68f30bd96b39f05f57c6ba88925eb692ab403934abafae81e7b959e448c72

Evidence: `evidence-v1/result.json`, `factor-stats.json`, `factors.npz`,
`jacobi-trace.npz`, `fsai-trace.npz`; outer custody: `capture-v1/result.json`.
