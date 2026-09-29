# Solutions and instructor keys

Use these after making a written attempt. A correct answer that you cannot
explain without looking is not yet mastered.

## Lab keys

### Lab 1

```text
A*x = [5,3,13]^T
r = b-A*x = [1,-1,-1]^T
||r||1 = 3
||r||2 = sqrt(3)
||r||inf = 1
nnz(A) = 6
xi = r·r = 3
sqrt(xi) = sqrt(3)
```

Residual is computable from available data. Forward error needs a trusted exact
solution. Conditioning controls how residual size translates into error bounds.

### Lab 2

- AXPY: `[6,-3,5]^T`.
- Dot: `4-2-3=-1`.
- ADD reduction of `[3,5,7,9]`: `24` at the root/destination.
- ADD allreduce: `24` at every PE.
- BiCGStab generalized AXPYs:

```text
s = (-alpha)*v + r
x = alpha*p + x; x = omega*s + x
p = (-omega)*v + p; p = beta*p + r
```

### Lab 3: CG

For `A=[[4,1],[1,3]]`, `b=[1,2]`, `x0=0`:

```text
r0=p0=[1,2]
q0=A*p0=[6,7]
alpha0=5/20=1/4
x1=[1/4,1/2]
r1=[-1/2,1/4]
beta0=(5/16)/5=1/16
p1=[-7/16,3/8]
q1=A*p1=[-11/8,11/16]
alpha1=(5/16)/(55/64)=4/11
x2=[1/11,7/11]
r2=0
```

The matrix is SPD and exact-arithmetic CG finishes in two iterations.

For the official SDK coefficients, opposite off-diagonal pairs are equal and
the diagonal is sufficiently positive. The two baseline matrices are SPD, so
CG is valid for them. The dedicated third driver makes west/east unequal and
successfully exercises a genuinely nonsymmetric system.

### Lab 4: BiCGStab

For `A=[[4,1],[2,3]]`, `b=[1,2]`, `x0=0`:

| Quantity | Result | Type |
|---|---|---|
| `rho` | `5` | dot/global scalar |
| `v` | `[6,8]^T` | SpMV |
| `alpha` | `5/22` | scalar from dot |
| `s` | `[-4/11,2/11]^T` | AXPY |
| `t` | `[-14/11,-2/11]^T` | SpMV |
| `omega` | `13/50` | two dots/global scalars |
| `x1` | `[73/550,138/275]^T` | AXPY passes |
| `r1` | `[-9/275,63/275]^T` | AXPY |
| `rho_new` | `117/275` | dot/global scalar |
| `beta` | `117/1573` | scalar arithmetic |

`b-A*x1` equals `r1`. The exact solution is `[0.1,0.6]^T`, so forward error is
`[-0.032727...,0.0981818...]^T`, not the residual.

### Lab 5

Row reductions produce `6` and `15` on the right edge. Last-column reduction
produces `21` at the bottom-right PE. After upward and westward broadcast, all
six PEs hold `21`. A row-only bug leaves the two rows with `6` and `15`. No phase
requires equal width and height.

### Lab 6

The canonical evidence map is [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md).
Expected counts:

```text
initialization: 1 SpMV, 1 solver dot/allreduce
one full iteration: 2 SpMVs, 6 FMAC passes, 5 solver dot/allreduces
six iterations: 13 SpMVs, 36 FMAC passes, 31 solver dot/allreduces
```

An additional synchronization allreduce occurs outside the solver count.

### Lab 7

Expected final values are in
[RESULTS_INTERPRETATION.md](RESULTS_INTERPRETATION.md). A passing memo must state
that `sqrt(xi)` is recursive, the independent residual check is L∞, host/WSE is
a discrepancy, allreduce spans the rectangle, and wall time is not device time.

## Exercise solutions

### A. Foundations

1. `x` has length 4; `A*x` has length 7.
2. For `A=[[a,b],[c,d]]`, `x=[x0,x1]^T`, `b=[b0,b1]^T`:
   `a*x0+b*x1=b0` and `c*x0+d*x1=b1`.
3. `[4,-2,6]^T`.
4. Equality states a relationship. Algorithmic assignment computes a new
   state from the old state and overwrites/stores it.
5. f32 rounds values; exact zeros, orthogonality, and finite-step termination
   can become approximate in real execution.

### B. Residual, error, and norms

