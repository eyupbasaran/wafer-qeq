# Full3000 shared operator integration

Implement the two H paths needed by the planned resident solver in one module.
This unit preserves all earlier sources and evidence. It is an operator
integration, not a completed QEq solve or a performance improvement claim.

Fixed frame997 capacities: N=3000, 40x25 PEs, M=2165, C=75, R=120,
three row-owned vector words per PE. Ordinary arithmetic comes from the
full-water SDK derivative. Only its two row-payload sends use the reviewed
offset-zero scratch correction. Kahan arithmetic comes from native_kahan_hq_v2,
with 25-way gathering, 120-row carry, and collision-free 16/6/10 tags.
No compensated ordinary arithmetic or legacy histories are retained.

The three-phase rectangular ownership schedule is the previously generated
layout-time schedule. Each PE has at most one send or receive per phase. Idle
PEs join every common barrier. The immutable row source survives all phases.
Physical send completion controls buffer reuse. Both arithmetic modes share
the existing tasks/queues and are reachable in the compiled image.

First operation: a bounded compile-only qualification in a fresh VM namespace,
guarded against shutdown. At most one compiler invocation in each recorded
attempt; no simulator, runtime materialization, scientific inputs, or physical
execution in that operation. Retain compiler diagnostics and stored ELF memory
inventory. A compiler failure is preserved before any separately versioned fix.
Compilation of the operator alone cannot establish full-solver memory fit.

Subsequent numerical qualification requires an authenticated input-only frame997
package, a prospectively fixed mixed-mode sequence, complete readbacks, and an
independent numerical audit. It is not implicitly passed by compilation.

## Reviewed compile-v2 operation

Compile-v1 reached the 600-second watchdog, returned 143 after TERM, and its
process group was confirmed empty. No stored ELF was produced. Read-only
diagnostics found 975 LLVM files and 967 object files, without a compiler error
in the retained stderr. This is compilation progress, not successful codegen.
Its temporary files totaled about 1.33 GB across the namespace, causing the
overbroad return archive to exceed its 512 MiB cap. Both failures are preserved.

The 21 source/log/output-metadata files were recovered and checked against the
frozen package; the 3,897 temporary files were hashed and remain remotely intact.
Compile-v2 uses byte-identical source-v1, one fresh namespace, and one compiler
invocation with a 1,200-second bound. Runner/transport/deadline margins expand
consistently. The returned archive includes sources, diagnostics, output metadata
and any linked ELF images. Temporary compiler products are inventoried and
hashed but retained remotely instead of copied into the return archive. There
is no cleanup, simulator, scientific execution, or within-attempt retry.

Compile-v2's SSH stopped at the guard preflight before namespace creation or
compiler invocation. The launcher incorrectly treated `state.requested` (an
arming intent) as an already-issued OS poweroff. The preserved acknowledgement
showed `phase=blocked`, `STOP_SETTING_UNVERIFIED`, and `would_request_poweroff=false`.
The installed guard's own transition function distinguishes these states: a
new `begin` atomically clears an arming intent, but rejects `poweroff_requested`.
Compile-v3 corrects only that launcher check, and ignores zombie processes in
the no-active-compiler census. Test both distinctions locally before dispatch.
The CSL source and 1,200-second compiler bound remain unchanged.
