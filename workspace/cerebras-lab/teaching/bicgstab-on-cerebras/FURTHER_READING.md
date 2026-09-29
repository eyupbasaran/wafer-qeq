# Further reading: a guided path

This is a reading sequence, not a bibliography to consume all at once. Begin
with intuition, return to the SDK source while ideas are fresh, and defer the
original research paper until the algorithm no longer feels like a wall of
symbols.

## Stage 1 — build intuition

1. [Jonathan Shewchuk, *An Introduction to the Conjugate Gradient Method
   Without the Agonizing Pain*](https://www.cs.cmu.edu/~quake-papers/painless-conjugate-gradient.pdf)
   
   Read the geometric discussion of quadratic forms, steepest descent,
   conjugate directions, and CG. It is the best companion to the course's CG
   sections. Stop and reproduce the two-dimensional drawings yourself.

2. [Netlib, *Templates for the Solution of Linear
   Systems*](https://www.netlib.org/templates/templates.pdf)
   
   Read the short chapters on CG, BiCG, CGS, GMRES, and BiCGStab. Use it as an
   algorithm map: note matrix requirements, storage, matrix-vector products,
   inner products, and breakdown risks.

## Stage 2 — connect theory to this implementation

Read these local sources side by side with [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md):

1. `../../../sdk-examples-v2.10.0/benchmarks/bicgstab/run.py`
2. `../../../sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl`
3. `../../../sdk-examples-v2.10.0/benchmarks/bicgstab/src/layout.csl`
4. `../../../sdk-examples-v2.10.0/benchmarks/benchmark-libs/stencil_3d_7pts/`
5. `../../../sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/`

For every line, annotate one of four labels: local vector work, neighbor
communication, local scalar work, or global collective. Then annotate the
mathematical role: SpMV, AXPY/FMAC, dot, reduction, or scalar recurrence.

## Stage 3 — read the original method

[H. A. van der Vorst, *Bi-CGSTAB: A Fast and Smoothly Converging Variant of
Bi-CG for the Solution of Nonsymmetric Linear
Systems*](https://epubs.siam.org/doi/10.1137/0913035)

Read this only after you can explain the roles of `r_hat`, `rho`, `alpha`, `s`,
`omega`, and `beta` without looking them up. Focus first on the motivation for
the stabilization step and residual behavior. A full proof is not required for
practical mastery of the SDK example.

## Stage 4 — deepen numerical linear algebra

- [Yousef Saad, *Iterative Methods for Sparse Linear Systems*, second
  edition](https://epubs.siam.org/doi/book/10.1137/1.9780898718003) — Krylov
  theory, preconditioning, convergence, and nonsymmetric methods.
- [Anne Greenbaum, *Iterative Methods for Solving Linear
  Systems*](https://epubs.siam.org/doi/book/10.1137/1.9781611970937) — a more
  rigorous treatment of convergence and finite-precision behavior.

## A practical reading rule

Never read more than twenty minutes without producing something: a hand
calculation, a diagram, a code annotation, a prediction, or a testable claim.
Passive familiarity is not the same as being able to explain or debug a
solver.