6. `A*x=[4,3]^T`; `r=[1,1]^T`.
7. `||r||1=2`, `||r||2=sqrt(2)`, `||r||inf=1`.
8. `xi=2`; `sqrt(xi)=sqrt(2)`.
9. `e=x*-x=[0.2,0.4]^T`.
10. `A`, `b`, and current `x` are known; `x*` is generally unknown.
11. No. Poor conditioning can amplify the relation from residual to forward
    error.

### C. Sparse kernels

12. Seven nonzeros.
13. `[2,4,7]^T`.
14. It applies every sparse row and produces a vector; a single dot produces
    one scalar.
15. `[0,-1,2]^T`.
16. `4-2-3=-1`.
17. SpMV: vector. AXPY: vector. Dot: scalar.
18. Each nonzero often needs matrix metadata/value and vector data, so bytes
    moved per arithmetic operation are high.

### D. Stencil and matrix size

19. Center, west/east, north/south, bottom/top; equivalently center and ±x, ±y,
    ±z.
20. Some neighbor coordinates fall outside the domain.
21. For width 3, height 4, z 5: `N=60`. Neighbor edges are
    `2*4*5 + 3*3*5 + 3*4*4 = 40+45+48=133`; `nnz=60+2*133=326`.
22. `N=125`; edges are `100+100+100=300`; `nnz=125+600=725`.
23. The device holds a fixed seven-coefficient stencil per PE and communicates
    known neighbors; it does not traverse arbitrary CSR row pointers/indices.

### E. Collectives

24. Sum is `21`. Reduce leaves it at the destination; allreduce returns `21` to
    all six participants.
25. Row sums `6` and `15`; bottom-right global sum `21`; broadcast produces six
    copies of `21`.
26. Bottom-right PE.
27. Top row `6`, bottom row `15`.
28. They update pieces of one distributed mathematical vector. Different
    scalars would destroy a coherent global recurrence.
29. No. It is one routing phase followed by column aggregation and broadcast.
30. The successful 4 × 6 configuration.

### F. Solver choice and CG

31. `A=A^T` and `z^T A z>0` for every nonzero `z`: symmetric with strictly
    positive quadratic energy.
32. a. CG. b. MINRES. c. BiCGStab. d. GMRES is a common first candidate.
33. Its orthogonality, A-conjugacy, energy minimization, and positive-denominator
    arguments rely on SPD structure.
34. One SpMV, about two dot/global reductions, and roughly three vector updates
    in the conventional recurrence.
35. No. The A-norm of error has the cleaner monotonic property under exact SPD
    assumptions.
36. No. Solver name does not classify generated data.
37. Symmetric positive definite for these boundary conditions/diagonal values;
    opposite edge coefficients match and the diagonal supplies positivity.

### G. BiCGStab recurrence

38. `r_hat`: fixed shadow residual; `rho`: shadow/current coupling; `p`: search
    direction; `v=A*p`; `s`: residual after the alpha correction; `t=A*s`;
    `omega`: one-dimensional residual-minimizing stabilization scalar.
39. `v=A*p` and `t=A*s`.
40. `r_hat·v`, `t·s`, `t·t`, `r_hat·r`, and `r·r`.
41. `s=r-alpha*v`; two passes for `x+=alpha*p` and `x+=omega*s`;
    `r=s-omega*t`; `p-=omega*v`; `p=r+beta*p`.
42. It defines the fixed shadow space used by the biorthogonal recurrence.
43. Expand `f(omega)=(s-omega*t)^T(s-omega*t)`:
    `s^Ts-2*omega*t^Ts+omega^2*t^Tt`. Set derivative
    `-2*t^Ts+2*omega*t^Tt=0`, yielding `(t·s)/(t·t)`.
44. The correction often smooths BiCG-like behavior, but residuals can still
    rise, stagnate, or encounter zero/tiny denominators.
45. Tiny `r_hat·r`, `r_hat·v`, `t·t`, or `omega`.
46. If `s` already converged, update `x+=alpha*p` and avoid unnecessary SpMV;
    if `s=0`, computing omega could create `0/0`.
47. No.

### H. Operation counts

48. `SpMV=1+2k`; iterative FMAC passes `=6k`; solver dots/allreduces `=1+5k`.
49. `13`, `36`, and `31`.
50. It synchronizes timestamps before the algorithm; it is not a numerical
    recurrence dot.
51. Independent dots can be packed into one vector allreduce or communication
    can be fused/pipelined while computing the same mathematics.

### I. Code reading

