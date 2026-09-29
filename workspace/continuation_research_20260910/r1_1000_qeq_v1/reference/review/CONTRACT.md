# Independent saved-reference check

`audit_reference.py` performs no factorization, iterative solve, network access
or source execution. Root invokes it once on complete saved reference evidence.
Required arguments are `--result`, `--result-sha256`, `--source-validation`,
`--validation-sha256`, `--generator-sha256`, `--plan`, `--plan-sha256` and an
exclusive `--output` directory. Generator/plan/result/source pins must be the
identities reviewed by root. Set OMP_NUM_THREADS, OPENBLAS_NUM_THREADS and
MKL_NUM_THREADS to1. Cooperative guards measure full process CPU and elapsed
wall from before scientific imports; root retains a120-second external timeout.

The checker verifies all recorded raw source-input hashes, source output hashes,
reference output hashes and exact solver-only closure. H32 coefficient bits and
CSR coordinates must equal H64 cast once to FP32. Chi is cast once; B is the
FP64 reciprocal of the represented diagonal cast to FP32, and w is exactly B.
The solver bundle contains only H32 CSR, chi/B/w and its manifest. Reference
arrays, source paths and H64 values are excluded by exact field/file schemas.

Saved u uses fsum(s)/fsum(t), and saved q_aux must equal the specified FP64
s-u*t operations exactly. Four independent scalar H32 products verify Hs=-chi,
Ht=-1, both charge gradients, and the full KKT equation. The full KKT residual
includes sum(q) as the final component and uses norm(chi) as denominator. This
supplementary1e-11 gate was approved before reference generation to validate the
saved multiplier. Charge disagreement uses max(1,maxabs(q_kkt)) exactly.
Producer metrics are independently recomputed; reported rounding differences
use relative1e-10/absolute1e-13 comparison while numerical acceptance still uses
the unchanged1e-11 residual and1e-10 neutrality/cross-charge gates.

Successful producer receipts must declare two factorizations, two solve calls,
three scalar RHS solutions and four validation H applications. These counts
are supported by frozen producer source and receipts, not independently observed
inside the factorization library. This checker adds four audit H applications,
zero factorizations and zero RHS solves. Successful checks give no SPD
certificate, forward-error bound, chemical-accuracy claim or device result.

Tests use a hand-derived3×3 diagonal problem. Independent equation tests check
signs, multiplier, exact algebra and bit corruption; a complete fake directory
tests source/intent/result/NPZ/manifest custody, counts and reference leakage.
No actual reference was evaluated by these tests.
