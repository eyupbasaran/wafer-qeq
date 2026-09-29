# Independent prospective CHO105 auditor review

28 September 2026. Read-only source and preserved-test review by the research
red-team agent. No solver, SDK, compiler, remote connection, runtime preparation,
or candidate execution was performed for this review.

Decision: **GO for root to use this prospective local endpoint auditor after the
separately controlled CHO105 runtime.** This is not native numerical acceptance
and does not authorize a runtime independently of root's custody checks.

## Reviewed identities

| Artifact | SHA-256 |
|---|---|
| `cho105_review_v1/audit_terminal.py` | `7bd81f89090f872c3c6404840460fb200c520713b18eda0f7ce7bcace57d462c` |
| `cho105_review_v1/test_audit_terminal.py` | `73d46c29cf81256c55c1704873347d088d7b0a7055cd5a6a47a9006b86a228a8` |
| `cho105_review_v1/auditor-tests-v1/result.json` | `fbb12d3f71b30c30c9ab6f9d60b68070ad0565c0ecaa65fa7ed319e912538f61` |

The author executed 21 host-only synthetic/mutation groups once, all passing.
The preserved outer capture records one process, return code zero, known
termination, 0.6438851 seconds wall time and 0.609375 seconds CPU. I read the full
auditor and test sources and verified their current hashes and the saved results;
I did not rerun these tests.

## Independent checks

- ABI29 phases20/21 project live q twice before the final logical Hq launch.
  The auditor correctly binds raw last Hq to final `row_input_bits` and canonical
  terminal q. The pre-P2 snapshot is not substituted as that operand. First Hp
  binds the actual saved first p. Negative tests cover the incorrect pre-P2 use.
- Terminal status formulas agree with the source: with K updates and C true
  checkpoints, H=K+C, restarts=C-1, pilot SUMs=11K+9C+5, square roots=1+K+C,
  and divisions lie in [9K+4C+2, 9K+5C+2]. The variable division count reflects
  the zero-L1 neutrality branch. Caps remain 200 updates and 400 H applications.
- The 35-owner physical order is 5*y+x. The exact ADD helper is privately adapted
  to width5/height7; each local sum is ((a0+a1)+a2), then the rightmost owner adds
  x0..3 and the bottom row adds y0..5. It does not call the legacy 1000-value
  adapter. A cancellation-sensitive test distinguishes this association.
- The source-specific bridge, physical mode0, native completion and transpose
  fields are checked for every owner. Last transpose input owner is 7*x+y;
  received tags bind the actual H epoch and three source-owned words. Per-PE
  clocks are ordered locally; no cross-PE clock subtraction is used.
- Independent endpoint residual uses original-order H32/chi32 promoted for
  math.fsum dot products and the denominator ||P chi32||. Charge error and
  scaled neutrality retain the declared 1e-6 and 2^-24 thresholds. Online
  reason1 and the unchanged online 5e-7 threshold are also required.
- All 83 raw transfers join both their decoded values and the aggregate,
  alongside full initial/final matrix persistence, immutable cold chi/B,
  initial zero method state and the single-session operation census.
  Tests reject missing operations, malformed chronology, wrong admission,
  raw-byte mutation and a coherently rehashed raw/record change inconsistent
  with the aggregate. Upper16 raw wire bits for memcpy16 are preserved without
  incorrectly treating them as numerical payload bits.

## Limits that must remain in the conclusion

The gamma117 product test is a fixed observed acceptance inequality for the
first Hp and last Hq, not a universal parallel-Neumaier error theorem or proof of
every intermediate H product. Final gradient replay is conditional on captured
Hq and quotient words. Division, square root and compiler reassociation are not
newly certified; the full recurrence is not replayed. The deliberately synthetic
positive test is not native evidence.

The auditor leaves `native_execution_proven`, `full_solver_qualified` and
performance/publication claims false. Root still has to join actual source/ELF,
runtime process and host-session evidence, immutable retrieval receipt and ACK.
Even a fully joined passing CHO105 result demonstrates a small complete cold
solver regression, not large-system feasibility or a speed advantage.
