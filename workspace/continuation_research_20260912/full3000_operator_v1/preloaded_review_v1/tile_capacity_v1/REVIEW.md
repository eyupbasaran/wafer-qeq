# Tile-specific stationary storage: small worst-PE benefit

The bounded local analysis passed in 10.84 s with one terminated process. It
matched all 1,000 actual ELF hashes to compile receipt `9358106a...`, used the
full storage-v2 proof to associate each ELF with its authored owner, and checked
all three count arrays against both the frozen input and initialized ELF bytes.
No matrix product, scientific result, compiler, simulator or network was used.

## Counterfactual result

Each estimate subtracts declared padding bytes from that tile's actual linked
static end. Code, alignment, linker placement and dynamic memory are assumed
unchanged. These are allocation counterfactuals, not compiled savings.

| Stationary arrays trimmed | Aggregate raw bytes removed | Projected worst end | Minimum headroom | Gain at limiting PE |
|---|---:|---:|---:|---:|
| None: actual current images | 0 | 48,320 B | 832 B | 0 |
| Values + coefficient-row indices | 5,431,980 | 48,112 B | 1,040 B | 208 B |
| Above + three column metadata arrays | 5,435,340 | 48,106 B | 1,046 B | 214 B |
| Above + stationary row-map array | 5,444,630 | 48,100 B | 1,052 B | 220 B |

Formulas per tile are `6*(2165-nnz)`, optionally `6*(75-nnz_cols)` and
`2*(120-nnz_rows)`. The 4-byte per-array alignment effects are intentionally
excluded; they do not make these linked-address predictions exact.

The unique maximum-nnz tile is owner 916, logical PE (36,22), with 2,165 nonzeros,
74 nonzero columns and 117 nonzero rows. Its current static end is 48,112 B,
with 27,064 B `.text`. The maximum `.text` anywhere is 27,256 B, so the
maximum-nnz tile is not the maximum-code tile. Their small code difference
leaves owner 916 as the new limiter after padding removal elsewhere.

| Limiting owner | PE (x,y) | nnz | Current end | NNZ padding removed | Projected end |
|---|---|---:|---:|---:|---:|
| 916 | (36,22) | 2,165 | 48,112 | 0 | 48,112 |
| 749 | (29,18) | 2,104 | 48,112 | 366 | 47,746 |
| 759 | (39,18) | 2,046 | 48,320 | 714 | 47,606 |
| 84 | (4,2) | 2,060 | 48,128 | 630 | 47,498 |
| 989 | (29,24) | 2,035 | 48,080 | 780 | 47,300 |
| 126 | (6,3) | 2,011 | 48,112 | 924 | 47,188 |
| 167 | (7,4) | 2,008 | 48,112 | 942 | 47,170 |
| 915 | (35,22) | 2,003 | 48,112 | 972 | 47,140 |

nnz ranges 579..2,165 (mean 1,259.67); nonzero columns 65..75; nonzero rows
90..120. Aggregate savings are substantial, but the resident solver must fit
the worst PE. This change alone does not provide several kilobytes there.

## Source feasibility: NNZ-only is the narrow candidate

In `source-v1/hypersparse_spmv/pe.csl`, `max_local_nnz` occurs only as the
parameter at line103 and the values/row-index pointer extents at lines116/118.
Ordinary products access coefficients within local column length and
`local_nnz`; Kahan `compute_block` uses the same packed-column prefix. The
wrapper validates all packed column intervals and `end==local_nnz` before H.
No arithmetic loop deliberately traverses the trailing coefficient padding.

A fresh NNZ-only source could therefore give each kernel instance a positive
tile capacity M=actual nnz, shorten only the two stationary array initializers,
and pass matching fixed-array types into the existing SpMV module. Retain the
75-word column geometry, 120-row output/transport geometry, every live coefficient
and row-index byte, column metadata, arithmetic order, routes and packet sizes.
Change the kernel's literal `max_local_nnz==2165` assertion to a reviewed local
capacity condition; keep 2,165 as the maximum allowed global dataset capacity.

Required proof changes are real work: tile-specific initializer lengths,
source/ABI metadata, per-owner ELF object extents and full active coefficient
coverage must be checked by a new inspector. The old uniform-size storage-v2
proof cannot qualify changed arrays. The original padded input archive can
remain the frozen data source; generated prefixes must preserve every active
coefficient/row index exactly. No result from the active ordinary run is thereby
transferred to a newly compiled candidate.

The actual `build/bin/out_rpc.json` exports the arrays as `[*]f32` and `[*]u16`
through pointer symbols, with no length in the RPC descriptor. That supports
retaining the export type, but does not prove heterogeneous-capacity SDK behavior.
The present 16-word prefix transfers stay inside every nnz/column/row minimum.
Any future whole-array upload/readback must use each tile's actual capacity;
the old uniform 2,165-word call would overrun a shortened allocation. Global
`build/out.json` parameter echo alone cannot certify per-tile extents.

Column metadata could also be separately shortened because most loops use the
runtime column count, although all boundary/short-circuit accesses need explicit
review. Its total potential is only 3,360 B over the grid and 6 B on the limiter.
Do not make the global vector geometry equal to local nonzero-column count.

The row-map option is not a declaration-only change. `y_rows_init_buf_dsd`
declares 120 elements (line394), and ordinary initialization copies it with
`@mov16` without shortening that descriptor (lines1793-1795). Shortening the
backing alone would create an out-of-bounds read. Separately shortening this
source descriptor/copy needs review while all directional buffers, receive
capacities and Kahan row/packet geometry remain120. The extra worst-PE benefit
is only6 B; it is not worth introducing that change into the first candidate.

## Recommendation

Keep this as a valid later storage optimization, especially for aggregate
allocation and input-packaging size. For immediate full-solver fit, the existing
960 B cross-mode overlay targets the limiting PE more directly than this
208 B worst-PE counterfactual. Neither is a compiled fit or speedup result.
The next resident design still needs an actual code/state budget and a linked
memory audit; widespread unused space cannot be borrowed by owner916.

Evidence: `result-v1/result.json` contains scenario summaries and top limiters;
`result-v1/tiles.json` contains every tile. `analyze.py` is the bounded reproducible
analysis. Original sources and evidence remain unchanged.
