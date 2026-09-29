# Directional product convergence screen

Prospective, CPU-only: exactly four cold frame997 cases, frozen together before source-case execution.

| Product policy | Fixed own-chunk assignment | Fixed owner merge |
| --- | --- | --- |
| Ordinary SciPy CSR Hp; directional Neumaier Hq | north | ascending |
| Ordinary SciPy CSR Hp; directional Neumaier Hq | south | descending |
| Directional Neumaier for every Hp and Hq | north | ascending |
| Directional Neumaier for every Hp and Hq | south | descending |

Use the exact 3000-row represented H32, chi/B/w and seed-0 permutation from `single_pass_inner_v1/plan.json`. The preserved candidate core supplies the complete recurrence unchanged: one-pass inner search/residual projections, two-pass initial/charge-checkpoint/gradient projections, constrained Jacobi, period16 checkpoints/restarts, 200-update cap, first online acceptance, FP32 scalar/vector operations, and complete traces. The only overridden method is `Ops.Hproduct`. The inherited `csr` arm avoids constructing an unused canonical Kahan model; the override decides the product arithmetic explicitly.

The directional model is the unchanged, previously tested 40x25 host model. It forms separately rounded FP32 products; north traverses higher columns descending and south lower columns ascending; each fixed arm assigns the own three-value chunk wholly to north or south. Each directional accumulation retains its Neumaier sum and correction. The block merge consumes `(sN,cN,sS,cS)`, then collapses once to FP32; owner partials merge by Neumaier in the frozen order. All model arithmetic must remain finite normal or zero. Unsupported inputs/intermediates stop that case; no fallback or threshold adjustment is allowed.

This tests whether the source-informed grouping remains usable inside a complete **host** recurrence. It is not a native emulator or convergence prediction: mixed per-PE assignments, task interleaving, compiler fusion, actual callback arrival order, native division/square root and native allreduce association remain absent. The two associations are fixed bracketing examples, not proven numerical worst-case bounds.

Each source case is a separate invocation under the pinned `local_once.py` 120-second watchdog, with a 110-second cooperative guard checked around every H product and at existing recurrence boundaries. Exclusive `cases/<case-id>` outputs retain intent, trace arrays, all existing counters, explicit requested/completed directional-model calls and partial state on a caught failure. External forced termination may prevent final serialization; the outer capture then remains a failure, never a missing-case pass. There is no retry, shared warm-start state, reference access, baseline rerun, compiler, simulator, network, cleanup or VM action.

The online gate stays eta <= 5e-7 and scaled neutrality <= 2^-24. A separate later saved-output audit must check represented-H32 FP64 residual <= 1e-6, maximum charge-reference error <= 1e-6 and scaled neutrality <= 2^-24, then replay the retained scalar/vector recurrence with its existing conditional-on-Hp/Hq limitation. An online return alone is not qualification. Count all failed and nonaccepted cases; do not select a best iterate or retune the policy after inspection. Host elapsed time and logical sums are not native cycle measurements.

Preparation and tiny synthetic tests do not run any source case. The root reviews the frozen plan and owns the four actual launches and independent saved-output audit.
