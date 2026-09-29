# Results interpretation

## Answer first

Both prepared configurations built, ran on the WSE-3 fabric simulator,
completed six BiCGStab iterations, met the recursive relative-residual test, and
passed the SDK's host/WSE validation. The successful 4 × 6 case provides runtime
evidence that the collective spans a rectangular PE grid rather than requiring
a square.

These two cases are a correctness and topology demonstration. They are not a
controlled scaling benchmark.

The same cases were reproduced on July 20, 2026, on the current remote host.
The iteration counts, final device values, cycles, and device runtimes matched
the July 15 records exactly. The rerun wall times were 22.010625 s and
22.934508 s, reinforcing that wall time is a broader, host-dependent measure.

A third, controlled `nonsymmetric_4x6_z8` case was then run on July 20. It
proved `A != A^T`, converged in six iterations, and passed both the recursive
stopping test and a freshly recomputed residual test. This is the matrix-class
test that the two SPD baselines did not provide.

The proposed matched CG comparison is also complete. On both SPD baselines CG
converged in 9 iterations versus 6 for BiCGStab. The completed CG solves still
used less total work: 10 versus 13 SpMVs and 19 versus 31 full-rectangle
reductions. Device time was 62.4294 versus 81.4388 us on the 5 x 5 case and
69.6188 versus 90.8494 us on the 4 x 6 case, reductions of 23.342% and
23.369%. See
[CG_VS_BICGSTAB_SPD_RESULTS.md](CG_VS_BICGSTAB_SPD_RESULTS.md) for the beginner
lesson and
[COMPARISON_RESULTS.md](../../experiments/008_cg_vs_bicgstab_spd/COMPARISON_RESULTS.md)
for the auditable technical record.

## Recorded evidence

Run date: July 15, 2026  
SDK: 2.10.0, build `sdk-202604101435-4586d3f0d8`  
Architecture: WSE-3 fabric simulator  
Arithmetic: f32  
Driver: official host-driven `benchmarks/bicgstab/run.py`

| Metric | `square_5x5_z5` | `rectangle_4x6_z8` |
|---|---:|---:|
| PE rectangle | 5 × 5 | 4 × 6 |
| PE count | 25 | 24 |
| Local z length | 5 | 8 |
| Matrix order | 125 | 192 |
| Nonzeros | 725 | 1,136 |
| Estimated/printed 2-norm condition number | 7.93984 | 8.67896 |
| Convergence under recursive test | yes | yes |
| Iterations | 6 | 6 |
| Final `xi=r^T r` | 0.280983359 | 1.127769947 |
| Recursive `sqrt(xi)` | 0.530078634 | 1.061965135 |
| `||b||2` | 811.711 | 1541.999 |
| Recursive relative L2 residual | 6.53e-4 | 6.89e-4 |
| Independently recomputed residual L∞ | 0.133586884 | 0.317873001 |
| L∞ normwise backward error | 1.4200453e-4 | 2.3441850e-4 |
| Host/WSE solution discrepancy L∞ | 7.6293945e-6 | 1.5258789e-5 |
| Timed device cycles | 69,223 | 77,222 |
| Cycle-derived device runtime | 81.4388 µs | 90.8494 µs |
| End-to-end wall time | 22.010625 s | 22.934508 s |
| SDK marker | `SUCCESS!` | `SUCCESS!` |

### Dedicated nonsymmetric evidence

The dedicated driver changes west/east coefficients from `-1/-1` to
`-0.75/-1.25`. Their average is still `-1`, so the symmetric part is exactly
the baseline matrix while the skew part is nonzero.

| Metric | `nonsymmetric_4x6_z8` |
|---|---:|
| PE rectangle / local z | 4 x 6 / 8 |
| Matrix order / nonzeros | 192 / 1,136 |
| `||A-A^T||_inf` | 1.0 |
| Relative Frobenius symmetry defect | 0.0720843592 |
| Minimum diagonal-dominance margin | 0.75 |
| Symmetric-part baseline difference | 0.0 |
| Condition number | 8.62352657 |
| Iterations | 6 |
| Final recursive `xi` | 1.276069522 |
| Recursive relative L2 residual | 7.32576820e-4 |
| Freshly recomputed relative L2 residual | 7.32575429e-4 |
| Freshly recomputed residual L-infinity | 0.379478455 |
| Relative backward error | 2.60531000e-4 |
| Float64-reference solution error L-infinity | 0.152472208 |
| Device cycles / time | 77,221 / 90.8482 us |
| Wall time | 22.692685 s |
| SDK marker | `SUCCESS!` |

See the experiment's `NONSYMMETRIC_RESULTS.md` for the raw-evidence hashes,
iteration trace, validation report, and limitations.

## 1. Did the solver converge?

The configured rule is:

```text
tol = 1e-3*||b||2
continue while xi > tol^2 and k < 20
```

All three runs stopped at `k=6`, below the maximum, and each recursive relative
norm was below `1e-3`. The nonsymmetric run also freshly recomputed
`||b-Ax||_2/||b||_2 = 7.32575429e-4`. Therefore every run converged according
to the implementation's criterion, with an additional true-residual check for
the nonsymmetric case.

Do not report only “converged.” Report the criterion, iteration count, final
value, and maximum iteration limit.

## 2. What exactly is `xi`?

The device recursively updates `r=s-w*t` and globally computes:

```text
xi = r^T r
```

So:

```text
sqrt(0.280983359) = 0.530078634
sqrt(1.127769947) = 1.061965135
```

