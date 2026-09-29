# Outline the auxiliary H launcher: source-only capacity falsifier

This prospective plan is fixed before preview generation. The parent is the
uncentered ABI8 candidate `193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946`.
It is independent of the centered-RHS preview. The entire source change is
`fn aux_launch_h` to `noinline fn aux_launch_h`, once.

## Hypothesis and decision rule

The launcher is called from ordinary PCG continuation, charge checking and
refinement. Its body calls `start_operator`, which performs per-H resets,
input/CSR validation and PRECHECK setup. Outlining may avoid replicated code.
The compiler may already share or specialize that work, so a reduction is not
assumed. The parent compile report has 35 compute ELFs, 49 total images and a
maximum low-memory end of 44,320 bytes. One compute `.text` is 38,388 bytes;
these are distinct quantities and the last number is not asserted to be a
maximum across all compute images.

For a later matched compile, retain the same SDK/options/matrix/geometry and
compare the maximum `.text` bytes across exactly the 35 authenticated compute
PE images (exclude support images) against the same maximum in the parent.
The prospective promotion threshold is at least 25% reduction in that maximum.
Record every matched PE's text size and total low-memory end as well. All images
must still satisfy the existing 48,128-byte reserve gate. No runtime speedup,
greater usable matrix capacity, or scientific validity follows from text size
alone. A smaller reduction fails this specific promotion target; preserve it.

## Lifetime review

The function receives two scalar arguments. It copies role/mask-derived state
and owned vector values into global state/buffers before invoking the operator.
The queued reduction references global `collective`, not a local array or an
argument address. No pointer to a local frame escapes. Callback/task identities
and scheduling sites remain unchanged. Existing `noinline aux_reduce` and
`noinline aux_finish` already enter this collective family with global state.
This is a source-level lifetime argument, not a compiler or re-entry proof.

## Bounded scope

Authenticate the complete parent source and four carried files; prove exact
inverse restoration; verify the same three call sites and unchanged parameter,
body, exports, clock, arithmetic, callback and state declarations. Generate
only a local kernel/layout/diff/manifest review preview after tiny source tests.
No matrix evaluation, new host solve, candidate freeze, operational controls,
compiler invocation, SSH or native execution is authorized by this preview.
Outlining is a conventional compiler optimization, not a novel solver method.
