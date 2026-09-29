# Prospective seed0 ordinary-chi known-answer gate

This separate gate permits one simulator session and one `start` call, epoch1,
mode0, on the exact compiled-in seed0 matrix. It permits no Kahan call, matrix
upload, solver or physical hardware run. Its input archive is
`9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1`,
permutation `0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182`.
Global dimensions3000, grid40x25, capacities1380/75/120 are fixed.

Before launch, authenticate the successful compiler-only receipt, all1000 ELFs,
all3,108,000 initialized matrix words against the independent candidate source
and original-coordinate proof, complete memory inventory, original numerical
oracle and both input-vector permutation identities. Preserve source arithmetic
and communication; only the capacity assertion and initializers differ.

The driver reads initial/final firstmin(16,extent) prefixes of all nine matrix
symbols, performs the same five control/input poison uploads and prelaunch
readbacks, and retains every one of the21 complete snapshot symbols. All row and
native inputs, physical callback counts, epochs, mode, control receipts, ordered
root clocks and both output aliases must pass the independent protocol replay.
No protocol-only status implies numerical acceptance.

Numerical acceptance uses all3000 candidate output rows. Bind
`candidate_vectors == original_oracle.source_vector_bits[new_to_old]`, verify
the exact bijection/inverse, then call the unchanged original numerical oracle
with `old_order_bits = candidate_bits[old_to_new]`, mode0 and labelchi. Require
zero failed entries under the exact original rule:

`abs(output - exact_dot) <= 117/(2^24-117) * exact_sum_abs_products`.

Exact original-coordinate coefficient bits and vector bits imply identical
permuted exact dots/absolute sums. The unchanged source and75-column/40-PE row
geometry retain the1+75+1+40 per-term rounding-depth bound. Original dyadic
quantum and strict overflow checks therefore carry over. Do not change the
tolerance, use rounded FP64 in its place, or assert old Kahan bitwise equivalence.

Complete return custody, known successful simulator termination and original
compiled-file persistence remain required. Prefix checks do not establish
complete device-matrix persistence. One accepted vector does not establish
arbitrary-input, repeated-call, fullsolver or QEq endpoint correctness.

After numerical PASS, report the matched READY-to-DONE instrumented wrapper
cycles and compare with the authenticated identity ordinary baseline276,282
cycles. This interval includes preparation, redistribution, barriers and native
work; it excludes host transfers, compilation, PRECHECK and final DONE broadcast.
One result is exploratory; it gives neither variability nor pure-kernel,
fullsolver or physical-chip speedup. Seed0 selection followed disclosed
structural counts; it was first-listed and also structurally best of3 seeds.
