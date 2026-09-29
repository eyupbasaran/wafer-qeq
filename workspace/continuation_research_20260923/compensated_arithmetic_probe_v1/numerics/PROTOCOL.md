# Frozen scalar arithmetic conformance probe

This is a one-PE compiler/runtime arithmetic check, not an SpMV, QEq solver,
performance, or physical-hardware qualification. Two identical calls in one
session check accumulator/output reset. Inputs and all local expected outputs
are frozen before remote execution. Reference outputs remain local.

There are eight cases with capacity 32 terms: positive cancellation, negative
cancellation, changed operand dominance, multiplication/fusion-sensitive terms,
signed zeros, an empty reset case, and two fixed real q55 row/block sequences.
The real samples are permuted row 0/block 0 and row 1499/block 20 of the same
40-column-block represented H32 matrix. Their increasing-column terms are used
unchanged with the saved FP32 q55. Blocks contain 75 columns.

For every active term, independently round a*b to binary32 and update naive,
standard Kahan, and Neumaier accumulators. Kahan uses x-c, t=s+(x-c),
c=(t-s)-(x-c), s=t and returns s. Neumaier uses t=s+x and adds (s-t)+x to c
when abs(s)>=abs(x), otherwise (x-t)+s; it returns rounded s+c. Each primitive
is separately rounded to nearest with ties to even. All intermediates must be
finite normal binary32 values or signed zero.

Trace fields are product, naive sum, Kahan sum, Kahan correction, Neumaier sum,
Neumaier correction, and the pre-update Neumaier branch (1 for >=, 0 for <).
Final fields are naive sum, Kahan sum, Kahan correction, Neumaier sum,
Neumaier correction, and Neumaier final sum+correction. Inactive trace terms
retain sentinel 0x7fc0c0de. Empty-case final values are positive zero.

The reference evaluates every primitive using exact rational arithmetic and
explicit binary32 round-to-nearest-even, including zero signs. A separate
NumPy FP32 implementation must agree on all reference trace/final words before
the fixture is accepted. No native output is used to choose expected bits.

The runtime input NPZ contains only input_a_bits uint32[8,32], input_b_bits
uint32[8,32], and input_lengths uint32[8], all case-major. Padding inputs are
positive zero. The local reference NPZ contains trace_bits uint32[8,32,7] and
final_bits uint32[8,6]. The returned capture contains both calls: trace_bits
uint32[2,8,32,7], final_bits uint32[2,8,6], status uint32[2,8], and exact input
echoes input_a_bits/input_b_bits uint32[2,8,32], input_lengths uint32[2,8].
Status is [launch count, completed cases, completed terms, error flags,
trace reset words, final reset words, version=1, reserved=0].

Accept only exact equality of every trace, final, input-echo, and status word,
with launch counts 1 and 2. Transport custody and SDK completion must be
independently authenticated by the caller. This numerical checker cannot prove
native execution from a supplied NPZ alone. Any failure remains a failure;
no tolerance, expected value, or algorithm is changed after observing output.
