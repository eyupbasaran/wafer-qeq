# Resident two-update control integration

Status: local source-design and transformer tests only. No compiler, simulator,
SSH or AWS operation was performed by this subtask. The math fragment must be
supplied and reviewed separately; the transformer deliberately has no default
mathematical implementation.

## Exact boundaries

The source is the qualified seed0 full3000 kernel under
`continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/source`.
Its SHA-256 and the unchanged protocol/native/allreduce hashes are pinned in
`make_kernel.py`. Only the top-level kernel is transformed. Matrix initialization,
ownership permutation, native arithmetic/transport, message-passing protocol,
queues, colors and task bindings are unchanged.

The existing wrapper only admitted epochs 1..4 in modes 0,1,1,0. The new wrapper
admits epochs 1 and 2, both mode 0; the native `start_h` already admits these calls
and needs no edit. Epoch continuity remains checked against
`last_completed_epoch + 1`.

The transformer makes seven changes, all exact-anchor replacements:

1. Update the `run_config` comment.
2. Change the wrapper's epoch/mode domain to two ordinary calls.
3. Put `pilot_before_root_broadcast()` before the existing root/active checks.
4. Put `pilot_barrier_done()` before the existing callback's active check.
5. Rename the old `start()` to unexported `start_operator()` without changing its body.
6. Retain the complete H DONE validation and bookkeeping through `active=false`,
   then call `pilot_h_done()` instead of returning to the host.
7. Insert the supplied math fragment before the export block and add the exported
   `start()` whose only call is `pilot_start()`.

## Required math-fragment contract

| Hook | Required behavior |
| --- | --- |
| `pilot_start() void` | One-shot pilot admission, initialize separate pilot state, set up cold resident recurrence. Do not start H until the common setup checks pass. |
| `pilot_h_done() void` | Snapshot all per-H evidence before another `start_operator()` reset. Include errors found by the original DONE callback in the next common error reduction. Continue the corresponding recurrence update. |
| `pilot_before_root_broadcast() bool` | Return true only for an armed mathematical collective. Record root timing synchronously; never start a collective inside this hook. Return false for every original H phase. |
| `pilot_barrier_done() bool` | Consume only the armed mathematical collective. Validate its generation/phase and global error lane, perform synchronous math, then issue at most one subsequent action. Return false for all H phases. |

The fragment owns `pilot_active`, its mathematical phase, reduction arming and
generation. These are separate from the H wrapper's `active` and `wrapper_phase`.
The H wrapper is inactive during mathematical work. Before internally calling
`start_operator()`, the fragment copies the actual resident direction into
`row_input_bits`, sets `run_config={epoch,0}`, and proves the previous operator
has completed. It must never call the externally exported `start()` internally.

There must be exactly one terminal `sys_mod.unblock_cmd_stream()` site in the math
fragment. The structural generator checks this count; it does not prove reachability
or termination. Early convergence/zero residual is a diagnostic terminal status,
not full-solver acceptance. Local errors must enter a common reduction before
divergent control is possible. Nonfinite operands must be replaced by a finite
sentinel in the data lanes while the error lane records the failure, so an ADD
collective does not spread a NaN and obscure the failure.

New exported evidence pointers need matching declarations in the generated
layout. The existing layout's `start` name remains valid. The fragment may add
its own `comptime` export block; it must not redefine baseline functions.

## Shared-resource lifetimes

