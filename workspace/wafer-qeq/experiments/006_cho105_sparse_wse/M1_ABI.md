# Experiment 006 M1 device ABI

This is the frozen host/device interface for the distributed, Jacobi-
preconditioned, fused two-right-hand-side PCG gate. Every symbol is exported
per PE on the 15 x 7 program rectangle. Float values are IEEE binary32.

## Exported symbols

| Symbol | Per-PE type and length | Direction | Meaning |
|---|---|---|---|
| `diag` | `f32[1]` | host to device | local Hessian diagonal |
| `row_length` | `u32[1]` | host to device | active local ELL slots |
| `columns` | `u32[MAX_DEGREE]` | host to device | global atom ranks |
| `values` | `f32[MAX_DEGREE]` | host to device | local ELL coefficients |
| `rhs_local` | `f32[2]` | host to device | `(-chi_i,+1)` |
| `x_local` | `f32[2]` | both | initial/final `(s_i,t_i)` |
| `r_local` | `f32[2]` | device to host | one-update residual |
| `p_local` | `f32[2]` | device to host | one-update `p_next` |
| `ap_local` | `f32[2]` | device to host | one-update `H*p` |
| `q_local` | `f32[1]` | device to host | `s_i-lambda*t_i` |
| `diagnostics` | `f32[12]` | device to host | one-update scalar audit |
| `metrics` | `f32[16]` | device to host | replicated numerical audit |
| `stats` | `u32[8]` | device to host | replicated status and counts |
| `status` | `u32[4]` | device to host | PE-local completion audit |
| `time_words` | `u16[6]` | device to host | 48-bit start/end timestamps |
| `time_ref` | `u16[3]` | device to host | 48-bit reference timestamp |

Frame 0 initializes `x_local` from `source_s_start` and normalized
`wafer_t_start`. Both vectors are numerically exact zero; `source_s_start`
contains `+0.0`, while sign normalization leaves `wafer_t_start` as `-0.0`.
M0's known final vectors are never legal M1 starts.

`diagnostics` is replicated and ordered as `rho[2]`, `pHp[2]`, `alpha[2]`,
updated residual squared `[2]`, `rho_new[2]`, and `beta[2]`.

`metrics` has this fixed index contract:

| Index | Meaning |
|---:|---|
| 0 | charge-constraint multiplier `lambda` |
| 1, 2 | final recursive-residual state slots for `s`, `t`; an RHS that became inactive may subsequently read as zero |
| 3, 4 | mandatory final fresh residual squared for `s`, `t` |
| 5, 6 | right-hand-side norm squared for `s`, `t` |
| 7, 8 | `(atol + rtol*||b||_2)^2` for `s`, `t` |
| 9 | `sum(s)` |
| 10 | `sum(t)` |
| 11 | `sum(abs(t))` |
| 12 | `sum(q)` |
| 13 | denominator guard |
| 14 | `abs(sum(q)-Q)` |
| 15 | reserved, written as zero |

The denominator guard is `8*gamma_105*sum(abs(t))`, where binary32 unit
roundoff is `u=2^-24` and `gamma_105=(105*u)/(1-105*u)`. Reconstruction is
rejected unless `sum(t)>guard`. This is an N-scaled summation error bound with
an explicit safety factor, not a molecule-specific empirical threshold.

`stats` retains the Experiment 001 meanings:

| Index | Meaning |
|---:|---|
| 0 | synchronized PCG update count |
| 1, 2 | stop update for `s`, `t` |
| 3, 4 | RHS status for `s`, `t` |
| 5 | QEq reconstruction status |
| 6, 7 | fresh-residual replacement count for `s`, `t` |

RHS status is 0 converged, 1 maximum iterations, 2 nonpositive curvature,
3 nonpositive rho, 4 bad diagonal/input, 5 false recursive convergence, and
6 nonfinite state. Code 7 is the successful one-update diagnostic stop. QEq
status is 0 valid, 1 unreliable denominator, 2 failed linear solve, 3
nonfinite reconstruction, and 5 not attempted. Code 4 is reserved and is not
emitted by the frozen M1 kernel. Unknown codes fail closed. The device reports
`abs(sum(q)-Q)` in `metrics[14]` but does not reject a finite charge sum on that
basis; the host independently enforces the declared neutrality gate before it
accepts the result.

`status` is PE-local: `[completion, rank, row_length, final_phase]`. Completion
is 1 for a successful diagnostic, 2 for a successful full solve, and 3 for a
failed launch. Rank is `py*15+px`, and row length must equal the uploaded value.
The final phase is nonzero and identical on every PE. A diagnostic completion
requires RHS statuses 7/7 and Q status 5. A full completion requires 0/0 and 0.
The host checks `status`, then replicated `stats` and `metrics`, before it
interprets `x_local` or constructs a charge solution.

## Exported functions

```text
enable_timer()
sync()
reference_timestamps()
one_update()
solve(i16 max_iters, f32 rtol, f32 atol, f32 total_charge)
```

`REPLACE_INTERVAL` is a compile parameter and defaults to 8. The host refuses
to run a binary whose width, height, N, `MAX_DEGREE`, or replacement interval
does not match its uploaded payload and requested solve.

## Ordered arithmetic and synchronization

Scalar allreduces accumulate west to east (`px=0..14`) within each row, then
north to south (`py=0..6`) over the row partials. ELL slots are visited in
ascending slot order. The ordered host oracle rounds each multiply and add to
binary32 and does not assume fused multiply-add contraction.

The two RHSs have independent active masks but one collective schedule. No PE
may return early. If either active RHS reaches a recursive convergence
candidate or the periodic replacement interval, the same sparse traversal
refreshes every still-active RHS and all refreshed active directions restart
from `p=z`. The iteration-limit traversal is also fresh and may promote an RHS
to converged. It must not overwrite a prior nonfinite, curvature, rho, or input
breakdown. Charge reconstruction is attempted only after both RHS statuses are
fresh-converged.
