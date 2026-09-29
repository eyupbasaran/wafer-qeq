# One charge-controlled pure-auxiliary refinement comparison

11 September 2026. Local numerical experiment following the completed native
Kahan-Hq gate. Preserve all earlier source, evidence, reports and presentations.
No VM, new trajectory/reference solve, cleanup or physical execution is needed.

## Question and fixed inputs

Can a conventional pure-auxiliary iterative-refinement control reach the same
accepted-charge gate as linear-q and auxiliary-seeded projected correction, with
a competitive fully paid operation ledger? This tests a missing comparator,
not a new algorithm or measured device speedup.

Use only the twenty existing water3000 R1 solver-only systems, steps 997–1016,
sequence SHA-256 98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b.
Bootstrap is 997–1000; evaluation is 1001–1016. The source MD trajectory is
prescribed and candidate charges do not affect it. This is a repeatedly inspected
development window, not held-out generalization.

Start private four-slot s and t histories from positive FP32 zero. Retain the
source cubic-s/quadratic-t predictor, RHSs -chi and -1, exact represented H32 and
positive Jacobi B=w. No references or competitor endpoints enter the candidate.
The driver uses the already pinned closed solver-only loader and shared arithmetic.

## Prospective policy (no sweep or post-outcome adjustment)

1. Predict s/t from the candidate's own raw auxiliary histories. Solve both
   auxiliary systems sequentially using the existing source-formula FP32 PCG
   association and weighted recursive tolerance FP32(1e-6).
2. Each RHS has at most 400 completed Krylov updates across its initial solve and
   all correction solves. Test the target after each completed update before
   labeling a cap. This intentionally removes the old loop's 399-update/last-step
   cap precedence; all work remains counted. Preserve finite capped endpoints.
3. Reconstruct raw q=s-u*t with u=sum(s)/sum(t). Use the unchanged two-pass charge
   projection and canonical-Kahan Hq checkpoint. First online acceptance requires
   eta<=FP32(5e-7) and scaled neutrality xi<=FP32(2^-24). Only this gate accepts.
4. On rejection, perform at most eight correction rounds. For each RHS with
   remaining update budget, compute a fresh residual r=FP32(b-KahanH(x)). Solve
   H*delta=r from a positive-zero FP32 start using Jacobi PCG to the first
   recursive rho<=FP32(0.01)*rho_initial, or the remaining update budget. Add the
   correction by separately rounded FP32 x+delta. A budget-exhausted RHS stays
   frozen while the other may refine. This is pure auxiliary correction; never
   run projected Krylov correction on q.
5. An exactly zero residual permits an explicit zero-correction branch. A zero
   preconditioned rho with a nonzero residual is numerical breakdown, not
   convergence. Inner recursive success is only INNER_CANDIDATE; no true
   auxiliary-residual reduction is claimed from it.
6. Reconstruct/project/check q after each round, including the last permitted
   round or update. Acceptance takes precedence over cap or stagnation. On failed
   charge check stop when both update budgets are exhausted, eight rounds are
   exhausted, or both updated auxiliary bit patterns are unchanged. Do not repeat
   an identical failed state. Document the exact terminal precedence in source.
7. Commit refined raw s/t to their own histories only after online acceptance.
   Corrected/projected q never becomes auxiliary history. Stop the dependent
   sequence on nonacceptance or numerical/resource failure. Independent offline
   false acceptance invalidates that frame and downstream sequence claims.

## Counts and numerical evidence

Every non-skipped initial or correction PCG invocation pays its initial CSR H
product, including a zero start. Count all Krylov CSR products, fresh Kahan
auxiliary products, Kahan charge checks, predictor/reconstruction/projection
work, residual updates, Jacobi applications, dots/reductions, scalar operations,
zero fills, copies and history moves. Retain terminal/discarded work. Distinguish
ordinary and Kahan products; do not collapse counts into elapsed device time.
Skip work only on an explicit source branch and include that event in the trace.

Save every solver recurrence, fresh residual, correction commit, charge checkpoint
and owned history with exact bits and identities. A separate saved-output audit
must not import/call the candidate solver. It may replay saved products and
recurrences and use existing independent represented-system references to check
all accepted endpoints: true projected eta<=1e-6, max charge error<=1e-6 e and
scaled neutrality<=2^-24, alongside the unchanged online first-return gate.
The historical absolute-neutrality1e-10 criterion stays separately visible.
These are algebraic gates, not proven force/energy or coupled-MD requirements.

## Bounded operation and decision

Before actual computation: complete tiny synthetic kernel/driver/audit tests,
review final source and policy, then bind code and plan hashes. One local candidate
operation under a 180-second wall/CPU watchdog, internal budget<=170 seconds,
sampled RSS/output limits 2 GiB each; preserve partial/failure evidence. One
separate saved-output audit under the same 180-second outer/170-second inner
limits. No retries, alternative tolerance, new reference solve, or silent fallback.
JSON-only comparison may follow accepted audit evidence, with a short bound.

Compare only eligible windows and report startup/full sequence separately. A
cheaper rejected endpoint is not a win. A dominating accepted pure-auxiliary
ledger weakens the case for a costly projected/hybrid port; a tradeoff requires
matched accepted-solve native timing. A failed fixed control remains unresolved,
not proof of our method's superiority. Do not rerun the completed packing ledger
or infer full-water latency from native192 microkernel cycles.

The residual/correction/update structure follows conventional iterative refinement;
see Carson and Higham, [Accelerating the Solution of Linear Systems by Iterative
Refinement in Three Precisions](https://eprints.maths.manchester.ac.uk/2629/1/cahi18.pdf).
This FP32/Kahan-PCG variant is a prospective practical comparator, not a reproduction
of that paper's mixed-precision algorithm or a use of its convergence guarantees.
