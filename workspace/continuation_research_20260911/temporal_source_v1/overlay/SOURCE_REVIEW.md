# Fixed-window QEq history overlay

11 September 2026. Output-only derivative of the preserved exporter. No compiler, LAMMPS, SSH or molecular-dynamics process was invoked by this implementation task.

## Frozen sources

- New cpp: `1db8785fa16f6efe22592b0f56161ecb8ce32ec7e3edcdb083be42c5a8d94210`.
- New header: `8364f755c16b26b2ae43d95d4905545c366bd48de190f96bcbe4422e3671f3b9`.
- Original cpp: `c651e5e6fee3725a83ea79109aa5603f097bfa47beb10c0cb5bd29c33a404568`.
- Original header: `7a50eaee195f578d83c4bbb0c57b5ade4b7f6c5ef507ca1f2498a82fe73e43a8`.
- Authenticated upstream cpp: `research_question_20260909/workload_pilot/water3000_reconstruction_v1/fix_qeq_reaxff.cpp`, SHA256 `4b73d235c90459b562a5844f6a03313c4a63619a0e496a6e3dda7d1b822edf03`, matching the existing stock/exporter source inventory for commit `c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`.

The pinned [upstream header](https://raw.githubusercontent.com/lammps/lammps/c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf/src/REAXFF/fix_qeq_reaxff.h) was read directly: the history arrays and depth are protected, and both overridden hooks are virtual. The local cpp fixes depth four in its constructor, initializes history only in the existing post-constructor path, and preserves atom-associated history through its existing atom callbacks. No such initialization or callback is added here.

## Changes and alignment

Only timesteps 997 through 1016 inclusive produce files. The first statement in each output routine rejects all other steps, before atom/edge enumeration or file creation. Observer vector copying is also restricted to this window. The inherited init_matvec and calculate_Q each still execute exactly once on every original QEq invocation; the window does not turn the physics or history updates off.

Before the inherited init_matvec, the overlay snapshots four s-history and four t-history slots plus each current local atom tag. The existing post-init_matvec s0/t0 capture records the actual predictor vectors. The existing pre-calculate_Q capture records solved raw s/t. The inherited calculate_Q remains unchanged, including charge formation and history shift. The sidecar then reads the resulting history, with current local tags checked against the before-prediction tags. Atom reordering between calls is allowed because upstream histories move with atoms; a local order change within a captured call fails the evidence gate.

The upstream predictor uses a cubic expression for s and a quadratic expression for t. History slot0 receives the newly solved raw auxiliary value; slots1..3 receive the preceding slots0..2. The sidecar records values rather than recomputing these expressions. It does not record ilist summation order or claim exact replay of compiler contraction or charge-multiplier accumulation.

The original WAFERQEQ_QEQ_SYSTEM 1 serialization is unchanged. The new `.history` path replaces the companion filename's `.wqeq` suffix. Exact sidecar schema:

```text
WAFERQEQ_QEQ_HISTORY 1
lammps_commit c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf
timestep <997..1016>
fix_id <unchanged fix id>
capture_window 997 1016
history_depth 4
n_atoms <N>
atoms tag s_pre0 s_pre1 s_pre2 s_pre3 t_pre0 t_pre1 t_pre2 t_pre3 s_post0 s_post1 s_post2 s_post3 t_post0 t_post1 t_post2 t_post3
<N rows, sorted by unique atom tag>
end
```

Both files use the classic locale and binary64 max_digits10 precision. A successful pair is required downstream: a partial pair after I/O failure is not complete source evidence. The inherited readable-file existence check is retained before truncating opens. Its no-clobber assurance is scoped to the parent's fresh0700 single-writer directory, with no external competing writer; it is not an atomic O_EXCL guarantee.

## Local checks and remaining qualification

`test_overlay.py` passed six groups once; evidence is in `tests-v1/`. Removing the marked additions and new declaration/include restores every non-whitespace character of both original exporter files. Tests also cover pinned upstream equations/depth, capture ordering, absence of upstream numerical/history assignments, both window endpoints and exclusions, synthetic sorted-tag alignment/history shift, rejection of within-frame reordering, and binary64 17-digit round trips. The preserved originals remain hash-identical.

The test process took0.269 seconds at the command boundary; test-body wall0.00614 seconds and CPU0.015625 seconds. A conservative1-second preparation/test charge covers imports and finalization. These tests are source checks and a separate small Python history model, not C++ compilation or actual file-stream/trajectory validation.

The next gates remain a fresh source-authenticated build, an uninterrupted fix lifetime from the initial configuration, full stock/exporter state comparison, complete frame/file custody, and independent predictor/history/operator validation. Instrumentation can perturb execution even without changing numerical source statements; unchanged actual trajectories must be tested, not assumed.
