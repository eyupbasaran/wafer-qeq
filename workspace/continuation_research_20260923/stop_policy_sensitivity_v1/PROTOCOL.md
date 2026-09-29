# Online-tolerance sensitivity control

This is a separate four-case host experiment. It tests whether the earlier
comparison depends on the conservative online stopping margin. It does not
qualify any result under the original policy.

The four cases are naive/Neumaier checkpoint products crossed with the fixed
east-then-west/west-then-east owner-first interleaves. Each starts from zero on
the same frame997, seed0 permutation and represented FP32 matrix. Ordinary CSR
Krylov products, inner P1 projections, checkpoint/initial P2 projections,
preconditioner, fresh-residual restart, period16 and 200-update cap are unchanged.
Only the shared `ONLINE_TOL` constant changes from FP32(5e-7) to FP32(1e-6).
That constant controls both the recursive-residual checkpoint trigger and the
checkpoint online acceptance test. Fresh runs are required; old traces cannot
be interpreted as counterfactual runs under the new policy.

The independent FP64 represented-H residual gate remains 1e-6, the maximum
charge-error gate remains 1e-6, and scaled neutrality remains 2^-24. References
are read only by the saved-result auditor, never by the candidate. The auditor
replays vector/scalar recurrence conditional on saved Hp/Hq, including the new
trigger and acceptance threshold. It does not independently replay H products
or all floating-point operations. Every accepted, capped, failed or timed-out
case remains in the four-case report. No earlier best iterate is selected.

Each of the four new cases allows one process and one attempt, no retry, with a
120-second outer watchdog and a 110-second cooperative limit. Source preparation
and synthetic tests execute no real case, solver or native operation. Parent
approval of this prospective preparation is required before launching cases.

Preparation order: run `derive.py`, run `test_source.py` under the bounded local
watchdog into `tests-v1`, then run `prepare.py`. Use the resulting exact plan SHA
with `run_case.py --plan-sha256 SHA --case-id CASE`, each via its pinned outer
watchdog into `capture-CASE-v1`. After all four attempts, run
`audit_saved.py --plan-sha256 SHA --output NEW.json`. There is no batch launcher
or automatic rerun in this preparation.

This control can show that ordinary arithmetic reaches the unchanged endpoint
criteria efficiently under a less conservative online margin. It supplies no
native timing, device-convergence or general compensation-necessity claim.
