# Student guide: from zero to BiCGStab on a Cerebras PE mesh

## 0. The complete mental map

We want to solve a linear system:

```text
A x = b
```

For a large sparse problem, we usually do not form `A^-1`. Instead, an
iterative solver starts with a guess and repeatedly improves it. BiCGStab is one
such solver. Its repeated work can be decomposed into four small computational
ideas:

```text
linear system
    ↓
BiCGStab iteration
    ├── sparse matrix-vector products (SpMV)
    ├── scaled vector additions (AXPY/FMAC)
    ├── local dot products
    └── global sum allreduces
            ↓
distributed vectors on a 2D rectangle of PEs
            ↓
convergence and performance measurements
```

The course moves through that picture from top to bottom. At every stage, ask:

1. What mathematical quantity is being computed?
2. Which data is local to one PE?
3. Which data must be shared globally?
4. What evidence proves that the computation succeeded?

---

## 1. Notation survival

### Scalars, vectors, and matrices

A **scalar** is one number, such as `3`, `-0.2`, or `alpha`.

A **vector** is an ordered list of numbers:

```text
x = [x0, x1, x2]^T
```

The superscript `T` means transpose; it lets us write a column vector on one
line. The element `x_i` is the element at position `i`.

A **matrix** is a rectangular array:

```text
    [a00  a01]
A = [a10  a11]
```

An `m × n` matrix has `m` rows and `n` columns. It maps an `n`-element vector
to an `m`-element vector.

### Equality versus assignment

In mathematics, `x = y` states that two quantities are equal. In algorithm
pseudocode, `x = x + alpha*p` usually means: compute the right-hand side and
store it back into `x`. The old `x` and new `x` are different algorithm states.

### Exact versus floating-point values

Computers store a finite approximation to most real numbers. f32 uses 32 bits
per floating-point number and provides roughly seven decimal digits of
precision. Therefore:

- two algebraically equivalent orderings may round differently;
- a theoretical zero may appear as a tiny nonzero value;
- repeated updates can accumulate rounding error; and
- stopping and breakdown thresholds matter.

### Scientific notation

`1.42e-4` means `1.42 × 10^-4 = 0.000142`. It is not an error code.

**Quick check:** if `A` is `4 × 6`, what length must `x` have and what length is
`A*x`? Answer before continuing: `x` has length 6 and the product has length 4.

---

## 2. What does `A x = b` mean?

Consider:

```text
    [4  1]       [x0]       [1]
A = [2  3],  x = [x1],  b = [2]
```

The single matrix equation represents two coupled scalar equations:

```text
4*x0 + 1*x1 = 1
2*x0 + 3*x1 = 2
```

The exact solution is `x* = [0.1, 0.6]^T`. Multiplying verifies it:

```text
A*x* = [4*0.1 + 1*0.6,
        2*0.1 + 3*0.6]^T
     = [1, 2]^T
     = b
```

### Why not simply compute the inverse?

For a small dense matrix, a direct factorization is often appropriate. Large
scientific systems are different:

- `A` can have millions or billions of rows;
- most entries can be zero;
- explicitly stored factors can require far more memory than the original
  sparse operator; and
- we may only need an approximation accurate enough for the surrounding
  simulation.

Krylov iterative methods need the action `A*x`, vector updates, and inner
products. They do not need an explicit inverse.

### Approximation sequence

An iterative solver produces:

```text
x0 → x1 → x2 → ... → xk
```

The solver stops when a stated quality measure is small enough or when it
reaches a safety limit such as `max_iterations`.

---

## 3. Residual, error, norms, and conditioning

### Residual

Given an approximation `x`, the **residual** is:

```text
r = b - A*x
```

It measures how badly `x` fails to satisfy the original equation. We can
compute it because `A`, `x`, and `b` are available.

Using the same system and the guess `x=[0,0]^T`:

```text
r = b - A*0 = b = [1,2]^T
```

After one BiCGStab iteration in our worked example:

```text
x1 ≈ [0.13273, 0.50182]^T
r1 = b - A*x1 ≈ [-0.03273, 0.22909]^T
```

The residual is smaller, so the new approximation satisfies the equation more
closely.

### Error

The **forward error** is:

```text
e = x* - x
```

