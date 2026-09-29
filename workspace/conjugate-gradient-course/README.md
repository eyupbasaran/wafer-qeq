# Conjugate Gradient Course

## Scope

This is a compact numerical linear algebra unit centered on Conjugate Gradient (CG), with Preconditioned Conjugate Gradient (PCG), BiCGStab, and the surrounding Krylov-solver landscape. We assume CG means **Conjugate Gradient** and PCG means **Preconditioned Conjugate Gradient**.

**Core study time:** approximately 15 hours  
**Recommended spaced review:** approximately 2 additional hours  
**Suggested pace:** three lessons per week for three weeks, or two lessons per week for five weeks.

## Learning outcomes

By the end of the unit, you should be able to:

- Explain CG geometrically, algebraically, and as an optimization method.
- Derive its update equations rather than memorize them.
- Work through small CG problems by hand.
- Implement matrix-free CG with sensible stopping criteria.
- Predict how eigenvalues and conditioning affect convergence.
- Diagnose when CG is inappropriate or failing.
- Explain preconditioning and implement PCG.
- Choose among CG, PCG, MINRES, GMRES, and BiCGStab.
- Understand BiCGStab well enough to use and troubleshoot it.

The assumed background is matrix-vector multiplication, dot products, and a basic notion of eigenvalues. Any gaps will be repaired during the opening diagnostic.

## Coursework schedule

| Part | Time | Main content | Central example | Evidence of mastery |
|---|---:|---|---|---|
| 0. Diagnostic and orientation | 30 min | Prerequisite check; why iterative solvers exist | Dense versus sparse systems | Short diagnostic |
| 1. Geometry of SPD systems | 75 min | Symmetric positive definite matrices, quadratic energy, gradients, norms | Elliptic contours in 2D | Explain why SPD matters |
| 2. Deriving CG | 120 min | Steepest descent, conjugate directions, residuals, CG recurrences | A small 2-by-2 SPD system | Derive and interpret one CG step |
| 3. CG by hand | 90 min | Complete iterations, orthogonality, conjugacy, exact termination | 2-by-2 then 3-by-3 SPD systems | Solve without looking up formulas |
| 4. Why CG converges | 90 min | Krylov subspaces, polynomial viewpoint, A-norm error, condition number, eigenvalue clustering | Diagonal matrices with controlled spectra | Predict relative convergence |
| 5. Practical CG | 90 min | Sparse and matrix-free implementation, stopping tests, finite precision, debugging | 1D Poisson equation | Build a reliable CG implementation |
| 6. PCG and preconditioning | 120 min | Coordinate transformation, PCG derivation, Jacobi and incomplete factorizations, symmetry requirements | Poisson with and without preconditioning | Explain and measure acceleration |
| 7. Solver landscape | 60 min | CG versus MINRES, GMRES, BiCG, CGS, and BiCGStab | SPD, indefinite, and nonsymmetric matrices | Choose a solver from matrix properties |
| 8. BiCGStab | 90 min | Bi-Lanczos intuition, stabilization, algorithm, breakdown and stagnation | Nonsymmetric convection-diffusion system | Trace and diagnose BiCGStab |
| 9. Comparative capstone | 150 min | Experiment design, convergence plots, residual interpretation, solver choice | Poisson plus convection-diffusion systems | Analysis and solver recommendation |

## Lesson rhythm

A typical 90-minute lesson uses this structure:

1. **Recall — 5 to 10 minutes:** answer a few questions without notes.
2. **Intuition — 10 to 15 minutes:** geometry, pictures, and motivation.
3. **Derivation — 20 to 25 minutes:** develop the equations one step at a time.
4. **Guided example — 20 minutes:** calculate together.
5. **Independent attempt — 15 to 20 minutes:** solve before seeing the answer.
6. **Exit check — 5 to 10 minutes:** short conceptual and computational questions.

After each lesson, spend 10 to 20 minutes on short exercises. The next day, do 5 to 10 minutes of retrieval practice without notes; one week later, do a 15 to 20 minute cumulative review.

## The CG spine

We will connect four views of the same problem:

\[
Ax=b.
\]

