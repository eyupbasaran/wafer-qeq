# One geometric cold host-model screen

Frozen before the scientific outcome. Exactly one frame-997 cold q=0 case uses
the existing represented H32, frozen chi/B/w and the geometric permutation in
the 26 September operator initialization fixture. No reference solution, old
iterate, old outcome or q55/q48 vector is supplied to the candidate.

Reuse the pinned original P2 recurrence. Increasing remapped-column, separately
rounded ordinary FP32 rows compute Hp; Neumaier rows compute checkpoint Hq.
Every scalar sum first sums the three entries owned by each PE as (a+b)+c, then
uses the pinned exact-integer model of the SDK 40x25 ADD association. Inputs,
products and modeled intermediate outputs must be normal/zero FP32; unsupported
nonfinite/subnormal values fail rather than fall back. NumPy FP32 division and
sqrt remain host operations. This is a host feasibility model, not native
trajectory equivalence, convergence, performance or hardware evidence.

Unchanged gates: initial/search/recursive-residual/checkpoint-charge/checkpoint-
gradient projections use two passes; operator projection uses one. Checkpoint
period 16; maximum 200 updates; online relative residual 5e-7; online scaled
neutrality 2^-24. A terminal cap or numerical failure is preserved, not retried
and not replaced by an earlier iterate. The only run has a 110-second cooperative
limit within local_once.py's 120-second external bound. Preparation and tiny
synthetic tests execute no full-system solve.

A separate saved-output auditor reads the independent reference only after the
candidate has terminated. It checks original-coordinate represented-H32/chi32
FP64 projected residual <=1e-6, max absolute charge error <=1e-6, and scaled
neutrality <=2^-24, and verifies the reference KKT equations. Candidate returns
only a host online candidate; success requires this independent endpoint gate
and a complete row-call/iteration/host-SUM ledger. No claim is made that this
audit independently replays every intermediate vector or every H product.

The method has one fixed policy; no parameter search, baseline rerun, branch on
the reference, tolerance relaxation, or second scientific attempt is permitted
by this plan. Host numerical SUM count is 10*K+7*C+4; strict native controller
safety agreements are separate, giving 11*K+9*C+5 for that controller.