Unlike the residual, it needs the exact or trusted solution `x*`. In real
problems we usually do not know `x*`; finding it is the purpose of solving.

Residual and error obey:

```text
r = A*e
```

They are connected, but they are not the same vector and need not have similar
magnitudes.

### Vector norms

A vector norm reduces a vector to one nonnegative measure of magnitude:

```text
||r||1   = sum_i |r_i|
||r||2   = sqrt(sum_i r_i^2)
||r||inf = max_i |r_i|
```

For `r=[1,-1,-1]^T`:

```text
||r||1   = 3
||r||2   = sqrt(3)
||r||inf = 1
```

The SDK example stores:

```text
xi = r^T r = sum_i r_i^2 = ||r||2^2
```

Therefore `sqrt(xi)`, not `xi`, is the residual 2-norm.

### Absolute and relative stopping

An absolute rule such as `||r||2 < 0.1` depends on the scale of the problem. A
relative rule compares against `||b||` or the initial residual. The SDK example
sets:

```text
tol = 1e-3 * ||b||2
stop when xi <= tol^2
```

That is equivalent to `||r||2 <= 1e-3*||b||2`.

### Conditioning

The condition number describes sensitivity: how much errors or perturbations
can be amplified by solving. A poorly conditioned matrix can produce a larger
forward error even when the residual is small. This is why good reports do not
equate “small residual” with “accurate solution” without qualification.

The experiment also reports a **relative backward error**, which asks how small
a scaled perturbation would make the computed result an exact solution. It is a
different quality measure from forward error.

---

## 4. Sparse matrices and the 7-point stencil

### Dense versus sparse

A dense `N × N` matrix has `N^2` positions. A sparse matrix has relatively few
nonzeros. For example:

```text
    [ 4 -1  0]
A = [-1  4 -1]
    [ 0 -1  3]
```

has seven nonzeros rather than nine. At large scale, avoiding zeros changes the
memory requirement and the computation dramatically.

General software often stores sparse matrices in CSR format: nonzero values,
their column indices, and row boundaries. A structured stencil can do better by
generating known neighbor interactions instead of storing arbitrary indices.

### What is a stencil?

A stencil is a repeated neighborhood rule. The SDK example constructs `A` from
a 3D 7-point stencil. An interior point couples to:

- itself;
- its neighbors at `x-1` and `x+1`;
- its neighbors at `y-1` and `y+1`; and
- its neighbors at `z-1` and `z+1`.

So an interior row of `A` has at most seven nonzeros. A boundary point has fewer
valid neighbors.

### Counting unknowns and nonzeros

For a grid `width × height × zDim`:

```text
N = width*height*zDim
```

Count the diagonal once and every undirected neighbor edge twice:

```text
nnz = N + 2 * [
    (width-1)*height*zDim
  + width*(height-1)*zDim
  + width*height*(zDim-1)
]
```

For `5 × 5 × 5`:

```text
N = 125
neighbor edges = 100 + 100 + 100 = 300
nnz = 125 + 2*300 = 725
```

For `4 × 6 × 8` (height × width × z):

```text
N = 192
neighbor edges = 160 + 144 + 168 = 472
nnz = 192 + 2*472 = 1,136
```

Those are exactly the recorded matrix sizes.

---

## 5. The four computational building blocks

### 5.1 SpMV: sparse matrix-vector multiplication

SpMV computes:

```text
y = A*x
```

Using:

```text
    [ 4 -1  0]       [1]
A = [-1  4 -1],  x = [2]
    [ 0 -1  3]       [3]
```

we get:

```text
y0 = 4*1 - 1*2       = 2
y1 = -1*1 + 4*2 - 1*3 = 4
y2 = -1*2 + 3*3      = 7
y  = [2,4,7]^T
```

The zero entries perform no useful multiplication. In large sparse solvers,
SpMV is often limited more by moving matrix/vector/neighbor data than by the
number of arithmetic units.

The SDK solver uses one initial SpMV for `A*x0`, then two per full iteration:

```text
v = A*p
t = A*s
```

### 5.2 AXPY and AXPY-like updates

AXPY means:

```text
y ← alpha*x + y
```

For `alpha=2`, `x=[1,-1,3]`, and `y=[4,2,0]`:

