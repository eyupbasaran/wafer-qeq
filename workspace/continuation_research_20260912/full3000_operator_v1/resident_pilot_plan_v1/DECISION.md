# Next full-size solver step: two resident PCG updates

**Do not launch a 200-update cold solve yet.** The next useful experiment is a
separate, fixed two-update resident-PCG pilot on the qualified seed0 layout. It
should produce actual solver-state transitions and their cost, without claiming
convergence or implementing checkpoint streaming first.

## What the evidence says

| Observation | Meaning and limit |
| --- | --- |
| Original 276,282; seed0 249,380 ordinary READY-to-DONE cycles | Matched instrumented H wrappers; seed0 used 9.737% fewer cycles in one observation each. Includes preparation, redistribution and barriers; not one PCG iteration. |
| Original 1,350 s; seed0 1,267 s whole host sessions | Includes simulator scheduling and transfers; neither isolates resident H wall cost. Original start to first post-read was roughly 11 min and can contain queued computation. |
| 5,536 B measured static headroom | Enough to pursue integration. The prior 552 B named-state budget leaves 4,984 B before added code, pointers, alignment, stack and spills; fit remains unproved. |

A resident loop pays session setup and terminal readbacks once, but retains
native work, control and mathematical reductions each iteration. We have not
measured these recurrence costs or the effect of removing per-H host returns.
Multiplying 1,350 s or 11 min by 200 is not a forecast. Multiplying the hardware
cycle count does not predict wall time on this four-vCPU simulator either.

The earlier Kahan budget note gave approximately 0.98–3.64 hours for **two**
full-size Kahan calls under two different extrapolation assumptions from192 rows,
before some overheads. Those are scenarios, not observations or bounds. Full3000
Kahan remains unmeasured. The existing full-solve proposal pays an initial
checkpoint and further canonical-Kahan checkpoints, making a200-update launch
especially hard to budget or diagnose now.

## Smallest decisive experiment

1. Keep matrix, cold q, r, p, preconditioner and recurrence state resident. Run
   **two complete ordinary-PCG updates**, with the prescribed projections,
   constrained Jacobi setup, alpha/beta and finite/positivity checks. Return to
   the host only after the second update or a common terminal error.
2. Retain both actual p/Hp pairs, q/r states and scalar reduction/update operands.
   Capture them once at termination. This checks H reentry and scratch reuse
   with changing solver-generated vectors, which one H*chi call cannot establish.
3. Independently audit each captured Hp against the original-coordinate matrix
   and its actual p using the same predeclared gamma117 rule. Check dyadic and
   overflow assumptions for those new inputs; reject an unsupported case. Audit
   scalar/vector transitions and report true residual/neutrality diagnostically.
4. Record both H intervals, each active update interval, mathematical-reduction
   cost and complete session wall time. Keep terminal readback separate. This
   supplies a first measured resident cost decomposition; it does not estimate
   variability or certify a200-step completion time.

This pilot explicitly defers the canonical-Kahan checkpoint/first-accept policy;
it is **not** a passing full-solve gate. Use a bounded operation budget chosen
using the completed matched run as limited budget evidence. If both updates audit cleanly and fit,
the next step is one real checkpoint, followed by a bounded convergence run.
Defer the overlay and checkpoint-streaming machinery until these results justify
them. The measured permutation memory gain supersedes the old plan's need to
qualify the overlay first.

Sources: `ORDINARY_RESULT.md`; `PERMUTATION_RESULT.md`; `preloaded_review_v1/RESIDENT_NEXT.md`;
`preloaded_review_v1/PERMUTATION_MEASURED_MEMORY_V1.md`;
`preloaded_transport_tests/budget-v1/stdout.txt`. Planning only; no code or run.
