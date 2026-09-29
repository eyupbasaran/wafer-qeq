# E3b result: first native compilation failed; exact cause isolated

**Decision: STOP at the one-compile gate.** One compiler invocation, zero
simulator sessions, zero new QEq solves. This is an implementation failure,
not a measured failure of FSAI's numerical or performance hypothesis.

The authorized window began 2026-09-29 20:57:57 UTC with hard end 22:57:57 UTC.
The one-compile allowance was consumed and the operation closed early. No
automatic repair compile or extension is authorized by this report.

## Observed outcome

- Frozen ABI31 v1: 80 source files, based on ABI30 policy1. 42 parent files
  byte-identical; old H and Jacobi solver arithmetic retained in source.
- Six local source serialization/graph/provenance tests passed before launch.
  They did **not** type-check CSL and missed the pointer mismatch below.
- Compiler exit **1**, operation `FAIL_COMPILE`; compiler-process orchestration
  **2.626292359 s** (not device cycles or performance). No timeout, monitor error,
  forced termination or live descendants at terminal capture.
- **No ELF images** produced. Static memory, retained native solver symbols,
  stack/SDK headroom, runtime placement and transport/numerical gates not reached.
- Complete receipt contains **97 files**, all retrieved and exact-byte checked;
  receipt SHA-256 `aeaae540cd148612e3bb6bb1a14340c5389bd366c726c131fb8cceedccab98c5`.
  Receipt ACK verified. Remote evidence was not changed or deleted.
- Final 21:21:06 UTC pinned-VM observation: no named scientific processes,
  all **126** guard jobs received, shutdown unarmed. VM left running; it can be
  stopped when idle. No new science follows automatically.
- Local closure audit rechecked 115 E2 freeze entries and all 24 E3a manifest
  entries; old sources/results remained unchanged. Audit is same-author, not
  an external independent validation.

## Exact failure and bounded correction

`message_passing.csl:194` rejects a buffer whose inferred type is not a
16-/32-bit element pointer. The stored SDK source checks exact type equality
against `[*]u32` (or its supported peers); `recv_message` accepts `anytype`,
which does not provide a target type for the raw `&fsai_rx` argument. The v1
source used raw array addresses for both new send and receive calls. The old
working transpose path explicitly declares `[*]u32` pointers instead.

`candidate-v2` changes only those two arguments to the **existing explicitly
typed export pointers** `export_fsai_tx` and `export_fsai_rx`. No new arrays,
fields, task IDs, queues, colors, numerical rules or solver changes are added.
Eight source-level tests pass, including all six inherited tests and two
pointer/diff regressions. The failed v1, launched package and logs remain exact.

**v2 has NOT been compiled or run.** The diagnostic specifically identifies
the receive type assertion; the same source-type correction is applied to the
send call prospectively. Further compiler errors may still exist. Source tests
cannot establish a successful compiler fix.

## Claim boundary and research value

This phase delivered a native source implementation of the frozen 21-phase
factor communication design, auditable provenance, a real compile rejection,
and a minimal uncompiled correction. It did not demonstrate memory fit,
communication liveness, G/GT arithmetic, solver acceptance, speedup or a
publication-ready contribution.

The previously accepted water3000 solve, case-specific CHO105 5.8279% saving,
and failed E2 robust host-benefit gates are unchanged. Accurate ABI30 policy1
(ordinary Hp plus parallel-Neumaier Hq) remains the required strong control.
There is still no custom full-size speedup. A credible publication direction
remains conditional on resource, transport, numerical and matched native
cycles-to-accepted-solution evidence—not on passing these source tests.

Primary evidence: [terminal audit](terminal-audit-v1/result.json),
[compiler diagnostic](compile-v1/retrieval-v1/retrieved/logs/compile.stderr),
[custody outcome](compile-v1/retrieval-v1/result.json),
[v2 exact correction](candidate-v2/CORRECTION.json),
[prospective review](SOURCE_REVIEW.md).
