# A 2-3 day CPU go/no-go screen

Question: **Does convergence-aware ownership/preconditioning retain a useful
advantage after a competent weighted partitioner, realistic starts, and local
memory constraints are included?** This screen selects whether to implement
one device candidate; it cannot establish WSE speedup or publishability.

## Starting evidence

The water3000 reconstruction shows a conflict between Morton halo volume and
small-block PCG iterations. It does not show that this conflict survives a
strong partitioner. Coefficient-weighted graph partitioning may preserve strong
matrix couplings and locality simultaneously, making the initial story routine.
This is the most valuable early refutation test.

The polynomial alternative also needs no expansion now: the water pilot takes
56 paired Chebyshev applications versus 37/29 FP64 CG updates at rtol=5e-6.
Fewer global checks compete with more matrix work. Estimated spectral bounds,
cold starts, and unequal execution schedules prevent a device winner claim.

## Day 1: exact input and baseline readiness

1. Obtain one exact water3000 setup-frame export from the existing pinned
   LAMMPS/exporter commit. Compare stock/exporter charges and compare the exact
   H/RHS with our reconstructed candidate. Preserve failures. Use sparse
   storage and an independent residual/constraint check. If this is unavailable,
   the remainder stays reconstruction-only and cannot pass the source gate.
2. Freeze four ownership controls: canonical IDs, Morton, balanced unweighted
   graph partition, and balanced strength-weighted graph partition. Use a
   standard partitioner such as METIS; weights are proportional to
   abs(H_ij)/sqrt(H_ii H_jj), with integer conversion fixed before outcomes.
   Report the partitioner's objective, balancing policy, seeds, time, and any
   repair. Do not call RCM a substitute for this baseline.
3. Fix 500 logical owners with an enforced maximum six rows each. Compare
   Jacobi and local block sizes three/six without changing the owners. Every
   arm receives the same maximum occupancy, index width, mesh hypothesis, and
   equivalent solver safety/check policy. Reject a partition that violates the
   common capacity rather than silently adding rows. If standard partitioner
   balance cannot satisfy the cap, use one disclosed common repair or reduce
   the screen to an exactly balanced common allocation.

## Day 2: numerical and communication Pareto test

Use the exact frame and, if source validation succeeds, two separately seeded
short water trajectories: one development and one held-out, eight evaluated
frames each after the same fixed warmup. They remain one chemistry family,
not 16 independent systems. Keep complete histories within each trajectory.

For the 12 partition/preconditioner combinations, compare cold and
candidate-generated native predictor starts at rtol=5e-6 and 1e-8. Freeze the
method and tolerance before opening held-out results. Count actual initial,
update, replacement and final operator applications, active RHS work, global
reductions and preconditioner operations; do not multiply halo size by a
mislabelled iteration count. Recompute true residuals, neutral charge, KKT
error and charge differences against a stricter independent reference.

Record per-owner nnz, unique halo values, worst-owner work, memory, setup and
update costs. Recompute communication demand for each changed H. Every mapping
is evaluated at the same resource budget. Retain cold starts as a sensitivity
control; native starts are the important steady-trajectory baseline.

## Day 3: decision, not another broad search

- **Stop the proposed co-design novelty claim** if the ordinary weighted
  partition plus block-Jacobi removes the identity/Morton conflict, or one
  competent fixed policy dominates the candidates across matrix work,
  preconditioner work, halo burden, memory and setup. That would be useful
  engineering, insufficient evidence for a new research method.
- **Permit one simulator prototype** only if a reproducible held-out Pareto
  tradeoff survives, there is a concrete policy/mechanism to exploit it, and
  conservative memory accounting leaves space for code, solver vectors,
  scratch and routing state. Nondominance alone is not a paper result.
- Do not convert proxy counts into cycles with arbitrary weights. A later
  simulator microbenchmark must measure the relevant local compute,
  preconditioner, halo and reduction costs and test whether the apparent
  Pareto tradeoff survives actual schedules.

The current six-row structural estimate leaves about 21 KB (identity) or
25 KB (Morton) for everything omitted. Roughly 20 KB of existing code consumes
most of the first margin. Twelve rows already fail realistic full-image
accounting. If six-row images do not fit, prospectively restart with three-row
ownership for every arm; do not grant only the proposed method extra PEs.

## Achievable workload scope within weeks

Water3000 exists now as public input and reconstructed matrix; exact exports
are the immediate prerequisite. A real source-engine 2x1x1 periodic supercell
would give 6,000 atoms for a size test, and 2x2x1 gives 12,000 if resources allow.
Those are derived water scales, not independent chemistries or acquired
trajectories. Never tile the matrix. Existing exact CHO105 is a regression and
transfer sanity case, not the second large workload.

A credible wider-generalization study still needs an independently qualified
second benign chemistry/structure family. We have not identified a ready
larger oxide/polymer export in the workspace, so a promise of several diverse
production workloads within days would be unsupported. First pass this
bounded water screen; secure the second family before claiming broad QEq
generality or committing to a strong-paper schedule.
