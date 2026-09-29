# Cerebras SpMV prior-art clarification

Reviewed 2026-09-23. Read-only primary-source review; no VM operation or experiment. This supplements `row_owned_1d_baseline_v1/CONTRIBUTION_PRIOR_ART_REASSESSMENT.md`. The ISC poster PDF was not located, but its official abstract and explicitly tagged source release were available. A separate SCA/HPCAsia poster was available as full PDF text; its screenshot did not render through the web tool, so no claim depends on visual interpretation of its heatmaps.

## 1. The ISC work is identifiable beyond its title

**Daniel Renschler, Jonathan Schäfer, Johannes Gebert and Mark Parsons, “SpMV for the Cerebras Wafer-Scale Engine,” ISC High Performance 2026 research poster.** The official abstract describes CSR input, arbitrary sparsity without matrix reordering, a host/WSE computation split, and communication-dominated scaling. A fully on-WSE SpMV and later Krylov solver are stated as future work in that abstract. This is the publication's stated scope, not proof of what the authors have implemented since then. [Official abstract](https://isc.app.swapcard.com/event/isc-high-performance-2026/planning/UGxhbm5pbmdfNDQwOTk5MQ%3D%3D)

The authors explicitly identify tag `v1.0` as the code used for the ISC results; the release page shows commit prefix `4be5ff4`. This separates the published implementation from subsequent design records on `main`. [ISC source release](https://github.com/hlrs-fcg/cerebras-spmv/releases/tag/v1.0)

## 2. What the released implementation actually does

The tagged host source assigns **complete rows** to PEs using power-of-two NNZ buckets, distributing larger buckets first in round-robin order. It builds a per-PE array containing `x[j]` for every assigned nonzero and reconstructs the output by global row ID. Thus it has row ownership, but does **not** store a complete copy of x on every PE. Repeated column indices can cause repeated stored vector values. It does not split an oversized row in this inspected mapping. [Tagged partition/gather source](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/src/spmv_prototype.py)

The device receives matched coefficient/vector-value arrays and row offsets. Its local dot-product kernel uses 32-element vector multiplication chunks followed by ordinary FP32 chunk and total sums; short rows and remainders use scalar expressions. The inspected kernel has no inter-PE vector exchange. This is also prior evidence for chunked vector multiplication as a conventional implementation technique, not a novelty opportunity for our chunked-product preview. [Tagged PE kernel](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/src/csl/pe.csl)

The README estimates roughly 8 bytes per nonzero plus row metadata. The worker issues blocking per-PE transfers, launches one product, retrieves results, and checks against `A.dot(x)` with a relative-norm tolerance of 1e-4. These are different acceptance semantics from a projected QEq residual, charge error and neutrality check. Its reported memory estimate is not a complete emitted-code/stack/buffer fit proof. Raw timing fields also need auditing before numerical comparison: `cycles / 0.85 / 1e6` is stored in variables named seconds, although a 0.85-GHz conversion to seconds requires 1e9. This source observation does not establish which poster plots used those fields. [Tagged README](https://github.com/hlrs-fcg/cerebras-spmv/tree/v1.0), [tagged worker](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/cluster/worker_runtime.py)

The authors' later retrospective ADR confirms no NoC use and worker-side output assembly in v1.0. It reports large-scale strong/weak scaling and identifies host communication, partitioning and aggregation as limiting components. These are useful qualitative comparisons; they are not comparable to our guarded simulator interval, and their scale is much larger than our current 1,000-PE operator. [ADR-000](https://github.com/hlrs-fcg/cerebras-spmv/blob/main/docs/adr/ADR-000-v1-baseline-isc26.md)

## 3. The newer design records overlap with the research space

ADR-002 proposes column-distributed x slices replicated down PE columns, streamed 2D matrix tiles, and east-to-west partial-result reduction. It explicitly motivates this with the inability to replicate a large vector within each PE's SRAM. Therefore “2D partitioning resolves per-PE vector-memory limits” is already an articulated design rationale in this directly related project. The record is architectural intent; this review did not establish its compiled implementation, measured performance, or correctness. [ADR-002](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/main/docs/adr/ADR-002-2d-data-layout.md)

ADR-005 sketches on-wafer aggregation, a southward output conveyor, dot-product integration and vector redistribution for future CG compatibility. It supplies no accepted full-solver trace in the inspected document. Its qualitative direction matters for novelty assessment, but its “free” work/communication and quantitative cost statements should not be adopted as verified measurements. [ADR-005](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/main/docs/adr/ADR-005-aggregation-and-cg-compatibility.md)

## 4. A separate, concrete 2D SpMV poster

**Saho Orihara, Koki Sakai and Takaaki Miyajima, “Towards Acceleration of Sparse Matrix-Vector Multiplication on the Cerebras CS-2,” SCA/HPCAsia 2026.** The full poster describes 2D matrix blocks, downward vector distribution, local products and leftward aggregation. It uses the SDK 1.3.0 simulator, Poisson3Da (13,514 rows; 352,762 nonzeros), and grids from 30x30 to 60x60. Its main interpretation is that unequal local work delays communication/reduction starts. The text distinguishes those waits from intrinsic communication costs. It reports a 2.17x strong-scaling improvement over its 30x30 case, not improvement over a competing SpMV implementation.

This directly overlaps simple claims about mapping SpMV onto a 2D PE mesh and profiling compute/broadcast/reduction. The poster does not identify its code as the SDK hypersparse benchmark, provide a complete solver, or report QEq-style endpoint tests. Exact format, routing, memory-fit proof and arithmetic association remain unavailable from this poster alone. Its cycle counts cannot be ranked against ours across different matrices, SDK versions, geometries and timing contracts. [Full poster](https://www.sca-hpcasia2026.jp/data/poster/post254.pdf)

## 5. Consequences for our comparison

| Question | Evidence-grounded distinction |
|---|---|
| Is our 1D row ownership itself new? | No such claim is supported. ISC v1.0 also keeps complete rows on PEs. Our full-vector replication and on-wafer exchange differ from its host-prepared matched values. |
| Is generic 2D SpMV a contribution? | Insufficient. The SCA poster and vendor benchmark already supply direct comparators; the ISC follow-on design also discusses this layout. |
| Does ISC v1.0 already use our direct all-gather? | No, the inspected release uses no inter-PE vector exchange. That distinction does not make all-gather itself new; collectives prior art remains applicable. |
| Are memory constraints new? | No. Both row length and vector replication must be accounted for. Our contribution would require a demonstrated useful choice under total compiled memory, rather than observing that memory is finite. |
| Does this establish an accepted-solve advantage? | No. The reviewed sources benchmark products or discuss future Krylov support. Our own accepted native full-solve cost is also still unavailable at this review point. |

The defensible next comparison remains **startup-inclusive cost to an independently accepted solution**, with fixed stopping policy, memory accounting, strong row-owned and distributed-row baselines, and held-out regimes. A resident projected QEq implementation could differ substantively from these product studies. Until it completes and wins a fair comparison, that is a research objective, not an achieved advantage. A 24.09% improvement over our zero-SUM gather remains an ablation against our own surrogate, not a speedup over either poster.

## Remaining literature gaps

- ISC poster graphics/full PDF and the exact datasets/plot-processing pipeline were not located or audited; use the tagged release, not a reconstructed poster, when describing its algorithm.
- The later architecture records were not validated as delivered code or experimental results. “Accepted” is their design-record status, not scientific acceptance evidence.
- The separate SCA poster's implementation source and numerical checks were not found in this bounded search. Do not infer them from its algorithm diagram or title.
- This targeted review does not clear first-SpMV, first-resident-solver, first-QEq-on-Cerebras, or a new collective/numerical-method claim.
