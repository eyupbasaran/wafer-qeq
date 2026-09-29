# Endpoint audit passes; large-block native work is not justified yet

The independent saved-output audit recomputed all seven endpoints and exactly
matched the reported residual, charge error and neutrality. It verified the
reference KKT equation, hashes before/after, first reported stopping event,
scalar trace lengths and block coefficient census. No factorization or solve
was repeated. Full recurrence replay is unavailable because intermediate vectors
and constructed preconditioner blocks were not saved.

The constrained inverse M−(M1)(M1)^T/(1^T M1) is mathematically appropriate:
it is symmetric positive semidefinite, annihilates the constraint direction,
and is positive definite on the neutral subspace when M is SPD. Each block's
Cholesky check establishes its SPD property. Positive visited curvatures do not
constitute a proof that the full Hessian is SPD everywhere.

The current PE assignment uses the seed0 permutation and three consecutive
permuted rows per owner (source_tools/prepare.py). Therefore block3-seed0 is
the currently local preconditioner: it increases updates45→49 and misses the
charge gate. Block3-identity saves13.3%, but requires a changed ownership mapping
or nonlocal preconditioner data. Its improvement is not a free local optimization.

Blocks12 and48 in original order both need38 updates. Their15.6% reduction fails
the prospective25% motivation threshold. Even with no setup cost,38 versus45
updates permits only18.4% extra per-iteration cost before losing a time comparison.
These are algebraic break-even calculations, not measured bounds on device time.
Three-row original blocks permit15.4% extra cost on the same assumption.

The FP64 experiment is an optimistic diagnostic, not a mathematical upper bound
on possible FP32 iteration savings. It evaluates a true Hq every step, has no
periodic restart and uses different arithmetic from the current solver. Reported
update savings alone therefore do not establish a speedup. The1e-6 charge gate
is an engineering allowance; the two misses are not demonstrated physical errors.

The saved audit is audit-result-v1.json (SHA
32802525959246f1f8ac88e51ed15b9f3a98ac76a611b5576e28c4d259a140bb).
Its checker is audit_saved.py (SHA
c6a11a73ea32a173fc1b3dc99f16226752fb07b74b8752d7a424f59a7118b7ae).
