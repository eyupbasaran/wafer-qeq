# CHO105 frame-zero partition audit

Validated graph metrics; no SDK invocation, scientific solve, VM operation, or timing experiment.

The frozen matrix has 105 diagonal and 4,134 directed off-diagonal nonzeros (2,067 undirected edges). The 16-frame union has 2,074 edges. These are different graphs.

Equal contiguous row blocks are compared before and after symmetric reverse Cuthill–McKee ordering. RCM is a bandwidth heuristic, not an optimized graph partitioner.

| Order | PEs | Rows/PE | Remote offdiag % | Remote x sum | Remote x max | Remote x mean | Neighbor PEs mean/max | Local offdiag % | Local nnz max/mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| identity | 105 | 1 | 100.00 | 4134 | 65 | 39.37 | 39.37/65 | 0.00 | 1.000 |
| identity | 35 | 3 | 95.55 | 1643 | 84 | 46.94 | 19.43/32 | 4.45 | 1.090 |
| identity | 21 | 5 | 91.73 | 1128 | 89 | 53.71 | 15.05/20 | 8.27 | 1.174 |
| identity | 15 | 7 | 87.86 | 859 | 92 | 57.27 | 11.60/14 | 12.14 | 1.211 |
| identity | 7 | 15 | 74.31 | 448 | 90 | 64.00 | 6.00/6 | 25.69 | 1.350 |
| symmetric_rcm | 105 | 1 | 100.00 | 4134 | 65 | 39.37 | 39.37/65 | 0.00 | 1.000 |
| symmetric_rcm | 35 | 3 | 95.55 | 1665 | 72 | 47.57 | 18.97/27 | 4.45 | 1.090 |
| symmetric_rcm | 21 | 5 | 91.34 | 1082 | 79 | 51.52 | 13.14/18 | 8.66 | 1.134 |
| symmetric_rcm | 15 | 7 | 87.42 | 812 | 82 | 54.13 | 10.00/13 | 12.58 | 1.176 |
| symmetric_rcm | 7 | 15 | 73.10 | 431 | 77 | 61.57 | 5.43/6 | 26.90 | 1.294 |

## Definitions

- **ownership**: Equal contiguous blocks after symmetric row and column reordering; all 105 rows retained.
- **symmetric_reordering**: H_prime = Pi H Pi^T; x_prime = Pi x and b_prime = Pi b; original x = Pi^T x_prime. perm[new] = old.
- **cross_partition_fraction**: Directed nonzero off-diagonal entries whose row and column have different owners, divided by all directed off-diagonal nnz (4134).
- **remote_x**: Distinct remote vector indices needed by one PE, counted once within that PE; summed across destinations. This is a halo payload proxy, not routed words or messages.
- **neighbor_pe_count**: Distinct owners of the remote x indices required by a PE; logical destinations/sources, not physical mesh neighbors.
- **local_nnz**: Nonzeros in owned rows whose vector index has the same owner, including the diagonal.
- **local_nnz_imbalance**: Maximum local nnz over mean local nnz. Also reports total owned row nnz imbalance to avoid conflating locality with total arithmetic load.

## Required caveats

- These are graph-only metrics for frame zero, not measured cycles, speedups, energy, messages, or congestion.
- RCM reduces bandwidth heuristically; it is not an optimized graph/hypergraph partitioner and has no communication-volume guarantee.
- The existing M3 implementation replicates complete vectors. Lower halo demand helps only a newly implemented communication scheme.
- Reducing PE count increases rows and arithmetic per PE and changes concurrency. No best runtime layout can be selected here.
- This audit omits mesh placement, routes, injection/receive scheduling, buffering, synchronization, memory limits, and packing overhead.
- Frame-zero nonzero graph excludes 14 union-ELL offdiagonal slots with zero value. The compiled M3 schedule spans the 16-frame union.
- Reordered floating-point accumulation can alter rounding and PCG trajectories; a future implementation requires full numerical validation.

## Verification and reproducibility

All three dataset files, the original preprocessing source, and the package manifest were SHA-256 verified. Source-edge reconstruction equals the stored Hessian exactly. Symmetry, frame and union counts, permutation round trips, and nnz accounting passed. The original preprocessing entry point was not executed because its chemistry loader runs a KKT solve.

The JSON contains all per-PE arrays, both direction mappings, metric definitions, exact source hashes, and library versions.

Run `python -B audit_partition.py --output-prefix audit-v2` for a fresh no-clobber audit. Existing outputs are never overwritten.
