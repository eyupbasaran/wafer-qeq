# Complete saved-host recurrence replay passes

The new implementation bitwise reproduces the saved arithmetic of **216 host
trajectories**: repetition zero of all six arms on all 20 water frames and all
16 CHO frames. It independently accumulates every recorded H/G/GT application
and checks the PCG dependency chain, including predictor input, constrained
actions, projections, alpha/beta, updated charges/residuals, restart edges,
first passing checkpoint and returned charges. Signed zero is preserved.

| Recomputed repetition-zero work | Water3000 | CHO105 |
| --- | ---: | ---: |
| Trajectories | 120 | 96 |
| H products | 2,933 | 1,618 |
| PCG updates | 2,446 | 1,351 |
| True-residual checkpoints, including startup | 487 | 267 |
| G/GT products, including setup w | 1,552 | 590 |
| Restarts | 247 | 75 |
| Beta transitions | 2,079 | 1,180 |

The other **432 trajectories** are checked arraywise against their corresponding
repetition-zero traces, with matching factor coefficients and state metadata.
They are not 432 additional independently recomputed arithmetic trajectories.
A separate standard-library reconciliation checks all 648 frame/history/input
bindings, the complete population without omissions or duplicates, original
counts, and 1,638 original source-file identities. That reconciliation is not
a second implementation of the numerical replay.

The sole real-data replay completed normally: internal wall 37.4696229 seconds;
owned process wall 37.8857206 seconds; CPU 36.46875 seconds. The highest sampled
RSS was 92,135,424 bytes, not an exact peak. No cap fired, no retry was made and
the child is known terminated. The seven final synthetic tests pass, including
23 trace/transition mutation scenarios, a separate scalar-row oracle, signed
zero, initial return and restart coverage. Two earlier synthetic issues and
their failed captures remain in [the test history](TEST_HISTORY.md).

## What changes

The earlier E1/E2 statements that full host PCG and every H product had not
been independently replayed are now supplemented by this result. Their original
documents remain immutable snapshots. The new evidence strengthens the
operation-count and recurrence provenance behind the host studies.

It does **not** change the failed robust host timing gates or the failed native
link-memory gates. No custom full-size speedup or new economically superior
certificate follows. Publication readiness remains unestablished.

## Precise limits

- This is another implementation by the same author, not independent external
  replication. NumPy FP32 primitives and reductions are shared arithmetic
  dependencies, not separately verified hardware/software implementations.
- The audit imports no original candidate, core, operator or prior auditor for
  real records. Synthetic tests alone use the pinned original core to generate
  small synthetic traces. H/G/GT replay uses explicit canonical-row accumulation,
  not SciPy's sparse matrix-vector multiplication.
- Factor construction, physical-model validity, input-fixture generation,
  OS reference-access isolation and new charge-reference mathematics are not
  re-audited. Earlier endpoint and factor-construction audits remain separate.
- **Native** PCG/H recurrence replay, full water runtime matrix/initial-charge
  readback and matched accepted native controls remain missing. Host replay
  cannot fill these native evidence gaps.
- Batched checking uses all previously recorded vectors before checking their
  dependency links. It is not an online solver. Audit runtime is not a solver
  timing improvement and is not comparable to the original method timings.
- No new candidate solve, VM action, compiler invocation, workload selection,
  tolerance adjustment or tuning was performed on real data.

## Inspectable evidence

- [Prospective scope](PROTOCOL.md) and [frozen implementation](FREEZE.json).
- [Arithmetic replay result](replay-v1/result.json), SHA256
  `3b0cbc94166d593d38297dce05ad46e741e998080ca6e4cf3973cfa7f392942d`.
- [Owned-process result](replay-capture-v1/result.json).
- [Separate population/count/custody reconciliation](reconcile-v1/result.json).
- [Report scope update](REPORT_ADDENDUM.md).
