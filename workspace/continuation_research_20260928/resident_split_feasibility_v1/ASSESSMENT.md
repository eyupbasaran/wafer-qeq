# 3,000-row resident solver: next structural step

## Decision

No-go for a complete 3,000-row SDK-derived cold solve in the current remaining window. The original and pruned resident programs both fail linking, and neither produced a runnable compute ELF. A fresh geometry or helper-annotation attempt is not justified. No candidate, compile, simulator or remote operation was performed for this assessment.

The smallest credible **architecture** experiment is a dedicated scalar/state coordinator plus a compact local-vector worker on each of the existing 1,000 matrix PEs. This is an engineering hypothesis with a strict memory budget, not an established fit, speedup or novel method. Moving only divide/sqrt to the existing matrix-owning root is insufficiently motivated.

## What the evidence actually says

| Measured or source-exact quantity | Bytes |
|---|---:|
| Actual standalone compensated SDK 3,000-row maximum linked endpoint | 46,272 |
| Remaining room below the unchanged 48,128-byte gate | **1,856** |
| Its maximum-image `.text` / `.data` / `.bss` | 28,020 / 9,088 / 7,704 |
| Its `.data.lo` / task table | 424 / 1,024 |
| Current 40x25 nine-array matrix allocation per worker | 8,976 |
| Source-scaled six float and six uint16 row-scratch arrays | 4,320 |
| Actual complete CHO105 maximum `.text` | 36,024 |
| Actual CHO105 `barrier_done` function, including inlined live controller work | **13,732** |
| Actual CHO105 `pilot_sqrt` / `__divsf3` symbols | 404 / 348 |

The first rows are actual 3,000-row operator measurements, not extrapolations from CHO105. The matrix already fits with the communication/operator program. Adding the complete resident controller is the failing integration. The 1,856-byte margin is a demanding budget for any worker additions; a coordinator alone does not automatically solve it.

The CHO105 callback occupies 38.1% of its text. That identifies a substantial combined control/vector/bridge code region; it does **not** make all 13,732 bytes removable. Dividing global scalars and taking square roots account for much smaller standalone symbols. A useful split must remove replicated **phase control and scalar-state handling**, while retaining a small worker dispatcher and local vector arithmetic.

The fresh pruned compile still reports exhaustion for `.bss`, `.data.hi` and the task table. These are placement failures, not evidence that those named regions alone are the cause. No returned 3,000-row resident ELF establishes an exact overflow. Earlier source-scaled estimates of approximately 53,918 bytes are planning estimates, not linker bounds.

Prior noinline experiments already tested the obvious small changes: `pilot_reduce` saved 0–196 raw bytes; short-vector helpers about 1.1 KiB; extra scalar leaves about 1.9 KiB relative to the inspect-only variant. All still failed. The larger inspect-only saving was already incorporated in the current lineage. Do not count those savings again. The earlier coordinator idea was documented on 15 September; it has not become a demonstrated solution in the records reviewed here.

## Concrete proposed boundary

Keep the exact matrix, 40x25 ownership, represented coefficients, SpMV routes and local three-element vector arithmetic on the matrix PEs. Replace the replicated full PCG phase machine with a small closed command set: form local sums/dots, project, precondition, update q/r, update p, form the true residual, and launch the existing operator. q/r/p/z/v remain local; neither q nor a reference solution is supplied by the coordinator.

Put phase progression, den/d/rho/alpha/beta, divide/sqrt, checkpoint decisions, counters and acceptance state on a **separate matrix-free tile**. Do not overload the present matrix-owning reduction root. The compute-root reduction result must reach the coordinator, and the resulting phase-tagged scalar packet must return to workers. Keep the existing ADD association and two-pass projections; charge the added packet/handshake, routing, extra tile(s), setup and failure consensus. The current synchronous before-broadcast hook cannot simply block on an asynchronous reply or recursively start another collective.