| Phase | Resources and safe handoff |
| --- | --- |
| Row-to-column permutation | MP bank14, input queue2/output queue7. Completion activates local task22, also the allreduce state-entry task. Keep `external_completion()` unchanged and drain all three scheduled phases after data errors. Never bind a new math task to22. |
| Original H wrapper collectives | Allreduce input queue3/output queue6; explicit dest/src0/src1 DSR1. Callback follows broadcast data/control completion and teardown. Start the next collective only from its completion path. |
| Native ordinary H | Input queues4..7/output queues2..5. Dest DSRs1,4,5,6,2,3; src1 DSRs4,1,6,7,2,3. It overlaps directions internally. Do not use math DSRs or allreduce until its callback. |
| Native completion to H DONE | `post_processing()` checks north/south route reset and no active east/west transfers, writes output/status, then calls `native_complete()`. That callback validates native completion and starts the existing common DONE collective. Keep both boundaries. |
| H DONE to math | Only after the full DONE callback, all local native transfers and the common H collective have finished. Snapshot before resetting any H evidence. Synchronous explicit math instructions may reuse DSRs now, with no asynchronous math lifetime. |
| Math to H2 | Finish the mathematical collective and local update; prepare actual p1; call `start_operator()`. Existing PRECHECK, READY, transpose initialization, three transpose barriers and ordinary native initialization all run again. |

The native ordinary path's `post_processing()` records status22 as DONE without
changing its internal `hq_phase` variable. This is harmless only because the next
`prepare_body()` calls the unchanged `reset_hq(epoch)` before `start_h`. Do not
infer native-idle from the private phase or remove that reset.

The existing native `spmv()` fixes its internal repeat count to one. Keep it one;
raising that count repeats the same x without the required PCG update and bypasses
the intended per-operator protocol.

## Evidence and timing

Snapshot both actual p/Hp pairs, recurrence q/r, mathematical operands/results,
and per-operator protocol status before H2 resets the H scratch. The ordinary path
leaves the 75-word `q_column_bits` buffer poisoned; it does not collect that vector.
If replacing its two raw snapshots with local poison checks, explicitly include
those checks in the common error result and use a new pilot validator.

The original root READY-to-pre-DONE-broadcast clock remains an instrumented H
interval, including preparation, redistribution and intermediate barriers.
It excludes the final DONE broadcast. Keep it separately from contiguous pilot
phase intervals, which must include every boundary once. Do not add overlapping
intervals or add per-PE maxima as if they shared one critical path. H reentry and
solver recurrence correctness remain unproved until the generated candidate is
compiled and runs through the independent numerical/protocol audits.

## Local test evidence

`python -m unittest -v test_make_kernel` passed **16 tests**. They authenticate the
source/module pins, reject absent/malformed fragments, check no-clobber output,
preserve native/transpose functions byte-for-byte, preserve the original internal
start body and DONE bookkeeping, and check dispatch ordering and entry exports.
The test-only fragment is never a candidate and is never compiled or executed.

## Complete source/input preparation

`prepare_source.py --fragment ../pilot_math.csl --output ../source-input-v1`
authenticates the complete 1,009-file baseline against the pinned initializer
manifest, applies the kernel transformer, and adds the seven pilot layout
exports. It preserves all 1,000 matrix files and the six other supporting CSL
files byte-for-byte. The original source manifest is retained as provenance;
the fresh source manifest inventories the modified kernel/layout correctly.
The output root must not exist. Inputs and source are validated before its
first write, and every written file is hash-checked afterward.

The input NPZ contains only `pilot_input_bits[25,40,6]` as uint32: chi[3] and
B[3] for each row-major owner. The generator authenticates the exact frozen
solver-input NPZ and seed0 permutation; rejects nonfinite/subnormal source
values, nonpositive B, a bitwise w/B mismatch or an invalid permutation; and
checks bitwise permutation and row-owned packing round trips. It creates no
H products, reference outputs or solver states.

The final fixed export sizes are input6, status16, q/r12, localSUM24,
globalSUM/divide/sqrt46 and Htrace210 uint32 words per PE, plus171 uint16
timestamp words. Literal fragment backing declarations, pointer targets and
export names/types are checked against these sizes. Compiled placement still
requires the independent ELF gate.

The combined transformer/preparation suite passed **32 offline tests**. The
full-generation test uses an explicitly test-only math fragment in a temporary
directory, verifies every matrix/supporting file and the input payload, checks
the original source is unchanged, and verifies no-clobber behavior. No test
candidate is compiled or sent remotely.
