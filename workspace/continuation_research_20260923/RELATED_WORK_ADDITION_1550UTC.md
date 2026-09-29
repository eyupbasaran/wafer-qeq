# Additional directly relevant public work

Read on 23 September 2026. This note records source inspection, not a reproduced benchmark. GitHub main is mutable; a performance comparison would require a pinned revision, qualified build and matched experiment.

## HLRS: SpMV for the Cerebras Wafer-Scale Engine

The authors' repository identifies v1.0 as the implementation presented at ISC26. Their retrospective architecture record describes host-pre-gathered vector entries, per-PE transfers, independent PE dot products, and off-chip aggregation. It attributes poor end-to-end scaling largely to the transfers and host-side work. That measurement scope differs materially from our resident solver cycle intervals. We must not compare its end-to-end numbers to our kernel-only clocks. [Repository](https://github.com/hlrs-fcg/cerebras-spmv), [published-baseline architecture record](https://github.com/hlrs-fcg/cerebras-spmv/blob/main/docs/adr/ADR-000-v1-baseline-isc26.md).

The newer design distributes vector slices by PE column, replicates a slice down that column, and reduces partial products across rows. It explicitly recognizes the per-PE capacity failure of full-vector replication and the need to move updated vectors between row and column layouts. These ideas overlap with standard 2D SpMV and our existing SDK-derived comparison path. We cannot claim distribution, residency, or avoiding full replication as novel. [2D-layout record](https://github.com/hlrs-fcg/cerebras-spmv/blob/main/docs/adr/ADR-002-2d-data-layout.md).

Its CG-compatibility record describes future scalar reductions and vector redistribution. The inspected compute kernel contains local CSR accumulation and an east-to-west partial-result reduction; this inspection did not establish a complete accepted CG solve, numerical-accuracy qualification, or measured timings for all the proposed architecture decisions. Treat those records as design descriptions rather than validated performance evidence. The vector-layout compatibility of local dot products and updates needs checking in any implementation, including ours. [CG design record](https://github.com/hlrs-fcg/cerebras-spmv/blob/main/docs/adr/ADR-005-aggregation-and-cg-compatibility.md), [inspected kernel](https://github.com/hlrs-fcg/cerebras-spmv/blob/main/src/csl/pe.csl).

Our potentially useful distinction is evaluation of a complete, accuracy-qualified, resident constrained solver with the full code/data/communication footprint counted. That is a proposed contribution requiring broader evidence, not a novelty claim established by this literature search. A sparse-exchange implementation alone remains weak publication material.

## Other relevant leads

HyperWafer's official DAC26 abstract describes hypergraph/topology-aware mapping and congestion-sensitive routing for SpGEMM with dedicated architectural support. Only the abstract was read. It is a different operation and execution platform, but demonstrates that communication-aware wafer mapping is already an active research area. [Official abstract](https://63dac.conference-program.com/presentation/?id=RESEARCH2132&sess=sess169).

Transformer Lab reports a simulator study contrasting dense-position scanning against compressed nonzero traversal and investigating poor multi-PE scaling. This is an author-hosted report; its kernels and raw results are listed as available on request, and we have not reproduced them. Its practical lesson motivates measuring our bitset-scanning cost rather than inferring speed from traffic. Its cycle counts are not imported as predictions for our kernel. [Author report](https://lab.cloud/research/sparsity-free-on-a-wafer/).

The official CSL builtin documentation includes 16-bit DSD-destination population-count and trailing-zero operations. Native SDK2.10 support and setup costs remain unqualified here. These are possible implementation tools if measured scalar scanning is too expensive, not a novel bitset algorithm. [CSL builtin documentation](https://cerebras-sdk-docs-130.netlify.app/csl/language/builtins).

