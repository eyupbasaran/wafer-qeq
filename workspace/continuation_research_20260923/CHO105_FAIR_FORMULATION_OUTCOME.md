# Accepted print-free formulation comparison

23 September 2026. One cold complete CHO105 frame0 solve per arm on 35 simulated compute PEs (7 by 5, three rows per PE). All use the same original H32 matrix, chi/B input bits, strict original acceptance gates, and startup-collective-inclusive resident root clock. No host transfer, SDK startup or cold local initialization is included in this interval.

| Formulation | Resident cycles | Useful H products | H traversals | Mathematical SUM phases | Validation-only solver ADD calls | All collective calls |
|---|---:|---:|---:|---:|---:|---:|
| Uncentered paired auxiliary | 5,868,365 | 113 | 60 | 145 | 1 | 327 |
| Centered paired auxiliary | 4,963,799 | 97 | 51 | 120 | 1 | 275 |
| Projected residual-update CG | 3,267,182 | 53 | 53 | 240 | 58 | 458 |

The projected method used 34.18% fewer resident cycles than the centered paired method in this single matched case. Centering reduced the paired method's cycles by 15.41%, but did not make it the fastest implementation. The paired method's narrower reduction count does not account for its extra useful H products, two-lane operations, local control and verification work.

## Acceptance and scope

All three completed their bounded SDK runs, had complete evidence retrieved and acknowledged, passed full initial/final CSR persistence checks, and passed independent original-problem residual, maximum charge error and neutrality gates. Online residual tolerance remained 5e-7; independent represented-H32 residual and maximum charge error remained 1e-6; scaled neutrality remained 2^-24.

| Formulation | Independent relative residual | Maximum charge error |
|---|---:|---:|
| Uncentered paired | 4.1385e-7 | 2.1185e-7 |
| Centered paired | 2.1222e-7 | 2.3060e-7 |
| Projected | 4.6049e-7 | 5.9538e-7 |

These are descriptive single-run simulator observations, not a variance estimate, hardware throughput result, end-to-end timing or universal formulation ranking. The centered result has a smaller endpoint residual; all methods satisfy the same prescribed gates, and no cycle claim is normalized to exactly equal residual values. Whole native Krylov trajectories were not replayed; raw terminal evidence, source-derived control counts and independent endpoints were audited.

## Correct accounting

The projected method's 298 solver ADD calls include 58 validation-only calls: startup, pre-H arithmetic census and checkpoint consistency. The remaining 240 execute mathematical SUMs; four initial/restart residual-norm SUMs are unused by the checkpoint trigger. The paired method packs two active mathematical values where possible; its centered 120 mathematical phases execute 217 mathematical SUM values. H guards and terminal consensus are included in the last column, not hidden as mathematical work.

Maximum compute-PE low-memory ends, from the independent ELF-symbol audit, are 44,320 bytes (uncentered), 44,384 (centered) and 26,512 (projected). The projected compile's 35,952-byte all-image maximum belongs to an SDK support image and must not be labelled its compute-PE footprint. None of these proves a larger two-RHS implementation fits.

## Decision

Retain projected residual-update CG as the current performance baseline. Do not advertise the paired implementation as a speed improvement on this case. The known centering improvement strengthens the auxiliary baseline but is not new algorithmic research. Limited code-capacity tests remain useful for understanding feasibility; they do not rescue a speed claim.

Next priority is the fixed complete-3000-row ordering/compact-halo feasibility screen. Its inherited random order was chosen for an older 2D objective. Repairing that mapping would improve the baseline, not by itself establish novelty. A publishable contribution still requires a validated broader accuracy/resource/performance argument.

## Exact evidence

- Comparison: `row_owned_1d_baseline_v1/cho105_full_v1/uninstrumented_formulation_comparison_v1/result-v1.json`, SHA256 `714f37ee250fbce65b340bc6c4982c78835201fa25cd3b3ebc505ac057f88a4a`.
- Uncentered final audit: `541e9787f9653e95a767ba15f702b7e2f8af87f22bc3be1aab60957d57997656`.
- Centered final audit: `914c6b87f4ed1e41ce97fbed25c3534e5102412de1ddbc6261bdf8c1b120808d`; runtime receipt `7ef82ad1ab5b78a24662bc081bcaf554655b21c3baed45be59766b18de79e733`.
- Print-free projected final audit: `6484e44ef56503851e35caa63a5cc29fe27365bc6f8009d73f5622878e3a3250`; runtime receipt `76e61cefc0b4872586bfa076913ed207a4c2cf80aec63217a0e04f567fd84f81`.
- Projected runtime ended normally in 334.625 orchestration seconds; centered in 499.711. Those durations are not device-cycle measurements.

All current remote jobs are acknowledged. The VM shutdown timer is cancelled and the VM is intentionally kept running for the authorized window through 19:00 UTC.
