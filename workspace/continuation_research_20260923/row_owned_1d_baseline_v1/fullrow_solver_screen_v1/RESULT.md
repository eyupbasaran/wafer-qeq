# Full-row checkpoint controls: independently audited outcomes

Exactly the two prospectively frozen cases ran once, under separate 120-second local watchdogs. Both completed normally within the limits. The ordinary case's exit 2 denotes its preserved iteration-cap outcome, not a transport failure. No compiler, simulator or native solver was invoked.

Plan SHA: `4f60442319817ee1d649f3602768c994964c89fcec7ff9bb55017381a459f627`. Saved-output audit: `audit-result-v1.json`, status `PASS_BOTH_FULLROW_OUTCOMES_AUDITED`, one independently qualified endpoint.

| Checkpoint arithmetic | Completed updates | H products | Logical SUMs | True projected relative residual | Maximum charge error | Outcome |
|---|---:|---:|---:|---:|---:|---|
| Full-row ordinary |200|232|1,828|2.67489745e-6|3.86854469e-6|Cap; residual and charge criteria fail|
| Full-row Neumaier |52|57|455|3.49915964e-7|3.96019885e-7|First online candidate independently accepted|

Scaled neutrality passes in both cases. The old absolute charge-sum diagnostic does not pass; it is separate from the unchanged scaled criterion. No endpoint was replaced with an earlier best iterate.

Every search-direction product remains ordinary SciPy CSR. Only checkpoint Hq accumulation changes, using separately rounded FP32 products in complete-row increasing-column order. All core recurrence, projection, restart, input and stopping rules match the preserved owner-first controls. Independent auditing recomputes endpoint metrics and conditionally replays the vector/scalar recurrence using the saved Hp/Hq; it does not independently replay those products.

The two compensated owner-first 2D association controls each used 56 updates, 62 H products and 494 SUMs. The full-row compensated host case uses four fewer updates, five fewer products and 39 fewer SUMs. This is an association-dependent convergence observation on one input, not a native speedup. Logical SUM counts do not directly equal packed native collective phases.

The ordinary capped result has no accepted time-to-solution, so 200/52 and 232/57 must not be reported as speedups. These outcomes do not establish that compensation is necessary at every practical tolerance. A separately declared stopping-rule sensitivity is being prepared, while the native complete-row product test remains pending.
