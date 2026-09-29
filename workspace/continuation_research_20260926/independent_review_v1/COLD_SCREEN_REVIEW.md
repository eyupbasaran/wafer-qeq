# Independent geometric cold-screen review

Read-only review, before the scientific run. No candidate, model or VM execution
was performed by this reviewer. Sources reviewed were `screen.py`, `audit.py`,
`PROTOCOL.md` and `test_screen.py` in
`operator_source_v1/geometric_cold_screen_v1`, the pinned FP32 recurrence and
row model, and the actual bundled SDK allreduce implementation.

## Findings

- The candidate opens original represented H32, method-only chi/B/w and the
  geometric structural initialization archive. It does not open prior charges,
  q55/q48, reference solutions or prior scientific outcomes. The pinned core
  starts from q=0 and contains no file loaders.
- The geometric permutation is applied to both H axes and to chi/B/w. Sorted
  remapped CSR values, columns and three-row offsets are checked against all
  1,000 owners' operator fixture. The inverse is validated.
- Scalar grouping is local ((a+b)+c), then SDK own-rightmost plus x=0..38,
  followed by own-bottom row plus y=0..23. This matches the actual reduction
  source; a left-to-right sum beginning at owner zero would be different.
- The endpoint auditor reconstructs original coordinates as q_geo[inverse].
  Saved last_q must equal the final checkpoint charge, preventing an earlier
  best-iterate substitution. Independent FP64 represented-H32 residual, charge
  error, neutrality and KKT gates retain their previous thresholds.
- The host numerical SUM formula 10*K+7*C+4 is consistent with P2 search and
  residual projections, P1 operator projection, and terminal return before the
  final preconditioner. It is separate from native safety-agreement counts.

## Requested before freeze

1. The main case must explicitly use Neumaier for both Hp and Hq to match the
   currently compiled native operator. A selective ordinary-Hp/Neumaier-Hq case
   must have its own prospective policy, output and bound. The existing native
   6,000-word Neumaier oracle does not qualify an ordinary-Hp native path.
2. Bind the saved outer capture to the actual script, explicit plan SHA,
   one process, known termination and 120-second bound. A generic `passed`
   capture flag alone does not identify the candidate invocation.

## Interpretation limits

Host division and square root are not established as bit-equivalent to native
operations. The endpoint audit does not replay every intermediate recurrence or
H product. A host pass supports this cold policy on this represented matrix;
it does not prove native convergence, speed, full-solver fit or publication.

The pinned vectorized Neumaier model evaluates both correction branches before
`np.where` selects one. Normal/zero checks can conservatively reject an unused
branch that native code would not execute. Such a failure is a model-domain
failure, not evidence of native nonconvergence. It cannot create false
acceptance under the stated finite-normal arithmetic model.
