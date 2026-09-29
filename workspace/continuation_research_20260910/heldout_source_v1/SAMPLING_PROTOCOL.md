# Frozen evolved-snapshot selection

10 September 2026, before any new MD or candidate-solver outcomes. This is a
same-model numerical generalization pilot, not an equilibrium or chemical
accuracy study. It explicitly narrows the earlier proposal for post-equilibration
samples: equilibration has not been established and will not be inferred from
a thermostat or a chosen elapsed time.

Use the existing pinned official water3000 data, force field, O/H mapping,
periodic31.0430456Angstrom cube, ReaxFF settings,300K NVT with50fs damping,
0.5fs timestep, native QEq tolerance1e-6 and maxiter400. All three replicas
share the original coordinates and differ only in their random initial velocities.

Freeze velocity seeds and geometry samples:
- R1:4928459 (official example seed); steps1000 and5000.
- R2:8675309; steps1000 and5000.
- R3:31415927; steps1000 and5000.

The sampled times are0.5ps and2.5ps. Candidate evaluation order is
R1_1000,R2_1000,R3_1000,R1_5000,R2_5000,R3_5000. Staging the first two is allowed
only in this order; no sample replacement, seed change or post-outcome selection.
Treat replica as the sampling cluster and retain all failures/caps/false returns.
These six matrices do not represent six independent chemical systems.

## Capture and numerical scope

Generate geometries with the stock serial executable, never with the exporter
integrating every MD step. Qualify selected saved geometries with matched fresh-fix
stock/exporter setup solves, using identical reconstructed input for both arms.
This is cold-start QEq at evolved geometries, not a native warm-predictor-history
experiment. Original MD charges need not be bit-identical to fresh-fix charges;
stock/exporter fresh-fix nonperturbation must still be checked.

Before any new candidate evaluation, qualify exact metadata, atom identities,
box/positions, complete periodic edge inventory and per-frame operator values,
raw RHS signs/auxiliary solutions/charge algebra and unchanged source residual
gates. Generate and independently check each new represented-H32 reference.
Never reuse the old initial-frame reference, exact edge counts or matrix hashes.

All three candidate policies retain q=0, Jacobi preconditioning, the original
recurrence, period16/recursive checkpoints,200-update cap, first-online-return
rule and numerical gates. No tolerance retuning based on this new set.
No such solver batch runs under the MD feasibility operation below.

## Preliminary stock-MD feasibility gate

Run exactly100steps (50fs) once with R1 seed, in a fresh remote pilot namespace.
This pilot is separate from the six selected cases; it must not determine new
sampling times. Preserve stdout/stderr, full input identities, thermodynamics
every10steps and sorted full-precision state at0and100. Include energies and
atom count in thermodynamics. No exporter, reference calculation, candidate
solver, compiler or simulator runs.

Accept basic source viability only if exit0, exactly100completed steps, unchanged
3000atom IDs/types/cell, finite state and thermodynamic values, positive temperature
and kinetic energy, no lost atoms/nonfinite/neighbor overflow/QEq convergence
warnings, and complete expected captures. The previously understood X valency
compatibility warning is allowed and retained; unexpected warnings require review.
Inspect temperature/energy transients, but do not require pressure near1atm or
conservation of raw total energy under NVT. Passing is not equilibrium evidence.

Bound pilot to one serial child with OMP_NUM_THREADS=1,120CPU seconds,150wall
seconds,6GiB address space,16MiB per-file limit,64MiB total new output, and a
512MiB free-disk floor sampled during execution. Parent transport at most190s,
ConnectionAttempts=1, strict host key and no retry. Terminate/reap only this
operation's owned child on failure. No cleanup of any existing or partial data.

All pilot writes must remain in
`/home/ubuntu/qeq-heldout-source-20260910-v1/pilot-r1-100`, with parent namespace
created exclusively only after prechecks. Root reviews source and independent
synthetic tests before the sole launch. Snapshot generation follows only under
its own cost-informed, prospectively recorded operation plan.
