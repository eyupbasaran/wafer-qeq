# Teaching lesson: fixed-grid scaling of CG and BiCGStab

## Learning goal

By the end of this lesson, you should be able to:

- explain what a fixed 4-by-6 PE grid means;
- convert the local length `z` into the global matrix order `N`;
- distinguish an iteration from the work performed inside an iteration;
- compare CG and BiCGStab using SpMVs, solver-region dot-product reductions,
  vector passes, numerical quality, and device cycles;
- explain the difference between a recursive residual, a fresh residual, and
  a backward error; and
- describe the observed growth without turning four measurements into a
  universal scaling law.

No prior scaling or iterative-solver knowledge is assumed.

## Evidence boundary

Every recorded result in this lesson comes from two frozen experiment-009
tables:

- [per-solver frozen CSV](../../experiments/009_cg_bicgstab_spd_scaling/final-scaling-results-13.60.206.210-20260720/results/solver_summary.csv);
- [paired frozen CSV](../../experiments/009_cg_bicgstab_spd_scaling/final-scaling-results-13.60.206.210-20260720/results/paired_summary.csv).

The first table contains one row per solver and problem size. The second joins
CG and BiCGStab for each matched problem. It confirms `fingerprint_match=True`,
`spd_diagnostics_match=True`, and `pair_success=True` in all four pairs.

Values labeled **derived** below are arithmetic performed on numbers in those
CSVs. They are not extra measurements.

---

## 1. Five ideas to know first

### PE

A processing element, or **PE**, owns part of the distributed vectors and
performs work on that part. This experiment always uses 4 PE rows and 6 PE
columns:

```text
4 rows * 6 columns = 24 PEs
```

### Local `z`

Each PE owns `z` consecutive vector values. `z` is therefore the local vector
length, or the amount of vector data stored on one PE.

The PE count stays 24, so the global number of unknowns is:

```text
N = PE count * values per PE
  = 24 * z
```

Doubling `z` doubles `N` while leaving the physical PE rectangle unchanged.

### SpMV

**SpMV** means sparse matrix-vector multiplication:

```text
y = A*x
```

The matrix is sparse, so the calculation uses its nonzero entries rather than
every possible matrix entry. A Krylov solver repeatedly applies `A` through
SpMV.

### Vector update, or AXPY-like pass

An AXPY has the form:

```text
y <- alpha*x + y
```

CG and BiCGStab also use closely related updates involving two or three
vectors. The experiment counts each complete traversal that updates a vector
as one **vector-update pass**.

### Dot product and global reduction

A dot product is:

```text
x dot y = sum_i x[i]*y[i]
```

Each PE can first form a partial sum from its local values. Those partial sums
must then be combined into one solver-wide scalar. The CSV calls that combine
a **global reduction**. The CSV's `total_global_reductions` field counts these
solver-region dot-product reductions. They matter because they add
communication and a synchronization point; they are not interchangeable with
cheap scalar arithmetic.

There is one additional full-grid allreduce to know about. Before the device
timer begins, the driver calls `f_sync` to synchronize the participating PEs;
`f_tic` starts the timestamp only afterward. This pre-timer synchronization is
not a solver dot product, is not included in the formulas or
`total_global_reductions`, and is not included in `device_cycles` or
`device_runtime_us`. Thus a reported count of 19 means 19 timed solver-region
dot-product reductions, not 20 reductions hidden inside the timed solve.

---

## 2. What fixed-grid scaling means

This is a **local-length sweep at a fixed PE grid**:

```text
PE rectangle: fixed at 4 by 6
PE count:     fixed at 24
local z:      4 -> 8 -> 16 -> 32
global N:     96 -> 192 -> 384 -> 768
```

It is not strong scaling, because the global problem is not held fixed while
the PE count grows. It is not weak scaling, because the work per PE is not held
fixed while the PE count grows. The PE count does not grow at all.