```text
y ← 2*[1,-1,3] + [4,2,0] = [6,0,6]
```

These are local elementwise vector passes: element `i` only needs element `i`
from the input vectors and a scalar. The SDK uses f32 DSD operations such as
fused multiply-accumulate/subtract. The six per-iteration passes are:

```text
s = r - alpha*v
x = x + alpha*p
x = x + omega*s
r = s - omega*t
p = p - omega*v
p = r + beta*p
```

The two `x` passes together implement `x = x + alpha*p + omega*s`; the two `p`
passes together implement `p = r + beta*(p - omega*v)`.

### 5.3 Dot product

The dot product of equal-length vectors is a scalar:

```text
x·y = sum_i x_i*y_i
```

For `x=[1,2,3]` and `y=[4,-1,2]`:

```text
x·y = 1*4 + 2*(-1) + 3*2 = 8
```

Dot products create solver coefficients such as `alpha`, `omega`, and `beta`.
They also create squared norms, because `r·r=||r||2^2`.

### 5.4 Reduction, broadcast, and allreduce

Suppose four PEs hold local values `[3,5,7,9]`.

- **Reduce ADD:** combine them to `24` at one destination.
- **Broadcast:** copy one source value to every participant.
- **Allreduce ADD:** combine to `24` and return `24` to every participant.

A distributed dot product has two layers:

```text
each PE: local_sum = dot(local_x, local_y)
all PEs: global_sum = allreduce_ADD(local_sum)
```

The multiplication is local. The global sum synchronizes the PE group.

---

## 6. Why global reductions matter

BiCGStab's coefficients must describe the entire distributed vector. If every
PE used only its local `r_hat·v`, each PE would choose a different `alpha`, and
the global vector would cease to represent one mathematical solver state.

Allreduce ensures every PE receives the same scalar. This creates a tension:

- AXPYs are local and parallel.
- Stencil SpMV mainly exchanges neighbor data.
- Dot/allreduce requires information from every participating PE and creates a
  synchronization point.

On many parallel machines, reducing the number or latency of global reductions
is as important as reducing arithmetic. Some advanced Krylov variants fuse or
pipeline reductions. The exact SDK example, however, performs the documented
five per full BiCGStab iteration.

---

## 7. Iterative and Krylov methods

### Repeated matrix information

Starting with residual `r0`, repeated applications of `A` generate:

```text
r0, A*r0, A^2*r0, A^3*r0, ...
```

The span of the first `k` such vectors is a Krylov subspace:

```text
K_k(A,r0) = span{r0, A*r0, ..., A^(k-1)*r0}
```

A Krylov method chooses improved approximations from an expanding space built
from these matrix actions. You do not need to materialize `A^2`; repeated SpMV
generates the information.

### Search directions and recurrence

The solver maintains a small set of vectors and scalars. A **short recurrence**
reuses only a fixed number of recent vectors, keeping storage bounded. CG and
BiCGStab both have short recurrences, unlike unrestarted GMRES, whose basis
grows with iteration count.

### Preconditioning preview

A preconditioner applies a cheaper transformation intended to make the system
easier for the iterative method. Informally, it tries to undo difficult scaling
or spectral structure without paying for the exact inverse. The SDK example is
unpreconditioned, so its iteration counts should not be generalized to every
matrix.

---

## 8. Conjugate Gradient: the clean SPD case

### The required matrix class

Ordinary CG requires `A` to be **symmetric positive definite**:

```text
A = A^T
z^T A z > 0 for every nonzero z
```

Symmetry alone is not enough. Positive definiteness supplies a valid energy
geometry and positive denominators such as `p^T A p`.

### CG recurrence

One unpreconditioned version is:

```text
r = b - A*x
p = r
repeat:
    q = A*p
    alpha = (r·r)/(p·q)
    x = x + alpha*p
    r_new = r - alpha*q
    beta = (r_new·r_new)/(r·r)
    p = r_new + beta*p
    r = r_new
```

Typical full iteration cost:

- one SpMV `q=A*p`;
- several AXPYs; and
- about two global reductions, depending on formulation and fusion.

### Why “conjugate”?

CG constructs search directions that are orthogonal under the `A`-weighted
inner product:

```text
p_i^T A p_j = 0 for i != j
```

