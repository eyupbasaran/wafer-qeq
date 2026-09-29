# Independent review: symmetric-permutation capacity estimate

13 September 2026. Read-only review of `partition_balance_v1/analyze.py`, its
plan, actual result and REVIEW.md, against the current initialized operator
source and measured memory. No VM, compilation, solver or active-run edits.

**Conclusion:** the structural result and raw-storage formula are sound. I found
no source-level requirement that would inherently consume the modeled 4.4-4.7 kB
again when rebuilding with a smaller uniform coefficient capacity. This is a
plausible way to obtain materially more solver space. Repacking, numerical
reference regeneration and a new compiled memory proof remain necessary.

## What is verified by the producer

The convention is `p[new]=old`, with `H_new=H_old[p,:][:,p]`. The same permutation
is applied to both axes. The inverse is formed by `inverse[p]=arange(N)` and
recovers the original CSR offsets, columns and coefficient bits exactly. A
second comparison recovers original coordinate keys using `p[new_row]` and
`p[new_col]`, sorts those keys and compares every coefficient bit. This verifies
relabeling of all 1,259,670 entries; it does not independently establish SPD or
any new physical property of the source matrix.

The count formulas assign a nonzero at (r,c) to block
`(r//120,c//75)`. Occupied-column and occupied-row counts use independent axes;
every block is also checked by sparse slicing. The identity counts agree with
the initialized input's observed limits 2165/75/120 and my separate all-ELF
capacity census. The source matrix/manifest hashes exactly match
`input-v1/manifest.json:source_inputs`, so this is the same represented matrix
as the current initialized build, not a different frame with similar counts.

The numerical values below are internally consistent:

| Case | Z | C / R | Raw stationary bytes per PE | Raw saving per PE |
|---|---:|---|---:|---:|
| Identity | 2,165 | 75 / 120 | 13,686 | 0 |
| Seed 0 | 1,380 | 75 / 120 | 8,976 | 4,710 |
| Seed 1 | 1,428 | 75 / 120 | 9,264 | 4,422 |
| Seed 2 | 1,420 | 75 / 120 | 9,216 | 4,470 |

`6Z+6C+2R+6` counts values (4Z), compressed row indices (2Z), three column
metadata arrays (6C), one row-map array (2R), and three u16 counts (6). The nine
actual original ELF object sizes sum to 13,686 B. Although the producer's memory
anchor is compile-v3, independent inspection of the newer initialized build
also measured maximum static end48,320 and maximum text27,256. Thus its numerical
anchor is consistent with the current build. There is no claimed compiled
saving from either version.

The 4-byte-alignment nuance is small but concrete: old `mat_rows_buf[2165]u16`
has2 B of padding under that alignment, while all three proposed Z values are
even. A same-layout aligned-array calculation therefore differs by2 B from the
raw formula. Subsequent section alignment can differ too. Report43,610 etc. as
raw-byte models, never exact future linked addresses.

## Actionable rebuild constraints

1. **Repack the matrix, do not shuffle old tile payloads.** Reconstruct sorted
   local CSC columns, compressed row maps, column starts/lengths and counts from
   the permuted CSR. Every active coefficient/index must reconstruct the new
   global matrix exactly. Its coefficient count stays1,259,670; the padding and
   metadata change. Preserve the saved permutation itself by hash rather than
   relying on regeneration from a seed with an unspecified library version.

2. **Lower uniform Z only.** In `hypersparse_spmv/pe.csl`, `max_local_nnz` occurs
   as its parameter and the two coefficient-array pointer extents. Product loops
   consume validated active prefixes. Keep C=75, R=120, three row-owned words,
   25-way gathering, 241/121-word packets and the existing rectangular ownership
   schedule. No extra transpose route, buffer or new communication dimension is
   needed merely because the atoms have new indices. Update the kernel's literal
   Z==2165 assertion and layout/compiler parameter consistently in fresh source.

3. **Keep uniform exported extents.** A uniform1380-word values/index capacity
   avoids the heterogeneous-array issue identified in tile-padding review.
   Actual RPC metadata exposes pointer types rather than fixed array lengths.
   Existing16-word prefix transfers remain inside every candidate allocation.
   New input/driver metadata must nevertheless use1380, and uniform2165-word
   transfers must never reach the shortened buffers.

4. **Replace frozen gate constants in new versions.** Existing storage-v2 and
   input validators require Z2165, the old input SHA and4,678,000 initialized
   logical words. They cannot qualify this candidate. For seed0, the nine uniform
   arrays contain3,108,000 words and8,976,000 bytes across1,000 PEs. Rebind actual
   source/array/ELF identities and inspect every emitted extent, initialized
   byte, object range and complete low-memory image. Preserve all old proofs.

5. **Permute vectors and audit order explicitly.** Use `chi_new=chi_old[p]` and
   the same convention for B/w and any comparable input vector. To restore a
   returned charge, assign `q_old[p]=q_new`. A probe regenerated from the new
   index formula is a different test vector; either permute the existing probe
   or specify that distinct choice before running. Recompute canonical Kahan
   expectations in increasing *new* column order. Allreduce groups and scalar
   FP32 association also change under relabeling, so old native trajectories or
   first-accept counts cannot be expected. The original represented-system
   reference remains usable by inverse-permuting outputs for independent audit.

6. **Do not turn a single-frame capacity into a multi-frame promise.** Z1380 is
   a measured maximum for this exact seed/frame. Another frame can exceed it.
   A later sequence must freeze one permutation and determine its capacity over
   all intended frames, or explicitly rebuild/reallocate with those costs paid.

## What could offset the benefit

Local occupied rows rise from115.355 on average to essentially120, and occupied
columns from74.44 to75. Those arrays and directional buffers are already sized
to120/75, so this increase does not require more backing storage in this source.
It can increase ordinary row/value forwarding and reduce locality. Vertical
vector movement and the canonical Kahan packet dimensions remain fixed by the
grid; a smaller Z does not imply fewer network cycles or a faster solver.

Changing capacity immediates, initialized values or compiler lowering can alter
machine code/section alignment. There is no evident new source loop unrolled
over Z and no new array required by this particular rebuild, making a large
systematic cancellation of the raw saving less likely than in a redesign that
adds buffers. This is a source inference; only the next ELF inventory settles it.

Unlike tile-specific padding removal, lowering the **uniform maximum** removes
bytes on the previously limiting PE too. That is why the predicted headroom is
5,254-5,542 B rather than approximately1,040 B. It may accommodate the proposed
552 B named resident additions and some solver code, but code/math imports and
dynamic safety have not yet been measured in that integrated binary.

This is an appropriate standard partitioning baseline and a stronger immediate
memory-fit candidate than padding trimming alone. Random permutation is not a
novel algorithm. A successful rebuild would establish a useful memory result;
an accuracy-matched solve and timing comparison would be separate milestones.
