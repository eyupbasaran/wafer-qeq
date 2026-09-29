# BiCGStab implementation anatomy

## Collective scope

The dot-product collectives cover the complete `width`-by-`height` PE core
rectangle. They are not separate collectives confined to individual rows or
individual columns.

The implementation reaches the full 2D scope in three phases:

1. Every PE row reduces from west to east, leaving one partial result at the
   last PE in each row.
2. Those row results reduce from north to south along the last PE column,
   leaving the global result at the bottom-right PE.
3. The bottom-right PE broadcasts north along the last column, after which
   every PE in that column broadcasts west across its row.

Therefore “2D rectangle” is more precise than “2D square”: `width` and
`height` are independent, and the same collective supports a non-square PE
configuration. The prepared 4-by-6 case exercises that fact.

The source evidence is in:

- `benchmarks/benchmark-libs/allreduce/layout.csl`: supplies every PE with the
  shared rectangle `width` and `height` plus first/last row/column flags.
- `benchmarks/benchmark-libs/allreduce/pe.csl`: `allreduce()` always installs
  `STATE_ROW_REDUCE`, `STATE_COL_REDUCE`, and `STATE_BCAST` before
  `STATE_DONE`.
- `benchmarks/bicgstab/src/layout.csl`: instantiates one allreduce module with
  the full BiCGStab core rectangle.

## Main numerical components

### Matrix representation and property

The host constructs a CSR matrix for reference and validation, but the WSE does
not execute a generic CSR kernel. Every PE stores seven structured stencil
coefficients and applies the 7-point operator directly. The coefficients can
vary across the PE x-y plane but are constant along one PE's local z-vector.

For the two recorded runs, opposite off-diagonal coefficients are paired at
`-1` and the center is `6 + j`. The resulting matrices are symmetric positive
definite, so CG would also be mathematically valid. BiCGStab's general
nonsymmetric capability is an algorithm property, not something these two
coefficient sets test.

### Sparse matrix-vector products

`stencil_mod.spmv()` applies the distributed 7-point stencil. There is one
initial `A*x0`, then two SpMVs per iteration:

- `v = A*p`
- `t = A*s`

Each PE owns the complete local z-vector and exchanges x/y-neighbor data with
adjacent PEs; z-neighbor operations stay within the PE-local vector.

### AXPY-style vector updates

The kernel uses f32 DSD operations (`@fsubs`, `@fmovs`, and `@fmacs`). The
iteration contains six fused multiply-add vector passes:

- `s = r - alpha*v`
- `x = x + alpha*p`
- `x = x + w*s`
- `r = s - w*t`
- `p = p - w*v`
- `p = r + beta*p`

Initialization also forms `r0 = b - A*x0` and copies `r0` into `r` and `p`.

### Dot products and global reductions

`blas_lib.dot()` first computes a local f32 dot product over each PE's z-vector.
Every local scalar is immediately passed to the 2D rectangle-wide
`reduce_mod.allreduce(..., ADD)`.

Initialization performs one global dot/reduction for `(r,r)`. Each iteration
performs five:

- `(r0,v)` for `alpha`
- `(t,s)` and `(t,t)` for `w`
- `(r0,r)` for `rho`
- `(r,r)` for convergence

The timing synchronization calls the same rectangle-wide allreduce once more,
outside the solver iteration count.

## Driver choice and timing

This experiment uses the official `run.py` driver. It issues each kernel phase
from the host and copies recursive `xi = r^T r` back after every iteration,
which makes its output useful for convergence auditing. In f32, that recursive
residual can drift from a freshly recomputed `b-Ax`; the driver independently
recomputes the latter for its L-infinity backward-error check. The reported `time_send`
comes from synchronized WSE timestamp counters and includes the timed solver
region. It is distinct from the end-to-end wall time, which also includes
compilation, simulator startup, host transfers, validation, and log handling.