These directions do not undo earlier progress in exact arithmetic. For an
`N × N` SPD problem, exact-arithmetic CG terminates in at most `N` iterations,
but finite precision, tolerance, and preconditioning determine real behavior.

### Important nuance

CG's ordinary Euclidean residual norm is not guaranteed to decrease at every
iteration. The clean monotonic statement concerns the `A`-norm of the error
under exact SPD assumptions. A temporary residual increase is not by itself a
proof of a bug.

### Why not use CG on the SDK example by default?

BiCGStab is designed to support unsymmetric matrices, whereas CG's theory does
not. However, the particular coefficient generator used in our two SDK runs
creates symmetric opposite-neighbor coefficients of `-1` with a sufficiently
positive diagonal. Those two measured matrices are SPD, so CG would also be a
mathematically valid—and normally cheaper—choice for them. The runs demonstrate
the BiCGStab implementation and its topology; they do not demonstrate a
nonsymmetric test case. A solver should be chosen from the actual matrix
structure, not from the benchmark's name.

We subsequently ran a dedicated controlled case with west/east coefficients
`-0.75/-1.25`. It has `||A-A^T||_inf=1`, while `(A+A^T)/2` is exactly the
original SPD operator. On the same 4-by-6-by-8 layout it converged in 6
iterations, with a freshly recomputed relative L2 residual of `7.32575429e-4`.
CG's SPD guarantee does not apply to this third matrix. The full evidence is in
the experiment's `NONSYMMETRIC_RESULTS.md`.

---

## 9. From BiCG to BiCGStab

### The nonsymmetric challenge

For `A != A^T`, CG's one-sequence orthogonality/conjugacy construction does not
carry over directly. BiCG uses coupled primal and shadow sequences to recover a
form of biorthogonality, but its residual history can oscillate sharply.

BiCGStab—Biconjugate Gradient Stabilized—combines a BiCG-like recurrence with a
small residual-minimizing correction. Despite its ancestry, standard BiCGStab
does not explicitly multiply by `A^T`.

### What “stabilized” means

After the first correction, BiCGStab has an intermediate residual `s`. It
computes `t=A*s` and chooses:

```text
omega = (t·s)/(t·t)
```

This is the scalar that minimizes `||s - omega*t||2` along that one direction.
The new residual is:

```text
r = s - omega*t
```

The method often looks smoother than BiCG, but it is not guaranteed to be
monotonic or immune to breakdown.

---

## 10. BiCGStab line by line

### The variables in words

| Symbol | Meaning |
|---|---|
| `x` | current solution approximation |
| `r` | current residual `b-A*x` |
| `r_hat` / SDK `r0` | fixed shadow residual, chosen as the initial residual |
| `p` | search direction |
| `v` | `A*p`, matrix action on the search direction |
| `rho` | coupling `r_hat·r` |
| `alpha` | first correction size |
| `s` | residual after the `alpha` correction |
| `t` | `A*s`, matrix action for stabilization |
| `omega` / SDK `w` | residual-minimizing stabilization size |
| `beta` | amount of prior direction retained |
| `xi` | `r·r`, squared residual 2-norm |

### SDK-equivalent ordering

Initialization:

```text
r_hat = b - A*x
r = r_hat
p = r_hat
xi = r·r
rho = xi
```

One full iteration:

```text
1.  v = A*p
2.  alpha = rho / (r_hat·v)
3.  s = r - alpha*v
4.  t = A*s
5.  omega = (t·s)/(t·t)
6.  x = x + alpha*p + omega*s
7.  r = s - omega*t
8.  rho_old = rho
9.  rho = r_hat·r
10. beta = (rho/rho_old)*(alpha/omega)
11. p = r + beta*(p - omega*v)
12. xi = r·r
13. test xi against tol^2
```

### Operation inventory

| Stage | SpMV | AXPY/FMAC vector passes | Globally reduced dots |
|---|---:|---:|---:|
| Initialization | 1 | residual/copies | 1 |
| Each full iteration | 2 | 6 | 5 |
| Six-iteration run total | 13 | 36 | 31 |

The 31 reductions count solver dots: one initialization plus five times six.
Timing synchronization calls the allreduce library again outside this solver
count.

### A complete hand-worked iteration

Use the nonsymmetric system:

