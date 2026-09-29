# Prospective lower-transfer known-answer qualification

This is a separate proposed qualification scope. It does not replace, relax or
retroactively pass runtime-v1 or NUMERICAL_GATE.md. No native H output was seen
when this proposal was written. A changed driver and a new recorded operation
are required before using it.

## Question and permitted claim

Do the existing full3000 compiled images produce correct full-length outputs
for two fixed vectors across the four specified mixed-mode invocations?

A successful result would support exactly that tested-output claim. It would
not prove complete device-matrix persistence, correctness for arbitrary vectors
or frames, a full QEq endpoint, a speedup or physical-chip performance. Two
vectors cannot uniquely identify a matrix with 1,259,670 coefficients. Errors
whose effect cancels on both vectors can remain invisible.

## Retained evidence

- Authenticate the same exact source, compile-v3 images, packed input and frozen
  frame997 CSR. Keep independent references off the VM.
- Upload the complete matrix once. Verify every input-pack coordinate and value
  locally against frozen CSR as already done.
- Use ordinary(chi), Kahan(probe), Kahan(chi), ordinary(probe), without changing
  either vector after results are observed.
- Retain all-PE row-owned and redistributed vector readbacks, applicable gathered
  column readbacks, complete protocol/control receipts and both output aliases.
- Require exact canonical Kahan bit equality on all 3,000 rows for both vectors;
  retain the exact ordinary gamma117 rule and all existing arithmetic assumptions.
- Preserve complete raw outputs, source/input file identities, original ELF
  identities, generated auxiliary inventory and confirmed process termination.
- Interpret instrumented clocks only after all four numerical/protocol calls
  pass, with the same wrapper-only timing scope.

## Transfer change

Replace the initial and final complete device-matrix dumps with a prospectively
fixed small prefix echo, repeated at both ends: first min(16, extent) elements
per PE of each of the nine uploaded matrix symbols. This includes all three
one-element count symbols. Check exact active value bits and the low 16 bits of
16-bit SDK readbacks. Never describe this sampled echo as a full matrix check.

The nine full echo extents sum to 4,678 elements/PE. The proposed sampled extents
sum to 99 elements/PE, or 99,000 across the rectangle. Both initial and final
checks together request 198,000 elements instead of 9,356,000. These are logical
host-array elements, not a measured fabric byte count or runtime saving.

The sample is deliberately simple and biased toward each array's prefix. Its
role is upload/persistence sanity checking; the full-length numerical outputs
provide the main operator check. No kernel/SDK modification is justified solely
to make sampling more elaborate at this stage.

## Practical limitation

The complete matrix upload still costs 4,678,000 logical elements. Immediate
H2D API returns do not prove completion on all PEs. The first blocking D2H may
wait for queued uploads as well as its own readback. Reducing echo volume does
not guarantee completion within the earlier 1,200-second whole-session budget.
Use the separately prepared tiny I/O diagnostic and preserved v1 terminal logs
to choose a defensible new bound. Never extend a frozen attempt in place.

Independent methodological review judged this a reasonable known-answer test
with a narrower claim than complete matrix-persistence qualification. The older
full-dump attempt remains separately recorded regardless of its outcome.
