# Bounded host-only block-preconditioner screen

Prospective design, 23 September 2026. One complete frozen water3000 frame997,
cold start. This tests an optimistic FP64 feasibility ceiling, not native FP32
convergence or performance. No candidate is selected using reference charges.

Compare constrained Jacobi with exact nonoverlapping block Jacobi of sizes3,12,48
in original index order and the already frozen seed0 permutation: seven solves.
No molecular or spatial meaning is assigned to original index blocks here.
For inverse block diagonal M, apply the SPD constrained inverse
M - (M1)(M1)^T/(1^T M1). CG acts on P H P in the neutral subspace. Use promoted
H32 and chi32, zero initial charge, at most200 updates and a true projected
relative residual stopping threshold5e-7. This idealized control has no periodic
restarts or FP32 arithmetic and must not be compared as the same solver as P2.

Every iteration's true-residual H application is recorded separately as diagnostic
work. Report algorithmic Hp count, setup cost, preconditioner stored coefficients,
and saved independent endpoint checks (eta<=1e-6, maximum charge error<=1e-6,
scaled neutrality<=2^-24). Reference is withheld until each solve has stopped.
The reference solves the represented H32/chi32 problem; no chemical accuracy claim.

Stop criterion: if both three-row blocks save less than10% of baseline updates,
do not prioritize an on-PE block implementation. Larger blocks are a generous
upper bound: extra remote communication, SRAM, setup and FP32 cost are unpriced.
Only a >=25% update reduction motivates a further cost test, never a speedup claim.
All outcomes, including failures, remain in the evidence. No search beyond these
seven fixed configurations in this screen. One bounded single-thread local run,
at most120seconds. No VM, SDK, compiler or cleanup.

Prior art: O'Hearn, Alperen and Aktulga (SISC2020),
https://doi.org/10.1137/18M1224684, already studies charge-model preconditioners
including construction and solve cost. This screen challenges our choice of
baseline; it does not invent block Jacobi or constrained preconditioning.
