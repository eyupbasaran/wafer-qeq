# Source-grounded interpretation guide

Prepared while the first raw-timeline campaign runs, before looking at its phase
results. This file is additional local documentation; it changes no frozen code.

The six categories are solver-stage envelopes. They mix local arithmetic,
collective service/waiting, numerical guards, audit work, callback scheduling
and profiler bookkeeping.

| Category | Count | Included work |
|---|---:|---|
| setup | 1 | Timed state initialization, owned-row input checks, validation AllReduce, callback checks. |
| initial_x | 1 | x preparation/gather, SpMV, residual/Jacobi/search-direction initialization, local norm/rho sums, initial scalar AllReduce and stopping checks. |
| p_update | 46 | p preparation/audit/gather, SpMV and Ap trace, local pHp sum and AllReduce, alpha/x/r update, residual AllReduce and branch decision. |
| refresh_x | 7 | x preparation/gather, fresh SpMV/residual, local norm preparation, refresh AllReduce and convergence checks. |
| direction | 45 | Jacobi/rho preparation, rho AllReduce, beta/p update, direction-error AllReduce and callback checks. |
| final_x | 1 | x gather, SpMV, fresh residual/solution sums, scalar AllReduce, lambda/q reconstruction, charge-sum AllReduce and final checks. |

The source-qualified census is 55 vector gathers, 55 dual-RHS SpMV calls and
193 scalar collective calls. It is specific to the accepted 46-update path.
Calling all of the remainder outside SpMV "communication" would be incorrect.

## Readout rules

1. Read the predeclared whole-duration overhead gates before attributing costs.
2. Confirm all scientific fields, chemistry gates and timing repetitions pass.
3. Compare absolute PE-local category totals and their denominators, not just
   percentages. A percentage may fall when another category grows.
4. Subtract the existing P-gather intervals only from their matching P-update
   intervals on the same capture and PE. The remainder is mixed work/waiting.
5. Do not sum category maxima from different PEs. Latest-finishing-PE accounting
   describes one PE's timeline; another PE can delay it through a collective.
6. R1/R3 simultaneously changes row ownership, PE count, collective geometry and
   local FP32 grouping. The profile does not isolate partitioning causality.

## Profiling completion boundary

A passing timeline completes macro-stage accounting, not the advisers' full
SpMV-versus-scalar-reductions-versus-vector-work distinction. The earlier
accepted local-SpMV pilot covers R3 only. A matched R1/R3 local-SpMV probe is the
smallest direct way to measure their row-loop difference. Any further split
should target the important macro-stage identified by the actual data.

For P-update that means pHp/residual collective intervals versus alpha/x/r work;
for direction it means rho/direction-flag collectives versus Jacobi/beta/p work.
No finer campaign is authorized or launched by this documentation alone. A
failed gate is retained as diagnostic evidence and is not relaxed after seeing
the data. The separate 48-hour paper-readiness effort has not started.

## Source and review

Independent read-only source review by profile_design_review. The unchanged
source is `../device_v1/package-v1/repo/experiments/006_cho105_sparse_wse/pe_multirow_control.csl`
(SHA-256 `f0d11f33759857b43f7ff41e41541f3a245d365a74f7c58ec5e186c08ae325ea`).
Key entrypoints: x gather line 288, p gather 324, direction 802, original timed
start 1297 and end 299. Callback bodies: initial 368-511, update 513-720,
refresh 723-799, direction 802-962, final 964-1115.
