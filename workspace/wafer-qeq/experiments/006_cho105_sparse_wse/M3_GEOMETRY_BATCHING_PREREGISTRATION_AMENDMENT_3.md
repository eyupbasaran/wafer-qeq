# Gate E-A preregistration amendment 3

Date frozen: 2026-07-21, before any retained timing invocation.

This amendment preserves amendments 1 and 2 and supersedes only the host
oracle's bookkeeping of a residual-squared scalar after a reliable residual
refresh. The kernel, causal arms, rectangles, numerical settings,
qualification gates, retained 54-invocation schedule, endpoints, exclusions,
and decision rules are unchanged.

## Trigger and disclosure

The fresh amendment-2 campaign passed all six compiles, all twelve SDK support
materializations, and all six materialization audits. Its first untimed device
invocation, R1 control, passed the corrected replicated stats check and the
amendment-2 inactive-lane prediction at `metrics[1]`. Strict comparison then
stopped at `metrics[2]`: the device reported `0x2fe35580` while the
amendment-2 host oracle expected `0x2fddab38`.

The invocation emitted neither a qualification capture nor a child result.
No retained invocation ran, and no retained device timing was read or
inspected. R2--R6 device solver outputs remained unobserved when the corrected
six-geometry predictions below were generated. The failed root is
`results/m3-geometry-batching-campaign-v3` on the qualification host. It is
retained as negative evidence and must not be resumed or relabeled as a
completed campaign.

After the fail-closed stop, one separately labeled, lock-isolated R1 control
diagnostic replay reused the compiled v3 binary and copied only the untimed
scientific/path ABI. It did not resolve timer symbols, calculate cycles, or
retain simulator trace. Its explicitly unvalidated raw capture has SHA-256
`c2f7295d95fda4593f1053d3379e5076013929567fd10f295189fd35e66fd81b`
and exists only to confirm the disclosed R1 failure;
it is not qualification or timing evidence.

## Root cause

At R1 update 51, the recursive t residual reduction is `0x2fddab38` and meets
the convergence threshold. The PE then executes its mandatory reliable
refresh. `process_refresh_scalars()` assigns the fresh reduction back to
`residual2_t`; the refreshed value is `0x2fe35580`, still below threshold, and
the RHS becomes inactive. `finish_run()` subsequently exports that refreshed
scalar as `metrics[2]`.

The host reference performed the same fresh SpMV, replaced the residual vector,
and made the same convergence decision, but left its `recursive2` bookkeeping
scalar at the pre-refresh value. Thus host and device solver states, stats,
charges, chemistry gates, and execution path already agreed; only the final
strict diagnostic oracle retained stale host state.

The correction assigns each completed fresh residual-squared reduction to the
host `recursive2` slot before convergence logic, exactly mirroring the PE.
A regression test freezes the R1 terminal-refresh identity
`metrics[2] == metrics[4] == 0x2fe35580`.

## Corrected predictions frozen before rerun

Geometry stats remain exactly those frozen in amendments 1 and 2. The newly
predicted final recursive slots and independently recomputed mandatory-fresh
slots are:

| ID | `metrics[1]` | `metrics[2]` | `metrics[3]` | `metrics[4]` |
|---|---:|---:|---:|---:|
| R1 | `0x00000000` | `0x2fe35580` | `0x3237d600` | `0x2fe35580` |
| R2 | `0x00000000` | `0x2f8d7d80` | `0x32694a00` | `0x2f8d7d80` |
| R3 | `0x00000000` | `0x2fde4980` | `0x326f2f00` | `0x2fde4980` |
| R4 | `0x00000000` | `0x2fbec480` | `0x32496c00` | `0x2fbec480` |
| R5 | `0x00000000` | `0x2fcf2580` | `0x32385800` | `0x2fcf2580` |
| R6 | `0x3247a400` | `0x2fd50200` | `0x3247a400` | `0x2fd50200` |

The regenerated host-qualification JSON freezes all 16 metric words,
auxiliary and charge hashes, stats, traces, and dense-f64 chemistry gates for
all six geometries. Its SHA-256 is
`7b8abe3ec7538a1f2c9e02a76f06e93155d6cb87370f534dc2bb937685148207`.

## Rerun rule

All three failed campaign roots are immutable. A rerun must use a fourth fresh
result root, recompile every geometry, redo all materialization evidence, and
execute all 18 untimed C/S/B qualification invocations. Retained timing remains
forbidden unless every amended bitwise oracle and every original chemistry and
provenance gate passes. Any further mismatch requires another prospective
amendment; expected values must not be edited in place after observing more
device output.
