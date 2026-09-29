# Critical next-step decision

2026-09-10, about03:50 UTC. Read-only planning; no new arithmetic experiment or source edit performed.

## Decision before04:30

Complete the already prepared four-row device replay and its audit. If time remains, the smallest useful numerical bridge is the [fixed seven-checkpoint,40-column-block association check](PLAN.md), with its30-second evaluation/audit cap. Do not introduce a new distributed native kernel tonight merely because the local row tree works.

That offline check answers one concrete question: **does the accepted full-row checkpoint still produce an acceptable FP32 online residual when its terms are first grouped into the actual native column partitions and then merged with a fixed tree?** A failed answer would immediately stop the proposed association path; a passed answer would justify a new, separately specified blocked-checkpoint solver test. No continued solve is needed to make this first decision.

This remains a candidate blocked arithmetic model, not an emulator of current native execution. Its accepted q has the same true charge error whichever Hq evaluator is applied. What can change is the computed residual and online decision; that distinction must remain visible.

## The concrete native-source obstacle

The qualified SDK-derived inner source contains three arithmetic decisions absent from the host complete-row tree:

1. `compute_north_fn` consumes columns in descending order, and `compute_south_fn` consumes them ascending (lines614–668).
2. `compute_local_task` sends the PE's own input segment into the north or south accumulator according to `is_rx_south_done` (lines1549–1566). This depends on execution progress, not simply the matrix coordinates.
3. `start_reduce` first merges N/S partials; subsequent `reduce_local_west` and `reduce_local_east` add received partials into the same output according to task execution (lines779,796,889,925).

Replacing a local expression with pairwise summation does not determine the final row's association. Forwarded sparse coaches also carry row/value payloads, not the proposed full set of source-column-indexed tree leaves. An ordered row-partial tree therefore needs an explicit provenance/ordering protocol, retained partial storage and completion conditions. Those are meaningful implementation changes with memory and communication costs.

## Smallest later test against actual native execution

After the blocked model passes, the smallest honest device comparison is **one fixed SpMV input with a source-matched arithmetic trace** in a fresh namespace: record which accumulator receives each local segment, local N/S row partials, and the order/identity of horizontal contributions for a prespecified small set of output rows. Reconstruct those returned operations independently and compare their result with a deterministic blocked-tree alternative on exactly the same coefficients/vector.

Reuse a qualified geometry and bound the instrumentation; retain unchanged native sources and baseline evidence. A192-row slice is sufficient to qualify that tracing/association mechanism but cannot establish full-water QEq accuracy. For a full-water stopping claim, the accepted3000-row q and H32 must eventually be evaluated under the actual full geometry. An input-only replay of the real allreduce would address another issue, the global scalar association, and must not be reported as a native Hq check.

No new such tracing run is proposed before the present cutoff unless its code, fixture and independent review are already complete. Recorded traces are diagnostic and can perturb arrival order; they prove the observed association, not every possible schedule. They are a first comparison, not a universal numerical guarantee.

## Falsifiable research question

**Can a fixed checkpoint-only accumulation policy, implemented under native two-dimensional ownership, make FP32 QEq stopping reliable at a common true H32 stationarity and charge-error gate without online high-precision corrections, and what additional memory, communication and arithmetic does it require?**

The immediate hypothesis is narrower: the new two-level blocked tree preserves the accepted candidate's online5e-7 decision. Reject it if the frozen block model loses that decision; do not adjust thresholds or tree order. Later reject practical integration if the actual device association fails the same numerical gate or its mandatory checkpoint storage/communication cannot fit the validated implementation budget.

Success at one fixed q is insufficient: a future blocked residual feeds restart directions and can change the entire trajectory. A fresh fixed solver screen would need common H32-reference stationarity, maximum charge error and separately stated neutrality checks, all checkpoint work, and a competent standard repaired control. Multiple matrices/frames and a defensible chemical error criterion remain missing.

Residual replacement and pairwise summation are established methods. This question currently identifies an implementability and reliability gap in our prototype. It does not establish a novel method, a publishable result or a speedup. The morning decision can be limited to whether the new blocked arithmetic warrants further engineering.
