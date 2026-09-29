# Offset-zero row-scratch framing control

Status: prospective plan only. No device source, package, compiler or runtime operation has been created by this plan.

## Question

Does sending the exact same u16 row payload from a dedicated offset-zero scratch prefix remove the reproducible stream displacement seen in the two-PE replay?

The preceding replay authenticated the same corruption in original and equal-extent modes. Its first coach (length 11, offset 0) was exact. The second coach (length 12, offset 3) first differed at receive row index 7, then a residual row word displaced the value stream and a trailing value supplied the next header. No documented prohibition on odd u16 offsets has been established. Offset, data packing, memory placement and compiler behavior remain possible mechanisms.

## Two predeclared arms in one fresh build

Use the same two-PE source-only/sink-only geometry, four semantic coach payloads, known source patterns, lengths `(11,12,9,7)` and original offsets `(0,3,1,2)`. Retain the same headers, f32 value transfers, receiver, bounded bad-header containment, callbacks, routes, queues, explicit DSRs and microthreads. Fix descriptor extents to the original replay values in both arms: TX fabric extent 1, RX memory capacity 24.

- Mode 0: send u16 rows from the selected original buffer using its original source offset.
- Mode 1: send u16 rows from a dedicated scratch prefix with source offset zero. The prefix contains exactly the selected original row subrange, in the same order.

Prepare the scratch prefix and capture its contents in **both** arms before each coach's transfer. This makes copy instructions and scratch preparation common to the two arms. Only the u16 row-transfer memory operand selection differs. Keep all f32 source offsets unchanged. Scratch is not rewritten until the source's complete value-transfer callback for the preceding coach has run.

The new build changes memory and code placement in both arms. Therefore, the original arm must reproduce a failure in this new binary before a passing scratch arm supports the intervention. If both arms pass, this build does not isolate the cause; no fix claim follows.

## Audit outputs

Retain every existing output with the same meaning: both configuration echoes, status, raw header history, full original source and received row/value buffers, and every transition field. The original source history continues to expose the unchanged complete 24-element buffer.

Add `scratch_history[96]` u32 per PE: four full 24-element scratch snapshots. On the source, the first `length` entries are `23-(offset+i)` and the remaining entries are `65535`. On the sink, every word remains `0xdeadbeef` because it never prepares a transmit scratch buffer. Prepare all history words as poison before start. Host and independent auditor check every added word, including tails. Total completed output becomes 728 words across two PEs, plus the eight configuration-echo words, or 736 captured words per arm.

Use the same fixed QEQFR log fields and cap of 16 records per PE. Log offsets describe the semantic original source subrange, not the physical scratch operand offset. The arm identity and frozen source identify which operand is used. Document this distinction explicitly rather than changing the transition contract.

Do not call the scratch buffer aligned without evidence. Record its compiled symbol address and natural alignment if the symbol table exposes it; offset-zero is the primary intervention and does not depend on asserting a particular address modulus. A stricter base-alignment arm would require a separate source mechanism and is not included here.

## Local and prelaunch gates

1. Authenticate the preceding replay source and start from a fresh copy; preserve the old package and all evidence.
2. Review the new diff. No receive, route, queue, DSR, microthread, callback or value-transfer changes are permitted. Only common scratch preparation/history and the mode-selected row memory operand are added.
3. Test the independent host oracle for both complete source/scratch histories, received prefixes and untouched tails. Include an intentional scratch-data and tail corruption rejection.
4. Review all accesses: `offset+length <= 24`, scratch indices below 24, no overwrite before local transfer completion. Check code/resource static fit using the same stored-ELF gate.
5. One fresh compile; two separate fresh simulator sessions, mode 0 then mode 1, epoch 1, each at most 90 seconds plus existing bounded termination. No retry. Infrastructure/termination/trace guard failures stop subsequent launches; ordinary arm content failure or timeout does not automatically cancel the distinct predeclared second arm.
6. Authenticate package, source, retrieval manifest, raw receipts and logs after return. Every header mismatch, capacity clamp or bit difference fails that arm. Completion status alone is insufficient.

No extra even-offset arm is included. Later coaches after a bad header are contaminated and cannot diagnose their offsets independently. A clean single-coach offset-parity control can be designed later if this result motivates it.

## Installed memcpy/resource coexistence check

The authenticated installed SDK files are in `halo_transport_prototype_20260909/v1/resource-inspection-v1`, with hashes in its `inventory.json`.

- `004-sys_params.csl:46` through `:95`: memcpy data/command colors are 21/22/23, context color 20, data queues 0 and command queues 1. Reserved local tasks include 24, 27, 28 and 30; teardown uses 29. Replay route color 6 and tasks 17/19 do not overlap.
- `005-memcpy.csl:85` through `:86`, `:197` through `:198`: memcpy uses explicit destination/source-1 DSR 0. Replay uses source destination/source-1 DSR 2/3 and sink destination/source-1 DSR 1/7.
- `007-memcpyh2d.csl:237` through `:241`, `:435` and `:469`: H2D uses queue/UT 0 and only releases the command stream after transfer completion. The replay uses source UT 2/output queue 4 and sink UT 7/input queue 7.
- `002-memcpy.csl:94` through `:103`: host commands are sequential on the command color and the application releases that stream at RPC completion. The driver completes H2D, blocking prepare and configuration echo before start. Any source-side post-completion D2H uses separate data queue/UT 0.

No concrete explicit queue, task, route, DSR or UT collision was found in these paths. This source-level check does not prove absence of a compiler or lower-level interaction. It does not justify replacing the row-offset control with an unmotivated resource reassignment.

## Interpretation

- Original fails, scratch passes: supports an offset-sensitive row-source transfer interaction under this binary. It is not proof of an even-offset restriction, a compiler defect or production correctness.
- Both fail identically: offset-zero copied rows are insufficient; inspect the first differing word and the now-audited scratch prefix.
- Both pass: the added code/data layout or timing changed reproduction; the causal comparison is inconclusive.
- Original passes, scratch fails: the proposed row-scratch path fails qualification.

This test contains no SpMV, PCG, physics or performance comparison. Any subsequent native change needs a fresh complete 192-row numerical qualification before timing.
