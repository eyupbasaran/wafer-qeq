# E3c result: v2 reaches linking, integrated PE-memory gate fails

**STOP / NO-GO for native runtime.** The one newly authorized compilation
consumed this phase's allowance. No repair compiler attempt or simulator ran.
The observed failure is a capacity barrier for this exact integrated image,
not evidence that FSAI is numerically wrong or impossible on every mapping.

## New evidence

The exact source-v2 manifest
`97f1dbb049228654399d5101dbadc393f8a1909f076187dfc4185342e4a13dba`
was compiled once with the preserved SDK2.10/WSE3 compiler and geometry.
Eight local source tests passed beforehand. The previous generic pointer
rejection is absent; the build progressed to `ld.lld`, which reports exhaustion
for `.bss`, task table and `.data.hi`. There are four occurrences of each
diagnostic, **not a verified count of four distinct PEs**.

Compiler exit1 after **42.688786789 s orchestration**; operation `FAIL_COMPILE`.
The log also says `Failed to terminate linker worker processes`. Separately,
the process-custody monitor recorded known termination with no remaining
descendants, and the final read-only VM census found no named scientific
process. The compiler's message is retained, not hidden or used to infer a
continuing process in conflict with those subsequent observations.

All **98 receipt files** were retrieved and hash-checked; receipt
`3fce860299b600dadab1b18496e41613eef0e7f2e71d7ca2e2ae4f6766be6b0c`
was ACKed once. There are **zero retained ELF, object or map files** from this
attempt. Thus exact overflow bytes, failing-owner identity and new function
sizes cannot be reconstructed. The 67-entry compiler-generated RPC metadata
preserves all 43 old exports and adds 21 data exports plus three entry points;
that is a schema observation, not linked-symbol or placement proof.

At 21:37:42 UTC the pinned VM was idle under the documented named-process
census, all 127 guard jobs were received, and shutdown was unarmed. The VM is
left running, not stopped automatically; it can be stopped when idle. This
90-minute phase has ended early because its one-compile allowance is consumed.
No later experiment/window is inferred.

## What the historical memory audit adds

The local auditor re-parsed the preserved **35 compute + 14 I/O ABI30 images**
and reproduced their saved section-memory report exactly. These are prior
images, not substitute evidence for failed ABI31.

| Quantity | Bytes / scope |
|---|---:|
| Original ABI30 maximum static endpoint | 43,264 |
| Unchanged reserved static ceiling | 48,128 |
| Original headroom under that ceiling | 4,864 |
| Maximum declared new factor arrays/scratch | 1,942 |
| Difference after subtracting that array ceiling | 2,922 |

The final row is only a conservative planning remainder for new code, SDK
state, alignment and stack obligations. It is **not measured new usage**, an
overflow estimate or proof of available runtime stack. A maximum-end parent
example already contains 37,212 bytes of `.text`. Its largest preserved
`barrier_done` symbol across the grid is 14,352 bytes; that combined callback
contains live controller work and is not freely removable.

The linker's `.bss` and task-table errors identify where placement failed;
they do not establish that data alone caused the failure. Preceding generated
code competes for the same local memory. The new factor engine's callback
expansion is a source-level investigation target, not a measured attribution.

## Scientific scope

This is a negative **integrated-fit result** and a useful engineering constraint.
No native G/GT correctness, FSAI-PCG solve, cycle saving, full-size speedup or
publication-ready contribution is established. The accepted earlier results
and failed host-benefit gates remain unchanged. The strongest accurate control
remains ABI30 policy1; do not replace it with a weaker baseline.

No v3 source or speculative memory-saving patch was produced in this phase.
The next step is [a bounded local resource redesign](NEXT_STEP.md), before any
new compile is proposed. Prior small noinline experiments are historical
negative evidence, not unclaimed savings to count again.

## Inspectable evidence

- [Compiler diagnostic](compile-v1/retrieval-v1/retrieved/logs/compile.stderr)
- [Actual compiler/process status](compile-v1/retrieval-v1/retrieved/logs/compile.status.json)
- [Terminal audit](terminal-audit-v1/result.json)
- [Recomputed historical memory/symbol context](terminal-audit-v1/historical-memory-context.json)
- [Compiler RPC-schema-only review](terminal-audit-v1/rpc-schema-review.json)
- [Exact receipt ACK](compile-v1/acknowledgement-v1/result.json)

The local audit is same-author. All 335 files in the prior E3b frozen manifest
were rechecked unchanged. Historical documents calling v2 "uncompiled" remain
accurate snapshots of their earlier phase; this document supplies its new result.
