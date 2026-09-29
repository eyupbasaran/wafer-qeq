# E3a: bounded local transport-design continuation

User said "devam" after E2 closed. This continuation implements local schedule
generation and protocol-model tests, then writes the next native qualification
proposal. No QEq solve, factor rebuild, numerical tuning, native compilation,
simulator, SSH/VM, physical WSE, heartbeat or resource action is admitted here.
Root works locally; no new agent delegation. Self-imposed closure by
2026-09-29 21:15 UTC. A later remote window is not inferred.

Inputs: only the hash-bound E2 saved topology JSON and preserved SDK/controller
sources. The real factor arrays and numerical solver are not opened/executed.
All E2 files and verdicts remain unchanged. New namespace only.

## Fixed finite design comparison, before running the model

Generate exactly three schedules for the same 220 G owner-pairs:

1. Preserved one-pair-per-phase serial baseline.
2. Deterministic lexicographic first-fit endpoint-disjoint batches.
3. Deterministic lexicographic first-fit bounding-rectangle-disjoint batches.

GT reverses each G pair in the same phase; no second optimization or sweep.
Matching gives each PE at most one send OR receive in a phase, never both.
Rectangle exclusion also separates the two endpoints' inclusive axis-aligned
boxes. This is conservative only under a separately qualified monotone route;
it does not prove the SDK's actual fabric routing or deadlock freedom.

Record all pairs, per-PE role/peer tables, global expected counts, dense input
cache footprint and proposed packet overhead. No phase count is a cycle claim.
Do not select a best runtime or infer runtime bounds from these schedules.

## Local checks and bounds

Two finite local steps, each <=30s active subprocess with owned termination:
generator, then separate structural/protocol tests. No network in either.
Input topology must be <512KiB and match its E2 SHA. Outputs <2MiB total.
Tests cover exact edge census, no duplicates, receive demand coverage, G/GT
reverse symmetry, per-PE single-role phases, rectangle exclusions, deterministic
tables, packet epoch/kind/phase/destination/source checks, write-once caches,
callback accounting and early buffer reuse rejection. Structural tests are
not independent native qualification or proof against arbitrary callbacks.

## Decision products

SCHEDULES.json, SCHEDULE_SUMMARY.json, PROTOCOL_MODEL_TESTS.json,
SOURCE_BINDINGS.json, TRANSPORT_DESIGN.md, NEXT_QUALIFICATION_PLAN.md.
Next admission remains conditional on source review, exact installed SDK match,
fresh all-image linked audit and explicit complete compile/runtime bounds.
Remote packet smoke (not a full solve) must precede any full native comparison.
