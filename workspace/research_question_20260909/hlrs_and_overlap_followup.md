# Follow-up: HLRS baseline and overlap-policy novelty

Date: 2026-09-09. Read-only primary-source review; no remote execution.

## What HLRS v1.0 actually provides

The [ISC26-tagged README](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/README.md) describes host-gathered `(matrix value, vector value)` pairs. The [host prototype](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/src/spmv_prototype.py) balances rows by nonzero-count histogram buckets and assigns them round-robin. The [PE kernel](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/src/csl/pe.csl) computes independent row dot products; it has no inter-PE solver communication, Krylov iteration, or preconditioner. The [worker](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/cluster/worker_runtime.py) transfers prepared inputs, launches SpMV, and collects outputs. Thus v1.0 is relevant prior work and a host-assisted comparison, not a resident full-solver baseline.

The [compiler](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/src/spmv_runner/core/compiler.py) specializes grid dimensions and capacity bounds (`TOTAL_NNZ`, `MAX_ROWS`). Numerical values and row offsets are runtime inputs. Reuse within those bounds is possible; a baseline that recompiles for every changed sparsity pattern would not follow from this design.

The worker also deserves a numerical-metric audit before reproducing reported throughput: variables named seconds are computed as `cycles / 0.85 / 1e6`, whereas cycles at 0.85 GHz convert to seconds with `1e9`. This source-level observation does not establish which public figures used that path. Prefer independently decoded raw cycles and verified units.

## Current main branch is more ambitious, but intent differs from demonstrated code

The [ADR index](https://github.com/hlrs-fcg/cerebras-spmv/tree/main/docs/adr) marks a new streaming architecture accepted. [ADR-002](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/main/docs/adr/ADR-002-2d-data-layout.md) specifies permanent column-distributed vectors, streamed matrix tiles, and on-wafer row reduction. [ADR-005](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/main/docs/adr/ADR-005-aggregation-and-cg-compatibility.md) discusses future CG compatibility, including reductions and data redistribution. Its design statements and cost estimates must not be represented as verified full-solver results.

The inspected [main PE source](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/main/src/csl/pe.csl) contains local indexed SpMV and east-west reduction; it does not contain a full resident Krylov loop, preconditioner, or convergence-aware partitioner. The scan does not rule out unpublished work or other branches. Current baseline burden therefore includes a competent resident SDK-style path and full-solver controls, with HLRS included in the appropriate streamed/host-assisted category. Beating v1.0's avoidable host round trips alone would be a weak research claim.

## Critique of separating numerical domains from ownership

This separation is already established. [PETSc PCGASM](https://petsc.org/release/manualpages/PC/PCGASM/) permits subdomain solves on subsets of processes; [PCASMSetLocalSubdomains](https://petsc.org/release/manualpages/PC/PCASMSetLocalSubdomains/) accepts arbitrary global index sets and multiple local subdomains. Consequently, independent numerical domains, duplicated unknowns, and overlap are not new by themselves.

The proposed method becomes sharper if its actual algorithm is a **memory- and schedule-budgeted construction of nonuniform overlap**, with a symmetric gather/apply/scatter implementation and an explicit admission criterion. Candidate objective: minimize full-solve cost subject to per-PE code/data memory, routing capacity, and accuracy. This is more concrete than autotuning a few existing settings, but the underlying Schwarz operator remains standard.

It must demonstrate something that a tuned, already-decoupled Schwarz implementation cannot readily do: for example, construct an admissible sparse set of remote corrections that yields better time-to-solution under the same hard budget, and predict when those corrections should be omitted. Include the extra residual gather and correction scatter on every preconditioner application. They are not free merely because the matrix's SpMV halo is already known: the vector values and dependencies differ.

For ordinary PCG, freeze the SPD preconditioner within a solve and use a symmetric overlap construction. Restricted additive Schwarz generally requires care because an asymmetric restriction/prolongation can invalidate ordinary PCG assumptions. Changing the policy mid-solve needs an appropriate flexible method.

## Honest verdict

This remains a potentially useful systems/algorithm co-design project, not a proven novel preconditioner. The current numerical pilot only establishes that two naive orderings have different locality and block quality. A simple strength-aware grouping followed by geometry-aware placement might remove that conflict; it is therefore an essential falsification baseline before pursuing a complex overlap policy. If that baseline dominates, the adaptive-construction motivation weakens substantially. A genuine algorithm, broad held-out evidence, and source-faithful workloads would be needed to make the story strong; names such as “convergence-aware” do not supply those contributions.
