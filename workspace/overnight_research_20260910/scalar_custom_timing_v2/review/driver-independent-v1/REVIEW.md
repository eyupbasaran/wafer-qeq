# Scalar custom timing v2: independent host review

2026-09-10. Local-only review. No SDK, compiler, simulator, SSH or actual process launch.

**Host fixture/driver checks PASS; six mocked runner gates PASS.** Separate device-source review and actual execution qualification remain required. Repeating host checks does not prove that the new measured INIT barrier removes the source-level liveness concern.

[Nine host test methods](evidence-v1/result.json), including multiple negative subcases, verified:

- All prior fixture array bytes are unchanged, with exactly six added `epoch_NN_init_result` arrays. Their per-PE values are `[64,64*epoch,0]`; corruption is rejected in every epoch.
- All 7,180 coefficient bits/global columns, stable local-first splits, padding and both inputs match authenticated source H32. All 384 exact dyadic references, common bounds and product-grid/overflow assumptions pass independently.
- Explicit column-major transfers, uniform dynamic inputs, cumulative completion state, no-op reset, poisoned/partial readbacks, exact output fields, arithmetic bounds and timestamp-domain checks pass.
- The six-epoch fake session produces **144 raw records, 174 operations, 356 stage markers and 147,968 words**. Equal valid timestamp intervals across epochs remain acceptable because `enable_tsc` executes once per entrypoint before its interval.

The preserved v1 review source is reused by selecting authenticated function/class/import definitions and adapting only the four count expectations. Its top-level test/output code is never executed. All v1 evidence remains untouched.

[Six runner tests](runner-evidence-v1/result.json) cover successful/nonzero process outcomes, no launch after deadline, sim.log limit termination, monitor-exception termination, no retries and trace inventory. All process calls are fakes. Read-only v1/v2 runner/launcher comparison confirms only the new namespace, fixture pins/input paths and scope description changed; compile/runtime/watchdog bounds remain the reviewed values.

Reviewed identities:

- Driver: `822587ec42249fc23eee99bbf8b89b8df93dfecd89d49ee28f74d9d20b54e4e2`.
- Runner: `14657e6064dd0f4d853676710737c86460fc6a45dda593c101b4beab93d12e08`.
- Launcher: `7f9d1001fa5ca06bd12b9cabc66c22481148548195af169305523398d918207b`.
- Fixture manifest: `70b5add760833a926174ea4c950798963b215205327a0454622c278c9a6c08a8`.
- Bundle: `7013ffb77d0f877a6d74789c5f711d1af826d8884db32bb35581463310acc418`, 95,018 bytes.

No host blocker was identified. The validation checklist keeps this numerical/readback result distinct from source protocol correctness, actual simulator timing, a native/custom speedup, full-water QEq, or physical-chip performance.
