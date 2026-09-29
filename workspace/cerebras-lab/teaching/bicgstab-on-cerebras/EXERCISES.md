# Exercises

Do not open [SOLUTIONS.md](SOLUTIONS.md) until you have written an attempt.
Mark every answer with confidence `1–5`; low-confidence correct answers still
need retrieval practice.

## A. Foundations

1. If `A` is `7 × 4`, what length is `x` and what length is `A*x`?
2. Expand a 2 × 2 equation `A*x=b` into two scalar equations.
3. For `x=[2,-1,3]^T`, compute `2*x`.
4. Explain the difference between mathematical equality and an in-place
   assignment such as `x=x+alpha*p`.
5. What does f32 imply about exact arithmetic claims?

## B. Residual, error, and norms

Use:

```text
    [3 1]       [1]       [5]
A = [1 2],  x = [1],  b = [4]
```

6. Compute `A*x` and `r=b-A*x`.
7. Compute `||r||1`, `||r||2`, and `||r||inf`.
8. Compute `xi=r·r` and verify `sqrt(xi)=||r||2`.
9. If the exact solution is `x*=[1.2,1.4]^T`, compute forward error.
10. Explain why a residual is normally available while forward error is not.
11. Can a small residual guarantee a small forward error for every matrix?

## C. Sparse kernels

Use:

```text
    [ 4 -1  0]
A = [-1  4 -1]
    [ 0 -1  3]
```

12. Count `nnz(A)`.
13. Compute `A*[1,2,3]^T`.
14. Why is this operation called SpMV rather than a dot product?
15. For `alpha=-0.5`, `x=[2,4,-2]`, `y=[1,1,1]`, compute
    `y←alpha*x+y`.
16. Compute `[1,-2,3]·[4,1,-1]`.
17. Identify the output type of SpMV, AXPY, and dot: scalar or vector.
18. Why can SpMV be data-movement-limited even though it performs arithmetic?

## D. Stencil and matrix size

19. List all seven positions in a 3D 7-point stencil.
20. Why do boundary rows have fewer nonzeros?
21. Derive `N` and `nnz` for a `3 × 4 × 5` grid.
22. Verify `N=125` and `nnz=725` for `5 × 5 × 5`.
23. Explain why the WSE implementation is structured stencil SpMV rather than
    generic CSR SpMV.

## E. Collectives

24. Six PEs hold `[1,2,3,4,5,6]`. What is the ADD reduction result? What is the
    ADD allreduce result?
25. On a 2 × 3 rectangle, trace west-to-east row reduction, last-column
    north-to-south reduction, and the broadcast.
26. Which PE first owns the full result?
27. What would every row hold after a row-only bug?
28. Why must `alpha`, `beta`, and `omega` be identical on every PE?
29. Does a row phase imply a row-scoped collective? Explain.
30. What runtime evidence shows the topology is not square-only?

## F. Solver choice and CG

31. Define SPD in symbols and words.
32. Choose CG, MINRES, GMRES, or BiCGStab as a first candidate for:
    a. SPD; b. symmetric indefinite; c. general nonsymmetric with limited
    memory; d. nonsymmetric where basis storage is acceptable.
33. Why does ordinary CG's theory fail for general nonsymmetric matrices?
34. List the main CG kernels per iteration.
35. Is the Euclidean residual norm guaranteed to decrease every CG iteration?
36. The benchmark is named BiCGStab. Does that prove its generated matrix is
    nonsymmetric?
37. From coefficients `west=east=-1`, `north=south=-1`,
    `bottom=top=-1`, and positive diagonal `6+j`, classify the generated
    matrix used in our runs.

## G. BiCGStab recurrence

38. Define `r_hat`, `rho`, `p`, `v`, `s`, `t`, and `omega` in words.
39. Write the two SpMVs in one full iteration.
40. Write the five dot products/allreduces in the SDK iteration.
41. Write the six FMAC/AXPY-style vector passes.
42. Why is `r_hat` fixed?
43. Derive `omega=(t·s)/(t·t)` by minimizing `||s-omega*t||2^2` with respect
    to `omega`.
44. Explain why “stabilized” does not mean monotonic or breakdown-free.
45. List four potential tiny-denominator failures.
46. Why does a robust implementation check `s` for convergence before `t=A*s`?
47. Does standard BiCGStab require an explicit `A^T` multiplication?

## H. Operation counts

48. Count solver SpMVs, iteration FMAC passes, and solver dot/allreduces for
    `k` completed SDK iterations including initialization.
49. Evaluate those formulas for `k=6`.
50. Why is the timing synchronization allreduce excluded from the solver count?
51. Why can another BiCGStab implementation legitimately report fewer than
    five synchronization points per iteration?

## I. Code reading

52. Which file generates coefficients and orchestrates the host-driven loop?
53. Which file owns the f32 phase functions?
54. Which library applies the stencil?
55. Which library performs the full-grid allreduce?
56. Where is the local dot computed before allreduce?
57. Why is the `run.py` path valuable for convergence auditing?
58. How does `device_run.py` differ conceptually?
59. Is the WSE path production-hardened against every BiCGStab breakdown?

## J. Results

Use the recorded table in [RESULTS_INTERPRETATION.md](RESULTS_INTERPRETATION.md).

60. Did both runs converge under the implementation's criterion?
61. Verify `sqrt(xi)` for both cases.
62. Compute the recursive relative L2 residual for both cases using the listed
    `||b||2`.
63. What is independently recomputed in L∞?
64. Why is host/WSE discrepancy not exact-solution error?
65. Infer the WSE clock rate from cycles and microseconds.
66. Explain the 81–91 µs versus 24 s difference.
67. Why are the two cases not a strong-scaling study?
68. Why are they not a clean weak-scaling study?
69. What does the successful 4 × 6 run support?
70. What does it not formally prove?

## K. Debugging scenarios

71. A residual grows for one iteration. Is that automatically failure?
72. All PEs in each row agree, but different rows disagree. Which collective
    phase is suspect?
73. `xi` is 0.25 but the learner says the residual norm is 0.25. Correct them.
74. The log says `SUCCESS!`, but host/WSE discrepancy is unexpectedly large.
    Name four checks.
75. `rho` is near zero. What class of problem is this and what actions are
    reasonable?
76. A configuration change produces identical logs and artifacts. What setup
    issue should be investigated?
77. A learner reports 24 seconds as BiCGStab device time. What evidence corrects
    the claim?

## L. Experiment design

78. Design an aspect-ratio study that changes PE shape but holds PE count and
    local work constant.
79. Design a local-z study on one fixed PE rectangle.
80. Why should timing experiments have at least three repetitions?
81. Which variables must match in a fair CG-versus-BiCGStab comparison?
82. How would you create a genuinely nonsymmetric stencil test without losing
    numerical validation?
83. Write a one-paragraph claim that the two official-driver baselines support,
    then state what the dedicated nonsymmetric run adds and one limitation.

## M. Teach-back

84. In five sentences, explain the path from a 7-point stencil to a global
    BiCGStab coefficient.
85. In three sentences, compare CG and BiCGStab.
86. Draw one iteration as a dataflow and mark local, neighbor, and global work.
87. Explain why this implementation's collective is a full rectangle even
    though its source contains row and column phases.
88. State the most important caveat about the benchmark matrix class.
