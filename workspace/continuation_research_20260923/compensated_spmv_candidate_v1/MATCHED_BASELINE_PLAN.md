# Matched ordinary baseline for the compensated 40x25 operator

Design only, 23 September 2026. This note does not change source, authorize a launch, or establish a numerical or performance result.

## Immediate comparison

After the compensated q55 product passes its frozen numerical screen, compare it with a new **single-mode ordinary baseline** on exactly the same q55 bits. Use the same represented 3000-row matrix, seed-0 permutation, 40x25 grid, three row-owned values per PE, transpose, routes, packet formats, wrapper collectives, native status fields, timestamp hooks, and host readback sequence. Keep the one-call epoch1/mode0 admission in both arms.

Derive this baseline from the frozen compensated candidate, not by launching the old mixed-mode binary. The candidate manifest SHA is `e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7`; its complete delta is `candidate-v1/changes.diff`, SHA `c1f978c679a34c149d1c979fcbe1e2455d96d8ca04e2a3afd3b169d77640706f`. Keep that candidate and all previous evidence unchanged.

## Minimal source delta

Only `hypersparse_spmv/pe.csl` needs to differ between the paired one-call sources; the remaining 1,008 source files, including `kernel.csl`, remain byte-identical. Line numbers below refer to `candidate-v1/source/hypersparse_spmv/pe.csl`.

| Site | Ordinary baseline change |
|---|---|
| 212-236, correction declarations and helpers | Remove the three compensation arrays and the two compensation-only helper functions. |
| 663-664 and 697-698, directional updates | Retain the explicit `const product: f32 = ...` expression; replace each compensated update with the ordinary FP32 sum plus that product. |
| 847-855, directional merge | Replace the compensated sequence `(sN,cN,sS,cS)` and final correction with the original `sN+sS` merge. Preserve all row traversal and buffer placement. |
| 872-873, 966-967, 1003-1004, owner updates | Replace each compensated update with the ordinary addition at the same destination, retaining the callback structure. Actual arrival order may change with instruction timing. |
| 706-714, completion | Keep the common duplicate-completion guard before the timestamp. Remove only the owner `sum+correction` loop; both arms timestamp after all of their arithmetic. |
| 1840-1849, initialization | Remove only correction resets. Retain the existing sum, index, train, status and transfer-state resets. |

Keep `const h_mode=0`, the error-only `begin_carry`, and strict epoch1/mode0 `start_h` guard unchanged. The native192 implementation is a lifecycle/comparison precedent, not source to transplant: its 8x8 ownership and instrumented arithmetic ABI differ.

The baseline removes 972 bytes of compensation state per PE: two 120-word directional arrays and one three-word owner array. Resetting this state and finalizing it are part of the compensation cost being measured. Do not retain dummy correction work in the baseline or subtract its cost afterward. Linked code, alignment and stack effects remain measured/unknown until the new ELF check. Explicit source temporaries alone do not prove that the optimizer avoids fusion or reassociation; this compares the emitted implementations, not a certified isolated instruction cost.

## Reuse and compilation requirements

| Planned operation | Current compensated build reusable? | Additional compilation |
|---|---|---|
| One q55 product, or another frozen input in a fresh session | Yes, conditional on successful compile/ELF gates; its ABI is input-independent. | New ordinary baseline needs one full 40x25 compile. |
| Three consecutive products q55, q48, q55 in one session | No. Current source explicitly rejects epoch2. | Both arms need the same narrow epoch1..3/consecutive-epoch guard change and separate new builds. |
| Resident solver with checkpoint callbacks | No. Operator-only binary lacks resident solver state/control. | Both complete resident variants need new builds and fit checks if accepted-solve cost is compared. |

Three fresh sessions are not evidence for in-session reset. Three-call outputs must retain epoch identities; the current independent auditor requires unique checkpoint labels, so audit repeated q55 cases separately through its unchanged single-case path. A future three-call pair must use identical session structure, fixed inputs, host poisoning/readbacks, epoch checks and instrumentation. Any changed instrumentation requires a corresponding new matched arm.

## Measurement and falsifiers

Use the preserved root READY-to-DONE cycle interval, with the same root and same boundary definitions in both arms. This includes paid transpose, resets, wrapper communication and the implemented arithmetic; host uploads/readbacks lie outside that interval. Do not use SSH duration or simulator wall time as the SpMV speed metric. Do not subtract wrapper-only timing to invent an arithmetic-only result. Report raw intervals and `compensated_cycles / ordinary_cycles`, alongside numerical errors, static memory and exact binary identities. One pair provides one paired observation, not a run-to-run distribution or a hardware speedup.

The control must retain exact matrix initializer checks, all 1,000 image memory checks with the 1,024-byte static reserve, protocol/custody validation, and the same independent represented-H32/q audit. An ordinary numerical-screen failure is a valid accuracy/cost result, not permission to relax the error budget. A protocol, input identity, placement, clock or custody failure invalidates the timing comparison. An accepted q55 product does not establish a solved QEq endpoint.

Before running a full resident comparison, decouple logical Hp/Hq purpose from native mode: both products use native mode0, while pilot state determines which residual/update callback follows. Retain the existing residual, charge-error and neutrality thresholds. The meaningful endpoint comparison is accepted-solve cost, including checkpoints, restarts and failed acceptance attempts; equal iteration counts or single-product speed do not establish it.

The older 192-row paired result reported 113,574 versus 58,371 instrumented cycles (1.945726x). It used a different matrix, 8x8 mapping and stage instrumentation. It is context only and cannot supply the denominator or predict the cost of this 3000-row implementation. Source: `../../continuation_research_20260910/native192_compensated_v1/RESULT.md`.