1. **Linear-system view:** find the solution of \(Ax=b\).
2. **Optimization view:** minimize
   \[
   f(x)=\frac12x^TAx-b^Tx.
   \]
3. **Geometric view:** move along mutually \(A\)-conjugate directions.
4. **Krylov view:** choose the best approximation from
   \[
   x_0+\mathcal K_k(A,r_0).
   \]

The goal is for these to become different views of one mechanism, rather than disconnected facts.

## Main examples

### Hand-worked SPD example

\[
A=\begin{bmatrix}4&1\\1&3\end{bmatrix},
\qquad
b=\begin{bmatrix}1\\2\end{bmatrix},
\qquad x_0=0.
\]

This example supports elliptic level sets, steepest descent versus CG, residual orthogonality, \(A\)-conjugate directions, and exact convergence in at most two iterations in exact arithmetic.

### Spectrum experiments

Matrices such as

\[
\operatorname{diag}(1,2,10,100)
\]

will separate the effects of dimension, condition number, eigenvalue clustering, and outlying eigenvalues.

### Sparse model problem

A finite-difference discretization of the 1D and later 2D Poisson equation will demonstrate sparse storage, matrix-free products, mesh-dependent conditioning, Jacobi and stronger preconditioners, and realistic convergence histories.

### Failure cases

We will deliberately try CG on a symmetric indefinite matrix, a nonsymmetric matrix, a poorly scaled SPD matrix, and a system with an incorrect stopping test. Understanding failure is part of understanding the method.

### BiCGStab example

A small nonsymmetric matrix followed by a convection-diffusion discretization will show why nonsymmetric residuals may oscillate and why BiCGStab attempts to smooth BiCG's behavior.

## Representative questions

### Conceptual

- Why is \(r_k=b-Ax_k\) also the negative gradient of the quadratic?
- Why does ordinary orthogonality of search directions not suffice?
- What exactly is meant by \(A\)-conjugacy?
- Why can CG terminate in at most \(n\) steps in exact arithmetic?
- Why can a badly conditioned matrix still converge relatively quickly in CG?
- Is a preconditioner trying to approximate \(A\) or \(A^{-1}\)?
- Why must PCG preserve the correct symmetry and definiteness structure?

### Computational

- Perform two CG iterations by hand.
- Derive \(\alpha_k\) through line minimization.
- Determine whether a proposed matrix is SPD.
- Calculate an \(A\)-norm error.
- Compare predicted and observed iteration counts.
- Convert CG pseudocode into a matrix-free implementation.

### Diagnostic

- The residual is tiny but the solution is inaccurate. What could cause this?
- CG produces negative \(p_k^TAp_k\). What does that suggest?
- PCG is slower than CG. Which preconditioner and implementation properties should be checked?
- BiCGStab residuals spike before falling. Is that necessarily a failure?
- When should MINRES replace CG, and when should GMRES or BiCGStab replace it?

## Assessment

There are three checkpoints:

1. **CG derivation checkpoint:** derive the algorithm from line minimization and conjugacy.
2. **Implementation checkpoint:** produce and debug a correct matrix-free CG/PCG solver.
3. **Capstone:** compare CG, PCG, and BiCGStab on appropriate systems and defend the solver choice.

The capstone will include a convergence plot or iteration table, relative residual histories, matrix-vector-product and iteration counts, an explanation of observed behavior, and a solver recommendation grounded in matrix structure.

## Solver decision map

| Matrix structure | First method to consider |
|---|---|
| Symmetric positive definite | CG |
| SPD with difficult spectrum | PCG |
| Symmetric indefinite | MINRES |
| General nonsymmetric, memory available | GMRES |
| General nonsymmetric, limited memory | BiCGStab |
| Small or dense system | Often a direct factorization |

## Optional extensions

- Lanczos and its precise relationship to CG.
- Chebyshev convergence bounds.
- Incomplete Cholesky, algebraic multigrid, and domain decomposition.
- Flexible and pipelined Krylov methods.
- Communication costs on GPUs and distributed systems.
- Block CG and multiple right-hand sides.
- Nonlinear CG, as a different algorithmic setting.
- Reading and reproducing results from a numerical linear algebra paper.

