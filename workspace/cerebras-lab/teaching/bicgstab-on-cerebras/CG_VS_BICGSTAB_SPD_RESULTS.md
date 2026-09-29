# Teaching lesson: CG versus BiCGStab on the same SPD systems

## Learning goal

By the end of this lesson, you should be able to explain why CG can take more
iterations than BiCGStab and still finish faster, and why CG is normally the
right first choice when a matrix is symmetric positive definite.

No prior numerical-linear-algebra knowledge is assumed.

## 1. The problem both solvers are trying to solve

We want a vector `x` that satisfies

`A x = b`.

- `A` is a matrix describing how unknowns interact.
- `x` is the unknown solution vector.
- `b` is the known right-hand side.

If `A` is large and sparse, storing all of it and using a direct factorization
can be expensive. An iterative solver starts with a guess `x0`, measures the
mistake, and improves the guess repeatedly.

The residual is

`r = b - A x`.

If `r` is zero, `x` solves the equation exactly. In floating-point arithmetic,
we stop when the residual is small enough.

## 2. What sparse and SpMV mean

A sparse matrix contains mostly zeros. Our matrices come from a 3-D
seven-point stencil: each grid point interacts with itself and up to six
neighbors. Only those nonzero interactions need to be stored or computed.

SpMV means **sparse matrix-vector multiplication**:

`y = A x`.

SpMV is the main “apply the physics/operator” step. It is typically more costly
than a simple local vector update because it gathers neighboring values and
multiplies by matrix coefficients; this experiment did not time the kernels in
isolation.

## 3. What AXPY means

AXPY is a vector update of the form

`y <- alpha * x + y`.

The name comes from “A times X plus Y.” Solver formulas use several close
relatives, such as scaling a vector, subtracting one vector from another, or
forming `p <- r + beta*p`. We count these as vector-update passes because every
local vector element must be read and/or written once.

AXPY-like work is local: each PE can update its own data without needing a
single scalar from the entire machine.

## 4. Dot products and global reductions

A dot product is

`x dot y = sum_i x[i] * y[i]`.

Each PE can compute a partial sum for its local elements. Those partial sums
then have to become one scalar for the whole PE rectangle. Combining them is a
**global reduction**.

In this SDK implementation, “global” means the whole 2-D participating
rectangle. The allreduce reduces along one PE dimension, then the other, and
distributes the final value. It does not leave a different answer in each PE
row or column.

Reductions matter because they synchronize distant PEs. A solver with many dot
products can spend more communication/synchronization work even if it takes
fewer mathematical iterations.

The work counts below refer to solver-region dot-product reductions. Each
driver also performs one rectangle-wide `f_sync` allreduce before `f_tic`.
That pre-timer synchronization is outside the reported reduction formulas,
`device_cycles`, and `device_runtime_us`.

## 5. What SPD means

SPD stands for **symmetric positive definite**.

Symmetric means

`A = A^T`.

Positive definite means

`x^T A x > 0` for every nonzero vector `x`.

Intuitively, an SPD matrix describes a bowl-shaped quadratic energy with one
unique minimum. That special geometry lets Conjugate Gradient make efficient,
non-redundant progress directions.

Our two matrices were checked in several ways:

- exact symmetry;
- positive diagonal-dominance margin;
- successful Cholesky factorization;
- positive minimum eigenvalue.

Their condition numbers were about 7.94 and 8.68, so neither was especially
ill-conditioned.

## 6. Conjugate Gradient in plain language

CG is specialized for SPD matrices. Each iteration:

1. applies `A` to the current search direction with one SpMV;
2. uses dot products to choose a step length;
3. updates the solution and residual;
4. constructs a new search direction that is conjugate to earlier directions.

A simplified recurrence is:

```text
r0 = b - A*x0
p0 = r0

repeat:
    Ap    = A*p
    alpha = (r dot r) / (p dot Ap)
    x     = x + alpha*p
    r_new = r - alpha*Ap
    beta  = (r_new dot r_new) / (r dot r)
    p     = r_new + beta*p
```

For the measured implementation, one CG iteration costs approximately:

- 1 SpMV;
- 2 solver-region full-rectangle dot-product reductions;
- 3 vector-update passes.

CG is elegant and cheap, but its guarantees require SPD structure.

## 7. BiCGStab in plain language

BiCGStab means **Biconjugate Gradient Stabilized**. It is designed for the more
general case where `A` may be nonsymmetric.

It maintains extra vectors and scalar recurrences, constructs an intermediate
residual, applies the matrix twice, and uses a stabilization step to smooth the
often-irregular BiCG convergence path.

For the measured implementation, one BiCGStab iteration costs approximately:

- 2 SpMVs;
- 5 solver-region full-rectangle dot-product reductions;
- 6 vector-update passes.

That extra work buys generality. It is valuable when CG is mathematically
inapplicable, but it can be wasted overhead on an SPD problem.

## 8. Why iteration count is not runtime

Suppose solver A takes 9 cheap steps and solver B takes 6 expensive steps. You
cannot decide which is faster from 9 versus 6 alone.

Including initial residual construction, the operation formulas are:

| Solver | Total SpMVs after `k` steps | Solver-region dot-product reductions | Vector updates |
|---|---:|---:|---:|
| CG | `1 + k` | `1 + 2k` | `3k` |
| BiCGStab | `1 + 2k` | `1 + 5k` | `6k` |

At the observed stopping points:

