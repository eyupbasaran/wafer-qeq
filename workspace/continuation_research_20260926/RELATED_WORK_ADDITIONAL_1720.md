# Additional primary-source scope check

26 September 2026. This check informs experiment selection; it does not claim
that the project has a novel or publishable result.

Shah, Di and Becchi's April 2026 preprint studies CSL SpMM and SDDMM designs.
Its SpMM uses router, worker and accumulator PEs; sparse matrix chunks stream
from the host. Sections 3.1.2–3.1.3 describe a SELLPACK-like streaming layout and
on-chip output buffering to address distribution and host-copy serialization.
Its workload and execution boundary differ from our resident two-vector SpMV
case. Its reported speedups are not comparable denominators for our cycles.
Source: [Exploring Sparse Matrix Multiplication Kernels on the Cerebras CS-3](https://arxiv.org/html/2604.27985v1).

Dobrosavljevic and colleagues' technical report compares COO, CSR, CSC and
ELLPACK-based SpMM designs with a dense implementation. It studies several
matrix sizes and sparsities, and distinguishes parameter selection for overall
cost from plots of the isolated computation task. Section 5 discusses index
overhead and sensitivity to block parameters. These already-established issues
limit the novelty of a generic claim that grouping or metadata affects speed.
Source: [Sparse Matrix Multiplication on Cerebras WSE-2](https://filipdob.ro/papers/ProjectCerebras.pdf), sections 5.1–5.3.

The official SDK example already supplies a two-dimensional hypersparse matrix
partition and advises balancing nonzero counts. Row-owned dense versus halo is
a mechanism comparison within our implementation, not a replacement for this
baseline. Source: [Cerebras hypersparse SpMV example](https://cerebras-sdk-docs-140.netlify.app/csl/code-examples/benchmark-hypersparse-spmv).

## Consequence for our next decision

Retain the complete paid two-H bracket as the primary measured outcome, with
setup and local H phases as diagnostics. Three-word grouping tests an ordinary
engineering tradeoff: fewer copy descriptors versus more transferred/stored
words. It does not establish a new sparse algorithm. A positive component result
still needs an accepted complete solver, broader cases and a matched established
baseline. The current absence of those results must remain explicit.

The older local block-preconditioner screen was also rechecked before proposing
another experiment. Its best idealized FP64 reduction was only 15.6%, with extra
cost unpriced. Repeating that screen is not a new research direction; see
`continuation_research_20260923/block_preconditioner_ceiling_v1/READOUT.md`.
