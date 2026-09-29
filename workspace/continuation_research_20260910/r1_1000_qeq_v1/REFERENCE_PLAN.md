# New represented-H32 reference and isolated solver inputs

Prospective local gate for the fixed R1_1000 snapshot. Actual execution requires
the matched source-pair custody and complete sparse source validation to pass.
Bind the new validation JSON and all its output hashes; never reuse an old matrix,
reference or solver bundle. No source/SSH/MD/compiler/simulator/policy execution.

Use the newly qualified canonical source H64 and chi. Cast H coefficients and chi
once to FP32, require finite exact symmetry and canonical CSR, and interpret those
stored FP32 values in FP64 for the reference. Compute Jacobi B from the reciprocal
of the represented diagonal in FP64, then cast to FP32; w=B. These conventions
match the earlier numerical screen. No diagonal changes or new preconditioner.

Generate two mutually cross-checked references: one FP64 SuperLU factorization of
H32 promoted to FP64 for raw auxiliary RHS(-chi32,-1), and a separate augmented
KKT factorization for constrained charge. Require finite results, auxiliary
relative residuals<=1e-11, true projected stationarity<=1e-11, neutrality<=1e-10 e
for both charge constructions, and charge disagreement<=1e-10*max(1,maxabs(q)).
Retain the old numerical reference thresholds without post-outcome adjustment.
Before reference execution, also require the full augmented KKT relative residual
<=1e-11. This supplementary saved-equation consistency gate checks the stored
Lagrange multiplier; the projected charge test alone cannot check that value.
It uses the same reference accuracy scale, with no reference outcomes inspected.
Report KKT and auxiliary residuals; successful LU is not a positive-definiteness
certificate or a forward-error bound. No chemical equilibrium/accuracy claim.

Store reference values separately from a solver-only directory containing only
H32 CSR and chi/B/w FP32 vectors, with exact file inventory and hashed manifest.
Reference arrays and H64 must never enter that solver-only bundle. Candidate
policies remain unchanged and will not run under this reference gate.

Root reviews source and passing small analytical/synthetic tests before one
bounded reference generation. Generator and independent saved-reference audit
each have a120second whole-child CPU/wall limit, single-thread BLAS environment,
exclusive output directories and no retry. The independent checker performs no
factorization or iterative solve; it verifies coefficient/vector construction,
saved equations, cross-agreement, isolation and exact source/output custody.
Local preparation/tests are separately limited to10seconds per assigned component.
All failures and partial evidence are retained. No old artifact is overwritten.
