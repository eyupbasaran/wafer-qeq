# Symmetric permutation and 2D block balance

All three predeclared random permutations reduce the largest block of the frozen
3,000-row H32 matrix. They preserve all 1,259,670 FP32 coefficient bit patterns
and their original coordinates after inverse relabeling. No matrix-vector product,
solver, compilation or simulator was executed for this comparison.

## Fixed comparison

The matrix is R1 frame 997, SHA-256
`762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421`.
The grid is 40 columns by 25 rows; each block covers 120 rows and 75 columns.
The mean block NNZ is 1,259.67 in every case. Identity and NumPy `default_rng`
seeds 0, 1 and 2 were declared in PLAN.md before counting; all results are shown.

| Ordering | Min block NNZ | Max block NNZ | Mean / max | Largest within-block column NNZ | Uniform matrix bytes / PE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Identity | 579 | 2,165 | 0.5818 | 55 | 13,686 |
| Seed 0 | 1,142 | 1,380 | 0.9128 | 32 | 8,976 |
| Seed 1 | 1,148 | 1,428 | 0.8821 | 33 | 9,264 |
| Seed 2 | 1,155 | 1,420 | 0.8871 | 33 | 9,216 |

Uniform storage uses `6 Z + 6 C + 2 R + 6` bytes: one FP32 value and one u16
row index per NNZ, three u16 arrays per occupied column, one u16 row array, and
three u16 counts. Global C and R capacities remain 75 and 120 for all cases.
Only the uniform Z capacity changes in this calculation.

## Memory projection, not a compiled result

The authenticated existing build has a maximum static end of 48,320 bytes,
leaving 832 bytes below 49,152. The earlier 208-byte figure described the
estimated *additional gain* from trimming NNZ padding, rather than total free
memory. Subtracting the raw uniform-array savings gives the following model:

| Ordering | Raw bytes saved / PE | Projected maximum static end | Projected minimum static headroom |
| --- | ---: | ---: | ---: |
| Identity | 0 | 48,320 | 832 |
| Seed 0 | 4,710 | 43,610 | 5,542 |
| Seed 1 | 4,422 | 43,898 | 5,254 |
| Seed 2 | 4,470 | 43,850 | 5,302 |

This assumes every other allocation and code byte remains unchanged. A rebuild
could change alignment, linker placement, code, descriptors or stack use. These
numbers establish neither compiled fit nor safe runtime headroom.

## Tradeoff visible in the same counts

| Ordering | Mean occupied columns / block | Mean occupied rows / block |
| --- | ---: | ---: |
| Identity | 74.440 | 115.355 |
| Seed 0 | 75.000 | 119.997 |
| Seed 1 | 75.000 | 120.000 |
| Seed 2 | 75.000 | 120.000 |

Random ordering balances coefficient work and reduces the longest local column.
It also spreads entries across essentially every local row and column. That can
increase communication or metadata work in paths that use occupied rows and
columns; neither message volume nor communication timing was measured here.

## Interpretation and next decision

This is a worthwhile engineering baseline for the professor's partitioning
critique. The current memory pressure is partly caused by the worst block under
identity ordering, rather than only the matrix's total size. A standard random
permutation provides a much larger raw-storage reduction than padding trimming
alone on this one frame.

Random permutation itself is established practice and is not a novelty claim.
Three seeds and one matrix do not establish generality. The next measured
comparison should preserve all these baselines and test whether improved balance
also helps compiled memory and resident SpMV/solver cost. Vectors must be
permuted consistently in any future run. Changed floating-point summation order
also requires the correct new numerical reference; this local check does not
qualify a reordered solver.

## Evidence

- `evidence-v1/result.json`: all four summaries and exact checks.
- `evidence-v1/permutations-and-block-counts.npz`: all permutations and all
  1,000 per-block NNZ/row/column statistics for each case.
- `evidence-v1/analysis-plan.json`: producer, plan, source and NumPy identities,
  recorded before matrix loading/counting.
- `analysis-v1/result.json`: one bounded child, return code 0, 2.009 s wall,
  1.578 s CPU; 60-second limits, no retry.
- `tests-v1/stderr.txt`: five tests passed, covering inverse coordinates,
  coefficient-bit corruption, invalid permutations, empty blocks and axis order.

Both CSR inverse recovery and an independently sorted coordinate-key/bit check
passed for every coefficient in every case. Sparse block slices independently
recomputed all 4,000 block statistic tuples. Frozen source hashes were checked
before and after the analysis.
