# Full size accurate SDK specialization still exceeds PE memory

The single physical mode zero specialization **failed PE memory linking**.
Removing the legacy ordered Kahan code and its private state did not make the
unchanged 3000 row accurate SDK solver fit. One compiler invocation is closed;
zero simulator sessions were launched. This specific candidate is terminal and
will not be retried through annotation, flag or geometry tuning.

## What was tested

The authenticated pruned ABI28 parent contained 1009 source files. This candidate
changed only hypersparse_spmv/pe.csl, removing nine legacy mode one dispatch
blocks, ten legacy-only functions, and their private declarations and reset
writes. The source is 11963 bytes shorter. That is a source-file difference,
not a measured reduction in compiled PE memory.

All 1008 other files, including the kernel, solver recurrence, matrices, layouts,
exports and timing hooks, are byte identical. The live Neumaier arithmetic,
shared traffic tasks and buffers, correction arrays, status/error checks and
observed poison arrays remain. The internal mode guard now rejects nonzero
physical mode; the unchanged kernel has one start_h call and passes literal
zero. Logical true-residual checkpoints remain live and accurate.

The complete source argument passed 16 local preservation and mutation tests;
four adapter tests passed. These source checks are not machine-code or numerical
equivalence proofs. The first mutation-test setup correction is preserved in
LOCAL_TEST_HISTORY.md and did not change the frozen candidate.

## Observed compiler outcome

The pinned compiler ran for 952.9044744590065 seconds of orchestration and
exited with code 1. It reported PE-memory exhaustion for task tables and
.data.hi sections. No timeout, trace or host-log limit fired. The outer operation
closed with return code 2 and FAIL_COMPILE. These seconds are not a device
performance measurement.

The returned build contains one ELF, build/bin/out_0_0.elf, and out_rpc.json.
That partial output does not establish complete image coverage or a qualified
solver image. The failed link supplies no certified maximum image footprint,
exact overflow size, or before/after memory saving. Do not promote partial
output, source byte savings, or the absence of a particular diagnostic into a
memory fit result.

Although the compiler printed that linker workers could not be terminated,
the owned-process monitor recorded known termination and no descendants after
leader exit. The later independent read-only census found no science process
under the preserved comm-name check. The raw diagnostic remains unchanged;
neither that line nor a silent log is treated as the sole liveness authority.

## Evidence closure

All 1026 terminal receipt files were retrieved once and byte-verified against
the receipt, with all original package and source identities checked. The
receipt SHA256 is
03af9832d1636b5a31294c57681680ecb338dfea86439e282e365f8bf9bf5182.
The exact receipt was acknowledged once. No job was relaunched or recollected.
The local terminal custody audit passes, while the scientific fit gate fails.

The 29 September 23:59:41 UTC observation found the same pinned boot, all
131 jobs received, no science processes in the preserved census, and shutdown
unarmed. This observation is not a claim about arbitrary unrecognized processes
or later VM state. Compiler temporary files excluded from retrieval are listed
and hashed separately in the receipt; they are not represented as downloaded.

- [Terminal custody and source audit](terminal-audit-v1/result.json)
- [Exact compiler diagnostics](compile-v1/retrieval-v1/retrieved/logs/compile.stderr)
- [Compiler process result](compile-v1/retrieval-v1/retrieved/logs/compile.status.json)
- [Prospective scope and stopping rule](PROTOCOL.md)
- [Frozen source manifest](candidate-v1/manifest.json)
- [Source diff](candidate-v1/native.diff)
- [Reproduction boundaries](REPRODUCIBILITY.md)

The source author also performed this review. No independent external review,
full recurrence replay, dynamic output qualification or performance claim is
newly established.

## Research decision

This removes one concrete engineering possibility from the immediate plan:
legacy-only source pruning is not sufficient for this full-size integration.
It does not prove that every memory redesign or SDK-based solver is impossible.
Do not reopen the older branch-only pruning, coordinator/geometry speculation,
or consumed compact-controller annotation attempts without a distinct proof.

A matched full-size accepted solve comparison remains unavailable. The accurate
SDK two-H control is still faster than the custom controls, and the accepted
custom full-size solve does not establish a speedup. On CHO105 the new ordinary
control differs from selective by only 30 cycles; the earlier 5.8279 percent
saving remains restricted to accurate-only controls. No publishable acceleration
contribution has been demonstrated.

The remaining window is better used to make supported findings inspectable and
test the scope of a narrow technical contribution, not to force another long
run. [Follow-up admission limits](FOLLOWUP_ADMISSION_LIMITS.md) explain why the
four-control frame-seven study does not fit the inherited bounds. The
[publication route screen](PUBLICATION_ROUTE_SCREEN.md) explains why changing
the paper label is not a substitute for new evidence. The user window ends at
30 September 05:00 UTC; this result grants no extension or new runtime admission.