```text
    [4 1]       [1]
A = [2 3],  b = [2],  x0 = [0,0]^T
```

Choose `r_hat=r0=b` and `p=r0`:

```text
rho = r_hat·r = 1^2 + 2^2 = 5
v = A*p = [6,8]^T
alpha = 5 / ([1,2]·[6,8]) = 5/22
s = r - alpha*v = [-4/11, 2/11]^T
t = A*s = [-14/11, -2/11]^T
omega = (t·s)/(t·t) = (52/121)/(200/121) = 13/50
```

Update the solution:

```text
x1 = x0 + alpha*p + omega*s
   = [73/550, 138/275]^T
   ≈ [0.13273, 0.50182]^T
```

Update the residual:

```text
r1 = s - omega*t
   = [-9/275, 63/275]^T
   ≈ [-0.03273, 0.22909]^T

||r1||2 = 9*sqrt(2)/55 ≈ 0.2314
```

Directly computing `b-A*x1` gives the same `r1`. The exact solution is
`[0.1,0.6]^T`, so this also displays the difference between residual and error.

For the next search direction:

```text
rho_new = r_hat·r1 = 117/275
beta = (rho_new/rho)*(alpha/omega) = 117/1573
p = r1 + beta*(p - omega*v)
```

Do not rush through this example. Label each line as SpMV, AXPY, dot, or scalar
arithmetic. That labeling is the bridge to the parallel implementation.

### Standard early exit

Many production descriptions check `||s||` after the first correction. If it
is already below tolerance, they update `x += alpha*p` and stop without forming
`t`. The SDK host-driven ordering shown here executes the full documented phase
sequence and checks `xi` after the residual update.

---

## 11. Breakdown, stagnation, and preconditioning

### Breakdown denominators

BiCGStab can fail mathematically or numerically when these values are zero or
tiny:

- `rho = r_hat·r`;
- `r_hat·v`, the denominator of `alpha`;
- `t·t`, the denominator of `omega`; or
- `omega`, used in `beta`.

The example specifically warns when `abs(rho) < 1e-4` and suggests restart.
That threshold is implementation-specific, not a universal constant.

### Stagnation versus non-monotonicity

A residual increase for one iteration is not necessarily failure; BiCGStab can
be non-monotonic. **Stagnation** means useful progress stops over time.

Good diagnostics include:

- inspect the full residual history rather than only the final value;
- check all denominators and coefficients for extreme values;
- recompute the true residual `b-A*x` occasionally;
- check for NaN or Inf;
- validate data layout and boundary coefficients; and
- compare with a trusted host implementation.

### Preconditioning

Real difficult systems usually need a preconditioner. A good preconditioner can
reduce iteration count, but it adds work and can change communication. Solver
comparisons must include preconditioner setup and application, not just raw
iteration counts. This SDK example demonstrates the unpreconditioned core.

---

## 12. Mapping the 3D problem to a 2D PE rectangle

Keep three coordinate systems separate:

1. Logical grid coordinates `(x,y,z)`.
2. Physical PE coordinates `(column,row)` in a 2D rectangle.
3. The local `z` index inside one PE's vector.

The `width × height` PE rectangle represents the logical x-y plane. Every PE
stores a complete vector segment of length `zDim`:

```text
PE(x,y) owns values (x,y,0) ... (x,y,zDim-1)
```

Therefore:

- ±z stencil interactions stay inside one PE's local vector;
- ±x and ±y interactions communicate with neighboring PEs; and
- the complete distributed vector has `width*height*zDim` elements.

### Example mappings

```text
5 × 5 PEs, zDim=5  → 25 PEs × 5 values = 125 unknowns
4 × 6 PEs, zDim=8  → 24 PEs × 8 values = 192 unknowns
```

The layout supports independent `width` and `height`. Calling it a “square”
would be too restrictive.

---

## 13. The exact rectangle-wide allreduce

Suppose a 2-row × 3-column PE rectangle begins with one local sum per PE:

```text
1   2   3
4   5   6
```

### Phase 1: row reductions west to east

The rightmost PE in each row receives the row sum:

```text
row 0 → 6
row 1 → 15
```

### Phase 2: last-column reduction north to south

The bottom-right PE combines those row sums:

```text
6 + 15 = 21
```

