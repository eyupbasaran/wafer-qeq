# Independent E2 reference/audit implementation review

Scope: only new CHO audit/reference/test files; E1 science source and evidence
are untouched. Root owns every real input preparation, synthetic-test launch,
candidate run, reference run, audit run and publication. This reviewer executed
no solver, reference solve, compiler, simulator or remote action.

## Frozen interpretation and closure order

The independent auditor adapts the saved-output E1 audit to 105 original-order
rows, 16 chronological frames0..15, six arms, three repetitions and 288 intended
endpoints. It imports no candidate, builder or common module. E1's independently
written FP32 checkpoint, factor and constrained-action replay primitives are
preserved. CHO schema/identity and reference loaders are new, not Water aliases.

`reference.py` imports no candidate or auditor. Root must pass the exact candidate
terminal SHA and known-terminated candidate supervisor receipt. The generator
checks the complete intended/explicitly missing census, frozen source and input
files, every saved result/trace/factor hash and solver-only allowlist before
opening even the preserved old q-reference or running a KKT factorization.
Receipt binding additionally authenticates adjacent intent/process/log files,
their hashes, exact active-child limit, Python/script/hash/cwd/unique argv,
process PID and chronology, and the candidate's own intent PID/freeze. Audit
likewise binds the actual post-candidate reference invocation and its closure.

It performs exactly one represented-H32 106x106 KKT solve per frame, promoted to
FP64, with independent math.fsum residual/neutrality/KKT checks. No source-H64
reference campaign is added. No source q/s/t/history is read. Reference payload
is only q_reference and multiplier; result.json binds each exact solver manifest,
payload hash, candidate terminal, freeze and supervisor receipt. Frame0 is
cross-checked against the authenticated compatible Sept28 reference only after
terminal closure; H32/chi32/B32 must be bit-identical and q difference<=1e-11.

`audit.py` requires both candidate and reference processes known terminated and
the reference supervisor clean. It verifies every saved candidate identity
before reference access, checks the reference index binds the exact candidate
terminal/freeze/capture, and recomputes each endpoint against original-order H32.
Initial ordering is identity, not the Water geometry. B is verified against
the exact FP32 reciprocal of represented diagonal, matching Sept28 semantics.

## Numerical and accounting checks

- Online tolerance5e-7 and neutrality2^-24; offline residual/error1e-6 and
  neutrality2^-24; reference residual/neutrality1e-11 and KKT1e-10.
- Every case represented or explicitly missing; every observed sequence a
  chronological prefix and failed sequences never resumed.
- Candidate-owned incoming q history and separately rounded cubic predictor;
  independent failures taint all dependent future history.
- Paid initial checkpoint, first passing checkpoint, exact checkpoint/restart
  schedule, H/update/constrained-action and logical SUM census.
- Actual w=GT(G1), positive SUM(w), valid possibly negative individual w entries.
- Rep0 saved G and GT products and every constrained z/rho independently replayed;
  rep1/2 all trace arrays and factor coefficients byte-equal rep0, plus independent
  endpoint checks for every repetition.
- Canonical lower factor, identical FP32 cast coefficients for transpose, both
  degrees<=32, mutual graph degree<=31 and support/local certificate checks.
- All frame0 fixed/fresh/cold/cubic/repeat factors match; fixed factor identity
  persists, fresh factor evidence is frame-specific.
- Closed disjoint cost-component schema; all actual construction and per-frame
  setup/history paid. Nested diagnostics never summed twice.
- All16 primary totals, bootstrap4/evaluation12, cumulative crossover. Eight
  fixed/fresh-cold/cubic versus Jacobi-cold/cubic comparisons; practical host gate
  requires both accepted Jacobi starts, all paired faster, separated ranges and
  median reduction>=10%. No native timing claim follows.

## Bounds and synthetic qualification

Reference internal180s / outer240s; audit internal900s / outer960s. Each observes
its sampled RSS<=2GiB and free space>=4GiB; root supplies owned-process external
termination/publication envelopes. Partial/error records are not scientific PASS.
Absolute science end is 2026-09-29 21:19:54 UTC. Reference/audit admission checks
their full240s/960s envelope fits, and cooperative guards enforce that boundary.

Root should execute `audit_tests.py` under its synthetic-test supervisor before
freezing. Tests never open real input/reference arrays or import a candidate.
They cover inherited arithmetic/checkpoint tests, synthetic105-row dimensions,
negative valid w, corrupted G intermediate rejection, synthetic KKT reference,
missing intended endpoint rejection and forbidden truth-array rejection. Root
records syntax/self-test receipts and reviews integration schema before launch.

## Explicit limits

This is saved factor/action/checkpoint and endpoint validation, not full PCG
recurrence or all-H bitwise replay. Saved construction certificates and graph
invariants do not independently rebuild the factor or prove global SPD.
Source-order/allowlist checks are not OS-level reference access isolation.
Times are source/ledger-checked, not independently remeasured. Three repetitions
and all16 already exposed CHO frames are not held-out systems or trajectories.
Native admission, speedup and scientific novelty remain unestablished.

The new implementation is source-reviewed here; runtime PASS is only established
by root's subsequently preserved test/reference/audit receipts, not by this note.
