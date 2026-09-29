# Prospective SDK two-H input and numerical qualification

Local-only preparation. The operation sequence remains q55 then q48 for the
frozen 3000-row frame997 H32. The retained seed0 SDK 40-by-25 matrix packing is
unchanged; geometry, permutation and arithmetic differ from the row-owned arm.
This is an established-algorithm comparison, not an isolated communication
ablation. Both implementations must satisfy the same exact gamma117 operator
quality rule. Retain the row-owned arm's stricter bitwise Neumaier test as well.

The runtime input file contains only input_bits u32[25,40,6] (epoch-major owned
triples) and run_config u32[25,40,2]={1,0}. All exact references stay LOCAL ONLY.
Raw checkpoint words are mapped by integer gathers, verified against the source
checkpoint, then signed zeros are canonicalized consistently with the current
row-owned transport. Preserve raw words in the local reference archive.

The oracle is recomputed for these actual vectors. It must independently verify
all 6000 exact sums and absolute-product sums; input/product grids must be at
least 2^-126, and strict error-enlarged absolute sums below max finite FP32.
Acceptance uses exact rational arithmetic, never rounded FP64 bounds. No
tolerance adjustment is allowed after native results are observed.

Input ownership is row 3*(40*y+x)+lane. The SDK wrapper charges its existing
row-to-column transpose, internally invokes two ordinary epochs, and retains
output_history_bits u32[25,40,6]. Output words are converted to original order
with seed0 old_to_new before numerical checks. A continuous cold-root interval,
new compiled initializer/resource admission, complete protocol and custody
evidence, and fresh native audit remain required. This preparation alone is
neither a simulator run nor a performance/full-solver result.
