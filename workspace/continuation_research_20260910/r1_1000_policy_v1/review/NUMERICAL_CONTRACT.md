# Independent complete-trace audit

The numerical checker and segmented block implementation are byte-identical to
the previously reviewed versions. The new adapter closes the accepted array
inventory for each complete arm and compares prefixes among the new case's
authenticated runs. It does not read an old charge reference or trajectory.

Call `trace_inventory(arrays, record, n, arm)` before `audit_trace(H, chi, B, w,
arm, arrays, record, 200, qref, guard)`. The caller authenticates the input,
reference, producer, record, arrays and all three helper files. The caller also
enforces the external 120-second CPU/wall bound and exclusive output directory.

`prefix_check(current, record, previous, previous_record)` compares setup and
all completed updates through the first checkpoint whose Hq bits change. That
checkpoint's charge and incoming residual must match. If no shared checkpoint
differs, it compares the common completed update prefix. It does not assert that
trajectories remain equal after different checkpoint arithmetic.

Complete CSR, full-row pairwise and 40-block traces are supported. The audit
reconstructs products, projections, scalar arithmetic, preconditioner actions,
checkpoint decisions, first return, restarts and counters. Reference-aware
quality checks occur only in the saved-output audit. Their H applications are
reported separately; the audit never runs an iterative solver or factorization.

Partial numerical breakdown traces are not covered by this complete proof.
The custody entrypoint must report them as unverified partial evidence, with no
scientific acceptance or claim that the breakdown location was independently
reproduced. This limitation does not change the source outcome or permit a retry.

Synthetic tests use diagonal matrices only. They do not access the actual
R1_1000 matrix, reference or policy outputs. No test result demonstrates device
execution, physical accuracy, equilibrium, generality or a performance benefit.
