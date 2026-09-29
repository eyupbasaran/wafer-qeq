# Accurate full-solve control: remaining-window feasibility

Reviewed locally on 29 September 2026. Deadline: **14:00 UTC / 17:00 Istanbul**.
This review read preserved evidence only. It did not run a compiler, solver,
simulator, SDK, package builder, SSH command or numerical reference computation.
All paths below are relative to `C:/Users/eyupa/Documents/Cerebras 2`.

## Decision

**NO-GO for an additional fair, complete 3,000-row control solve in this window.**
The strongest released accurate SDK-derived implementation is a two-product
operator control. Its full resident integration has failed compilation twice;
neither attempt retained a runnable ELF. There is no already-qualified SDK
full-solve executable and no evidence-backed complete-operation budget that
fits the remaining time.

The new dense-exchange result establishes an accepted full-size cold solve and
its measured root-bracket cost. It establishes no comparative full-solver
speedup. Preserve this distinction in the research summary.

## Current result is now stronger than the older handoff

The older readiness notes and opening paragraphs of `RESEARCH_WINDOW_1700.md`
predate completion. The current custody join is:

`continuation_research_20260928/dense_longrun_1700_v1/terminal_audit_v1/join-capture-v1/stdout.txt`

It reports `PASS_INDEPENDENT_3000_ROW_COLD_SOLVE_ENDPOINT_WITH_CUSTODY`:

| Quantity | Observed result |
|---|---:|
| Rows / compute PEs | 3,000 / 1,000 |
| Updates / explicit checkpoints / H products | 52 / 5 / 57 |
| Complete cold-solve root bracket | 26,029,679 cycles |
| Independent projected relative residual | 3.675046815132618e-7 |
| Maximum absolute charge error | 3.9601988532922405e-7 |
| Scaled neutrality | 5.884727708241788e-10 |
| Simulator orchestration duration | 54,461.874154359 s, about 15.13 h |

The orchestration duration is a scheduling observation, not device latency.
The full-solve bracket includes cold setup and the resident controller; it
excludes the initial BOOT reduction, terminal broadcast tail and host I/O.
Those boundaries are specified in
`continuation_research_20260926/resident_integration_v1/PROTOCOL.md`.

Acceptance remains one simulator observation. Complete runtime CSR persistence
was not read back: the frozen driver checks static prefixes plus the admitted
all-image initializers. First Hp and terminal Hq were replayed from their actual
captured operands; the entire intermediate trajectory was not replayed. These
limits remain unchanged by successful completion.

## What the strongest accurate SDK comparison actually establishes

The released comparison is:

`continuation_research_20260926/sdk_compensated_comparison_v1/comparison-v1.json`

| Fixed two-H workload | Common root-bracket cycles |
|---|---:|
| SDK-derived parallel-Neumaier | 715,586 |
| Geometric row-owned dense exchange | 792,997 |
| Geometric row-owned sparse exchange | 887,739 |

The SDK implementation took **9.7618% fewer cycles than dense** in this workload.
Equivalently, dense took 10.8178% more cycles than SDK. This is evidence against
claiming an existing dense operator advantage.

The arms use the same original represented matrix and exact q55/q48 input
words, reconstructed through their respective permutations. SDK uses seed-0
2-D blocks; the row-owned implementations use geometric ownership. Conversion
and protocol work remain charged in the measured implementation boundaries.
SDK's first history copy is inside the primary bracket, its final history copy
is outside, and instrumentation is explicitly not identical. The result is a
whole-implementation observation, not an isolated partitioning effect.

All three arms passed the unchanged secondary product screens. Those screens
use supplied charge checkpoints and captured products. They do not execute the
device controller, stopping test or a cold solve. In particular:

- q55/q48 are test inputs, not evidence that the SDK solver converged in 55 or
  48 updates. They must not become starting solutions for a cold comparison.
- Different compensated association can change recurrence and convergence.
  Fifty-seven H products in the dense solve cannot be assigned to an unrun SDK
  solve.
- Multiplying either two-H cost by 57/2 would be an extrapolation. It would omit
  or miscount setup, scalar reductions, projections, checks and other resident
  controller work. It is not a measured SDK cycles-to-accepted-solution result.

The actual accurate SDK two-H runtime took 2,542.933958657 s. Its operation
explicitly says `H_applications_max=2` and `full_solver_executed=false`:

`continuation_research_20260926/sdk_compensated_runtime_v1/retrieval-v1/retrieved/{operation.json,logs/runtime.status.json}`.

## Why existing full-size alternatives are unavailable