At this instant, the bottom-right PE owns the global result.

### Phase 3: broadcast up the last column

Every PE in the last column receives `21`.

### Phase 4: broadcast west across every row

The last-column PEs broadcast to the remaining PEs:

```text
21  21  21
21  21  21
```

This proves the scope:

- not independent row collectives;
- not independent column collectives;
- one allreduce across all six PEs;
- valid for a rectangle, not only a square.

If a row-only bug occurred, the top row would see `6` and the bottom row `15`.
If the broadcast failed, only a subset would receive the global coefficient.

---

## 14. How the SDK implementation is organized

The full annotated map is in [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md). The
important layers are:

| Layer | Responsibility |
|---|---|
| `run.py` | compile/launch, host-controlled algorithm sequence, transfers, convergence, validation, timing report |
| `bicgstab.py` | NumPy/SciPy host reference recurrence |
| `src/layout.csl` | places and connects the BiCGStab, stencil, and allreduce modules |
| `src/kernel.csl` | f32 solver state and host-callable kernel phases |
| `src/blas.csl` | PE-local dot and norm helpers |
| `benchmark-libs/stencil_3d_7pts` | distributed 7-point SpMV |
| `benchmark-libs/allreduce` | full-rectangle reduce and broadcast state machine |

The host-driven `run.py` copies `xi` from the WSE after each iteration. That
makes convergence easy to audit, although the host/device interaction is not a
pure single-kernel timing model.

### Algorithm timeline

```text
host prepares A coefficients, b, and x0
    ↓
sync and timestamp start
    ↓
initial A*x0 → residual → global r·r
    ↓
repeat up to max_iterations:
    A*p
    global r_hat·v
    update alpha, s; A*s
    global t·s
    global t·t
    update omega, x, r; global r_hat·r
    update beta, p; global r·r
    copy xi to host and test convergence
    ↓
timestamp end, copy x, validate against host reference
```

---

## 15. Reading the recorded experiment

### Configurations

| Case | PE rectangle | PEs | zDim | Matrix | nnz |
|---|---:|---:|---:|---:|---:|
| `square_5x5_z5` | 5 × 5 | 25 | 5 | 125 × 125 | 725 |
| `rectangle_4x6_z8` | 4 × 6 | 24 | 8 | 192 × 192 | 1,136 |

### Numerical results

| Metric | 5 × 5 × 5 | 4 × 6 × 8 |
|---|---:|---:|
| Converged | yes | yes |
| Iterations | 6 | 6 |
| `xi` | 0.280983359 | 1.127769947 |
| Recursive `sqrt(xi)` | 0.530078634 | 1.061965135 |
| Independently recomputed residual L∞ | 0.133586884 | 0.317873001 |
| Relative backward error | 1.4200453e-4 | 2.3441850e-4 |
| Host/WSE solution discrepancy L∞ | 7.6293945e-6 | 1.5258789e-5 |
| Validation | `SUCCESS!` | `SUCCESS!` |

Both meet the configured recursive relative residual criterion. `xi` is formed
from the recursively updated f32 residual. In exact arithmetic `sqrt(xi)` equals
`||b-A*x||2`; finite precision can make them drift. The driver independently
recomputes `b-A*x` for its L∞ backward-error check, but not for a separate L2
print. The raw recursive norms differ because the systems and right-hand-side
scales differ; comparing only the absolute value would be incomplete.

### Performance results

| Metric | 5 × 5 × 5 | 4 × 6 × 8 |
|---|---:|---:|
| Timed cycles | 69,223 | 77,222 |
| Timed device runtime | 81.4388 µs | 90.8494 µs |
| End-to-end wall time | 22.010625 s | 22.934508 s |

At 850 MHz, device microseconds are `cycles/850`. Wall time measures a much
larger scope: compilation, simulator/runtime startup, host transfers,
validation, and logging. It is perfectly consistent for an approximately
90-microsecond timed region to occur inside a roughly 22–23 second command.

### The dedicated nonsymmetric result

The two tables above describe the official-driver SPD baselines. A third run
uses a generated driver with west/east coefficients `-0.75/-1.25`, leaving all
other neighbor coefficients and the `6+j` center unchanged. It is genuinely
nonsymmetric: `A-A^T` has 320 nonzeros, `||A-A^T||_inf=1`, and a 7.21% relative
Frobenius defect. Averaging each reciprocal pair recovers the baseline exactly,
and every row retains at least `0.75` strict diagonal-dominance margin.

