# SDK resident candidate: compile-only feasibility test

The immediate purpose is a complete-grid code and data fit check. This candidate
has not been compiled. Its simulator runtime and arithmetic are unqualified.

## Actual source basis

- Operator: `continuation_research_20260926/sdk_compensated_bridge_v1/candidate-v1`.
  The complete native compensated SpMV module, matrix initializers, transpose
  protocol, ownership map, and allreduce source remain byte-identical.
- Solver mathematics: the strict full controller in
  `continuation_research_20260926/resident_integration_v1/candidate-v2/dense/source/kernel.csl`.
  This is a zero-initial-guess, constrained-Jacobi projected PCG solve, bounded
  by 200 updates and 400 H calls. Period-16 explicit-residual checks, two-pass
  projections, online tolerance 5e-7, and neutrality tolerance 2^-24 remain.
- Old failure: `continuation_research_20260923/resident_compensated_probe_v1/LINK_MEMORY_DIAGNOSIS.md`.
  The retained owner0 image grew by 10,400 B, including 10,024 B of code, when
  the earlier resident controller was added. Only one linked owner survived.
  It provides no all-owner fit estimate.

## Two implementation choices

1. This SDK candidate retains parallel-Neumaier for all Hp and Hq calls. It
   replaces the fixed two-input bridge's history arrays and copy routines with
   a dynamic resident bridge, cumulative error/epoch checks, and final-epoch
   readbacks. It retains the full explicit checkpoint and final q/r/p/v output.
   Scalar add/multiply in the controller use f32 expressions whose results each
   cross the existing `noinline pilot_inspect` boundary. The native SpMV math
   has no changes. Compiler contraction, instruction semantics, fit, and
   numerical behavior still need validation.
2. The already all-grid-fit ABI27 dense resident build is the lower-risk full
   controller path. Its cold complete-solve simulator cost is too large for
   the present window, according to the parent's measured operator-throughput
   assessment. A genuinely adjacent-frame warm start needs a separate stated
   contract and truthful upstream solution cost; saved target-frame q55/q48 is
   unsuitable as a warm-start research result.

There is no claim that removed diagnostic history is a scientific speedup.
Any future comparison must use matched instrumentation and clock boundaries.
The new full root clock begins at cold BOOT consensus and ends before terminal
solver consensus broadcast; setup is charged. Per-H clock/status storage covers
the last call, while monotone epoch/completion/error counts cover the session.
There is only one terminal return to the host, and no per-iteration host solver.

## Admission and stopping

Only a fresh bounded compilation is appropriate now. Require all 1000 compute
images and exact frozen matrix initializer attribution, then enforce the same
48,128-byte reserved static ceiling. The verified operator already reaches
46,272 B, leaving 1,856 B under that ceiling. A direct controller graft has
little chance of fitting. This reduced wrapper and scalar-controller candidate
is a feasibility experiment, not a fit prediction.

If it fails linking, inspect actual emitted sections/functions before any
follow-up. Do not repeat old mode specialization or noinline-only trials. Do
not remove correctness checks or reduce the matrix to claim a 3000-row solve.
No compiler, simulator, SSH, or scientific runtime is invoked by the local
derivation and static tests. Any subsequent runtime needs fresh input custody,
ABI28 lifecycle checks, independent residual/neutrality/charge acceptance, and
a bounded complete operation that fits the authorized window.