A precise name is **fixed-grid local-work scaling**: keep the machine
rectangle fixed and increase how much data each PE owns.

### Exact problem sizes

| Local `z` | PEs | `N = 24z` | Matrix nonzeros | SPD 2-norm condition estimate |
|---:|---:|---:|---:|---:|
| 4 | 24 | 96 | 544 | 7.425272706739302 |
| 8 | 24 | 192 | 1,136 | 8.678957024523578 |
| 16 | 24 | 384 | 2,320 | 9.180697609117964 |
| 32 | 24 | 768 | 4,688 | 9.335420972301565 |

For every row, the per-solver CSV records exact symmetry, a successful
Cholesky SPD check, and `matrix_spd_verified=True`.

### What stayed fixed

The frozen CSVs directly show that these controls stayed fixed:

- grid: 4-by-6, with height 4, width 6, and 24 PEs;
- relative tolerance factor `eps=0.001`;
- maximum iteration count 20;
- matrix order equals both the row and column count;
- CG and BiCGStab receive the same problem fingerprint within each `z` pair;
- the SPD diagnostics match within each pair; and
- every solver row has successful exit codes and `sdk_success=True`.

These quantities changed:

- local `z`;
- global `N` and matrix nonzero count;
- the matrix fingerprint, because a different-sized matrix is a different
  problem;
- the condition estimate; and
- the absolute stopping threshold `tol`, because it is relative to `||b||2`.

| Local `z` | `||b||2` | Absolute `tol` | Relative `eps` |
|---:|---:|---:|---:|
| 4 | 547.298828125 | 0.547298828125 | 0.001 |
| 8 | 1541.9986572265625 | 1.5419986572265625 | 0.001 |
| 16 | 4352.9482421875 | 4.3529482421875 | 0.001 |
| 32 | 12299.9990234375 | 12.2999990234375 | 0.001 |

The phrase **same case** therefore means that CG and BiCGStab are paired on
the same `A` and problem fingerprint at one `z`. It does not mean that the
96-by-96 and 768-by-768 matrices are literally the same matrix.

---

## 3. CG and BiCGStab in one minute

Both methods iteratively solve:

```text
A*x = b
```

CG, or Conjugate Gradient, exploits the geometry of an SPD matrix. BiCGStab,
or Biconjugate Gradient Stabilized, supports a more general matrix class and
uses a more involved recurrence. On these SPD cases, both are mathematically
applicable, but their iterations do not cost the same amount.

The important question is not only:

> How many iterations did the solver complete?

It is also:

> What did each completed iteration require, and how many cycles did the whole
> measured region take?

---

## 4. Exact convergence, work, and device results

All eight solver rows report `convergence=converged` and `sdk_success=True`.

| `z` | Solver | Iterations | SpMVs | Solver-region dot-product reductions | Vector-update passes | Device cycles | Device runtime (`us`) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 4 | CG | 9 | 10 | 19 | 27 | 47,561 | 55.95411764705883 |
| 4 | BiCGStab | 6 | 13 | 31 | 36 | 61,970 | 72.90588235294118 |
| 8 | CG | 9 | 10 | 19 | 27 | 59,180 | 69.62352941176472 |
| 8 | BiCGStab | 6 | 13 | 31 | 36 | 77,222 | 90.84941176470589 |
| 16 | CG | 10 | 11 | 21 | 30 | 90,811 | 106.8364705882353 |
| 16 | BiCGStab | 6 | 13 | 31 | 36 | 107,723 | 126.73294117647059 |
| 32 | CG | 10 | 11 | 21 | 30 | 141,961 | 167.0129411764706 |
| 32 | BiCGStab | 6 | 13 | 31 | 36 | 168,726 | 198.50117647058826 |

### Answer first

BiCGStab uses fewer iterations in all four cases: 6 instead of 9 or 10. CG
nevertheless uses fewer SpMVs, fewer reported solver-region dot-product
reductions, fewer vector passes, and fewer device cycles in every case.

