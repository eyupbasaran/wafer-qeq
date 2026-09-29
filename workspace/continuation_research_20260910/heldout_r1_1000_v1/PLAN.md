# First fixed evolved-snapshot source stage

10 September 2026, before this source stage or any new candidate outcomes.
This operation is gated on the successful independent basic-viability audit of
the existing 100-step pilot. It is a separate operation, not a retry of that pilot.

The pilot completed 100 integration steps in 20.1637 seconds (20.59323 seconds
for its entire source process). A linear planning estimate for three 5000-step
replicas is about 50.4 minutes, before qualification and solver tests. Therefore
stage only the first prospectively fixed sample, R1_1000. All six sample choices
in ../heldout_source_v1/SAMPLING_PROTOCOL.md remain unchanged and pending.
No sample replacement, outcome-based selection, tolerance tuning, or equilibrium
claim is permitted. This snapshot is at 0.5 ps, with seed 4928459.

## Source production

Use the exact pinned original water3000 inputs and stock serial LAMMPS binary,
with the same physical settings and random seed as the pilot. Start from the
original coordinates and integrate exactly 1000 steps at 0.5 fs. Only run/output
settings change: thermo every 100 steps with step/atoms/temp/pe/ke/etotal/press/
density/vol at 17-digit floating precision, and sorted full-precision state dumps
at steps 0 and 1000 (id type x y z q vx vy vz). Preserve original input bytes.

One SSH process/connection to ubuntu@13.48.56.68 using crbrs.pem,
ConnectionAttempts=1, BatchMode=yes and StrictHostKeyChecking=yes. No retry.
Exclusively create /home/ubuntu/qeq-heldout-r1-1000-20260910-v1/run. All writes
remain inside that fresh namespace, apart from creating its fresh parent.
No prior files are modified, moved, overwritten or deleted.

Bound one stock serial child to 600 CPU seconds, 660 wall seconds, 6 GiB address
space, 16 MiB per file, 64 MiB total new output and a sampled 512 MiB free-disk
floor. Parent transport is at most 720 seconds including bounded cleanup time.
No OpenMP parallelism. Interruptions/timeouts terminate and reap only this owned
process group; all partial evidence remains. Retrieve bounded output and manifest
in the same SSH connection. No exporter, compiler, simulator, reference solve,
candidate policy or new software installation is included.

## Acceptance and interpretation

Root reviews the final input, harness, seal and synthetic tests before launching.
An independent saved-output audit must check exact custody, one source process,
exit 0, exactly 1000 completed steps, expected thermodynamic records, finite full
state, 3000 IDs/types and fixed periodic cell, and unchanged warning rules. Also
compare the initial state with the accepted pilot's initial state; output-only
changes must not change initialization. Positive T/KE are viability checks.
Pressure near 1 atm, raw total-energy conservation and equilibrium are not gates.

This creates an evolved geometry, not a qualified QEq matrix or candidate result.
Fresh-fix stock/exporter run-0 qualification, complete per-frame operator
reconstruction and new reference validation must precede all candidate evaluation.
The first candidate case is R1_1000 and all three fixed policies must be retained.
R1_5000 cannot be evaluated before R2_1000 and R3_1000 in the frozen order.

If R1_5000 is generated later, integrate again from the exact same original input
and seed through step 5000 and check its step-1000 prefix against this saved
geometry. Do not assume a restart preserves QEq predictor history. Incomplete
sampling is reported as partial evidence, never as a six-case generalization.
