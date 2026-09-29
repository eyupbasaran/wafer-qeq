# Seed 0 compile-only permutation candidate

Seed 0 is selected explicitly as the first of the three previously declared and
reported seeds. It also had the lowest observed maximum block NNZ. This is an
exploratory choice informed by structural counts, not an unbiased runtime tuning
experiment. Identity and seeds 1 and 2 remain preserved in partition_balance_v1.

The physical input is the same frozen H32 matrix from R1 frame 997. The candidate
uses `p[new] = old`, `H_new = H_old[p, :][:, p]`, and the same permutation for
both chi and the original-label probe. All coefficient bits, original coordinates
and padding are independently checked after native nine-array packing.

The grid remains 40 by 25, with 120-row and 75-column blocks. The uniform NNZ
capacity changes from 2165 to 1380; occupied-column and row capacities remain
75 and 120. All arithmetic and communication source text is preserved. The only
non-initializer source edit is the exact kernel compile-time capacity assertion
2165 to 1380. Reversing that one edit restores the preloaded baseline kernel.

Generated files are a compiler-only candidate. No compiler, simulator, native
operator output, matrix-vector product, solver, speed measurement or VM is run
by this local preparation. Future compiled storage and total SRAM checks must
use the candidate's exact new manifest and capacities. Prior source/evidence
families and numerical tolerances are unchanged.

The copied source/source-manifest.json is preserved historical ancestor metadata;
initializer-manifest.json is the authoritative inventory for this candidate.

## Local preparation completed

The single bounded generation passed in 44.073 s wall time and 41.938 s CPU
time with 120-second limits. Six unit tests passed. Native decoding recovered
all 1,259,670 original coordinate/coefficient-bit triples; all inactive padding
was zero. Textual readback verified all 3,108,000 generated initializer words,
including padding, for 8,976,000 matrix bytes across 1,000 PE payloads.

- `input-v1/arrays.npz`: 5,508,605 bytes; SHA-256
  `9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1`.
- `input-v1/manifest.json`: SHA-256
  `475be8aa81bbc6df7f87d79b77a9db906c512492a210745d49a1e8ad50be8424`.
- `initializer-manifest.json`: SHA-256
  `fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d`.
- `permutation.npz`: SHA-256
  `0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182`;
  keys `new_to_old` and `old_to_new`, both int64[3000].
- `source/`: 1,009 files totaling 60,519,199 bytes, fully inventoried in the
  initializer manifest.
- `generation-v1/` and `tests-v1/`: bounded local process evidence.

The input archive contains the original nine `input_*` matrix-array names plus
`global_rhs_bits` (uint32[3000,2]). No expected numerical output is included.
The initializer schema is `full3000-public-csl-permuted-matrix-v1`; its status is
`PASS_GENERATED_EXACT_PERMUTED_STATIC_MATRIX_SOURCES_ONLY`. This status describes
source preparation only. No compiled-memory saving has yet been established by
this candidate preparation.
