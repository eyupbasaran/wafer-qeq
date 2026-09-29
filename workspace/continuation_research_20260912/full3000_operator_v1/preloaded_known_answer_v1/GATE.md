# Prospective compiled-initializer known-answer test

This is a separate experiment and gate. It does not replace or retroactively pass
the full-dump runtime-v1 or host-upload known-answer-v2 gate. The arithmetic,
frozen frame997 represented matrix, source vectors, four-call sequence, and
existing numerical oracle are unchanged.

## Changed input delivery

The nine matrix arrays are initialized in the compiled compute-PE ELF images.
The driver issues zero matrix H2D calls and rejects matrix-upload requests.
The existing host-upload driver and its source images remain preserved.

Before a native launch, an independent local audit must establish:

1. Every changed kernel/source line is an initializer declaration/import needed
   for loading the frozen matrix. The arithmetic, communication, task, buffer
   extent, ownership and control logic are unchanged.
2. Every element of all nine initialized arrays on all 1,000 compute PEs matches
   the exact frozen input-v1 archive. This includes padding and the three count
   symbols. The audit compares symbol-addressed payloads in the actual compiled
   ELF files, not just generated CSL text.
3. Initialized-symbol ranges and all allocated sections pass the static-memory
   gate. Initializers must not increase array extents or conceal overlapping
   storage. Runtime stack safety remains a separate limitation.
4. The exact new compiled-file inventory, source-patch audit and ELF-initializer
   audit are bound into the launch intent. These are new images, not compile-v3
   images. The original compile-v3 receipt authenticates only the arithmetic
   source ancestor.

The source and ELF audit must be completed before launch and retained locally.
Independent numerical reference outputs remain off the VM. The actual 2-PE
static-initializer smoke receipt is
`d765aa1c066efbd2b5fa6d79ff9e3a74130187e63a06e9eb6bd2cd3f410b5ecd`;
it supports basic mechanism feasibility, not full3000 numerical correctness.

## Runtime checks

Read the first min(16, extent) elements of each matrix symbol on each PE, both
initially and finally, for 198,000 logical readback elements in total. These
prefixes are sanity checks; they do not establish full device-matrix persistence.

Run ordinary(chi), Kahan(probe), Kahan(chi), ordinary(probe), once each in one
simulator session. Retain every all-PE row-owned input, redistributed input,
applicable gathered column, protocol receipt, clock and output alias in the
unchanged 21-symbol snapshots. The host must never upload native-layout input
vectors or numerical reference outputs.

The unchanged independent oracle requires exact canonical Kahan output bits
for all 3,000 rows on both vectors and the exact ordinary bound
`abs(output - exact_dot) <= 117/(2^24-117) * exact_sum_abs_products`.
The existing input/product normal-arithmetic and strict overflow certificates
remain mandatory. No numerical tolerance is changed after output inspection.

Require all four calls, prefix checks, source/input file persistence, original
new-image persistence, generated auxiliary inventory, and process termination.
A failing or incomplete prefix does not qualify the operation.

## Claim boundary

A passing experiment establishes full-length output correctness for these two
fixed vectors across these four calls, using compiler-initialized matrix data.
It does not prove correctness for arbitrary vectors/frames, a complete device
matrix after the calls, a full QEq endpoint, a speedup or physical-chip timing.
Two fixed vectors cannot uniquely identify the matrix.

The READY-to-DONE clock interval has the same instrumented wrapper scope as the
earlier gate. Host upload removal and simulator wall-time reduction are test
execution changes, not a device-algorithm performance improvement. Any eventual
application requiring matrix updates must account for update/delivery cost.
