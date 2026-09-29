# Secondary SDK block-storage capacity diagnostic

Compare the current geometric row/column permutation with the retained seed-0
permutation for the exact frozen 3,000-by-3,000 H32 matrix. Both orderings use
the existing SDK 40-by-25 block grid: 120 matrix rows and 75 matrix columns per
block. Preserve every coefficient bit. This diagnostic performs no SpMV,
solver, compiler, runtime or VM operation.

For all 1,000 blocks, count nonzeros Z, occupied matrix columns C and occupied
matrix rows R. Record maxima and the complete per-block counts. For uniform
SDK array capacities, use max Z, max C and max R across all blocks and compute
the nine matrix-array bytes per PE as:

`6 Z + 6 C + 2 R + 6`.

The terms represent FP32 values plus 16-bit compressed-row indices, three
16-bit column arrays, a 16-bit occupied-row array, and three 16-bit counters.
Use exact necessary capacities, without compiler padding or capacity rounding.
Distinguish these minima from the retained SDK capacities 1380/75/120.

Authenticate the H32 archive, both permutation archives, and the SDK bridge
coordinate oracle. Verify each permutation and its inverse, their agreement
with the independent coordinate oracle, total counts, coefficient inventory,
and block-array accounting. Test the counting code on small independently
enumerated matrices and against an alternate counting method.

The previously measured seed-0 compiled memory is contextual reference only.
Do not add a matrix-byte difference to that measurement and claim compiled fit:
code, scratch, alignment, stack and generated scheduling may change. Even if
the matrix arrays alone exceed a hardware or reserved memory budget, state only
that lower-bound obstruction for this uniform-storage mapping.

This is a secondary one-matrix capacity diagnostic. It does not establish a
performance mechanism, a speedup, a novel partitioning method, or a general
claim. It does not recommend or authorize a recompile.