The paired CSV records the following exact ratios:

| `z` | `BiCGStab cycles / CG cycles` | CG cycle-savings fraction |
|---:|---:|---:|
| 4 | 1.3029583061752277 | 0.23251573341939646 |
| 8 | 1.3048665089557283 | 0.233638082411748 |
| 16 | 1.1862329453480305 | 0.15699525635193967 |
| 32 | 1.1885376969731123 | 0.15862996811398367 |

A ratio above 1 in the middle column means BiCGStab consumed more cycles than
CG. A savings fraction of `0.23251573341939646`, for example, means CG used
that fraction fewer cycles than BiCGStab in the `z=4` pair.

---

## 5. Why iterations alone mislead

For `k` completed iterations, the work formulas represented in the frozen
tables are:

| Solver | Total SpMVs | Total solver-region dot-product reductions | Total vector-update passes |
|---|---:|---:|---:|
| CG | `1+k` | `1+2k` | `3k` |
| BiCGStab | `1+2k` | `1+5k` | `6k` |

The leading 1s account for work before the repeated iteration body. The
per-iteration slopes reveal the main difference:

- one CG iteration adds 1 SpMV, 2 solver-region dot-product reductions, and 3
  vector passes;
- one BiCGStab iteration adds 2 SpMVs, 5 solver-region dot-product reductions,
  and 6 vector passes.

These formulas intentionally exclude the one pre-timer `f_sync` allreduce
described above. Adding that call to the formula would misstate both the CSV
field and the timed solver work.

### At `z=4` and `z=8`

CG completes 9 iterations:

```text
SpMVs      = 1 + 9   = 10
dot reductions = 1 + 2*9 = 19
passes     = 3*9     = 27
```

BiCGStab completes 6 iterations:

```text
SpMVs      = 1 + 2*6 = 13
dot reductions = 1 + 5*6 = 31
passes     = 6*6     = 36
```

Thus, 9 cheaper iterations perform less total listed work than 6 more
expensive iterations.

### At `z=16` and `z=32`

CG needs one extra iteration, so its totals become 11 SpMVs, 21 solver-region
dot-product reductions, and 30 passes. Those totals remain below BiCGStab's
13, 31, and 36.

This is why **iteration count is a convergence statistic, not a runtime
model**. To reason about performance, translate iterations into work and then
check measured cycles.

---

## 6. Recursive residual, fresh residual, and backward error

### Residual

For a returned solution `x`, the residual is:

```text
r = b - A*x
```

It measures how well `x` satisfies the linear equation.

### Recursive residual

An iterative solver maintains and updates a residual as part of its
recurrence. The CSV calls its normalized size
`recursive_relative_residual_l2`. This is the quantity associated with the
solver's stopping state.

### Fresh residual

A **fresh residual** is recomputed from the returned solution:

```text
r_fresh = b - A*x_returned
fresh relative L2 residual = ||r_fresh||2 / ||b||2
```

Fresh recomputation is valuable because floating-point updates can make the
recursive residual drift away from `b-A*x`.

### Backward error

The recorded relative normwise backward error is:

```text
eta = ||r_fresh||inf
      -----------------------------------------
      ||A||inf*||x||inf + ||b||inf
```

It asks: relative to the scale of the matrix, solution, and right-hand side,
how large a perturbation would explain the returned answer? It is not the same
as the distance from the exact solution.

### Exact numerical-quality results