| Option | Preserved evidence and limitation | Decision now |
|---|---|---|
| Accurate SDK resident ABI28, original | `sdk_resident_compile_v1/retrieval-v1/retrieved`: compiler exit 1 after 1,048.905689293 s; PE memory errors; zero retained ELF files | No admitted executable |
| Accurate SDK resident ABI28, dead-Q_READY-pruned | `sdk_pruned_compile_v2/retrieval-v1/retrieved`: compiler exit 1 after 1,011.394808760 s; task-table, `.data.hi` and `.bss` memory errors; zero retained ELF files | No admitted executable |
| Existing SDK two-H binary, repeatedly called | Qualified only for its two supplied operator inputs and fixed lifecycle; no resident cold controller or full-solve acceptance | A new integration would be required; host steering changes the contract |
| Full resident sparse-exchange source | Source exists in `continuation_research_20260926/resident_integration_v1/candidate-v2/sparse`; the inspected integration records contain the dense compile, not an admitted full sparse runtime | Source availability does not establish compiled fit or bounded completion; also not the strongest measured accurate control |
| Ordinary SDK arithmetic | `sdk_comparison_readout_v1/comparison-v3.json` retains both secondary screens as `INDETERMINATE_HOST_FP64_PROXY_ERROR_BUDGET` | Not a qualified substitute for the accurate control; this does not prove that every ordinary or mixed policy must fail |
| CHO105 full-solve controls | Accepted ABI29/30 runs exist for 105 rows; selective policy result is a separate, smaller case | Cannot serve as the 3,000-row control |
| CPU solve, warm start, supplied checkpoint, shorter cap or weaker tolerance | Changes platform, initial state, work, or acceptance contract | Not the requested matched cold-solve comparison |

The first two paths in the table are under `continuation_research_20260928`.
Their `operation.json`, `logs/compile.status.json` and `logs/compile.stderr`
record compile-only failures, zero requested runtime sessions and no retry.
The failures concern these integrations. They do not establish a fundamental
SDK memory limitation, a best possible SDK implementation, or a scientific
advantage of dense exchange.

## Time and full-operation bounds

The clock observation during this review was **11:33:01 UTC**: 8,819 seconds
remained until 14:00. The reviewed full-solve outer supervisor reserves
`R + 1,635` seconds, including transport, preflight, termination margins,
publication, retrieval, actual ACK and local safety
(`continuation_research_20260928/dense_runtime_tools_v1/window.py`).

At that instant its strict fit rule would allow at most **R=7,183 seconds**,
about 1 h 59 min 43 s. This is only a scheduling ceiling for that reviewed
supervisor, not a new authorization, an SDK completion bound or a proposed
launch. Time spent on new integration, compilation and admission would reduce
the available interval further.

The only actual complete 3,000-row run took approximately 15.13 hours. The SDK
has only a 42.38-minute two-H observation. Neither observation supplies an
upper bound proving that an uncompiled SDK full solve could finish in the
remaining interval. Older approximately 13-hour estimates are explicitly
planning scenarios, not measured SDK full-solve time or rigorous lower bounds.
We therefore have no defensible basis for another complete-control launch.

Repeating the already-qualified two-H test could fit a shorter window, but
would not close the full-solve comparison gap. It is not recommended merely
to add another successful run.

## Recommendation and publication gap

1. Release the accepted dense cold-solve result with its exact numerical,
   timing, simulator and audit scope. This is meaningful engineering progress.
2. Report the accurate SDK two-H advantage alongside it. Do not convert the
   new full solve into a speedup claim or describe SDK compilation failures as
   algorithmic superiority.
3. Use the remaining window for evidence consolidation and a concrete future
   SDK full-controller memory plan. Do not spend it on another speculative
   compile or partial run presented as a comparison.
4. A future comparative claim requires an accurate full-size SDK-derived
   controller that actually fits, unchanged cold inputs and stopping gates,
   matched charged timing boundaries, complete accepted endpoints and a
   sufficiently long explicitly authorized operation window. Repetition and
   additional real systems/sizes are then needed to assess reproducibility
   and generality. These requirements do not guarantee a favorable result.

At present the supportable statement is: **one complete 3,000-row cold QEq
solve passed the frozen acceptance gates in the simulator; the strongest
accurate SDK control remains faster on the measured two-H workload; relative
full-solve performance is unknown.** This is not yet a publication-quality
comparative performance result.

## Evidence identities read for this review

- Full-solve custody join stdout: SHA-256
  `c5978088d98e4bb57b470641548743ec892800c29a84c08fdf3518313f01ed52`.
- Accurate two-H comparison: SHA-256
  `8f23f9648b598bf7ab35f5d3daedd2632a146ee986953b3a8ff2bfe7c16098f1`.
- Original full SDK compile status: SHA-256
  `61dab6020f93c9a2b931cd4c5b80b2ccddcf89094b6ad5e17b8e5394cb969763`.
- Pruned full SDK compile status: SHA-256
  `fc0f291984c7dd840e3a012fe5d5b0e0f0fdae8eca7fc7f8426ef4b9ab354630`.

This feasibility review relies on the preserved numerical and custody
producers. It does not rerun or replace their independent acceptance audits.
