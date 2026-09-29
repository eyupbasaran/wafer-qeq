# Typed FP32 view of unchanged sparse vector storage

Prospective source-only follow-up. Do not launch before the current prevalidated
dense/sparse pair is terminal, independently accepted and actually acknowledged.
Promote only if its phase evidence retains a relevant row penalty and a complete
bounded compile/runtime operation still fits the 19:00 UTC deadline.

The accepted old checked pair has an exploratory, exact per-owner relation:
dense row cycles = 154 * nonzero terms + 337, sparse = 171 * terms + 337,
for both observed inputs on all1,000 owners. This is empirical, not a causal
proof or general instruction model. The sparse accessor reads an integer array
element and then bitcasts the loaded value; dense loads a float array element.
That different load representation is a candidate mechanism for the fixed
17-cycle/term difference. The changed placement and compiler lowering are
alternative mechanisms, and the ongoing new-policy pair may change the pattern.

Test exactly one source function change in the admitted prevalidated sparse arm:
construct a runtime f32 pointer view of the same compact_bits storage, then load
through that view. Keep compact_bits declared u32; do not change storage, packets,
copy routines, exported symbols, matrix, vector values, checks, counters,
Neumaier operations, phase clocks or immutable-plan trust boundary.

Official CSL documentation defines @ptrcast as preserving the address while
changing the pointer type, and requires runtime rather than comptime evaluation:
https://sdk.cerebras.ai/csl/language/builtins#ptrcast
The function-local cast satisfies that source constraint. This does not prove
compiler output, native numerical equivalence or a cycle reduction.

Required qualification: exact reversible one-function source diff; complete
unchanged source/initializer inventory; local view/index tests; independent
review; fresh compile/all1,000-image memory and initializer admission; same two
changing inputs and exact output/status oracle; actual closed runtime evidence
and ACK. Compare against the already admitted new-policy dense AND sparse arms.
A positive result would repair implementation overhead, not establish a new
sparse algorithm or publication-ready full QEq solver.
