# Ordinary accumulation control qualification

Frozen before any new compiler or runtime outcome on 29 September 2026. This
is a missing-control qualification on the already exposed CHO105 frame zero,
not the planned frame-seven robustness experiment and not a new holdout case.

## Question and decision

Does an all-ordinary SDK-style FP32 implementation satisfy the unchanged cold
QEq endpoint contract, and if it does, how does its complete root-cycle cost
compare with the preserved selective and accurate results on exactly this input?
This is a decision-changing baseline: a faster accepted ordinary solve would
undermine an interpretation that selective compensation is beneficial here.

Preserved comparisons are ABI30 selective 3,492,173 cycles in two identical
runs, matched ABI30 all-compensated 3,714,513 cycles in two identical runs, and
selector-free ABI29 accurate 3,708,288 cycles in one run. Do not rerun or select
among those results. They are historical comparisons, not new contemporaneous
matched repetitions. The ABI32 control extends the selector contract and keeps
its observability/storage scaffold; it is not a proven fastest possible stripped
ordinary implementation. A loss does not prove all ordinary implementations lose.

If accepted and faster than selective, retain that result and stop presenting
selective as the best tested policy for this case. If accepted and slower, report
the complete cost and iteration/check counts without inferring generality. A
numerical failure, cap or timeout remains visible and supplies no speedup
denominator. No checkpoint, tolerance, ordering or precision parameter tuning is
permitted in response. The old selective 10 percent promotion failure is unchanged.

## Source change and observability

Start from the exact 44-file ABI30 selective source and the same compile-initialized
matrix, geometry and immutable chi/B input. ABI32 adds one explicit policy value:
2 means ordinary Hp and ordinary true-check Hq. Policies 0 and 1 retain their
old selector truth tables. The new latch expression and completion-side expected
selector must agree; the old Hq safety condition is changed only to allow ordinary
Hq when policy is exactly 2. Invalid policies, epochs, purposes, pending work or
selector mismatches remain errors. Physical transport mode stays zero.

No arithmetic body, solver recurrence, cold setup, timing marker, task/queue,
transport, matrix, ownership, projection, reset, correction storage or exported
array is changed. The existing eight-word arithmetic census must report ordinary
entries H=K+C, accurate entries zero, first selector zero, final selector zero,
final logical purpose Hq, and no errors on all 35 owners. ABI fingerprints change
explicitly from 30 to 32; ABI31 remains reserved for the failed factor experiment.

The fallback to accurate transport after a selector fault remains only a drain
path with nonzero errors; it must not be accepted as an ordinary experiment.
The ordinary multiply/update source can compile to fused or unfused operations.
No bitwise equivalence to a serial host sum or another binary is asserted.

## Unchanged numerical and measurement gates

One autonomous cold solve, one immutable chi/B transfer, no reference charges or
checkpoints supplied, no intermediate numerical steering. Keep 200-update and
400-H caps, period-16 checkpoint rule, P2 projection, restart rule, online 5e-7
residual target, and scaled neutrality at most 2^-24.

Independent saved-output evaluation against represented original-order H32 must
pass projected relative residual at most 1e-6, maximum charge error against the
preserved FP64 reference at most 1e-6, and scaled neutrality at most 2^-24. Keep
the existing empirical gamma117 product gates on the saved actual first Hp and
last Hq operands, final-gradient/scalar consistency, all-owner raw-wire and
clock/lifecycle joins, and complete initial/final matrix persistence. Ordinary Hq
is a changed experimental arithmetic policy, not permission to relax an endpoint
or product-error threshold. No full-recurrence replay is newly claimed.

The primary outcome is the same complete cold common-root bracket; BOOT and
final broadcast exclusions remain. Wall-clock orchestration is not performance.
All policy, setup, checks, restarts and communication costs inside that bracket
are counted. Failed or incomplete operations are reported separately.

## Admission and limits

Overall research ends 30 September 05:00 UTC / 08:00 Istanbul. First prepare and
test one immutable candidate locally. Only one full-image compile is permitted
for this control, with the inherited 1200-second compiler cap and 4380-second
compile/custody/audit/publication reservation. Compiler launch cutoff is
23:02 UTC and this stage closes by 00:15 UTC. No compile retry or reduced image.

A simulator is not authorized by the source or compiler gate. Its later admission
requires actual all-49-image fit, all-35-owner initializer and export validation,
a prospectively frozen ABI32 driver/auditor and negative tests, current pinned
boot/process/guard checks, the complete 4800-second runtime-operation reservation
plus a separate 1800 seconds for numerical review/publication/closure. Numerical
caps and the 3600-second runtime cap remain unchanged. Start no such operation
unless those 6600 seconds fit before 05:00 UTC. No time estimate from two-H runs.

One root owns all remote actions. No second science job, resource purchase,
resize, deletion, physical WSE or armed shutdown. Preserve every old byte and
use fresh namespaces. Ordinary qualification is valuable but not publication
readiness; new frames, independent systems, a predictive mechanism and broader
validation remain missing even if this single run succeeds.
