# Shared short-vector reductions, final isolated-boundary probe

The scalar-leaf trial saved1900--1952 additional raw bytes and failed the fixed
2048-byte continuation threshold. Its add/mul annotations are not retained.
This trial starts from the measured inspect-only candidate and outlines
pilot_sum and pilot_dot. Removing exactly three noinline prefixes restores
the original paired kernel and math fragment. No other source change.

Source evidence: sum has10 textual call sites and dot5; both were absent as
standalone symbols in inspect-only and the scalar trial. Original dot640B is
not a valid savings prediction because older inspection code was inlined.
No byte-saving or linked-fit prediction is made.

Both helpers operate on the same three entries in the same order; multiplication
and addition remain separate and checked. Pointer inputs are read-only and can
alias each other. They do not alias arithmetic scratch. Arithmetic leaves load
their used DSRs and execute synchronously. There are no new collectives or
asynchronous launches. Existing callback-completion and error-lane boundaries
remain unchanged. Pointer/temporary preservation and extra call-depth/stack
costs need compiled qualification; source identity does not prove them.

Decision fixed before compilation: all selected full-kernel images must link
and pass the unchanged48128-byte endpoint gate before full-grid preparation
is promoted. If link fails, require at least2048 fewer raw allocated bytes on
EVERY selected owner against inspect-only, with no unexplained allocation
change, to retain this vector-helper hypothesis. Also compare with the scalar
trial so an inferior alternative is not hidden. Raw sums are not endpoints.
If this final isolated-boundary probe misses that threshold, stop such probes
and examine structural duplication in barrier_done. Do not change thresholds
or silently accumulate flags after seeing results.

One compiler with240-second limit, one SSH, fresh namespace
/home/ubuntu/qeq-resident-pcg-vector-outline-20260915-compile-v1. No retries,
cleanup or runtime. Four selected full kernels at owners0/41/519/999 and996
stubs; this selected grid MUST NEVER EXECUTE. All earlier evidence preserved.
Session deadline remains13:15UTC on15September2026.
