# Linear charge prediction gives a modest reduction in solver work

11 September 2026. The fixed twenty-frame linear-q sequence completed and all twenty solutions passed the independent common accuracy gates. On the sixteen evaluation frames, H applications decreased from 803 to 745 (7.22%) relative to the qualified previous-charge control. This is a measured reduction in logical solver operations, not a measured device speedup or a novel algorithm.

## Controlled comparison

Both runs used identical represented water3000 R1 systems and byte-identical projected-solver, Kahan-checkpoint and numerical-helper sources. Their thresholds, initial paid checks, period-16/recurrent-candidate checks and restart rules were unchanged. Each run owned its history. The only scientific intervention was the initial charge: previous returned q versus the separately rounded FP32 expression `2*q_previous - q_previous_previous` from step 999 onward. Steps 997 and 998 retained the common zero/previous startup.

Steps 997–1000 are paid bootstrap; every step 1001–1016 is evaluated. This is one correlated, source-prescribed MD development window. Candidate charges did not drive the source trajectory. The result does not establish coupled-MD stability, force fidelity or broader-workload generality.

## Accepted-solve work

| Scope | Previous-charge H products | Linear-q H products | Reduction |
|---|---:|---:|---:|
| Paid bootstrap, 4 frames | 208 | 203 | 2.40% |
| Evaluation, 16 frames | 803 | 745 | 7.22% |
| Complete sequence, 20 frames | 1,011 | 948 | 6.23% |

| Evaluation measure | Previous charge | Linear q |
|---|---:|---:|
| Krylov updates / H products | 706 | 649 |
| Checkpoint H products, including initial checks | 97 | 96 |
| Updates per frame | 44–46 | 39–41 |
| Median updates | 44 | 41 |
| H products per frame | 50–53 | 45–47 |
| Logical FP32 scalar reductions | 7,803 | 7,226 |
| Restarts | 65 | 64 |
| Immediate initial-checkpoint acceptances | 0 | 0 |

All H-product counts include paid initial and subsequent accuracy checks. Linear-q's evaluation checkpoint work comprised 120,939,012 coefficient multiplications and 483,756,048 Kahan add/subtract operations; Krylov products comprised 817,598,132 coefficient multiplications. A compensated checkpoint and an ordinary Krylov product have different costs. Logical scalar reductions are not inspected native collective calls.

The predictor additionally paid 48,000 FP32 multiplies and 48,000 subtracts during evaluation; 54,000 of each over the complete sequence. Successful returned charges were copied into history at every step, including the final step: 60,000 elements / 240,000 bytes over twenty frames. Startup also paid 3,000 zero assignments and one 3,000-element incoming copy. Those costs are recorded separately from core counters; H/reduction percentages are not complete runtime percentages.

Two retained FP32 history vectors require 24,000 bytes versus one 12,000-byte previous-charge vector. The named incoming buffer, core working arrays, traces, validation temporaries and Python metadata are additional storage. No per-PE footprint was measured. Both arms reuse the same operator/Jacobi input preparation; matrix assembly and preconditioner construction are outside this solver-operation comparison, not free parts of an end-to-end QEq solve.

## Independent quality

All twenty returned solutions and complete traces passed. No false acceptance or invalid dependent continuation occurred. The separate auditor verified the predictor, input identities, history commits, recurrences, first-return decisions, saved reference equations and all core/external counters.

| Worst endpoint across 20 linear-q frames | Observed | Fixed upper bound |
|---|---:|---:|
| True represented-system projected residual | 4.165085e-7 | 1e-6 |
| Maximum charge error | 4.026362e-7 e | 1e-6 e |
| Scaled neutrality | 2.957631e-8 | 2^-24, approximately 5.960464e-8 |

The old absolute-neutrality criterion, 1e-10 e, passed at zero endpoints. Maximum absolute charge sum was 4.339218e-5 e. Current success uses the frozen scaled-neutrality criterion and must not be described as meeting the old absolute criterion. Algebraic/reference checks do not provide a global SPD certificate, rigorous forward-error bound or physical-force certificate.

## What this changes

Evaluation initial true residuals decreased from 0.016074–0.017225 to 0.003592–0.003869. The first recursive candidate moved to updates 36–37; a further 3–4 updates were still needed to satisfy the online checker. Initial guesses improved, while substantial correction work and almost all checkpoint events remained.

This result supports using ordinary prediction as a stronger control. It does not identify the cause of the remaining iterations. In particular, the short late stopping tail does not explain all 39–41 updates, and deleting restarts has not been tested. No thresholds were tuned after observing outcomes.

The next priority is a competent candidate-owned dual s/t-history baseline at matched final charge quality, described in `NEXT_EXPERIMENT.md`. Additional charge-predictor variants and native optimization of this policy are lower priority until that comparison is available. A substantially cheaper standard dual baseline would weaken the case for developing this projected formulation. A numerical-quality issue in that baseline would motivate a distinct reliability question, not automatically establish novelty.

## Execution and reproducibility

One actual candidate ran locally: outer wall 17.851444 s, CPU 17.437500 s, exit 0 and confirmed termination. One independent saved-data audit ran locally: outer wall 13.921417 s, CPU 13.640625 s, exit 0 and confirmed termination. These include host processing/tracing and are not device timings or repeated performance measurements.

The audit used 1,148 audit-only H applications: 80 saved-reference products, 828 Krylov trace products, 120 independent Kahan checkpoint products and 120 canonical FP64 quality products. It invoked no factorization, reference solve or candidate. No new source trajectory or reference generation occurred. All seven audit sources were pinned before launch and checked again against the returned inventory and disk afterward; no final resource-failure sidecar exists.

Tests: six independent root predictor groups, ten candidate/driver groups and ten independent predictor-audit groups passed on tiny synthetic data. Two JSON comparison regression groups passed, including zero-update acceptance. A single bounded JSON-only comparison recomputed phase totals from authenticated per-frame records and reconciled them with both audit ledgers.

Evidence SHA-256 identities:

- Previous-charge audit: `f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee`.
- `candidate/evidence-v1/result.json`: `423ad70aebe08d381b5f0437d0b5309a74c0f6e181a327f773f4fa5244dc6be1`.
- `candidate/launch-v1/result.json`: `c9731ddb8d9291e98921cedd028f75bb495dd396891a7d60ea96584401beb349`.
- `review/evidence-v1/result.json`: `66703a41eca92d5ff1c284a3b8dbe8b525f61089e9d87f6ebca11ff8305864c0`.
- `review/launch-v1/result.json`: `48767b813726ddc3e868e0d8f8d808cfb2082083c0a8b37a64a44f9522d4ce7c`.
- `comparison-v1.json`: `84baa32df6ba2af1e60fc8a58a8cad81fbc380637e19bdb70c8e865263671ed4`.
- JSON comparison script: `3a18d21367901f1a530a34539c6ce337a422023e24fce03a50e123f4574e927c`.

The audit-plan CLI example was aligned to the actually used candidate implementation-plan path before the audit's first launch; no numerical code or evidence changed. The executed command and exact plan identities are in the outer receipts.

No process from this unit remains active. No VM connection, Cerebras compiler/simulator run, physical execution, cleanup, shutdown, report edit or presentation edit occurred. All previous versions and evidence remain preserved.
