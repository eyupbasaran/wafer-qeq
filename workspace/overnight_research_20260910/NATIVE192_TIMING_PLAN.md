# Native principal192 timing: minimum defensible next gate

## Decision and scope

Qualify a resident, single-RHS timing wrapper around the now-correct SDK-derived row-scratch kernel. Keep the native numerical/transport module byte-identical to its qualified revision. Change its enclosing kernel and layout to use the already-qualified common allreduce and root-clock hooks. First report a **native-input-layout kernel interval**. A row-owned resident solver comparison additionally requires an on-device input redistribution; the first timing gate does not include that work and cannot establish a solver speedup.

This is a plan, not implemented timing evidence. The main agent reports that the row-scratch native qualification has passed its independent actual audit: four products, 768 checked scalar outputs and exact repeated-input matches. Those observations permit this derivative gate; they do not qualify a changed callback or added resource allocation automatically.

The immediate purpose is to learn whether further custom-transport optimization is justified against a competent 2-D decomposition. Neither the row-scratch correction nor a first kernel timing result establishes publication-level novelty.

## Work and ownership contract

Both arms use the same exact FP32 principal matrix `H32[:192,:192]`, 7,180 nonzeros, 64 PEs on an 8-by-8 rectangle, and the existing two FP32 vectors. Each measured numerical call produces one scalar `y = H32 x`; there is no paired-lane, extra CSR-order traversal, or full PCG claim.

For PE `(x,y)` and local lane `j` in `0..2`:

| Quantity | Global index |
|---|---|
| Custom input and output | `24*y + 3*x + j` |
| Native input | `24*x + 3*y + j` |
| Native output | `24*y + 3*x + j` |

Thus a row-owned input triplet at owner `r = x + 8*y` belongs at native owner `T(r) = 8*(r mod 8) + floor(r/8)`, or coordinate `(y,x)`. The eight diagonal owners remain local; **56 triplets / 168 scalar values per RHS change PE**. Native output already has the common row-owner layout; no extra output permutation is required for this particular shape and ordering. This count is a logical ownership count, not measured word-hops or cycles. The authoritative driver formulas are `sdk_principal192_rowscratch_v1/simulator_driver.py:63`.

The first gate may preload the two different input layouts before timing. Its table must display “input redistribution excluded” beside the native interval, and “row-owned input” beside the custom interval. Do not use a hidden host transpose or add a separately measured permutation time to the kernel time and call the sum an observed integrated solver step.

## One resident entry point and one clock

Use the same qualified allreduce source, payload length three, reduction semantics and reference PE `(7,7)` as `scalar_custom_timing_v2`.

1. Before timing: validate immutable configuration and expected epoch/mode, clear only wrapper bookkeeping, enable the local timestamp counter, and perform the common precheck and READY gather.
2. At the reference PE, the existing pre-broadcast hook records `t0` after READY contributions arrive and before releasing any PE to the body.
3. In the READY completion callback, perform ordinary per-call outer-body preparation, then call `spmv_mod.spmv(&x_tx_buf, &y_local_buf)` exactly once for a numerical mode. This call and its `init_task` resets remain inside the interval.
4. Replace the enclosing import's `f_callback = sys_mod.unblock_cmd_stream` with a completion function. It checks wrapper state, contributes the local completion/epoch/error record, and enters DONE once. It must not unblock the host before DONE finishes.
5. At `(7,7)`, record `t1` immediately before the DONE broadcast, after every PE's completion contribution has arrived. Preserve both 48-bit values. The subsequent DONE callback checks the common record, finalizes status, and then unblocks the host.

Name the result **reference-PE release-to-completion-gather simulator cycles**. It includes release propagation, per-call preparation/reset, native vertical trains, local arithmetic, sparse horizontal reduction, both row-scratch copies, retained internal native timestamp reads and completion gathering. It excludes host transfers, immutable matrix preprocessing, compilation, the READY gather and the final DONE broadcast. It is neither a physical-device measurement nor pure SpMV arithmetic time.

The custom arm's measured MP initialization barrier, 12 transport-phase barriers, tag checks and per-call state management remain real costs of that implementation. Do not remove them retrospectively, add twelve artificial barriers to the native algorithm, or silently compare native body timestamps with the custom wrapper interval. A shared causal start/end contract is required; identical internal algorithm phases are not.

Keep the two native internal timestamp reads in the byte-identical module. Their instrumentation cost is included. Their local timestamps are not the comparison metric. The supported time API reads a local 48-bit counter as three little-endian 16-bit words; it does not establish a shared PE clock. Reject malformed, missing, duplicate or decreasing endpoints; do not hide a reset error with modulo subtraction. Keep the current decoder carry tests and bounded-operation assumptions.

## Resources and completion handoff

The qualified native PE module is `sdk_principal192_rowscratch_v1/source/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl`, SHA-256 `c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3`. Its arithmetic, row-scratch, route-reset, RX, TX and state-machine source should remain byte-identical for this gate. Only the enclosing kernel/layout, copied common wrapper modules and host timing contract change.

