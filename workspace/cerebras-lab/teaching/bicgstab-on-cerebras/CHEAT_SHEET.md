# BiCGStab on Cerebras cheat sheet

## The problem

`A x = b`

- `A`: known matrix or linear operator.
- `b`: known right-hand-side vector.
- `x`: unknown solution vector.
- Residual: `r = b - A x`—how badly the current `x` satisfies the equation.
- Error: `e = x* - x`—distance from the exact solution `x*`.
- Relation: `r = A e`. Residual and error are not the same.

## Four core kernels

| Kernel | Meaning | Example | Parallel consequence |
|---|---|---|---|
| SpMV | Sparse matrix × vector | `v = A p` | Neighbor/data movement |
| AXPY | `y ← αx + y` | `s = r - αv` | Local vector pass |
| Dot | Sum of pairwise products | `r̂ᵀv` | Local partial sum |
| Allreduce | Combine and return to all | sum local dots | Global synchronization |

## Norms

- `||r||₁ = Σ |rᵢ|`
- `||r||₂ = sqrt(Σ rᵢ²)`
- `||r||∞ = max |rᵢ|`
- In the SDK example, `xi = rᵀr = ||r||₂²`, so `sqrt(xi) = ||r||₂`.

## Matrix properties

- Symmetric: `A = Aᵀ`.
- Positive definite: `zᵀAz > 0` for every nonzero `z`.
- SPD: symmetric positive definite.
- Nonsymmetric: `A ≠ Aᵀ`.

| Matrix | First basic method to consider |
|---|---|
| SPD | CG / preconditioned CG |
| Symmetric indefinite | MINRES |
| General nonsymmetric, memory available | GMRES |
| General nonsymmetric, limited memory | BiCGStab |

## CG in one view

Requires SPD. One common unpreconditioned form:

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

Typical per iteration: 1 SpMV and about 2 global reductions.

## BiCGStab in the SDK's ordering

Initialization:

```text
r_hat = r = p = b - A*x
xi = rho = r·r
```

Iteration:

```text
v       = A*p
alpha   = rho / (r_hat·v)
s       = r - alpha*v
t       = A*s
omega   = (t·s)/(t·t)
x       = x + alpha*p + omega*s
r       = s - omega*t
rho_old = rho
rho     = r_hat·r
beta    = (rho/rho_old)*(alpha/omega)
p       = r + beta*(p - omega*v)
xi      = r·r
```

SDK operation count per iteration:

- 2 SpMVs: `A*p`, `A*s`.
- 6 AXPY/FMAC-style vector passes.
- 5 local dot products followed by full-grid ADD allreduces.
- 1 host copy of `xi` in `run.py` to test convergence.

At six iterations, including initialization: 13 SpMVs, 36 FMAC passes, and 31
solver dot/allreduces. Timing synchronization invokes an additional allreduce
outside the solver count.

## Breakdown checks

Danger when a denominator is zero or tiny:

- `rho = r_hat·r`;
- `r_hat·v` for `alpha`;
- `t·t` for `omega`;
- `omega` in `beta`.

Symptoms: NaN/Inf, huge coefficients, stagnation, or an explicit breakdown
warning. Possible actions: verify scaling/data, guard denominators, recompute the
true residual, restart, precondition, or choose another solver.

## The 7-point stencil

Each 3D grid point couples to:

```text
             z+
              |
       y- — center — y+
             / \
           x-   x+
              |
             z-
```

More precisely: center, ±x, ±y, ±z. Interior matrix rows have up to seven
nonzeros. Boundary rows have fewer.

For dimensions `width × height × zDim`:

```text
N = width * height * zDim
nnz = N + 2 * [
    (width-1)*height*zDim
  + width*(height-1)*zDim
  + width*height*(zDim-1)
]
```

## PE ownership

- One PE owns one complete local vector of length `zDim`.
- PEs form a `width × height` rectangle.
- ±x and ±y stencil neighbors cross PEs.
- ±z work stays within the PE-local vector.

## The full-grid allreduce

```text
1. Reduce every row west → east.
2. Reduce last-column row sums north → south.
3. Broadcast the global value south → north on the last column.
4. Broadcast east → west across every row.
```

Conclusion: one allreduce over the entire rectangle. Row and column operations
are phases, not independent collectives. The grid need not be square.

## Recorded results

| Case | 5 × 5 × 5 | 4 × 6 × 8 |
|---|---:|---:|
| Unknowns | 125 | 192 |
| Nonzeros | 725 | 1,136 |
| Iterations | 6 | 6 |
| `xi` | 0.280983359 | 1.127769947 |
| Recursive `sqrt(xi)` | 0.530078634 | 1.061965135 |
| Backward error | 1.4200e-4 | 2.3442e-4 |
| Host/WSE solution discrepancy L∞ | 7.6294e-6 | 1.5259e-5 |
| Cycles | 69,223 | 77,222 |
| Device time | 81.4388 µs | 90.8494 µs |
| Wall time | 22.010625 s | 22.934508 s |

Both converged in six iterations and emitted `SUCCESS!`.

## Never confuse these

- `xi` versus `sqrt(xi)`.
- residual versus solution error.
- absolute residual versus relative stopping test.
- full-grid allreduce versus its row/column phases.
- rectangular topology versus square-only topology.
- device runtime versus end-to-end wall time.
- two successful cases versus a controlled scaling study.

The two official-driver test matrices are SPD, so CG would also be a
mathematically valid choice for those baselines. BiCGStab's ability to handle
nonsymmetric matrices is a property of the algorithm, not something those two
matrices test.

The dedicated third case does test it: west/east `-0.75/-1.25` gives
`||A-A^T||_inf=1`, the symmetric part remains the SDK baseline, and BiCGStab
converged in 6 iterations. Fresh relative L2 residual: `7.32575429e-4`; device
time: 90.8482 us; wall time: 22.692685 s.