52. `run.py`.
53. `src/kernel.csl` for the host-driven path.
54. `benchmark-libs/stencil_3d_7pts`.
55. `benchmark-libs/allreduce`.
56. `src/blas.csl:184–193`.
57. It copies and prints `xi` every iteration, exposing the convergence history.
58. It launches `kernel_bicgstab.csl`, whose state machine keeps the recurrence
    on device rather than issuing every phase from the host.
59. No. The WSE path lacks comprehensive denominator guards and the standard
    intermediate-`s` early exit.

### J. Results

60. Yes: both stopped at `k=6<20` and recursive `xi<=tol^2`.
61. `sqrt(0.280983359)=0.530078634` and
    `sqrt(1.127769947)=1.061965135`.
62. Approximately `0.530079/811.711=6.53e-4` and
    `1.06197/1541.999=6.89e-4`.
63. The host freshly computes `r=b-A*x`, its L∞ norm, and the L∞ normwise
    backward error.
64. It compares two approximate implementations, neither necessarily exact.
65. `cycles/time_us≈850` cycles/µs = 850 MHz.
66. Device time is the counter-derived solver region. Wall time includes
    compilation, simulator/runtime startup, transfers, validation, and logging.
67. Global problem is not held constant, and PE count even decreases by one.
68. Work per PE, shape, and total size do not scale in a controlled proportional
    design.
69. It supports that independent width and height work and the full collective
    completes on a non-square rectangle.
70. It does not formally prove every dimension, performance scaling, or a
    nonsymmetric capability test.

### K. Debugging scenarios

71. No. Inspect later progress, thresholds, coefficients, and NaN/Inf.
72. Last-column reduction or subsequent broadcast.
73. `xi=||r||2^2`; the norm is `sqrt(0.25)=0.5`.
74. Verify matched problem/initial guess/tolerance, transfer layout/order, stale
    artifacts, recursive-residual drift, and raw host/WSE vectors.
75. BiCGStab near-breakdown. Guard denominators, verify scale/data, recompute a
    true residual, consider restart/preconditioning/different solver.
76. Suspect a stale build or driver reading a different output directory;
    compare command, parameters, timestamps, and ELF path.
77. The log's 69,223/77,222 cycles and 81.44/90.85 µs explicitly identify
    device time; the script's roughly 24 seconds is a separate wall metric.

### L. Experiment design

78. Compare 4 × 6, 3 × 8, and 2 × 12 if supported; keep 24 PEs, `zDim`,
    coefficients, tolerance, driver, and repetitions fixed.
79. Fix one rectangle, coefficients, tolerance, and driver; vary only `zDim`;
    report unknowns/nnz, iterations, cycles, time, and normalized metrics.
80. Repetition estimates variability and prevents one startup/noise event from
    being mistaken for a stable difference.
81. Same matrix, RHS, initial guess, precision, preconditioner, stopping rule,
    timing boundary, validation, and repetitions. Compare operations as well as
    iterations/time.
82. Make opposite neighbor coefficients unequal, keep a safely dominant
    center, build a matching host CSR operator, validate against a trusted host
    solver, and guard breakdowns. The completed controlled case uses west
    `-0.75`, east `-1.25`, and center `6+j`; their average keeps the original
    symmetric part unchanged.
83. Example: “The official f32 BiCGStab path built and passed on 5 × 5 and 4 × 6
    PE grids, converging in six iterations with small backward error. Source and
    the non-square run show one allreduce across the entire PE rectangle.
    Because size, local z, and topology all changed, the timings do not establish
    a scaling law.”

### M. Teach-back

84. A 7-point stencil defines each sparse matrix row from center and six
    neighbors. A PE owns one local z-line and communicates x/y neighbors during
    SpMV. The PE computes a local dot contribution. Row and column reduction
    combine all contributions. Broadcast returns the global scalar to every PE
    so all parts use one BiCGStab coefficient.
85. CG is a cheaper short-recurrence Krylov method whose theory requires SPD.
    BiCGStab uses two SpMVs and more global dots to support general
    nonsymmetric matrices without explicit `A^T`. BiCGStab can oscillate or
    break down; for these SPD benchmark matrices CG would also be valid.
86. A correct drawing marks AXPYs/local dots as local, stencil x/y exchange as
    neighbor communication, and each dot's ADD allreduce as global.
87. Every `allreduce()` runs row reduce, last-column reduce, then broadcast;
    those phases cover every width-height coordinate and return one result to
    all PEs.
88. The solver is general, but the coefficient generator used by the two
    official-driver runs produces SPD matrices. The later dedicated third run
    uses unequal west/east coefficients and is a validated nonsymmetric test.
