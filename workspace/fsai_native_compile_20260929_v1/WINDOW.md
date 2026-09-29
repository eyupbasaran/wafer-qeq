# E3b: user-authorized two-hour implementation / one-compile window

The user answered "devam" to the explicit offer of a new two-hour VM window
for implementation and **one compile**, not a simulator or full solve.
Start: 2026-09-29 20:57:57 UTC. Hard end: **2026-09-29 22:57:57 UTC**.
Local implementation/review/source-freeze cutoff: **21:42:57 UTC** (45 min).

Use NEXT_QUALIFICATION_PLAN.md from the frozen E3a design. Root works alone and
owns every remote action. One compiler invocation maximum; no automatic repair
compile, numerical solve, simulator session, physical WSE, heartbeat renewal,
resource purchase/resize, old-evidence deletion or weakened acceptance gate.
Keep the existing pinned VM running with shutdown unarmed during this window;
do not stop it automatically. At closure, verify idle/guard status and remind
the user it may be stopped when idle. No later window is inferred.

Preflight <=10min, compiler <=1200s, termination/reconciliation <=120s,
package/retrieval <=600s, all-image audit <=15min, publication <=8min,
unallocated reserve10min. Caps are limits, not completion promises. Admission
must include all remaining bounds and preserve retrieval/closure reserve.
If local implementation/review does not pass by its cutoff, do not compile.
Do not borrow retrieval budget for source work. Preserve all partial evidence.

Retain the original ABI30 H/controller entry points and exact H implementation;
new factor qualification entry points are additive. Passing this compile would
not prove a fully integrated FSAI-PCG solver, fabric liveness or performance.
The intended next gates remain packet-only transport, then G/GT intermediate
readback, each separately authorized after compilation and source/resource review.