On the 4-by-6-by-8 layout, BiCGStab stopped on iteration 6 with
`xi=1.27606952`. The freshly recomputed relative L2 residual was
`7.32575429e-4`, the device used 77,221 cycles (90.8482 us), and the whole
command took 22.692685 s. This establishes one controlled nonsymmetric case;
it does not establish behavior for every nonsymmetric operator.

### What the two runs prove—and what they do not

They support these conclusions:

- the staged SDK f32 example builds and runs;
- both configurations converge and match the host reference closely;
- a 4 × 6 rectangle works; and
- the allreduce source and the rectangular run agree on full-grid scope.

They do **not** constitute a clean scaling study. PE count, grid shape, local z
length, matrix size, and nonzero count change together. A causal performance
claim needs controlled variables and repetitions.

---

## 16. Comparing CG, BiCGStab, GMRES, and MINRES

| Property | CG | MINRES | GMRES | BiCGStab |
|---|---|---|---|---|
| Matrix class | SPD | symmetric, including indefinite | general nonsymmetric | general nonsymmetric |
| Recurrence/storage | short/low | short/low | growing or restarted | short/moderate |
| SpMVs/full iteration | usually 1 | usually 1 | usually 1 | usually 2 |
| Global work | dots/reductions | dots/reductions | orthogonalization reductions | several dots/reductions |
| Residual behavior | structured by SPD theory | residual minimizing | residual minimizing in basis | can oscillate |
| Main concern | invalid if not SPD | symmetry required | memory/orthogonalization | breakdown/stagnation |

This table is a starting point, not an automatic decision. Preconditioning,
matrix structure, memory, communication, desired robustness, and library
quality all matter.

---

## 17. Experimental thinking

A good experiment separates a question from a configuration.

### Example questions

- Does a more elongated PE rectangle change collective cost at fixed PE count
  and local work?
- How does iteration count change with tolerance?
- How does runtime change as local `zDim` grows on a fixed PE rectangle?
- How repeatable is simulator timing?

### Before running

Write:

1. the hypothesis;
2. the independent variable;
3. controlled variables;
4. the exact commands;
5. numerical and performance metrics;
6. the failure criteria; and
7. how many repetitions are needed.

For performance claims, use at least three repetitions and report variability.
For every result, preserve raw logs and environment metadata.

### Strong and weak scaling

- **Strong scaling:** same global problem, more PEs.
- **Weak scaling:** more PEs and proportionally more global work so work per PE
  stays approximately fixed.

The two recorded cases are neither clean strong nor clean weak scaling because
several dimensions change simultaneously.

---

## 18. Final synthesis

You should now be able to tell this story:

1. A sparse 3D stencil defines a large linear system `A*x=b`.
2. BiCGStab improves an approximation without computing `A^-1` and can work
   with nonsymmetric matrices where ordinary CG's SPD theory does not apply;
   the two official baselines happen to be SPD, while the dedicated third case
   is genuinely nonsymmetric.
3. Each full iteration uses two stencil SpMVs, six local vector passes, and five
   distributed dot/allreduce sequences.
4. Every PE owns a local z-vector; the PEs span the x-y plane.
5. Each dot begins locally and becomes global through a full-rectangle
   allreduce: row reduction, last-column reduction, and two-stage broadcast.
6. The two SPD baselines and the dedicated nonsymmetric case all converged in
   six iterations and passed SDK validation.
7. Device cycles/runtime and end-to-end wall time describe different scopes.
8. A useful next experiment changes one main factor, repeats runs, and reports
   limitations.

### Five-minute teach-back

Without notes, answer:

1. Why is the matrix sparse?
2. Why is CG not the default for a nonsymmetric matrix?
3. Where are BiCGStab's two SpMVs?
4. Why does a dot product require allreduce?
5. Does the collective span a row, a column, or the full PE rectangle?
6. What does `xi` store?
7. Why is 24 seconds not the solver's device runtime?

If any answer is uncertain, use the glossary and then redo the corresponding
lab rather than rereading the entire guide.
