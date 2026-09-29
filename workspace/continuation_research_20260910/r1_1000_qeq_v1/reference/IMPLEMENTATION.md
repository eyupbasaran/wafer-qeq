# Represented-H32 reference generator

Prepared and synthetically tested; no actual R1_1000 source or reference arrays
were evaluated by this component.

Approved plan SHA-256:
`87c67cf4856aa5fd08b2d138964cf9dc3632c4e0e614104547ab9cc6e3c2ced3`.
Generator SHA-256:
`948a7e54511fea2682f7d5f1ef8e7d5dd416a638c56f49d64c87e7aa1ba0a0e8`.

The generator binds the caller-pinned passing source validation and its exact two
output files. It casts that new canonical H64/chi once to FP32, computes Jacobi as
`(1 / H32.diagonal().astype(float64)).astype(float32)`, and copies w=B.
It does not import any old matrix, reference, strength grouping or device fixture.

Two independent SuperLU factorizations solve the represented operator promoted
to FP64: one auxiliary two-column RHS[-chi,-1], then the augmented neutral KKT
system. Auxiliary reconstruction is u=fsum(s)/fsum(t), q=s-u*t, lambda=-u.
The saved KKT multiplier is independently checked by its full-system residual.
The projector uses v-fsum(v)/N; projected eta is the L2 norm of that projected
gradient divided by norm(projected chi). Full KKT relative L2 divides the norm
of [Hq+chi+lambda,sum(q)] by norm(chi).

Successful work ledger: two factorizations, two solve calls, three scalar RHS
solutions, and four scalar H applications for saved-reference certification.
The independent checker performs its own four H applications without solving.
Matrix/vector quantization differences are reported; no H64 charge reference or
charge quantization error is computed in this gate.

Success artifacts:
- solver-only/h32_csr.npz
- solver-only/solver-inputs.npz, containing exactly chi/B/w FP32 vectors
- solver-only/manifest.json, binding only those two files, with no reference paths
- reference/reference-vectors.npz, containing aux_s/aux_t/q_aux/q_kkt FP64 vectors
  and scalar u_aux/lambda_kkt
- intent.json and result.json control receipts

The reference numerical gates are fixed prospectively. A failure retains any
written solver input artifacts and reference/partial-reference-vectors.npz when
an exception occurs after a reference phase. Consumers must require the parent
result and independent audit to pass; file or manifest existence is insufficient.
All directories/files are created exclusively; there is no retry or cleanup.

CLI: `generate_reference.py --source-validation VALIDATION_JSON
--validation-sha256 SHA --plan REFERENCE_PLAN.md --plan-sha256 SHA --output NEW`.
Use the reviewed parent local_once.py120-second whole-child CPU/wall bound with
single-thread libraries and -B. Internal guards supplement that hard limit.

Nine analytic/mocked tests passed on the sole invocation. Receipt:
tests-v1/receipt.json,0.516 seconds active wall and0.46875 seconds process CPU;
parent tool observed0.7372 seconds whole process wall. The tests cover an exact
three-variable analytical charge solution, cast/Jacobi bits, raw signs and dtype,
wrong charge/multiplier rejection, auxiliary preservation on second-factorization
failure, input custody, no-clobber/preflight fail-closed behavior, and a tiny
mock-dimension end-to-end isolation check. No source trajectory was executed.