| `z` | Solver | Recursive relative L2 residual | Fresh relative L2 residual | Relative backward error |
|---:|---|---:|---:|---:|
| 4 | CG | 0.0004375906141848924 | 0.0004376076260184018 | 0.00010475921339273467 |
| 4 | BiCGStab | 0.000312133071859304 | 0.00031214535652143233 | 0.00008663175470714623 |
| 8 | CG | 0.0009343632217965859 | 0.0009343923645509339 | 0.00028702904500670545 |
| 8 | BiCGStab | 0.0006886939424996827 | 0.0006886965708817321 | 0.0002344177955791133 |
| 16 | CG | 0.0007579554387883723 | 0.0007579592687744584 | 0.000267362579871146 |
| 16 | BiCGStab | 0.0009753402588504895 | 0.0009753460397875303 | 0.0002681039625515542 |
| 32 | CG | 0.0007021431888484887 | 0.0007021412720742454 | 0.0003217213724061011 |
| 32 | BiCGStab | 0.0008729490378450988 | 0.0008729518092237255 | 0.000245925344900527 |

Every recursive and fresh relative residual in the table is below the common
relative threshold `0.001`. The recursive and fresh values are close, but not
identical. That is the expected reason to preserve both columns.

Do not read the table as a contest to produce the smallest final residual.
Both methods stop after crossing a threshold; the final step can overshoot
that threshold by different amounts. A smaller final residual does not, by
itself, prove a better solver or a faster solve.

---

## 7. How to interpret cycles, device runtime, and wall time

### Device cycles are the direct device-work measurement

The `device_cycles` column counts the timed device region. Lower is better
when comparing the two matched solvers under the same case and timing scope.

### Device runtime is cycle-derived

Every frozen row satisfies:

```text
device_runtime_us = device_cycles / 850
```

up to the displayed floating-point rounding. For example:

```text
z=32 CG: 141,961 / 850 = 167.0129411764706 us
```

The cycle count and device microseconds are therefore two units for the same
measurement, not two independent timing trials.

### Wall-time columns cover a different scope

The per-solver CSV separately records `compile_seconds`, `run_wall_seconds`,
and `total_wall_seconds`. For the same `z=32` CG row, they are:

```text
device region:  167.0129411764706 us
compile:        7.758682 s
run wall:       28.494133 s
total wall:     36.259876 s
```

Those values are not contradictory. Microseconds and seconds refer to
different scopes. Compilation and host-side execution are outside the narrow
device-cycle measurement. Use device cycles for the matched solver comparison
in this lesson; preserve wall time as operational provenance.

---

## 8. What grew as `z` grew?

From `z=4` to `z=32`:

```text
local z growth = 32/4  = 8x
global N growth = 768/96 = 8x
```

The measured cycle growth was smaller than 8x:

```text
CG:       141,961 / 47,561 = approximately 2.98481949496436x
BiCGStab: 168,726 / 61,970 = approximately 2.72270453445215x
```

That is the specific sense in which the observed growth is **sublinear over
this measured interval**: the problem order grew by 8x while device cycles
grew by less than 3x.

This does not mean that an 8x larger problem is universally less than 3x as
expensive. A useful conceptual model is:

```text
measured cycles = fixed cost + size-dependent local work + collective work
```

If a substantial fixed cost is present, increasing `z` can amortize it, so
total cycles grow more slowly than `N` over a short range. The CSV summaries
do not isolate those components, so this is an explanation of how sublinear
growth can occur, not a measured attribution of the cause.

Other details also change across the sweep: the matrix itself grows, the
nonzero count and condition estimate change, and CG moves from 9 to 10
iterations. The observed curve is the combined result.

### Why this is not a general scaling law

The frozen evidence contains:

- only four local lengths;
- only one 4-by-6 PE rectangle;
- one matched CG/BiCGStab pair at each length, with no repeated-run
  distribution;
- one matrix family and one relative tolerance; and
- no measurements beyond `z=32`.

Therefore, the defensible conclusion is descriptive:

> On these four fixed-24-PE cases, both solvers' cycles grew sublinearly
> relative to the 8x increase in `N`, and CG used fewer cycles at every tested
> `z`.

Do not extrapolate a power law, predict arbitrary `z`, infer PE-count scaling,
or claim physical-system performance from this table alone.

---

## 9. Worked calculations

