# Same-matrix permutation: measured memory and cycle improvements

Completed 13 September 2026, Istanbul time. The full 3,000-row candidate passed
the unchanged numerical audit and used **9.737% fewer instrumented simulator
cycles** than the original ordering in one matched observation per ordering.

The seed-0 symmetric permutation reduced the maximum static memory end of the
full 3,000-row ordinary/Kahan operator from 48,320 to 43,616 bytes. All 1,000
compute images passed exact initialized-data and memory checks. A separate local
inspection of both builds independently confirmed the result.

| Metric | Original ordering | Seed-0 ordering |
| --- | ---: | ---: |
| Matrix nonzeros | 1,259,670 | 1,259,670 |
| Largest matrix block, nonzeros | 2,165 | 1,380 |
| Matrix array bytes per PE | 13,686 | 8,976 |
| Maximum static memory end | 48,320 B | 43,616 B |
| Minimum space below the 48 KiB boundary | 832 B | 5,536 B |
| Instrumented READY-to-DONE interval | 276,282 cycles | 249,380 cycles |
| Output rows accepted under the same exact error rule | 3,000 / 3,000 | 3,000 / 3,000 |

The measured worst-image improvement is **4,704 bytes**. Raw matrix arrays save
4,710 bytes per PE; alignment and section placement explain why this differs
from the final memory endpoint. Maximum code/text and BSS sizes do not increase;
the maximum initialized-data size decreases by 4,712 bytes.

The same permutation is applied to both matrix axes and both input vectors.
Independent unpacking recovers every original coefficient coordinate and FP32
bit pattern. Computation and communication source are unchanged, apart from the
matching capacity declaration/assertion and matrix initializers.

This is a practical memory-fit improvement for one represented matrix. It does
not establish full resident solver fit, dynamic stack safety, runtime placement,
or a novel partitioning algorithm. Seed 0 was selected after the structural
results for all three seeds were available; it was first-listed and also had the
best observed maximum block count. All three results remain recorded.

## Completed runtime comparison

The original ordering passed one full ordinary `H32 * chi32` evaluation with all
3,000 output rows accepted under the prospectively fixed exact gamma117 rule.
Its instrumented READY-to-DONE interval was 276,282 simulator cycles.

A single-call matched candidate runtime completed after independent compiled-
memory and prelaunch checks passed. All 3,000 inverse-permuted output rows pass
the unchanged original numerical oracle. The candidate maximum absolute error
is 0.0005586302463, and the largest error divided by its row-specific bound is
0.05766877. These values establish acceptance; the small error difference is
not an accuracy-improvement claim.

The measured interval falls by **26,902 cycles**, or **9.737%**, corresponding to
an original/candidate ratio of **1.10788**. Both observations use the same
instrumented wrapper and one ordinary chi call. Its interval includes operator
preparation, redistribution and control work; it is not a pure SpMV kernel time.
Compilation and host transfers are outside the device interval. The candidate
host session took 1,266.93 seconds including orchestration and readback; this
duration is separate from the device-cycle comparison.

This is a result for one matrix frame, one vector and one observation per
ordering. Variability, repeated calls, general inputs, dynamic matrix updates,
Kahan execution, full PCG/QEq convergence and physical-hardware performance are
unmeasured. The permutation and smaller uniform capacity were changed together;
the cycle reduction cannot be attributed uniquely to load balance without a
separate decomposition or ablation. Communication and data placement also change.

## Next experiment

The next useful implementation step is a **two-update resident PCG pilot** on
this layout. It should retain both actual p/Hp pairs and recurrence states,
audit the changing inputs and updates independently, and separate H, reductions
and update costs. The additional solver code and state must pass memory checks
before launch. This pilot is planned, not implemented or executed; it will not
certify convergence. See `resident_pilot_plan_v1/DECISION.md`.

## Evidence

- `permutation-compile-v1/result.json`: one successful compiler, no runtime,
  2,047 returned files; compiler wall time 636.489 s.
- Compile receipt:
  `f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72`.
- `preloaded_review_v1/permutation-memory-compare-v1/result.json`:
  independent all-image comparison, PASS.
- `permutation_known_answer_v1/prelaunch-audit-v1/result.json`:
  independent source, storage, input and original-oracle binding, PASS.
- `permutation-ordinary-runtime-v1/result.json`: complete retrieval of 1,059
  files; one simulator session, zero compiler/Kahan calls and matrix H2D uploads.
- Runtime receipt:
  `cdba0505d2d871ce56c0506b1f01a4d3513989b8ea252245bd5f2679d97b6ccf`.
- `permutation_known_answer_v1/final-audit-v1/result.json`:
  `PASS_FULL3000_PERMUTED_SINGLE_ORDINARY_CHI_KNOWN_ANSWER`; SHA-256
  `4e2579aa084ad2cb9b3915fb6939429e41e97cd146d7627529485d4ed8d5cbd2`.
- The unchanged independent audit completed in 12.36 s under a 120 s local
  limit, return 0. Runtime and audit processes are confirmed terminated.

All previous source versions, gates, failed attempts and user documents remain
preserved. No physical hardware was used. The VM is being kept on as requested;
the completed candidate job remains awaiting receipt acknowledgement. Begin a
new durable guard job before acknowledging the current one to avoid arming
shutdown between experiments.
