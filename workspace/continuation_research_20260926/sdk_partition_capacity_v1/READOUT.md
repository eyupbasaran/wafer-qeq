# The geometric ordering raises the SDK matrix-storage requirement

For the same frozen H32 matrix and the same 40-by-25 SDK block grid:

| Static quantity | Current geometric ordering | Retained seed-0 ordering |
| --- | ---: | ---: |
| Total coefficients | 1,259,670 | 1,259,670 |
| Nonempty blocks | 1,000 | 1,000 |
| Minimum block nonzeros | 1 | 1,142 |
| Maximum block nonzeros | 3,258 | 1,380 |
| Maximum occupied columns | 75 | 75 |
| Maximum occupied rows | 120 | 120 |
| Uniform nine-array bytes per PE | 20,244 | 8,976 |

Each block covers 120 matrix rows and 75 matrix columns. The nine-array formula
is `6 Z + 6 C + 2 R + 6`, using the global maxima for a uniform-capacity build.
The geometric ordering therefore needs **11,268 additional matrix-array bytes
per PE** under this specific storage design. Its matrix storage is about 2.26
times the seed-0 requirement. This is a capacity count, not measured allocation.

The historical seed-0 compiled operator had a maximum static end of 43,616 B,
leaving 5,536 B below 48 KiB. The additional raw matrix storage is larger than
that historical headroom. This makes memory pressure a credible concern for a
same-geometric-order SDK comparator. It does **not** prove that a new build
fails or predict its static end: code, scratch arrays, alignment and generated
scheduling can change. The geometric matrix arrays alone remain below both
48 KiB and the 48,128 B reserved static budget.

Consequently, a future comparison of the current geometric implementation with
the seed-0 SDK implementation changes partitioning and uniform storage pressure,
in addition to communication and arithmetic. A performance difference cannot
be attributed solely to communication from that comparison. This diagnostic
does not recommend a recompile or establish a partitioning novelty.

## Checks and evidence

Both permutations and inverses match the separately frozen SDK coordinate
oracle. Relabeling and then restoring original coordinates recovered all
1,259,670 coefficient bit patterns exactly for each ordering. All 1,000 seed-0
block counts also match the independently retained SDK packed-array counters.
The memory reference is hash-bound to its historical compile receipt.

Six small tests passed, including independent explicit set-based counts on
fixed and randomized examples, empty/full blocks, duplicate-coordinate and
inverse-mutation rejection, and the byte formula. The actual count operation
took 1.921 seconds within a 120-second local bound. No SpMV, solver, compiler,
simulator or remote operation was performed.

Complete block counts and source identities are retained in
`result-v1/block-counts.npz` and `result-v1/result.json`; captures are
`test-capture-v1` and `count-capture-v1`.
