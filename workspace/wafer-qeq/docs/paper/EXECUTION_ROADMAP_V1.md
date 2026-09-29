# WaferQEq execution roadmap v1

Status: active research plan; acceptance and flagship claims remain unproven.

Frozen planning date: 2026-07-25.

## Target paper

The central systems claim to test is:

> A topology- and trajectory-aware QEq solver can replace indiscriminate vector replication with persistent graph-selective communication on a wafer-scale dataflow engine, while an analytical selector predicts when sparse exchange is profitable.

Gate E supplies the motivation: reducing modeled traffic did not by itself beat the SDK collective. The next experiments must therefore demonstrate a real sparse mechanism, explain its crossover, and validate the complete solver rather than present another isolated port.

## Critical path

| Stage | Experiment | Evidence required to proceed |
|---|---|---|
| F0 | Same-image packed exact P versus graph-selective packed sparse S on CHO105 | Timer-free raw-bit correctness; immutable P,S,S,P captures; S faster in both pairs; S total exchange-plus-SpMV no slower than P |
| F0-opt | At most two focused optimization rounds if F0 is correct but slower | Predeclared changes to task granularity or placement; no post-hoc replacement of the original result |
| F1 | Replace only `gather_p` in one fused two-RHS PCG update | Bitwise recurrence/state agreement and a measured end-to-end one-update benefit |
| F2 | Complete QEq solve | Frozen residual, charge, KKT, and chemistry-observable guards; strongest WSE baseline; schedule-build cost included and amortized explicitly |
| F3 | Scale, sparsity, and trajectory matrix | At least three chemistry families; multiple graph densities, sizes, and topology-churn regimes; held-out cases reserved before model fitting |
| F4 | Analytical crossover selector | At most 10% held-out simulator MAPE; correct arm selection on at least 90% of held-out cases; ablation of every model term |
| H0 | Physical WSE-3 validation | Same correctness gates; performance direction reproduced; at most 15% median model error and at least 0.9 rank correlation |
| P0 | Paper and artifact freeze | Every headline table cell regenerates from sealed manifests; claims match evidence strata; negative cases retained |

## Immediate implementation sequence

1. Finish the M4 V2 CSL ABI and fail-closed runner.
2. Compile one WSE-3 image containing both P and S under the pinned SDK.
3. Run two fresh, timer-free qualification processes. Validate all 22,050 exchange-vector words per arm, independent ordered-f32 `Ap`, exact per-PE path counters, and device-read schedule tensors.
4. Freeze the compiled tree, qualification result, inputs, source, SDK image, and runner in `PRE_RUN_ARTIFACTS.sha256`.
5. Run four fresh simulator processes in the fixed order P,S,S,P.
6. Interpret the preregistered signed exchange-cycle differences before inspecting secondary diagnostics.
7. Authorize PCG integration only if the frozen progression gate passes.

The current host schedule has already established a deterministic 42.4176% payload-word-hop reduction, from 21,840 to 12,576, while reducing proposed physical sends by only 3.9524%, from 2,100 to 2,017. This makes F0 an informative test of whether payload or task/startup cost dominates; traffic reduction alone is not a performance result.

## Focused optimization rounds

If F0 is correct but tied or slower, only these two mechanism-driven rounds are permitted before stopping the speedup thesis:

1. **Task coarsening:** combine more owner rows or stages per activation while preserving exact packed payloads and the same correctness oracle.
2. **Topology-aware placement:** optimize atom-to-PE placement for multicast tree cost and congestion, compared against row-major, random, and graph-partition baselines.

Each round requires a prospective amendment, same-image strongest-baseline comparison, fresh qualification, and a new immutable campaign root. If neither round beats the strongest WSE-side baseline, pivot to a predictive crossover/mapping paper only if held-out generalization is strong.

## Benchmark design

The benchmark matrix must vary four independent drivers:

- atom count and PE occupancy;
- graph degree, cutoff, and spatial locality;
- trajectory coherence and neighbor-list churn;
- right-hand-side count and solve tolerance.

Select at least three defensible chemistry families from source-exact QEq/ReaxFF workloads. Before retained performance runs, freeze dataset hashes, frame selection, preprocessing, convergence tolerances, and family-level observable checks. Reserve complete size/family combinations as held-out model tests; do not split adjacent frames from one trajectory across training and test.

Required WSE baselines are the SDK collective, accepted exact batched exchange, and the best legal mapped sparse variant. Required ablations are packing only, pruning only, placement only, trajectory reuse only, and the complete method. CPU/GPU comparisons become eligible only on documented physical systems and must include equivalent convergence and numerical criteria.

## Model and measurements

The selector should predict communication and complete-solve cycles from measurable schedule features, including payload words, nonempty fabric operations, horizontal and vertical stage counts, maximum batch, congestion, local SpMV work, reduction count, and schedule-rebuild amortization.

Fit only after the benchmark split is frozen. Report integer simulator cycles, prediction error, arm-selection accuracy, and failure regions. Do not treat repeated deterministic simulator runs as statistical samples. Physical WSE-3 runs supply variability, throughput, power, and energy evidence.

## Paper-strength success gates

The flagship paper remains on the speedup track only if:

- sparse exchange beats the strongest WSE microkernel baseline by at least 10%;
- the auto-selected complete solver achieves at least 1.25x geometric-mean speedup on at least 80% of preregistered larger workload/size pairs, with 1.5x as the target;
- held-out simulator model MAPE is at most 10%;
- all three or more chemistry families pass physical and numerical guards;
- hardware validates direction, scaling, and model ranking; and
- the complete artifact regenerates all headline results.

## Stop rules and legitimate pivots

- Incorrect device state or failed provenance: no timing interpretation.
- Correct but slower F0: retain the negative result and run only the two focused rounds above.
- No sparse speedup after two rounds: stop claiming a faster solver.
- Strong held-out crossover prediction despite mixed performance: pursue a mapping/model contribution.
- No physical WSE-3 access before submission: do not submit a flagship WSE-3 performance paper; target a narrower artifact, methods, or workshop result instead.

## Submission order

Primary target: SC, with PASC or ICS as strong alternatives depending on whether the final center of gravity is scientific application, architecture/runtime mechanism, or performance modeling. Venue selection and dates must be rechecked against the official calls once the F2 result exists. The paper outline, figures, and artifact appendix should be maintained in parallel, but no headline should be promoted from “planned” until its evidence gate passes.