### Worked example A: map local `z` to global `N`

For `z=16`:

```text
N = 4*6*16
  = 24*16
  = 384
```

The frozen row reports `matrix_rows=384` and `matrix_cols=384`.

### Worked example B: translate iterations into work

At `z=8`, CG completes `k=9` iterations:

```text
1+k   = 10 SpMVs
1+2k  = 19 solver-region dot-product reductions
3k    = 27 vector-update passes
```

At the same `z`, BiCGStab completes `k=6` iterations:

```text
1+2k  = 13 SpMVs
1+5k  = 31 solver-region dot-product reductions
6k    = 36 vector-update passes
```

All six outputs match the corresponding paired CSV row.

### Worked example C: compute one backward error

For `z=4` CG, the per-solver CSV records:

```text
||r_fresh||inf = 0.06586599349975586
||A||inf       = 16.0
||x||inf       = 33.29606246948242
||b||inf       = 96.0
```

Therefore:

```text
denominator = 16.0*33.29606246948242 + 96.0
            = 628.73699951171872

eta = 0.06586599349975586 / 628.73699951171872
    = approximately 0.00010475921339273467
```

That matches the recorded relative backward error.

### Worked example D: compare matched cycle counts

At `z=8`:

```text
cycles avoided by CG = 77,222 - 59,180
                     = 18,042

CG savings fraction = 18,042 / 77,222
                    = 0.233638082411748
```

The exact savings fraction is already recorded in the paired CSV.

### Worked example E: distinguish growth from speedup

CG goes from 47,561 cycles at `N=96` to 141,961 cycles at `N=768`.
That is a within-solver size-growth comparison. It is not a speedup, because
the PE count did not increase and the problem did not stay fixed.

By contrast, 47,561 CG cycles versus 61,970 BiCGStab cycles at the same `z=4`
is a matched solver comparison.

---

## 10. A disciplined way to read any solver-scaling table

Use this order:

1. **Check identity.** Did both solvers receive the same case? Here, every
   pair has a matching fingerprint and matching SPD diagnostics.
2. **Check success.** Did both actually converge and pass validation? All
   eight rows did.
3. **Check numerical quality.** Compare the common relative criterion, fresh
   residual, and backward error.
4. **Translate iterations into work.** Use the solver-specific formulas.
5. **Compare matched cycles.** Do not substitute iteration count for timing.
6. **Study growth within each solver.** Keep solver identity separate from
   problem-size growth.
7. **State limitations before extrapolating.** Four single measurements are
   observations, not a general law.

---

## 11. Retrieval practice

Try these without scrolling upward.

1. How many PEs participate, and which quantity changes across the sweep?
2. What is the formula connecting `z` and `N`?
3. Is this strong scaling, weak scaling, or fixed-grid local-work scaling?
4. Which solver uses fewer iterations in every recorded pair?
5. Which solver uses fewer SpMVs and reported solver-region dot-product
   reductions in every recorded pair?
6. Why can 10 CG iterations be cheaper than 6 BiCGStab iterations?
7. What is the difference between a recursive residual and a fresh residual?
8. What question does backward error answer?
9. Are device cycles and device microseconds independent measurements here?
10. Why is less-than-3x cycle growth under 8x `N` growth not a universal law?

<details>
<summary>Retrieval answers</summary>

1. There are 24 PEs in a fixed 4-by-6 rectangle; local `z` changes.
2. `N=24z`.
3. Fixed-grid local-work scaling.
4. BiCGStab: 6 iterations in every pair.
5. CG.
6. In this implementation a CG iteration adds 1 SpMV, 2 solver-region
   dot-product reductions, and 3 vector passes, while a BiCGStab iteration adds
   2, 5, and 6.
7. The solver updates the recursive residual through its recurrence; the fresh
   residual is recomputed as `b-A*x_returned`.
8. It measures the residual relative to the scales of `A`, `x`, and `b`, or
   how small a relative perturbation can explain the answer.