| Solver | Iterations | SpMVs | Solver-region full-grid reductions | Vector updates |
|---|---:|---:|---:|---:|
| CG | 9 | 10 | 19 | 27 |
| BiCGStab | 6 | 13 | 31 | 36 |

CG takes 50% more iterations but still performs 23.1% fewer SpMVs and 38.7%
fewer reductions. This is the central lesson.

## 9. The actual matched results

| Case | Solver | Iterations | Device cycles | Device time (us) |
|---|---|---:|---:|---:|
| 5 x 5 PEs, z=5, N=125 | CG | 9 | 53,065 | 62.4294 |
| 5 x 5 PEs, z=5, N=125 | BiCGStab | 6 | 69,223 | 81.4388 |
| 4 x 6 PEs, z=8, N=192 | CG | 9 | 59,176 | 69.6188 |
| 4 x 6 PEs, z=8, N=192 | BiCGStab | 6 | 77,222 | 90.8494 |

CG used:

- 23.342% less device time on the 5 x 5 case;
- 23.369% less device time on the 4 x 6 case.

Equivalently, CG was about 1.3045x as fast on the first case and 1.3050x on the
second case in the measured device region.

## 10. Did both answers count as correct?

Yes. Both used the same stopping criterion:

`||r||2 <= 1e-3 * ||b||2`.

The final recursive relative L2 residuals were:

| Case | CG | BiCGStab |
|---|---:|---:|
| 5 x 5 PEs | 8.92065e-4 | 6.53038e-4 |
| 4 x 6 PEs | 9.34363e-4 | 6.88694e-4 |

BiCGStab's final values are smaller because its last step jumped farther below
the common threshold. The solver was not asked to stop at exactly `1e-3`.
Overshooting the threshold does not prove that one method is inherently more
accurate. The legacy BiCGStab records contain only the recursive `sqrt(xi)` L2
value; they do not contain a freshly recomputed L2 residual.

Fresh/recomputed infinity-norm residuals and relative backward errors were
also checked. Host and WSE solutions agreed to about `7.63e-6` or `1.53e-5` in
the infinity norm, depending on case.

## 11. Residual versus error

These ideas are related but not identical:

- **Residual:** how well the computed `x` satisfies `A*x=b`.
- **Forward error:** distance from the exact solution, `x - x_exact`.
- **Backward error:** smallest relative perturbation that would make the
  computed `x` an exact solution of a nearby problem.

A small residual is necessary evidence, but the matrix condition number affects
how residual translates into solution error. That is why the experiment
records condition numbers and backward errors rather than trusting the
recursive stopping scalar alone.

## 12. What was controlled, and what was not

Controlled:

- same two deterministic SPD systems;
- same `b`, zero `x0`, tolerance, and iteration cap;
- same f32 precision, SDK, WSE-3 simulator, PE grids, and local lengths;
- same stencil and full-rectangle allreduce code;
- official CSL kernels.

Important caveats:

- there is one simulator run per solver/case;
- device microseconds are derived from device cycles, so they are not an
  independent second measurement;
- the region is host driven and includes phase launches/residual transfers;
- this is not physical-wafer performance;
- archived wall-time fields are differently partitioned and therefore are not
  used to rank the solvers;
- old BiCGStab records lack stored A/b/x0 fingerprints. An independent
  reconstruction and matching generator diagnostics support problem identity.

## 13. The decision rule to remember

```text
Is A demonstrably symmetric positive definite?
    yes -> try CG first
    no  -> CG's assumptions do not hold; consider BiCGStab or another solver
```

Then compare solvers using:

1. convergence success;
2. residual and backward-error checks;
3. total SpMVs and solver-region dot-product reductions;
4. measured device cycles/time;
5. scaling and repeated measurements for any deployment claim.

Never choose from iteration count alone.

## 14. Self-check questions

1. What does `r = b - A*x` measure?
2. Why does a dot product become a global reduction on distributed PEs?
3. Does “global” here mean one PE row, one PE column, or the entire rectangle?
4. Why can CG use a cheaper recurrence than BiCGStab?
5. How can 9 CG iterations be faster than 6 BiCGStab iterations?
6. Does BiCGStab's smaller final residual prove it is always more accurate?
7. When would you reject CG even if it looked fast on these tests?

### Answers

1. How far the current `x` is from satisfying the equation.
2. Every PE owns only a partial sum; all partial sums must become one scalar.
3. The entire 2-D participating rectangle.
4. It exploits symmetry and positive definiteness; BiCGStab pays for handling
   nonsymmetry.
5. Each CG iteration uses half the SpMVs and far fewer reductions in this
   implementation, so total work is lower.
6. No. Both passed one threshold; BiCGStab simply overshot it farther.
7. When `A` is nonsymmetric, indefinite, or SPD cannot be established.

## 15. Evidence and next study step

Use the full technical record in
[`../../experiments/008_cg_vs_bicgstab_spd/COMPARISON_RESULTS.md`](../../experiments/008_cg_vs_bicgstab_spd/COMPARISON_RESULTS.md)
and the self-contained report in
[`../../experiments/008_cg_vs_bicgstab_spd/comparison/report/CG_vs_BiCGStab_SPD_report.html`](../../experiments/008_cg_vs_bicgstab_spd/comparison/report/CG_vs_BiCGStab_SPD_report.html).

The best next experiment is a scaling sweep over larger PE rectangles and a
range of condition numbers, followed by preconditioned CG and BiCGStab on
physical hardware.
