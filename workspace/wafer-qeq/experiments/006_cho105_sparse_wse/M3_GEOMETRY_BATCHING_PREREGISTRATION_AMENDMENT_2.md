# Gate E-A preregistration amendment 2

Date frozen: 2026-07-21, before any retained timing invocation.

This amendment preserves amendment 1's corrected last-PE reduction order and
supersedes only the host oracle's diagnostic treatment of inactive RHS lanes.
The kernel, causal arms, rectangles, settings, qualification gates, retained
54-invocation schedule, endpoints, exclusions, and decision rules are
unchanged.

## Trigger and disclosure

The fresh amendment-1 campaign passed all six compiles, all twelve SDK support
materializations, and all six materialization audits. Its first untimed device
invocation, R1 control, passed the corrected replicated stats check and then
stopped at strict metric comparison: device `metrics[1]` was `+0.0`
(`0x00000000`) while the amendment-1 host oracle expected `0x3237d600`.

The invocation emitted neither a qualification capture nor a child result.
No retained invocation ran, and no retained device timing was read or
inspected. No other R1 metric word was disclosed by the fail-fast comparison;
R2--R6 device solver outputs remained unobserved when this amendment was
frozen.

The failed root is `results/m3-geometry-batching-campaign-v2` on the
qualification host. It is retained as negative evidence and must not be
resumed or relabeled as a completed campaign.

## Root cause

Before every scalar reduction, the PE calls `zero_collective()`. Its update
path contributes a residual-squared lane only when that RHS is active. In R1,
RHS s converges at update 50 while RHS t remains active for synchronized update
51. The final update therefore reduces an all-zero s lane and deliberately
sets `residual2_s`, hence `metrics[1]`, to exact `+0.0`.

The host reference correctly stopped updating the converged solution and
search direction, but it continued recomputing both residual-norm diagnostics
on every synchronized update. That inactive diagnostic did not influence the
solver, stats, charges, chemistry acceptance, or timing; it only made the
strict metric oracle disagree with the documented PE ABI.

## Corrected predictions frozen before rerun

The host model now initializes per-update recursive residual diagnostics to
float32 zero and computes a lane only for an RHS active at the start of that
update. Geometry stats remain exactly those frozen in amendment 1. The newly
predicted final recursive metric bits are:

| ID | `metrics[1]` (s) | `metrics[2]` (t) |
|---|---:|---:|
| R1 | `0x00000000` | `0x2fddab38` |
| R2 | `0x00000000` | `0x2f8e9bcc` |
| R3 | `0x00000000` | `0x2fda8382` |
| R4 | `0x00000000` | `0x2fbee557` |
| R5 | `0x00000000` | `0x2fcdd90a` |
| R6 | `0x324200e9` | `0x2fd46c02` |

The regenerated host-qualification JSON, which freezes all 16 metric words,
auxiliary and charge hashes, stats, traces, and dense-f64 chemistry gates for
all six geometries, has SHA-256
`71e925db98714a1d4df5adbfd09cf61163a13227a5030ffccd138b8a7d079c82`.

## Rerun rule

Both failed campaign roots are immutable. A rerun must use a third fresh
result root, recompile every geometry, redo all materialization evidence, and
execute all 18 untimed C/S/B qualification invocations. Retained timing remains
forbidden unless every amended bitwise oracle and every original chemistry and
provenance gate passes. Any further mismatch requires a new prospective
amendment; expected values must not be edited in place after observing more
device output.
