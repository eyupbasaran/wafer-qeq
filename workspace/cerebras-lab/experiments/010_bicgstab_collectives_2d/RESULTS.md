# Results: SDK All-Reduce versus `collectives_2d`

## Test conditions

- SDK: 2.10.0
- Architecture: WSE-3 simulator
- Run date: 2026-07-21 UTC
- Compute region: 4 x 6 = 24 PEs
- Communication region: 4 x 7 = 28 PEs, including four zero-contribution helper PEs
- Matrix: float32 symmetric positive-definite seven-point stencil
- Initial guess: zero
- Relative tolerance: `1e-3`
- Maximum iterations: 20
- Device clock used for conversion: 850 MHz
- Primary metric: device cycles from `tic`, before local DSD initialization and initial residual work, through `toc` after the completed convergence loop

Only local z length changes among cases. Each matched pair uses the same problem fingerprint and alternates which backend runs first.

## Numerical validation

All eight runs converged in six iterations. The fresh relative residual and relative backward error were recomputed on the host from the returned solution.

| z | Order | Backend | Iterations | Fresh relative residual | Relative backward error | Host/WSE max error |
|---:|---:|---|---:|---:|---:|---:|
| 4 | 96 | SDK All-Reduce | 6 | 3.1214066e-4 | 8.6635547e-5 | 3.8146973e-6 |
| 4 | 96 | `collectives_2d` | 6 | 3.1214074e-4 | 8.6636306e-5 | 3.8146973e-6 |
| 8 | 192 | SDK All-Reduce | 6 | 6.8869645e-4 | 2.3442766e-4 | 7.6293945e-6 |
| 8 | 192 | `collectives_2d` | 6 | 6.8869950e-4 | 2.3441922e-4 | 1.5258789e-5 |
| 16 | 384 | SDK All-Reduce | 6 | 9.7533565e-4 | 2.6812620e-4 | 3.0517578e-5 |
| 16 | 384 | `collectives_2d` | 6 | 9.7534389e-4 | 2.6810396e-4 | 3.0517578e-5 |
| 32 | 768 | SDK All-Reduce | 6 | 8.7294901e-4 | 2.4590055e-4 | 9.1552734e-5 |
| 32 | 768 | `collectives_2d` | 6 | 8.7295868e-4 | 2.4595016e-4 | 6.1035156e-5 |

Every record also passed the untimed rectangle-scope probe: all compute PEs received 300 exactly.

The maximum absolute difference between the two backends' returned solution vectors remained small:

| z | Cross-backend max absolute difference |
|---:|---:|
| 4 | 1.9073486e-6 |
| 8 | 1.5258789e-5 |
| 16 | 1.5258789e-5 |
| 32 | 9.1552734e-5 |

These differences are expected from a different floating-point reduction order; both solutions independently satisfy the numerical gates.

## Performance

Both arms performed 31 timed reductions, 13 timed SpMVs, and 36 iterative vector-update passes. Both also performed the same three initial residual subtraction/copy passes inside the timed span; the recorded 36 count deliberately tracks only the six per iteration.

| z | Order | SDK cycles | c2d cycles | Cycle difference | c2d / SDK | c2d overhead | SDK time | c2d time |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 96 | 63,775 | 105,511 | 41,736 | 1.6544 | 65.4% | 75.029 us | 124.131 us |
| 8 | 192 | 79,122 | 120,759 | 41,637 | 1.5262 | 52.6% | 93.085 us | 142.069 us |
| 16 | 384 | 109,839 | 151,268 | 41,429 | 1.3772 | 37.7% | 129.222 us | 177.962 us |
| 32 | 768 | 171,257 | 212,259 | 41,002 | 1.2394 | 23.9% | 201.479 us | 249.716 us |

The SDK All-Reduce is faster in every controlled case. A ratio above 1 in the `c2d / SDK` column means the composed `collectives_2d` solver took more cycles.

The near-constant absolute gap and shrinking percentage gap suggest that the composed collective adds an approximately fixed cost at this fixed PE topology, while larger z values add local SpMV and vector work to both variants. More PE shapes and repeated samples would be required to turn that observation into a general scaling claim.

## Validation gates

The summarizer accepted the speed comparison only when each pair met all of these conditions:

- both compile and run exit codes were zero;
- exactly one success marker was present per run;
- the observed input fingerprint matched the pinned case fingerprint;
- both variants converged before 20 iterations;
- fresh relative residual and relative backward error were at most `1e-3`;
- host/WSE max discrepancy was at most `2e-4`;
- scope-probe minimum and maximum were both exactly 300;
- device cycles were positive and consistent with the recorded runtime;
- iteration counts and derived work counts matched;
- cross-backend solution max difference was at most `4e-4`.

The final receipt reports eight valid backend records, four valid pairs, and no errors. Its summary hashes are:

```text
backend_summary.csv  af05de2126437acc6ef1aee6c5a2e603e34f96431e4d83a2c6953d8e30b396d1
paired_summary.csv   801027380f89cc9c3dc6b1c47743ecda1480b461afb432b73d1f7e35e93c7143
```

## Limitations

- These are four single paired simulator observations, not repeated physical-system samples with confidence intervals.
- The PE shape is fixed at 4 x 6 compute PEs; only local z work and matrix order scale.
- Both benchmark arms include the east helper column. The comparison is therefore matched at 4 x 7 communication PEs, but it is not a timing comparison against the original unmodified 4 x 6 SDK topology.
- The adapter is deliberately a scalar f32 sum operation, which is sufficient for this BiCGStab implementation but is not a general replacement for every All-Reduce type or size.
- The result compares complete timed solver integrations. It does not isolate network latency, task callbacks, or any one collective phase.
- Host convergence checks occur each iteration in both variants, matching the SDK example structure. Although host wall-clock time is not reported as the performance metric, the device clock span between `tic` and `toc` includes command sequencing and the host-driven `xi` transfers used for convergence checks.

Raw logs, metadata, compact simulator outputs, and returned solution bytes are retained under [`results`](results). The machine-readable source of truth is [`backend_summary.csv`](results/backend_summary.csv), [`paired_summary.csv`](results/paired_summary.csv), and [`validation.json`](results/validation.json).

The automated receipt validates the run, numerical, scope-probe, timing, fingerprint, and equal-work gates listed above. A separate final evidence audit additionally confirmed that all eight solution files match their logged SHA-256 values, all four pair IDs/execution orders/exit codes are coherent, and the summary CSV hashes match the receipt. Those additional checks are audit findings rather than checks currently encoded in `summarize_results.py`.