This requires a new explicit ABI. Its proof obligations include epoch/phase ownership, one outstanding command, completion before buffer reuse, all-worker participation/error aggregation, original scalar operation order and signed-zero/normal-range behavior. Global scalar error handling must not silently change the successful or failing termination rules. The numerical thresholds and independently recomputed true endpoint stay unchanged. A new diagnostic layout must preserve equivalent evidence rather than discard inconvenient checks.

## First actionable work item and stop rules

First prepare a phase/packet table and **one compact worker continuation design against the already fitted standalone 3,000-row operator**. Budget all new worker code, q/r/p/z/v state and observation storage against its measured 1,856-byte worst-case margin. Budget the coordinator independently with no matrix or SpMV program. This local interface/resource design is the next task; it is not a request for another full compile today.

Only after that source review should one future bounded compilation test representative worst-case workers **and** the coordinator. Require the original 48,128-byte endpoint gate for every eventual real PE and retain the 1,024-byte reserve. A stub selection is compile-only and cannot admit runtime. If the worker extension cannot fit its genuine budget, stop the coordinator-addition hypothesis rather than accumulate flags or lower the reserve. A deeper rewrite of the operator's control/observation layer would then be a separate project.

Even successful capacity tests establish only engineering feasibility. Full-grid initialization, stack/resource lifetime, loaded placement, protocol, true endpoint and charged end-to-end comparison remain separate gates. Standard coordinator control, PCG and SDK SpMV should not be described as research novelty.

## Simulator window

The matched compensated SDK two-H operation took **2,542.934 seconds (42.38 minutes)**. That includes startup/readback, and cannot be divided by two to claim a pure-H wall time. Its lower device-cycle count than the dense control did not produce lower simulator wall time; global cycles alone do not predict event-driven simulation cost.

The existing independently prepared dense resident build already fits at 46,000 bytes. Its retained cold/two-H measurement supports a roughly **13-hour planning scenario for 57 H**, before full resident scalar work and readbacks. This is not a proven lower bound or convergence prediction, but it is enough to reject a few-hour promise. The host FSAI result at 14 total H has neither a native implementation nor an admitted complete-solve wall budget. Neither warm starts nor shorter caps can substitute for a full cold endpoint.

For a future full-3,000-row proof, a sufficiently long authorized simulator window using the existing dense build is a more concrete route than another speculative SDK compile. The proposed worker/coordinator split addresses SDK memory; it does not itself solve simulator throughput or justify running this evening.

## Inspectable sources

- `../sdk_pruned_compile_v2/retrieval-v1/retrieved/{operation.json,logs/compile.stderr}`: latest failure, no runtime.
- `../../continuation_research_20260926/sdk_compensated_compile_v1/retrieval-v1/retrieved/{operation.json,memory.json}`: actual standalone 3,000-row fit; maximum image `bin/out_519_0.elf`, SHA-256 `db93cb47b71e1ceab24e2b0c62da9ed2c1fa26f1b256abaa4d6820662ab8ec00`.
- `../sdk_geometry_capacity_v1/{REPORT.md,anchor-symbols-v1.json,LEGACY_MODE_DIAGNOSIS.md}`: full actual CHO105 attribution and exact matrix/scratch sizes.
- `../../continuation_research_20260914/resident_pcg_v1/{outline_reduce_v1,outline_inspect_v1}/OUTCOME.md` and `../../continuation_research_20260915/{resident_memory_v1,resident_vector_v1}/OUTCOME.md`: prior tested code-size changes.
- `../../continuation_research_20260915/resident_memory_v1/NEXT_DECISION.md` and `../../continuation_research_20260916/resident_architecture_v1/SESSION.md`: earlier structural options and the later 1,500-PE pilot history.
- `../dense_full_runtime_v1/FEASIBILITY.md` and `../../continuation_research_20260926/sdk_compensated_runtime_v1/retrieval-v1/retrieved/logs/runtime.status.json`: retained simulator scheduling evidence.