## Curated study sources

### Selection standard

These are deliberately **not** a collection of blogs, Wikipedia pages, or unvetted code snippets. Every source below is either written by a leading researcher, published by SIAM or NIST, supplied by an established numerical-computing organization, or maintained as official library documentation. When a book is not freely available, the link goes to the legitimate publisher page rather than an unofficial copy.

### Start here: the essential reading

1. **[Jonathan R. Shewchuk, *An Introduction to the Conjugate Gradient Method Without the Agonizing Pain* (free PDF)](https://www.cs.cmu.edu/~quake-papers/painless-conjugate-gradient.pdf)**  
   The best first exposure to linear CG in this course. It is unusually strong on geometry and intuition, with illustrations and a full derivation from quadratic forms through steepest descent, conjugate directions, CG convergence, stopping, and preconditioning. Use sections 3–12 alongside Lessons 1–6. It is old, but its mathematics and pedagogy are excellent.

2. **[Barrett et al., *Templates for the Solution of Linear Systems* (free Netlib book)](https://www.netlib.org/templates/templates.pdf)**  
   The best compact algorithm reference. It gives standard pseudocode, stopping details, preconditioned variants, and comparisons across CG, GMRES, BiCG, CGS, and BiCGStab. Use it for the implementation lessons and especially its PCG and BiCGStab algorithms. Netlib also hosts [C++ templates](https://www.netlib.org/templates/cpp/), [C sources](https://www.netlib.org/templates/single/), and [MATLAB templates](https://www.netlib.org/templates/matlab/); use these to compare against our own implementation, not to copy blindly.

3. **[Yousef Saad, *Iterative Methods for Sparse Linear Systems*, 2nd ed.](https://epubs.siam.org/doi/book/10.1137/1.9780898718003)**  
   The main long-term reference for sparse iterative methods and preconditioning. This is the book to keep using after the course, particularly for the broader Krylov-method landscape and practical preconditioners. Read selectively rather than cover-to-cover during the unit.

4. **[Anne Greenbaum, *Iterative Methods for Solving Linear Systems*](https://epubs.siam.org/doi/book/10.1137/1.9781611970937)**  
   Use as the advanced theory companion: Krylov-space viewpoints, finite-precision behavior, convergence, and preconditioning. It is more rigorous and less introductory than Shewchuk, which makes it ideal once the core CG derivation feels natural.

5. **[Trefethen and Bau, *Numerical Linear Algebra*](https://epubs.siam.org/doi/book/10.1137/1.9781611977165)**  
   A concise broader numerical-linear-algebra text. Its short lecture format is especially useful for the prerequisite material—orthogonality, conditioning, stability, eigenvalues—and for placing iterative methods in context.

6. **[Málek and Strakoš, *Preconditioning and the Conjugate Gradient Method in the Context of Solving PDEs*](https://epubs.siam.org/doi/book/10.1137/1.9781611973846)**  
   The focused advanced PCG source. Use it in Lesson 6 and the capstone if you want to understand preconditioning as a change of geometry rather than as a black-box speed trick.

### Course and worked-example complement

- **[MIT OpenCourseWare 18.335J: Introduction to Numerical Methods](https://ocw.mit.edu/courses/18-335j-introduction-to-numerical-methods-spring-2019/pages/resource-index/)** — watch or consult Lectures 18–23 for Krylov methods, Lanczos, GMRES, preconditioning/CG, CG convergence, and biconjugate-gradient algorithms. Its problem sets and solutions are useful for stretch practice.
- **[NIST: Hestenes and Stiefel, *Methods of Conjugate Gradients for Solving Linear Systems* (1952)](https://nvlpubs.nist.gov/nistpubs/jres/049/jresv49n6p409_a1b.pdf)** — the original CG paper. Read only after core CG is comfortable; it is valuable historically and mathematically, not as the first explanation.
- **[van der Vorst, *Bi-CGSTAB: A Fast and Smoothly Converging Variant of Bi-CG*](https://epubs.siam.org/doi/10.1137/0913035)** — the original BiCGStab paper. Read it during or after Lesson 8, after using the more approachable Templates presentation.

### Implementation and experimentation sources

We will first derive and write small solvers ourselves. These official sources are for verifying behavior, running larger experiments, and learning production interfaces.

| Need | Source | How we will use it |
|---|---|---|
| Python CG and PCG | [SciPy `cg`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.cg.html) | Validate our CG solver; study its SPD requirement, tolerance rule, callback, and preconditioner interface. |
| Python BiCGStab | [SciPy `bicgstab`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.bicgstab.html) | Compare our BiCGStab residual history and inspect convergence/breakdown status. |
| Matrix-free experiments | [SciPy sparse linear algebra](https://docs.scipy.org/doc/scipy/reference/sparse.linalg.html) | Use `LinearOperator` and sparse matrices so we learn that Krylov solvers need matrix-vector products, not a dense matrix. |
| Large-scale, parallel solver practice | [PETSc `KSPCG`](https://petsc.org/release/manualpages/KSP/KSPCG/) and [PETSc `KSPBCGS`](https://petsc.org/main/manualpages/KSP/KSPBCGS/) | Learn the constraints that production solvers enforce, inspect tutorial examples, and later discuss MPI-aware and pipelined variants. |
| MATLAB PCG examples | [MATLAB `pcg`](https://www.mathworks.com/help/matlab/ref/pcg.html) | Optional, but unusually good for its incomplete-Cholesky comparison and residual-history example. |

### Reading route for this course

| Course point | Read or consult | Target |
|---|---|---|
| Before Lessons 1–3 | Shewchuk: quadratic forms, steepest descent, conjugate directions, and CG | Build geometric intuition and derive CG. |
| Lessons 3–5 | Templates: CG pseudocode and stopping guidance; Trefethen–Bau for conditioning | Hand calculations, convergence, and a dependable implementation. |
| Lesson 6 | Shewchuk on preconditioning; Málek–Strakoš; SciPy `cg` or MATLAB `pcg` | Understand PCG and compare preconditioners fairly. |
| Lessons 7–8 | Templates on nonsymmetric methods and BiCGStab; van der Vorst after the lesson | Choose a nonsymmetric solver and understand BiCGStab's stabilization. |
| Capstone | Saad and Greenbaum as needed; SciPy or PETSc for experiments | Defend a solver/preconditioner choice from matrix structure and evidence. |

### How to use sources well

- Prefer the course derivation and your own handwritten calculations before reading production code.
- Use Shewchuk for intuition, Templates for algorithmic detail, and Saad/Greenbaum for depth and exceptions.
- Treat a tiny residual as evidence to investigate, not automatic proof that the computed solution is accurate; the finite-precision sources will make this distinction precise.
- Keep a one-page source note for each lesson: the property assumed of \(A\), the stopping quantity, the preconditioner, and the observed residual behavior.

## Teaching model: Accelerated Mastery Loop

### Decision

This course will use an **Accelerated Mastery Loop**: a retrieval-led, interactive tutoring model built for technical mathematics. It is deliberately not a lecture series and not a question dump.

Each important idea is learned through this progression:

\[
\text{recall} \;\rightarrow\; \text{mental model} \;\rightarrow\; \text{worked example} \;\rightarrow\; \text{faded example} \;\rightarrow\; \text{independent transfer} \;\rightarrow\; \text{feedback and delayed recall}.
\]

For CG, that means you will first predict what a residual or direction should do, then see and derive it, fill in parts of a calculation, perform an iteration independently, and finally explain when the same idea does or does not apply. Formula memorization alone does not count as mastery.

### Why this is the right model here

- **Fast:** no long passive exposition, compulsory reading, or large untargeted problem sets. Every question serves either diagnosis, construction of the algorithm, or transfer.
- **Effective:** retrieval practice and distributed practice have particularly strong evidence for durable learning; rereading and highlighting do not replace them. See [Karpicke and Roediger (2008)](https://doi.org/10.1126/science.1152408) and [Dunlosky et al. (2013)](https://doi.org/10.1177/1529100612453266).
- **Suitable for derivations:** worked examples reduce unnecessary search early in mathematical learning; we then fade the support rapidly so that you own the derivation. See [Sweller and Cooper (1985)](https://doi.org/10.1207/s1532690xci0201_3).
- **Adapted to CG:** the same variables recur in every iteration—\(x_k, r_k, p_k, Ap_k, \alpha_k, \beta_k\). Keeping a single state table visible makes the algorithm coherent rather than a sequence of symbols.

Fast does not mean rushing past practice. It means spending nearly all available time on the few actions that reveal and build understanding.

### The 65-minute studio session

| Segment | Time | What happens |
|---|---:|---|
| Retrieval warm-up | 5 min | Two or three questions from previous lessons; no notes at first. |
| Target model | 8 min | A concise explanation, diagram, or invariant. One idea only. |
| Worked derivation | 12 min | I solve one representative step while naming the reason for every move. |
| Faded example | 10 min | You supply selected lines, choices, or justifications; hints arrive only when needed. |
| Independent transfer | 15 min | You solve a nearby but genuinely new problem: calculate, derive, debug, or choose a solver. |
| Feedback and repair | 10 min | We classify any error and immediately retry a small variant. |
| Memory commit | 5 min | You state the central rule in your own words and receive a next-day recall prompt. |

Lessons requiring a longer derivation—especially core CG and PCG—use two linked studios. The BiCGStab and capstone sessions use a longer experiment block instead of an extra lecture.

### Promotion rule: mastery before momentum

We move on from a core idea only when you can do all three:

1. **Explain:** state what the object or invariant means.
2. **Execute:** carry out a representative calculation or code-level step.
3. **Transfer:** recognize when it applies and when it does not.

The usual exit target is four correct responses out of five, with no major structural mistake—for example, using standard CG for a nonsymmetric system. If the target is missed, we do an 8-to-12 minute focused repair and a fresh check instead of repeating the entire lesson.

### What will be interleaved and what will not

- Early in the course, practice is mostly **blocked**: SPD \(\rightarrow\) steepest descent \(\rightarrow\) conjugate directions \(\rightarrow\) CG. This keeps the initial cognitive load manageable.
- Once each idea is established, recall becomes **interleaved**: CG versus steepest descent, CG versus PCG, and CG versus MINRES/GMRES/BiCGStab. This trains solver selection rather than recognition of a chapter title.
- Every later lesson begins with one old CG question. CG remains the spine even while PCG and BiCGStab are introduced.

### Error-directed adaptation

Every substantive miss is tagged as one of:

- **Algebra:** arithmetic, sign, or indexing.
- **Notation:** confusing \(r_k\), \(p_k\), \(z_k\), or another state variable.
- **Concept:** not understanding orthogonality, conjugacy, the \(A\)-norm, or a Krylov space.
- **Method choice:** selecting a solver inconsistent with matrix structure.
- **Implementation:** incorrect stopping, preconditioner use, or matrix-vector logic.

The following retrieval question targets that category. This keeps repair precise and prevents a minor algebra slip from being mistaken for a conceptual gap.

### Course cadence

The planned unit will run as approximately nine 65-minute studios plus one 90-minute capstone studio. Add a 10-minute next-day recall after each studio and one 20-minute cumulative review each week. This keeps the complete core near 14 hours while retaining the full CG/PCG/BiCGStab scope.

Suggested intensive pace: four studios per week, with the short recalls on the days between them. The optional extensions remain separate and do not slow the core course.

### Chat interaction rules

- I will ask one meaningful question at a time and wait for your attempt before revealing the next step.
- You can request `hint`, `one more example`, `show the derivation`, `slow down`, or `speed up` at any time.
- We will use geometry, equations, and small code traces for the same idea whenever that adds value.
- We will write our own small solvers before trusting library calls; library code then becomes a verification tool.
- The capstone evaluates explanations, hand reasoning, and observed solver behavior—not only whether code returns a vector.

## Starting point

The first actual lesson is the 20-to-30 minute diagnostic, followed immediately by the geometric meaning of SPD systems.
