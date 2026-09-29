# Native SDK-derived full-water input qualification

Status: **PASS_OFFLINE_NATIVE_INPUT_QUALIFICATION**. No SDK operation, compiler, simulator or remote connection was used.

The binary fixture is `evidence-v1/arrays.npz` (5,807,453 bytes), SHA-256 `165f7744a9caa7070a1bd985b3c4cb632e06d5de36c2d1b44646ddae8bc4a0f0`. Its manifest SHA-256 is `4df33cf91273f4834964098411fffcdfcd415b27d2e0f059542274308c0d70f7`. These are the selected immutable inputs for later independent review; no replacement of the earlier source inventory was made.

The unchanged authenticated official preprocessing generated the native 40-by-25 buffers. Independent decoding recovered all 1,259,866 coordinates and FP32 coefficient bit patterns exactly. CSR/CSC conversion, zero padding, metadata counts, native vector ownership and COL_MAJOR wire round trips passed. All previously preserved sources and input hashes remained unchanged.

The native matrix block maxima remain 2,213 entries, 75 columns and 120 rows. Every block is nonempty. The two native input vectors contain the exact same `s,t` bits as the custom full-water fixture; matrix ownership differs between implementations.

For all 6,000 row/RHS outputs, the fixture stores exact integer numerators for the signed sum and absolute product sum, plus their common dyadic exponent. The minimum common product exponent is -82. This checks granularity of all products and possible partial sums, including cancellation, rather than their individual magnitudes. The prospective overflow certificate passed. An independent conventional sparse FP64 product satisfied its own arithmetic bound for all 6,000 entries.

The authoritative future acceptance rule is the **exact** inequality `|captured_FP32 - exact_sum| <= gamma117 * exact_absolute_sum`, with `gamma117=117/16777099`. Outward FP64 reference/bound arrays support reporting; they do not replace the exact dyadic acceptance test. Differing legal accumulation orders need not reproduce custom-kernel bits. These numerical results remain conditional on the reviewed source consuming every entry exactly once and the stated normal FP32 arithmetic model.

Twenty focused host tests passed, including coefficient-bit changes, corrupt column offsets, missing entries, duplicate row maps, invalid row indices, nonzero padding, preserved negative-zero entries, incorrect native ownership, wrong wire order, invalid geometry, exact references, cancellation and underflow/overflow rejection. Test evidence is `tests-v1/result.json`, SHA-256 `f7bee0244d90104d5637e156d588fc8889967497781382a3dcf4f15a6bdf3229`.

Construction ran in one offline subprocess with a hard 600-second cap. Preprocessing plus full independent matrix decoding took 18.43 host seconds; exact sparse-oracle construction took 1.62 seconds; total construction took 20.56 seconds. These are host preparation durations, not device performance.

Pending gates: independent bundle review, root-approved compiler/runtime configuration, complete compiled resource and placement review, then native simulator correctness with the separately proposed `s,t,s,t` sequence. Timing, solver-resident redistribution and a matched-work comparison remain later tasks. This input qualification establishes no stock equivalence, speedup, full QEq solve, chemical accuracy or publication-level novelty.