| Resource | Native SpMV / service use | Proposed common wrapper |
|---|---|---|
| Routable colors | Native 1–6; memcpy 20–23 | 7 |
| Input queues | Native 4–7; memcpy 0–1 | 3 |
| Output queues | Native 2–5; memcpy 0–1 | 6 |
| Local task IDs | Native 10–20, 24–26; service 21, 27–30 | 8, 9, 22, 23 |
| Explicit DSRs | Several, including ID 1 | Sequential reuse of destination/source ID 1 |

IDs 4–7 are not legal WSE-3 local-task IDs. The wrapper must use its four configurable local task parameters; it cannot reuse the custom arm's 17–20 assignment in this native context. The qualified asymmetric-queue allreduce copy provides input 3/output 6 without changing native queue bindings. Copy it byte-exact and pass new task IDs through layout parameters.

The native completion path gates `start_reduce()` on both vertical resets, waits for both horizontal trains to stop, then calls `f_callback()` as its final source action. This supports sequential local DSR reuse. It remains necessary to review the new callback chain and qualify its compiled/runtime behavior; a source argument is not proof against automatic allocation or outstanding low-level state issues.

Do not add an asynchronous MP redistribution module and assume callback IDs are available: this ledger uses every available local task ID through 30. Input queue 2 and output queue 7 appear unassigned, and bank 14–18 is separate, but free queues alone do not provide a valid completion protocol or extra task IDs. A future transpose needs an explicit resource/liveness design, possibly a reviewed sequential task-dispatch mechanism. It is not part of this first wrapper patch.

Check every stored ELF's static bounds, exact compile parameters and source identities before runtime. The added allreduce code/state changes the memory result; the old native memory gate cannot be reused as the new total. Report static section bounds without inventing a stack high-water mark or requiring one unique ELF file per PE.

## Qualification and reporting

Use one fresh build and a bounded single SDK session with six predetermined calls: wrapper-only, `s`, `t`, `s`, `t`, wrapper-only, each with a new epoch and per-call raw capture. Keep both baseline calls and every numerical interval, including the first. Preserve all earlier uninstrumented evidence.

The native wrapper-only mode may exercise outer wrapper bookkeeping and output poison preparation while bypassing `spmv()`. Label it **wrapper-only baseline**, not “native reset cost”: it does not execute the module's `init_task`. Likewise, the existing custom reset-only mode includes MP reset and its required INIT barrier. These two baselines have different bodies and must not be subtracted to claim exact arithmetic or communication cycles. If an identical empty wrapper control is desired later, qualify it as a separate declared ablation.

For each numerical call, check all 192 outputs against the same exact source H32/vector arithmetic reference and the already-predeclared native cancellation-safe bound (`gamma_34` times the exact absolute-product sum, plus reference-rounding handling). Keep the custom arm's order-specific bound appropriate to its algorithm. Different summation orders are allowed; a common global tolerance must not replace the validated bounds. Echo matrix and input before/after as in the actual qualification, outside the interval. Keep sentinel, epoch, completion count, sticky error, exact one-endpoint-per-root and zero-endpoint-on-other-PE checks. Preserve partial captures if a D2H call fails and do not continue later epochs after failure.

Report individual cycles and min/median/max for repeated identical work. Do not turn deterministic simulator repetitions into physical-hardware confidence intervals. The current custom baseline and profiled derivative are separate builds: use the unprofiled `scalar_custom_timing_v2` for the comparison, with profile data only as a clearly marked diagnostic. Preserve compile time, wall-clock simulator cost, memory and instrumentation details separately.

## What would make the comparison solver-ready?

A subsequent integrated native arm must start with row-owned `x`, move the 56 off-diagonal triplets to native input owners entirely on device, run native SpMV, and finish with the already row-owned `y`, all between the same `t0` and `t1`. It must validate the relocated input bits, use alternating/repeated inputs, and retain the same numerical gate. Any setup, buffering, synchronizations and error checking required by the chosen transpose are charged inside that interval. The diagonal triplets still incur whatever local staging the implementation performs.

A dedicated transpose-plus-kernel control is the minimum next ownership gate, not full PCG. It must be qualified and timed as an integrated operation; isolated measurements do not prove overlap or additive cost. Maintaining two vector layouts throughout PCG is another possible design, but its local vector updates, dot products and copy consistency would need separate full-solver accounting.

First obtain the native-layout kernel measurement. If it is already substantially more competitive than the checked row-halo implementation, prioritize the ownership-complete native path and full solver profiling rather than more custom transport tuning. If the ordering is close, missing redistribution and instrumentation costs prevent a meaningful solver winner. If the native-layout result is slower, that is evidence about these implementations on this small principal submatrix, not a general superiority result or a paper claim. Do not extrapolate any 192-row result to the full water3000 source matrix.

This plan changed no device code, runtime configuration or existing evidence, and performed no remote operation.
