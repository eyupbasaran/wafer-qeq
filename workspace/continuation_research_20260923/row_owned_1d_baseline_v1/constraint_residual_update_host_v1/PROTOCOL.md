# Constraint-preconditioned CG residual-update control

One prospective host-only frame997 cold solve uses the frozen seed0 permutation,
naive forward full-row Hp and Neumaier full-row Hq. Products and sums are separately
rounded FP32. It uses the same complete H32, chi, B and w inputs, cap200, period16,
online eta5e-7 and neutrality2^-24. The later independent endpoint gate remains
eta1e-6, max charge error1e-6, neutrality2^-24. No reference enters the solver.

This is a known-method baseline: Gould, Hribar and Nocedal (2001), section6.2,
Algorithm6.3. Their residual update reuses the constraint multiplier obtained
during preconditioning. It controls an otherwise unnecessary constraint-direction
component. It does not establish FP32 robustness for this implementation.
Primary source: https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf

The exact modeled order is y=fl(B*r), c=fl(SUM(y)/d),
z=fl(y-fl(B*c)), centered=fl(r-c). Compute rho=SUM(fl(r*z)) from the
unrecentered r, as in the general-G residual-update convention; retain that rho
for the next alpha/beta. Compute rr=SUM(fl(centered*centered)) independently.
These two scalar lanes may share one SUM phase, since neither depends on the other.
The host actually executes two NumPy FP32 sums; this is a prospective dependency
ledger, not a simulated native packed collective or a native reduction order.

No Euclidean projection of p, Hp, or the per-step residual is performed. Alpha uses
p^T Hp. After each update, a preconditioner/recentering action is paid before
testing sqrt(rr)/den. In exact arithmetic ||centered|| >= ||P r||, so this trigger
can be delayed relative to the existing projected trigger. FP32 rr is not a
certificate. P2 projection of q and the fresh checkpoint gradient, all online gates,
periodic/cap checkpoints and restart routing remain byte-identical to the parent.
An extra preconditioner is paid at a failed checkpoint restart; no work is hidden.

For a clean nonzero outcome with K updates, C checkpoints and R restarts:
logical SUM lanes = 4K+3R+7C+7; prospective SUM phases = 3K+2R+7C+6.
There are K+R+1 width-2 phases; other phases have width1. These counts exclude
native protocol/guard collectives and do not predict cycles. Local finite/positive
checks remain. Hp/Hq term censuses and all intermediate vectors are saved.

Preparation performs no source problem solve. Tests may exercise tiny synthetic
systems only. The real case is exclusive, one attempt, no retry, at most110s under
an external120s watchdog. Every cap/failure is retained. The fixed control tests
whether the heavily projected P2 recurrence is an unnecessarily costly baseline;
it does not claim a new CG algorithm, native feasibility or speedup.
