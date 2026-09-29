# Centered auxiliary RHS: source-only review plan

This plan is fixed before generating the source preview. The parent is the exact
uncentered ABI8 candidate `193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946`;
its kernel is `dd9c659be896895f6d02ee65f3aa8e75946b069d27b515be6f32fc3c007d1d94`.
No parent file, pending compiler, runtime, or previous evidence is modified.

## Prospective transformation

1. Declare `aux_centered_chi` as three FP32 words per PE.
2. In phase 0, immediately after the existing first projection of `aux_g`, copy
   its three words into that cache. Perform the existing phase-1 reduction next.
3. Make the lane-0 `aux_rhs_value` return the sign-negated cache word. Lane 1
   remains -1. Both initial and refinement RHS use the same helper.

The original immutable chi input remains the input to startup normalization and
every original-problem charge check. The second normalization projection still
operates on `aux_g`. No reduction, division, subtraction, H product, conditional
exit, stopping gate, cap, callback, export, timestamp, transport, or routing rule
is added or removed. Added declared storage is 12 bytes per PE, plus three local
copies once per valid cold start (105 copies across 35 PEs). Compiled code growth,
fit, native numerical behavior, and native performance remain unqualified.

## Checks before source review

- Authenticate the complete 39-file parent source inventory and four carried
  matrix/input artifacts. Only the kernel may differ, via the three fixed edits.
- Prove reversing those edits restores the exact parent kernel. Check unchanged
  callback/export/clock/reduction sites and the 22-array ABI.
- Verify the cache is assigned only in phase 0, before any initial RHS use, and
  is never modified by the second projection or later residual checks.
- Use small FP32 startup tests with the existing 7-by-5 source-associated SUM.
  Check finite/normal-or-zero handling, sign-bit negation, the lane-1 constant,
  alias isolation, and reuse for refinement.
- Read the already saved centered host predictor and authenticate its plan,
  inputs, result and event. Compare only its first-projection cached chi and RHS
  bits; do not invoke a solver, H product, factorization, or new scientific case.

## Interpretation

Centering is an established numerical technique. This is common-subexpression
reuse within the existing normalization, not a new algorithm. FP32 centering
can change the computed auxiliary trajectory, so future acceptance must use
the unchanged original-problem endpoint checks. The saved host result remains
separate evidence; this preview supplies no native convergence prediction.
The later native division may differ from NumPy's FP32 division. This review
does not remove that uncertainty or replace the future independent endpoint audit.

Deliver a kernel/layout review preview, exact diff, manifest, source/tests and
fresh bounded test capture. Do not generate a complete candidate, compiler or
runtime controls, or execute remote work until the parent reviews the preview.