The SDK print labels these values `|b-A*xf|_2`, but it does not freshly compute
that L2 residual at the print site. In exact arithmetic the recursive residual
equals `b-A*x`; in f32 a gap can develop. Use the precise label **recursive
residual norm**.

The later L∞ backward-error section does freshly compute `b-A*x` on the host.

## 3. Residual, backward error, and solution discrepancy

These answer different questions:

| Metric | Question answered |
|---|---|
| Recursive `sqrt(xi)` | How small is the solver's maintained residual state? |
| Recomputed residual L∞ | How well does the final WSE `x` satisfy the host CSR equation componentwise? |
| Backward error | How small is the residual relative to the scales of `A`, `x`, and `b`? |
| Host/WSE discrepancy | How closely do two implementations agree? |

The host/WSE value is not forward error to an exact solution. Both host and WSE
solutions are iterative approximations.

## 4. Why did both take six iterations?

The generated matrices are SPD and moderately conditioned, with reported
2-norm condition numbers below 9. The tolerance is a modest f32-oriented
`1e-3`. Those facts make six iterations plausible for these deterministic test
systems.

Do not generalize “BiCGStab takes six iterations.” Iteration count depends on
the operator, spectrum, right-hand side, initial guess, tolerance, arithmetic,
preconditioner, and breakdown behavior.

## 5. CG is valid for the baselines, not guaranteed for the third case

Although BiCGStab supports general nonsymmetric matrices, the generated
coefficients in these two runs are symmetric positive definite. A standard CG
implementation would therefore be mathematically valid and would normally use
one SpMV and fewer reductions per full iteration.

This makes a future CG-versus-BiCGStab comparison on either SPD matrix a useful
controlled experiment. The dedicated third matrix is genuinely nonsymmetric,
so ordinary CG's SPD convergence theory does not apply to it. Its successful
run now demonstrates the broader matrix class for which BiCGStab was designed.

## 6. Device runtime versus wall time

The cycle-derived time uses the WSE timestamp counter:

```text
time_us = cycles/850
```

Checks:

```text
69,223/850 = 81.4388 µs
77,222/850 = 90.8494 µs
```

The roughly 22–23 second wall time includes compilation, fabric-simulator startup,
host runtime, transfers, validation, and log collection. It measures the entire
command. These scopes differ by design.

Also note that the host-driven timed region includes initialization, separate
host-issued phase launches, and per-iteration device-to-host copies of `xi`.
It is not a monolithic device-kernel benchmark.

## 7. What the rectangular run tells us

The allreduce source receives independent `width` and `height` and installs:

```text
row reduce → column reduce → broadcast → done
```

The 4 × 6 case successfully completed every global dot and converged. This is
direct evidence for rectangular support in that configuration. It does not
formally prove every possible dimension is valid, but it refutes a square-only
interpretation of this implementation.

## 8. Why this is not a scaling comparison

From case 1 to case 2, all of these change:

- PE count: 25 to 24;
- PE aspect ratio: 1.0 to 1.5;
- local z work: 5 to 8;
- global unknowns: 125 to 192; and
- nonzeros: 725 to 1,136.

Runtime also changes from 81.44 to 90.85 µs, but no single cause is isolated.
The safe statement is descriptive: the larger 4 × 6 × 8 case used 7,999 more
cycles, about 11.6% more than the 5 × 5 × 5 case.

## 9. A better next experiment

Choose one main question and control the rest.

### Aspect-ratio study

Keep PE count, `zDim`, coefficients, tolerance, and driver constant. Compare
factorizations such as `4×6`, `3×8`, and `2×12` if supported. Repeat each at
least three times. This probes route length/aspect ratio while holding local and
global arithmetic approximately fixed.

### Local-work study

Keep one PE rectangle fixed and vary `zDim`. Report unknowns, nnz, iterations,
cycles, time, and cycles per unknown/nonzero. This isolates local-vector growth
more cleanly.

### Solver study

Implement or use a comparable CG path on the identical SPD matrices. Match
tolerance, initial guess, arithmetic, and timing boundaries. Compare SpMVs,
reductions, iterations, accuracy, and time—not only iteration count.

### Completed nonsymmetric study

The controlled west/east perturbation described above completed this study. A
useful follow-up is to predeclare several asymmetry strengths, repeat each run,
and report convergence behavior separately from timing variability. Do not
generalize one moderate, diagonally dominant matrix to all nonsymmetric systems.

## 10. Result-report template

```text
Question:
Hypothesis:
SDK/build/architecture:
Driver and timing boundary:
Configuration:
Matrix property and generation:
Tolerance and maximum iterations:
Repetitions:

Converged?                  yes/no
Iterations:
Final recursive xi:
Final recursive sqrt(xi):
Recomputed residual norm:
Backward error:
Reference discrepancy:
Device cycles/runtime:
Wall time:
Raw log path:

Interpretation:
Confounders/limitations:
Next test:
```

## 11. Claims checklist

Before sharing a conclusion, verify:

- [ ] Matrix property is stated correctly.
- [ ] Recursive and recomputed residuals are not conflated.
- [ ] Host/WSE discrepancy is not called exact-solution error.
- [ ] Convergence criterion and maximum iterations are included.
- [ ] Device time and wall time are labeled by scope.
- [ ] Collective scope is described as full rectangle.
- [ ] Scaling claims control variables and use repetitions.
- [ ] Raw evidence is preserved.
