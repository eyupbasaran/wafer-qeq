# Preloaded runtime transport review

This review is local-only. No SSH, compiler, simulator, or scientific execution
was performed by this review task. Frozen experiment files were not modified.

The final reviewed versions passed six bounded offline regressions in
`run-v2/`: 0.181 seconds within the suite, 0.363 seconds for the bounded child.
The capture records full SHA-256 identities of the test, launcher, runner,
base transport, guard-handoff template, and final evidence auditor.
`run-v1/` is preserved as the earlier passing capture before the expanded
prospective-binding tests.

Covered behavior:

- A frozen package retains the complete synthetic build and exact actual input
  archive while excluding local numerical oracle outputs and compiler sources.
- Eight stale prospective identities fail before an attempt directory is
  created: driver, capture auditor, protocol checker, qualification gate, source
  auditor, build inventory, initializer proof, and initializer manifest.
- Failed and timed-out transport each request one mocked process, with no retry
  or shutdown arming.
- The new durable active guard job precedes acknowledgement of the previous
  retrieved job. The current job remains unacknowledged after completion.
- Runtime, runner, outer controller, and transport watchdogs have consistent
  nested bounds: 2400, 2580, 2640, and 2880 seconds.
- Authenticated returns reject an altered original build or unresolved runtime
  process custody.

The runtime package and final auditor now use the same
`prelaunch_audit_sha256` field. The launcher also checks all prospective source
identities before transport. No remaining transport/API blocker was found in
the reviewed versions. The synthetic tests do not qualify scientific values,
actual initialized ELF placement, or actual remote shutdown behavior.

## Observation cost and partial evidence

The fixed driver requests 938,000 D2H wire words: 720,000 across the four full
21-symbol snapshots, 198,000 across initial/final matrix-prefix checks, and
20,000 in configuration/vector echoes. It also requests 428,000 H2D words.
Compiler initialization removes the original 4,678,000-word matrix upload;
the remaining 1,366,000 wire words can still be expensive in the simulator.
No watchdog duration can establish that the experiment will complete.

Each call's durable NPZ is written after all 21 symbols have been read.
Python exception paths can write partial records, but a watchdog signal while
the SDK is blocked may prevent those paths from executing. Partial results
must therefore be assessed from actual retrieved files, without assuming that
an observed host-stage line implies a complete output snapshot.

A future separately frozen driver could persist each completed critical
output/status read immediately, then complete the unchanged full observation
gate. Such partial records would support diagnosis only until the remaining
protocol and numerical requirements pass. This was not implemented or used in
the current experiment.
