# Next useful milestone

Target one complete resident solve of the full water3000 frame 997, followed by
an independent accepted-endpoint and paid-work audit. Use a fixed cold initial
state and the existing projected Jacobi policy, subject to an explicit native
arithmetic contract. Do not launch a new sequence or timing campaign from this
planning note.

The scalar qualification is a prerequisite. If native bits differ, identify the
first operation from the returned intermediates and resolve that contract before
integration. Preserve the strict failed qualification; do not relabel it with a
post-outcome tolerance. If it passes, stop repeating isolated arithmetic gates.

## Resolve the full layout before compiling

The frame-997 solver-only manifest records 3,000 rows and 1,259,670 nonzeros.
FP32 matrix values alone require 5,038,680 bytes. The combined 48 KiB per-PE budget
of an 8x8 rectangle is 3,145,728 bytes. Therefore the current scalar-test geometry
cannot hold this stationary full matrix, even before indices, code and vectors.

Start from the existing 40x25 stationary-block proposal: 120 rows by 75 columns
per block, with three row-owned vector entries per PE. First recompute the exact
current-frame local nonzero/row/column capacities, complete static allocation,
temporary lifetimes, and row-to-column ownership permutation without solving or
applying H. Earlier capacities from a different matrix are not valid evidence.
The square 8x8 transpose cannot implement rectangular ownership conversion.

## One integrated qualification, then comparative measurement

The first integrated binary must retain its matrix, iterate and solver state;
compute every ordinary Hp; project the actual current charge twice; and compute
a new corresponding Kahan Hq before the fresh gradient and charge tests. Cache
the per-frame denominator. Preserve every rejected checkpoint, restart and paid
H/reduction. No saved Hq or host-provided intermediate iterates may replace work.

Keep a prospectively fixed update/check schedule, endpoint gates and watchdog.
Stop at first accepted endpoint, numerical breakdown or cap. Native association
can change the trajectory, so the old host iteration count cannot be assumed.
Verify the final charge against the common independent endpoint criteria before
claiming a successful full solve. One solve establishes an integration milestone;
accuracy-matched multi-arm/window measurements remain necessary for a speedup.

Do not add the current 3,000-entry scalar interval to the earlier 192-row Hq
interval. They use different operators, ownership, geometry and reduction order,
have different instrumentation boundaries, and omit complete iterative work.
No measured full-QEq improvement follows from their separate qualifications.

Main risks are full-grid resource/liveness and numerical trajectory drift. The
immediate deliverable should be a full-frame structural fit decision, followed
by one integrated solver path if it is feasible, rather than another unrelated
microkernel comparison.
