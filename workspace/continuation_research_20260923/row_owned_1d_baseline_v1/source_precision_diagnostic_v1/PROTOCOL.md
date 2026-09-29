# Source-precision diagnostic

This post-hoc exploratory test keeps all nine terminal frame998 charges: seed0,
identity and seed1, each with ordinary, pairwise and Neumaier checkpoints. Capped
and independently rejected results stay included. No candidate trajectory runs.
The plan freezes every source, endpoint, permutation and canonical audit before
either new factorization. These are reordered versions of the same chemical input.

First, the original exported FP64 matrix and chi are checked against every bit of
the represented H32/chi32 preparation. Existing represented-H32 endpoint metrics
are replayed exactly. The retained reference is for H32 promoted to FP64; it is
not a source-H64 reference.

The unchanged pinned reference function performs one auxiliary two-RHS LU solve
and one independent KKT LU solve on original H64 and original chi64. Its existing
agreement, equation residual, projected stationarity and neutrality gates must
all pass. One180-second outer watchdog and160-second cooperative bound apply;
no retry is allowed. This is two factorizations, two solve calls, three RHS.
The auxiliary and KKT systems are independent formulations with the same SuperLU
backend, not independent numerical implementations or a rigorous forward-error
certificate. All computed source reference vectors and signed endpoint errors
are retained. The decomposition is q-q32ref plus q32ref-q64ref equals q-q64ref,
checked componentwise within explicit FP64 roundoff.

All nine original-coordinate endpoints are evaluated under both reference models
using the unchanged residual1e-6, maximum charge error1e-6 and scaled-neutrality
2^-24 criteria. A changed new classification cannot revise an earlier qualified
or rejected represented-H32 outcome. Reference differences describe coefficient
and chi representation jointly; they do not by themselves isolate accumulation
error or predict native convergence, runtime, performance or chemical generality.
