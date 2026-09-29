# Full 3,000-row ordinary SpMV: verified result

The single ordinary `H32 * chi32` call passed its prospectively fixed numerical
and communication checks on the complete frame-997 matrix. All 3,000 output
entries passed; the matrix contains 1,259,670 nonzeros on a 40-by-25 PE grid.

| Measurement | Result |
| --- | ---: |
| Accepted output entries | 3,000 / 3,000 |
| Maximum absolute error against the exact dot-product reference | 0.0005806658 |
| Largest error divided by its row-specific acceptance bound | 0.061005 |
| Instrumented READY-to-DONE interval | 276,282 simulator cycles |
| Ordinary calls / Kahan calls | 1 / 0 |
| Matrix H2D operations | 0 |
| Simulator host wall time, including setup and readback | 1,350.06 s |

The numerical bound is `117 / (2^24 - 117)` times the exact sum of absolute
products for each row. It was fixed before execution. The independent final
audit reconstructs source ancestry and initializer bytes, authenticates the
complete build and returned evidence, checks the protocol observations, and
checks all 3,000 output entries against the frozen exact reference.

The device-cycle interval includes the instrumented wrapper's communication and
control work. Host wall time is simulator orchestration cost. Neither is a
full-solver time. No speedup over another implementation has been measured by
this experiment.

## What this establishes

We now have one verified full-size ordinary matrix-vector product to serve as a
reference for subsequent changes. The earlier 192-row test alone did not cover
this matrix. Compiler initialization avoided the earlier large host-upload
bottleneck without adding to the observed static memory end of 48,320 bytes.

This test does not qualify repeated calls, arbitrary inputs, Kahan mode, dynamic
matrix updates, a complete QEq solve, or physical hardware. Full matrix bits
were checked in every compiled image; runtime matrix checks cover prefixes,
not a complete device-memory dump. The original compile operation's initializer
inspector failure remains preserved and was handled by a separate exact local
storage qualification before this runtime.

## Next measured improvement

The separate `partition_balance_v1` comparison finds a raw uniform matrix-array
reduction of 4,422–4,710 bytes per PE for three disclosed symmetric random
permutations. The next compiler-only candidate uses seed 0, the first tested
seed and also the best observed maximum block count. This is an exploratory
selection, not a held-out performance result. All coefficients and both axes
must be consistently permuted. A rebuild must measure actual static memory;
a later matched runtime must establish correctness and any cycle improvement.

Random permutation is a standard load-balancing baseline, not a novel method.
The immediate practical question is whether a more balanced layout creates
enough memory space for the resident solver while retaining acceptable cost.

## Evidence and state

- Runtime: `ordinary-runtime-v1/result.json`, complete retrieval of 1,057 files.
- Receipt: `0c01d31f2e1c9328e2fed6bcf17e4ada554ab8de065d117958025e5ab670778a`.
- Final audit: `ordinary_known_answer_v1/final-audit-v1/result.json`,
  `PASS_FULL3000_SINGLE_ORDINARY_CHI_KNOWN_ANSWER`.
- Bounded audit process: `ordinary_known_answer_v1/final-audit-launch-v1/result.json`,
  return 0, known terminated, 17.41 s wall / 14.20 s CPU.
- Runtime process: return 0, known terminated, no timeout or surviving descendants.
- The VM remains on. The completed job is deliberately awaiting receipt
  acknowledgement; a new durable job must begin before acknowledging it.

Earlier failed experiments and their gates remain unchanged. No old evidence,
report, presentation, or user version was removed.
