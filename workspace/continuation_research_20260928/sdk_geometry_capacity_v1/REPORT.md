# Four fixed SDK geometries: storage feasibility

## Decision

Changing only the 1,000-PE rectangle does not provide evidence of a viable
3,000-row resident compile. The existing 40-by-25 geometry has the smallest
nine-array matrix allocation in this predeclared set. A geometry-only compiler
attempt is not justified by this analysis.

All four cases preserve the same 3,000 rows, three vector entries per PE,
1,259,670 float32 coefficients, and the **existing seed-0 symmetric permutation**.
This is not the original geometry order. The retained input manifest declares
`p[new]=old; H_new=H_old[p,:][:,p]; input_new=input_old[p]`; its saved permutation
was reused without any reorder search.

## Exact packing

Width-by-height denotes the PE rectangle. Rows and columns are each PE's
matrix-block dimensions. Capacities are global maxima, charged on every PE.

| PE rectangle | Block rows / columns | Maximum nnz | Matrix bytes / PE | Max / mean nnz |
|---|---:|---:|---:|---:|
| 20 x 50 | 60 / 150 | 1,388 | 9,354 | 1.1019 |
| 25 x 40 | 75 / 120 | 1,380 | 9,156 | 1.0955 |
| 40 x 25 | 120 / 75 | 1,380 | 8,976 | 1.0955 |
| 50 x 20 | 150 / 60 | 1,388 | 8,994 | 1.1019 |

Mean nnz is 1,259.67 in every case. Every matrix block uses all of its row and
column positions. Matrix storage is
`6*max_nnz + 6*max_cols + 2*max_rows + 6` bytes: float32 values, uint16 row
indices, three uint16 column arrays, uint16 active rows, and three uint16 counts.
The tool reconstructs active CSC rows and coefficient bits for every block.
All nine baseline 40-by-25 arrays match the retained archive byte for byte.

## Memory estimates, not linker guarantees

The actual compiled CHO105 controller uses at most 42,032 low-memory bytes.
All 35 actual ELFs retain exactly 2,674 bytes in the explicitly dimension-scaled
objects below: 1,926 matrix bytes, 540 row-scratch bytes, a 124-byte ordered-HQ
packet and 84 q-column bytes. The module-qualified symbol capture verifies
these objects independently of the source-level size calculation.

| PE rectangle | Row scratch | Ordered packet | q-column | Matrix-only end estimate | Dimension-charged end estimate |
|---|---:|---:|---:|---:|---:|
| 20 x 50 | 2,160 | 484 | 600 | 49,460 | 51,956 |
| 25 x 40 | 2,700 | 604 | 480 | 49,262 | 52,298 |
| 40 x 25 | 4,320 | 964 | 300 | 49,082 | 53,918 |
| 50 x 20 | 5,400 | 1,204 | 240 | 49,100 | 55,196 |

The two estimates are `42032 - 1926 + new_matrix_bytes` and
`42032 - 2674 + new_explicit_scaling_bytes`. The reserved-memory ceiling is
48,128 bytes. Even the deliberately incomplete matrix-only estimate exceeds
that ceiling by 954 to 1,332 bytes. The full dimension-charged estimates exceed
it by 3,828 to 7,068 bytes. Shorter row blocks help scratch capacity, but they do
not establish a fit.

At one maximum-memory CHO105 owner, the actual sections are 424 bytes
`.data.lo`, 36,024 bytes `.text`, 2,048 bytes `.data`, 2,504 bytes `.bss`, and a
1,024-byte task table, with alignment between sections. This is not 40,106 bytes
of immutable controller code. The residual includes code, descriptors,
collectives, timestamp state, solver state, stack, task table and alignment.
Their compiled sizes can change with dimensions, ownership specialization and
source changes. Neither estimate is a mathematical lower or upper bound on a
future linked image.

The 20-by-50 and 25-by-40 shapes also exceed the legacy ordered-mode gather
mask's 32-bit height capacity. That path is not the full controller's selected
physical operator, but its retained source would need an explicit scope
decision before either geometry became a candidate.

## Evidence and scope

- `analyze.py` and `evidence-v1/result.json` preserve all 4,000 block counts,
  array-family hashes, pinned source identities and the original anchor scan.
- `evidence-v1/counts.npz` preserves exact nnz/row/column counts.
- `inspect_anchor.py` and `anchor-symbols-v1.json` preserve all objects,
  functions and low sections from all 35 pinned CHO105 ELFs. This separate
  capture corrects the first scan's omission of `spmv_mod.`-qualified scratch
  names; no previous evidence was overwritten.
- Result SHA-256: `7205fe3c2f15432deb1f07d3bdf8df2fbf490d1ab849e399a61b026fe8b71791`.
- Count archive SHA-256: `ecf09665af5160e0702df5a6f22b7fc6032e0b120d068d316621ae1b61a28cc7`.
- Symbol capture SHA-256: `8c03ee307dd5bb953afbcb0939adba67eb7d2e4fbab7f0ac715d1a3956baf63b`.

The packing calculation took 33.47 seconds locally. No new candidate source,
compiler invocation, simulator session, solve or network operation was used.
This is an engineering feasibility result, not a performance or research gain.
