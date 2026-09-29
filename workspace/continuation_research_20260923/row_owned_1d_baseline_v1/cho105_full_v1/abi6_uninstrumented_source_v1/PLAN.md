# Matched-instrumentation ABI6 baseline preview

The accepted ABI6 CHO105 full solver emits QFP simprint progress; paired ABI8
does not. Their existing resident cycle values therefore have an instrumentation
confound. We do not assume simprint costs zero or subtract an estimated cost.

This separate source preview removes the one simprint helper/import block and
exactly twelve call sites from the exact accepted ABI6 source. No other source,
arithmetic statement, numerical state, callback, guard, input, cap, reduction,
timestamp, clock-enable call, layout, matrix or export changes. The removal map
reconstructs the exact parent bytes. All 39 parent source hashes are checked.

This is not a compile, native solve, timing improvement or complete candidate.
Before any timing comparison, a separately compiled/run uninstrumented ABI6
must pass the same original-problem endpoint gates and complete native custody.
Record its counts and outputs rather than assuming unchanged native behavior:
removing prints can affect compiler layout/lowering. Compare the same resident
clock boundaries; host readback differences are outside that interval. Existing
matched ABI5-versus-ABI6 results retain their original scope.