9. No. The CSV device microseconds equal cycles divided by 850.
10. There are only four sizes, one grid, and one pair per size; fixed and
    size-dependent costs are not isolated, and extrapolation was not measured.

</details>

---

## 12. Exercises

### Exercise 1: reconstruct a row

Use the work formulas and the recorded `z=32` iteration counts to reconstruct
the SpMV, solver-region dot-product-reduction, and vector-pass totals for both
solvers. Then check your answer against the exact-results table.

### Exercise 2: compare convergence and accuracy

At `z=16`, identify:

- which solver uses fewer iterations;
- which has the smaller fresh relative L2 residual;
- whether both satisfy `eps=0.001`; and
- whether those facts alone determine which has fewer device cycles.

### Exercise 3: calculate cycle savings

At `z=4`, subtract CG cycles from BiCGStab cycles. Divide by BiCGStab cycles
and compare your result with the paired CSV's savings fraction.

### Exercise 4: explain a non-contradiction

Write two sentences explaining why `167.0129411764706 us` of device time and
`36.259876 s` of total wall time can both be correct for the `z=32` CG row.

### Exercise 5: design stronger evidence

Design a follow-up that tests whether the observed sublinear growth repeats.
Specify what you would hold fixed, which extra `z` values you would add, how
many repetitions you would run, and which numerical and timing fields you
would preserve.

<details>
<summary>Exercise answers and guidance</summary>

1. CG at `k=10`: 11 SpMVs, 21 solver-region dot-product reductions, 30 passes.
   BiCGStab at `k=6`: 13 SpMVs, 31 solver-region dot-product reductions, 36
   passes. The separate pre-timer synchronization is excluded from both
   counts.
2. BiCGStab uses fewer iterations. CG has fresh relative L2 residual
   `0.0007579592687744584`, smaller than BiCGStab's
   `0.0009753460397875303`. Both are below `0.001`. These facts do not predict
   cycles by themselves; the measured values are 90,811 for CG and 107,723
   for BiCGStab.
3. `61,970-47,561=14,409` cycles. `14,409/61,970` equals the recorded
   `0.23251573341939646` savings fraction.
4. Device time covers the cycle-counted device region. Total wall time covers
   the broader command scope, including separately recorded compile and run
   wall time.
5. A strong answer keeps the 4-by-6 grid, solver settings, and problem family
   fixed; adds predeclared smaller and larger local lengths; repeats each cell;
   and preserves convergence, iterations, fresh residual, backward error,
   work counts, cycles, and separate wall-time scopes.

</details>

---

## 13. Takeaways

1. A fixed 4-by-6 grid contains 24 PEs, so `N=24z`.
2. Increasing `z` grows the local work and global problem while the PE grid
   stays unchanged.
3. BiCGStab converged in fewer iterations, but CG performed less total listed
   work and used fewer cycles in every matched SPD case.
4. Iterations are not equal-cost units. Always account for SpMVs, timed
   solver-region dot-product reductions, and vector-update passes.
5. A fresh residual checks the returned solution directly; backward error
   puts that residual in problem-scale context.
6. Device runtime is a unit conversion of device cycles in these CSVs, while
   wall time covers a broader scope.
7. The less-than-3x observed cycle growth under an 8x increase in `N` is a
   useful observation, not a universal scaling law.
8. The strongest conclusion is the narrow one supported by the frozen data:
   for these four fixed-grid SPD pairs, CG used fewer cycles than BiCGStab and
   both solvers met the recorded numerical checks.

## Evidence links

- [Frozen solver summary](../../experiments/009_cg_bicgstab_spd_scaling/final-scaling-results-13.60.206.210-20260720/results/solver_summary.csv)
- [Frozen paired summary](../../experiments/009_cg_bicgstab_spd_scaling/final-scaling-results-13.60.206.210-20260720/results/paired_summary.csv)
