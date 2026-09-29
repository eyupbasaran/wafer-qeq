# Six SDK block geometries: static matrix-array capacity

**None of these geometry changes reduces the geometric ordering's matrix-array
requirement.** The existing 40-by-25 geometry has the lowest count among the six
fixed alternatives: 20,244 bytes per PE. The best seed-0 alternative saves only
30 bytes relative to its existing 8,976-byte requirement. This provides no
storage-based reason to prioritize a geometry-only rebuild.

The earlier `sdk_partition_capacity_v1` analysis covered 40-by-25 only. A bounded
search of the current work, earlier row-owned work and full-3000 SDK work found
no existing six-geometry capacity table. `PLAN.json` fixed all six geometries
and both orderings before this count. The 40-by-25 results were joined exactly
to the preserved prior evidence and retained seed-0 packed counters.

## Exact counts

Geometry is **PE columns by PE rows**. Matrix-block dimensions are **matrix
rows by matrix columns**. A triple is `(maximum NNZ, maximum active columns,
maximum active rows)` across all 1,000 blocks.

| PE geometry | Matrix block | Geometric triple | Geometric bytes/PE | Seed-0 triple | Seed-0 bytes/PE |
| --- | --- | --- | ---: | --- | ---: |
| 100 × 10 | 300 × 30 | (3544, 30, 279) | 22,008 | (1360, 30, 300) | 8,946 |
| 50 × 20 | 150 × 60 | (3689, 60, 150) | 22,800 | (1388, 60, 150) | 8,994 |
| 40 × 25 | 120 × 75 | (3258, 75, 120) | **20,244** | (1380, 75, 120) | 8,976 |
| 25 × 40 | 75 × 120 | (3258, 120, 75) | 20,424 | (1380, 120, 75) | 9,156 |
| 20 × 50 | 60 × 150 | (3689, 150, 60) | 23,160 | (1388, 150, 60) | 9,354 |
| 10 × 100 | 30 × 300 | (3544, 279, 30) | 23,004 | (1360, 300, 30) | 10,026 |

Bytes use the requested uniform nine-array expression:

`6*max_NNZ + 6*max_active_columns + 2*max_active_rows + 6`.

This accounts for FP32 values plus u16 row indices, three u16 column arrays,
one u16 active-row array and three u16 scalar counts. Each capacity is the
global maximum; those maxima need not occur on the same PE. These are exact
necessary array capacities without padding, not measured compiled allocations.
The column/row storage asymmetry explains why transposed geometries with the
same peak NNZ can have different byte totals. It says nothing about networking.

## What was held fixed

Every case uses the same 3,000-by-3,000 frame-997 H32 matrix and all 1,259,670
coefficient bit patterns. Both permutations are reused exactly. In particular,
the geometric permutation was originally constructed for a 40-by-25 mesh; it
was **not recomputed or optimized for each new geometry**. This is an aspect-ratio
test with fixed orderings, not a search over partitioning methods.

The reviewed `sdk_partition_capacity_v1/capacity.py` counting method was
authenticated before import. Coordinate relabel/recovery preserves every
coefficient bit. All 12 cases retain the full NNZ denominator and all 1,000
blocks. Complete NNZ/active-column/active-row arrays are saved in
`result-v1/block-counts.npz` with their identity in `result-v1/result.json`.

Six small tests passed, including independent set enumeration for several
rectangular aspects, transpose-axis accounting, empty/full blocks, invalid
coordinates and the byte formula. Tests took 0.54 seconds and the bounded local
count took 8.48 seconds. No SpMV, solver, compiler, simulator or network operation
was performed, and no current experiment file was changed.

## Decision and limits

For this fixed geometric ordering, changing only to one of these aspect ratios
does not address the observed capacity pressure. This does not establish global
optimality or rule out a different permutation/storage design. Seed-0's best
30-byte saving (about 0.33%) is too small to motivate a rebuild on capacity grounds
alone. No throughput, communication-volume, route, latency or speed benefit was
measured or inferred.

All listed nine-array totals are below 48 KiB, but code, native scratch buffers,
padding, alignment, stack and runtime-generated storage are excluded. Therefore
the counts neither prove nor disprove compiled fit. No historical compiled
memory offset was added to these totals to predict a new build.

The current SDK wrapper contains fixed 75-word storage/checking and compile-time
geometry/capacity assertions (`candidate-v2/source/kernel.csl`, lines 63,
355 and 660–662); the layout explicitly asserts 40-by-25 (line 102). Alternative
geometries require a freshly reviewed source/initializer/transpose-plan build
and new compile/runtime admission. They cannot be selected through the current
runtime configuration. This count does not authorize such a build.
