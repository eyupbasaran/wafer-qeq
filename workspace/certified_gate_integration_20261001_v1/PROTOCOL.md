# Prospective fixed-start solver integration qualification

This is a bounded host integration qualification, not a performance superiority
trial or an unexposed chemistry holdout. All 84 source frames and 420 parent
endpoints have been exposed. It tests whether exact-neutrality adjudication can
avoid changes and additional H checks caused solely by the historical rounded
neutrality gate while preserving independent represented-equation quality.

## Closed scope and interventions

Use all water3000, CHO105, AuO960, FeOH3-105 and ZnOH2-105 source frames, and
the five preserved controls: projected Jacobi CG, constrained Jacobi CG,
constrained FSAI CG, KKT MINRES and direct Cholesky. One complete repetition
per policy gives 840 endpoints. No case, method, frame or failure is discarded.

Each arm/frame receives the exact q_initial and historical predictor inputs
from repetition zero of controller_release_qualification_20261001_v1. Both
policies load those same isolated solver-only starts and rerun the predictor.
Current outputs do not feed later starts. The paid history-commit operation
is retained, but its result is not used as the next input. This isolates the
current-frame intervention, not a deployable own-history trajectory or its
propagated benefit. Parent final vectors/references are not candidate inputs.

The legacy policy keeps the NumPy FP32 gate and the qualified one-prefix
endpoint correction. The certified policy changes only neutrality adjudication:
when the unchanged FP32 residual gate passes, evaluate the frozen certified
interval/exact predicate on the unchanged projected FP32 vector. If the residual
gate fails, short-circuit neutrality certification. Historical NumPy gate
statistics are still computed and paid in both arms. A true certified rejection
can invoke the same prefix proposal at a library/direct return, followed by
the same paid H check and certified adjudication. One proposal maximum.
Initial failures do not trigger prefix repair. No threshold is weakened.

The residual, projection, solver recurrence, precision, preconditioner setup,
factor reuse and library tolerances are unchanged. Max 200 updates and 400 H
products remain. Exact-neutrality acceptance is a changed implementation of
the neutrality requirement, not equal-arithmetic acceleration. Historical
outcomes remain immutable. This predicate alone says nothing about charge error.

## Measurement and evidence

Use explicit controller-edge release in both policies. Preserve full solver
traces, every used interval tree, all proposal records and full cost/lifetime
telemetry. Filter work and its in-memory trace construction are paid inside
solve; serialization is in evidence and the whole-shard bracket. Existing
FP32 online arithmetic is not removed. Report integer operation counts and
descriptive whole-shard/supervisor cost only: one repeat, fixed order, Windows
CPU-clock quantization and trace overhead prohibit a speedup claim.

Rotate the five method positions by case index. Policy order alternates by
case. This balances method positions across cases but is not within-case
replication or randomized timing control. Do not pool cases into a speed claim.

Independent audit after all science is terminal must check all 840 returned
vectors against preserved separate references, exact-neutrality decisions,
every saved interval-tree node, paid H/count/phase ledgers, fixed-start identity
and full unchanged legacy traces against the parent. For certified traces,
compare the shared pre-correction trace arrays and report any recurrence
divergence rather than assuming equality. Full library recurrence replay and
all checkpoint H recomputation are not claimed by this audit.

## Admission and failure rules

Synthetic-only qualification precedes code/input freeze and real execution.
Ten science shards and twelve independent audit shards each have an external
180-second bound and internal 150-second bound. Reserve 540 seconds for
preparation, 600 for publication/evidence, and 600 for closure: full bound
5,700 seconds. Admit real science only when that entire bound fits before
2026-10-01 09:00 UTC. An earlier qualification consumes its own finite budget.
Each shard is serial, one child at a time, no automatic retry. Stop subsequent
science on failure or uncertain process termination; preserve partial evidence.
Use 2 GiB sampled RSS, 512 MiB per-shard evidence, 8 GiB free disk minimum.
No remote science, VM configuration, physical WSE or resource expansion.

After qualification, separately assess whether a fully bounded performance or
genuinely unexposed study fits. Neither is authorized by extrapolating two-H
measurements. Do not call this qualification a publishable contribution.
