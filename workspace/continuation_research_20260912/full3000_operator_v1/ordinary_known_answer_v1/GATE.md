# Prospective single ordinary-chi known-answer test

This is a separate one-call experiment. It does not replace or pass any earlier
full-dump, host-upload or four-call ordinary/Kahan experiment. No Kahan result is
produced or claimed by this test.

## Preserved compiler outcome and separate storage proof

Use only the compiled images in preserved receipt
`9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173`.
The compiler returned zero with confirmed termination. The containing operation
returned two and remains `FAIL_EXACT_INITIALIZERS`, with the captured error
`ValueError('All nine matrix object symbols required')`. It executed no simulator
or scientific entrypoint. Do not rewrite that outcome.

The separate `stored-symbol-prefix-v2` inspection accepts an exact bare matrix
symbol or the compiler spelling `$$csl_base_address$$<digits>$$<matrix symbol>`.
No approximate substring match is permitted. Duplicate aliases, wrong object
sizes, non-file-backed storage, overlapping arrays, wrong values or missing
tiles must fail. This is an offline inspection correction, not a compilation
or arithmetic change.

Before launch, independently reconstruct all tile array hashes and generated
sources from frozen input-v1; verify initializer-only changes against the
original compile-v3 source ancestor; and inspect all nine array payloads in all
1,000 existing compute ELFs. Require exactly 4,678,000 logical elements and
13,686,000 initialized bytes. Replay the complete static-memory gate. The
observed static endpoint is 48,320 bytes; that does not establish stack safety
or room for a complete solver.

## Single runtime call

The driver issues zero matrix H2D calls. Read the first min(16, extent) values
of each of the nine matrix symbols on every PE, initially and finally. These
198,000 logical readback elements are prefix sanity checks, not full device
matrix-persistence evidence.

Upload the frozen row-owned chi vector and configuration `[epoch=1, mode=0]`.
Launch `start` exactly once. Do not launch Kahan or upload native-layout vectors.
Retain every array in the unchanged 21-symbol all-PE snapshot, including input
redistribution, output aliases, protocol/control receipts and instrumented clocks.

All 3,000 output rows must satisfy the unchanged exact rational ordinary rule:

`abs(output - exact_dot) <= 117/(2^24-117) * exact_sum_abs_products`.

Use the existing independently generated oracle for represented frame997 H32
and chi32. Its input/product normal-arithmetic and strict overflow certificates
remain mandatory. Numerical reference outputs stay off the VM. No tolerance
changes are permitted after examining outputs.

Require complete raw retrieval, confirmed runtime process termination, exact
new-driver/input/source identities, original compiled-file persistence, and
generated auxiliary inventory. A timeout, protocol failure or partial output
does not qualify the operation.

## Permitted interpretation

A passing test establishes all-row numerical correctness for one ordinary
SpMV on this frozen matrix and chi vector. It provides a first full3000
ordinary-output baseline. It does not qualify Kahan, arbitrary vectors, repeated
calls, full device-matrix persistence, a complete QEq solution, a speedup or
physical-chip performance.

The READY-to-DONE interval retains the previous instrumented wrapper scope.
It includes preparation, redistribution, barriers and ordinary H work, and
excludes PRECHECK, host transfers, compilation and final DONE broadcast.
Compiler initialization avoids test uploads; it does not eliminate matrix
update costs from a future application.
