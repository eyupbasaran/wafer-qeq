# Design: rectangle reductions for BiCGStab

## What `collectives_2d` actually scopes

The SDK package name describes a library usable in a 2D layout; it does not mean each primitive automatically spans a 2D rectangle.

- An instance imported with `.dim_params = c2d_params.x` communicates along x, within one PE row.
- An instance imported with `.dim_params = c2d_params.y` communicates along y, within one PE column.
- `reduce_fadds` produces a reduction at a selected root of that one-dimensional group.
- `broadcast` distributes a root value along that same one-dimensional group.

Consequently, a rectangle-wide sum available on every compute PE must be composed from both axes.

## The composed scalar sum-all-reduce

The experiment implements only the operation BiCGStab needs: one f32 value with addition. The adapter asserts `n == 1` and `op == ADD`.

For a 4-row by 6-column compute grid, one helper PE is added to the east of each row:

```text
compute PEs                       helper column

C00 -- C01 -- C02 -- C03 -- C04 -- C05 --> H0
C10 -- C11 -- C12 -- C13 -- C14 -- C15 --> H1
C20 -- C21 -- C22 -- C23 -- C24 -- C25 --> H2
C30 -- C31 -- C32 -- C33 -- C34 -- C35 --> H3
                                            |
                                            v  y root
```

Each call advances through four asynchronous phases:

1. Every 7-PE row performs `mpi_x.reduce_fadds` to its helper PE. The helper contributes exactly zero, so the result is the sum of the six compute values.
2. The four helpers perform `mpi_y.reduce_fadds`, producing the rectangle total at the y root.
3. The helpers perform `mpi_y.broadcast`, giving every row helper the rectangle total.
4. Every row performs `mpi_x.broadcast`, giving all six compute PEs the rectangle total.

The compute-side state machine is in [`collectives_x_endpoint.csl`](variants/collectives_2d/src/collectives_x_endpoint.csl). The helper-side x/y state machine is in [`collectives_xy_root.csl`](variants/collectives_2d/src/collectives_xy_root.csl).

## Why the helper column is necessary

On WSE-3, the unchanged compute PE already needs these static queues:

| Consumer | Queues on a compute PE |
|---|---|
| memcpy | 0, 1 |
| one `collectives_2d` axis | 2, 3 |
| stock 7-point stencil | 4, 5, 6, 7 |

One normal `collectives_2d` PE instance needs two queues. Under these fixed WSE-3 assignments, instantiating both x and y on every compute PE would need four free queues, but only queues 2 and 3 remain after memcpy and the stock stencil are placed. A different stencil/resource mapping or a more extensive redesign was outside this controlled integration.

The helper PEs perform no stencil work. They can therefore use queues 2 and 3 for x and queues 4 and 5 for y. This preserves the stock stencil and the installed `collectives_2d` library unchanged.

The SDK All-Reduce control also uses the same helper column and the same 4 x 7 communication rectangle. Its helpers likewise contribute zero and perform no SpMV or vector arithmetic. This prevents the topology change itself from favoring one benchmark arm.

## BiCGStab component map

The solver is the SDK f32 BiCGStab structure with only its reduction backend replaced in the alternate variant.

### Sparse matrix-vector multiply (SpMV)

SpMV computes a vector such as `v = A p` without forming a dense matrix. Here, `A` is represented by a 3D seven-point stencil. Each compute PE owns one z-directed segment and exchanges boundary values with neighboring compute PEs through the stock stencil library.

The timed region performs:

- one initial `A x`;
- two SpMVs per BiCGStab iteration: `A p` and `A s`.

For six iterations this is `1 + 2 * 6 = 13` SpMVs.

### AXPY-style vector updates

AXPY means an operation of the form `y = a*x + y`. The CSL implementation uses vector moves, subtracts, and fused multiply-add operations. Each iteration contains six AXPY/FMA-style passes:

- `s = r - alpha*v`;
- `x = x + alpha*p`;
- `x = x + omega*s`;
- `r = s - omega*t`;
- `p = p - omega*v`;
- `p = r + beta*p`.

Six iterations therefore contain 36 iterative vector-update passes. Initial residual setup also performs vector subtraction/copies, but is not counted in that six-per-iteration figure.

### Dot products

`blas_lib.dot` first computes a partial dot product from a PE's local z segment. A local partial is not yet a solver scalar; partials from every compute PE must be summed.

The global scalar reductions are:

- initial `(r, r)`;
- per iteration: `(r0, v)`, `(t, s)`, `(t, t)`, `(r0, r)`, and `(r, r)`.

For six iterations this is `1 + 5 * 6 = 31` timed global reductions.

### Global reductions

The SDK control calls the example's `benchmark-libs/allreduce`. The alternate calls the experiment adapter composed from the compiler-provided `<collectives_2d/params>` and `<collectives_2d/pe>` modules. All solver call sites and their mathematical inputs are otherwise equivalent.

## End-to-end call sequence

```text
untimed: rectangle-scope probe; synchronize/reference clocks
timed:   tic; initialize local DSD lengths
         A*x; initialize r, r0, p; global (r,r)
         repeat until tolerance or iteration limit:
           A*p
           global (r0,v)
           update s; A*s
           global (t,s)
           global (t,t)
           update x and r; global (r0,r)
           update p; global (r,r)
         toc
untimed: copy results and timestamps to host; validate
```

The host checks convergence after every iteration by copying `xi` from the device. The device clocks continue between `tic` and `toc`, so the reported cycle span includes initialization, command sequencing, and these host-driven convergence-transfer gaps. Both variants use the same byte-identical host driver and the same timing boundary.

## Scope probe

Before timing, compute PE `(x, y)` contributes `1 + x + 6*y`, which assigns the values 1 through 24. Helpers contribute zero. A correct rectangle sum is therefore 300.

For every one of the eight backend runs, every compute PE received 300 (`min = max = 300`). This directly rejects a row-only or column-only interpretation of the adapter's output.

## Fair-comparison controls

Within each pair, the following are pinned or checked:

- identical 4 x 6 compute region and 4 x 7 communication region;
- identical matrix, right-hand side, initial guess, and problem fingerprint;
- identical f32 arithmetic, BLAS, stock stencil, host driver, tolerance, and iteration limit;
- identical timing boundary and derived solver work counts;
- identical helper contribution of zero;
- alternating backend execution order across the four cases;
- fresh host recomputation of residual and backward error;
- cross-backend solution comparison;
- exact SDK, source-tree, driver, input-contract, and installed-library hashes.

The comparison measures the whole timed solver using each reduction integration, not an isolated microbenchmark of one primitive.
