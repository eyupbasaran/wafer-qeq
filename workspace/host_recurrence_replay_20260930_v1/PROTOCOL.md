# Bounded independent saved-host recurrence replay

Prospective scope, 30 September 2026. This is an audit of already terminal
E1/E2 host records, not a new solver campaign, tuning, native measurement or
external replication. Earlier sources, traces, gates and timings are immutable.

## Question and coverage

Can every saved FP32 recurrence transition and every saved H product in
repetition zero of all six arms and all 36 frames be reconstructed by a new
implementation? Earlier audits checked endpoints, factor/constrained actions
and checkpoint policy, but explicitly did not replay all H products or the
entire PCG recurrence. This audit addresses that narrow numerical evidence gap.

Target: 120 water plus 96 CHO trajectories. Repetitions one and two are checked
arraywise against repetition zero with matching inputs and factor coefficients;
they are not reported as separately recomputed arithmetic. All archived frame
identities and traces must match the pinned original terminal manifests.

Implement from the recorded arithmetic contract, without importing candidate,
core, prior auditor or operator modules in the real-data audit. NumPy FP32
elementwise primitives and reductions remain the specified arithmetic runtime;
this is not an independent NumPy implementation or formal proof. CSR products
are independently accumulated in explicit canonical row order, with separately
rounded multiplication/addition. Checkpoint Hq uses the recorded Kahan order.
No SciPy sparse matrix multiplication is used for H/G/GT replay. Sparse loading,
index permutation and transpose are allowed; coefficients are never refitted.

Bind initial q to each arm's own prior accepted trace outputs, including the
specified FP32 cubic predictor. Recompute G/GT and constrained actions, startup
checks, projected directions, pHp/pPHp, alpha, q/r updates, norm triggers, every
checkpoint, replacements, beta and next direction, first return and final q.
Every computed array must match bitwise, including signed zero. A mismatch is
FAIL/UNRESOLVED, not permission to widen tolerance or alter old evidence.

Synthetic tests precede the real replay. Synthetic fixture generation may use
the original solver on explicitly synthetic small inputs; the audit itself
must not. Mutation tests must reject corrupted H products, scalars, state
links, transitions and returned charges. A discovered audit implementation
defect may be repaired with its failed capture preserved and explained. No
real-data scientific result may be selected or tuned to make an audit pass.

## Bounds and stopping

Root solo, local only, no children from audit, no network or credentials.
At most one admitted complete replay after synthetic tests: 900-second wall
and CPU supervisor bound, 840-second internal bound, sampled 2-GiB RSS cap,
4-MiB terminal-capture cap. Failed/partial evidence remains. No automatic retry.
Preparation, tests, replay, review and publication must fit the existing
05:00 UTC deadline; require at least 45 minutes remaining before real replay.
No new science or research extension is authorized by this record.

The new result does not audit native PCG, compiler code generation, physical
chemistry, full runtime matrix readback, complete factor construction, OS
reference-access isolation, or new endpoint-reference mathematics. Existing
endpoint audits remain distinct. Passing this audit cannot rescue failed timing
or native-fit gates or establish scientific novelty/publication readiness.
