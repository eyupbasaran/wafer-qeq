# Remaining-frame source-precision check

The nine saved endpoints from frames 1004, 1010 and 1016 retain their previous pass/fail classifications when evaluated against the original pre-rounding matrix and electronegativities. Pairwise and Neumaier pass on each frame; ordinary summation fails on each. These statements concern the fixed full-row, cold-start P2 host configuration and the declared numerical limits.

All three frames and all three methods were frozen before computing the new references. Capped ordinary cases remain included. The single bounded operation completed in 10.088 seconds; its separate saved-output audit completed in 1.853 seconds and checked 109 artifact identities. No iterative candidate trajectory, compiler or simulator was run. Frame 998 was retained from its earlier source-precision check and was not recomputed.

Maximum charge errors below are in units of 1e-6 elementary charge. The fixed allowance is 1.0; joint acceptance also requires projected relative residual at most 1e-6 and scaled neutrality at most 2^-24.

| Frame | Method | Represented H32 target | Source H64 target | Joint result under both |
| --- | --- | ---: | ---: | --- |
| 1004 | Ordinary | 3.414 | 3.281 | Fail |
| 1004 | Pairwise | 0.773 | 0.679 | Pass |
| 1004 | Neumaier | 0.700 | 0.606 | Pass |
| 1010 | Ordinary | 2.390 | 2.485 | Fail |
| 1010 | Pairwise | 0.719 | 0.722 | Pass |
| 1010 | Neumaier | 0.782 | 0.625 | Pass |
| 1016 | Ordinary | 2.306 | 2.385 | Fail |
| 1016 | Pairwise | 0.607 | 0.742 | Pass |
| 1016 | Neumaier | 0.924 | 0.759 | Pass |

The maximum reference-charge shifts are 3.2309801412111483e-7, 3.254964359156176e-7 and 3.079536391448201e-7 for frames 1004, 1010 and 1016, respectively. Including frame 998, the shifts span about 30.7–32.5% of the fixed allowance. This percentage is not a percentage error in physical charge. The narrow represented-system charge margin for frame1016/Neumaier does not turn into a source-system failure; its source-reference charge error is smaller.

Each source reference passed auxiliary-system and KKT equation, agreement and neutrality checks. These are two formulations using the same SuperLU backend, not independent numerical libraries or rigorous interval certificates. Six new factorizations and nine RHS solutions were completed in total. Full reference vectors and signed error components are preserved per frame.

## Research implication

The four-frame result survives this specific reference-model test: both stable checkpoint alternatives meet the declared limits on all four frames. Including the two additional coordinate orderings of frame998 gives 18 distinct saved endpoints checked under both models, with all 18 classifications unchanged. This is still four correlated development frames, not 18 independent chemical systems or a held-out validation set.

The result strengthens numerical validation. It adds no native timing measurement. The original represented-H32 outcomes remain intact; this exploratory source-model check does not redefine their original contract. The 1e-6 maximum charge-error allowance has not been justified through forces, energies or trajectory quality, and an exact residual alone does not certify it.

The next decisive experiment remains a completed native full solve with matched quality and a feasible strong baseline. More neighboring frames or order permutations do not substitute for that result. Publication readiness is still unproven.

## Evidence

- Plan: `c52366f17e5742703f125cff1ec2a10778a0aa3472e5f2e08de152efe416b63e`.
- Diagnostic: `2b6a9e6f4cffde14d9562eb59b16a2f8e12038394152bde903a789babfbe1982` (`output-v1/result.json`).
- Independent audit: `9498e2a60bbad9aeb2d0ba395e57e21f5fe85fe21b05d958b68851c5f787f296` (`../source_precision_cohort_audit_v1/result-v1.json`).
- Retained frame998 diagnostic: `57374d82cbebe82eea74a759fd9adb4afc0fb9d267faa375a2ada8cbabf8e4e0`.

Four source/preflight tests and four independent-verifier tests passed. Production admission occurred before the fixed 06:56 UTC cutoff on 23 September 2026, and both bounded operations finished before 07:00 UTC. No remote acknowledgement, cleanup or VM power change was performed.
