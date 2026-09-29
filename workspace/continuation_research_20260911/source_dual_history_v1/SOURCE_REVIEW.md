# Source review and interpretation boundary

The controlling preserved C++ and temporal input were read directly and independently reviewed before numerical execution. This is the standard sequential two-auxiliary path; `dual` in stock source names an OpenMP-only option and is not enabled in the captured run. Here, “two auxiliary” is the preferred description.

The actual maxiter is400, overriding the default200. The stock loop begins at1, includes initial Hx in its returned count, and can execute399 updates. A cap remains a cap even if the last diagnostic ratio passes: the stock loop short-circuits the final predicate. Preconditioning and beta/direction formation remain paid on the final update. Both four-slot histories start at zero; missing startup slots are not replaced by a previous-charge shortcut. Raw auxiliary endpoints, not reconstructed q, enter history.

The model deliberately uses full canonical CSR and separate FP32 primitives. Production LAMMPS uses double precision, half-matrix scatter, local-list/MPI reductions and its compiled expression association. A numerical miss in this model does not establish a production LAMMPS defect.

## Why the auxiliary tolerance is insufficient as a charge gate

For r_s=-chi-Hs, r_t=-1-Ht and q_star=s-u*t,

    P(H q_star + chi) = -P(r_s - u*r_t),  P = I - 11^T/N.

The actual separately rounded/projected q adds P H (q-q_star). Recursive residual gaps introduce another distinction between the monitored auxiliary residual and its true residual. Consequently `sqrt(r^T B r)/||b|| <= 1e-6` cannot by itself certify final charge stationarity1e-6 or maximum charge error1e-6 e. Final direct checks remain paid and separate.

The independent audit may use five FP64 metric products per frame (Hs,Ht,Hqraw,Hqchecked,Hdelta) to check this decomposition, plus four saved-reference equation products and saved-iteration/checkpoint verification. These are audit-only costs, not candidate cost. No new linear system is solved by that audit.

## Review corrections before actual launch

- Preserve cap classification through loop exhaustion and caller-owned partial trace state.
- Force final resource sampling after result serialization.
- Record paid predictor, startup and copy work on a capped pair, as well as a completed pair.
- Test exact starts, source-vs-Euclidean stopping, underfilled history, unequal RHS work, terminal beta and the exhausted-loop convergence edge.

The source-derived tolerance screen is a missing baseline qualification step. A failed common-quality result cannot support a speedup comparison. The next fair competitor, if needed, is a separately frozen reliable two-auxiliary method at the same charge gate.
