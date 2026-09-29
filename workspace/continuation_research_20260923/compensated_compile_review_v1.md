# Compensated operator: independent precompile review

Reviewed 23 September 2026. No compiler, SDK, remote operation or new numerical
experiment was run for this review.

## Assessment

The candidate is a plausible next native experiment. It retains the tested
40-by-25 distribution and communication protocol, adds ordinary scalar
Neumaier arithmetic, and avoids the definite DSR-lifetime problem that would
arise from calling the serial-Hq arithmetic helpers during active trains.
There is no identified source-level blocker.

This is not a fit prediction. The retained baseline's maximum static end is
43,616 bytes. The new correction arrays add 972 declared bytes per PE, leaving
3,540 bytes for other growth before the unchanged 48,128-byte static limit.
Inlining, register spills, stack use and retained or eliminated serial-path
storage remain compiler-dependent. Removing runtime mode selection may save
code, but those savings must not be counted before inspecting the new ELF files.

The one-PE arithmetic test verifies its own observed binary32 intermediates.
The operator's pointer-based helper and uninstrumented call sites create a new
compiler context. Native numerical validation remains essential.

## Existing gates fit this candidate

Use the exact `permutation-compile-v1/retrieved/elf_initializers.py` with the
preserved `partition_candidate_v1/initializer-manifest.json`. Its proof checks
the nine matrix arrays and complete payload coverage for all 1,000 owners. It
does not require the old kernel/native source hashes. Authenticate the new
source tree separately through the new candidate manifest.

The generic ELF memory inspector checks the 48-KiB boundary. The compile
operation must additionally require a maximum static end of 48,128 bytes to
retain the 1,024-byte reserve. This is static-layout evidence, not a proof of
dynamic stack safety or actual runtime placement. Coordinate decoding remains
descriptive; do not promote it to authoritative placement evidence.

Candidate manifest reviewed:
`e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7`.
Only `kernel.csl` and `hypersparse_spmv/pe.csl` differ from the authenticated
parent; all 1,000 matrix modules and 1,007 total files are unchanged.

## Decisive next observations

1. Complete the bounded compile and report its actual worst-owner static end,
   reserve and exact initializer result. A compiler error or memory failure
   should determine the next edit; do not assume a longer timeout solves it.
2. If compilation passes, apply the frozen native q55 screen to the new binary.
   Require raw protocol/custody checks and the existing product-error budget;
   report projected and unprojected error plus the host residual proxy. The
   host model's q55 proxy is close enough to the online threshold that actual
   native association matters.
3. A passing q55 product justifies repeated-call/reset and solver integration
   work. It cannot demonstrate protection against false stopping: that saved
   CPU charge already passes its independent endpoint checks. Boundary inputs
   such as q48/q54 and an actual device checkpoint/restart path remain useful.
4. Judge solver progress by an independently accepted endpoint and controlled
   time-to-solution. The present one-call candidate intentionally rejects later
   epochs and contains no solver. A single wrapper interval cannot isolate
   compensation overhead from mode specialization or establish a speedup.

The compensated q55 screen derivation preserves numerical function bodies,
thresholds and input bits. Its unchanged custody auditor expects the established
`parallel-checkpoint55-screen-v1` package schema and
`PASS_PARALLEL_CHECKPOINT_READBACK_ONLY` operation label; runtime packaging must
retain those labels unless a separate explicit compatibility edit is made.
