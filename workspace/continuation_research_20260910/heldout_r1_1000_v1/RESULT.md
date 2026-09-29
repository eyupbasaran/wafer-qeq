# First evolved geometry is ready for QEq operator qualification

10 September 2026. The fixed R1_1000 source stage completed and its independent
saved-output audit passed on the first invocation. This is the first of the six
prospectively selected geometries, at 0.5 ps. The other five remain pending.

| Observation | Value |
|---|---:|
| Completed MD steps / atoms | 1000 / 3000 |
| Integrated loop / entire source process | 200.557 / 201.000 s |
| Entire source CPU | 200.972 s |
| Captured states / thermodynamic records | 2 / 11 |
| Temperature range at sampled steps | 297.52–303.73 K |
| Final temperature | 299.72 K |
| Initial-state comparison with pilot | Exact for every field and cell |
| Unexpected warnings / nonfinite state | None |
| Retrieved files / total bytes | 13 / 1,260,384 |

The atom IDs/types, 1000 O / 2000 H composition and periodic cell were preserved.
The accepted X valency compatibility warning remains recorded. The source child
ended cleanly; this operation used one SSH connection and no retry. No exporter,
compiler, simulator, new matrix/reference or candidate solver was executed.

## The geometry differs from the development frame

An additional local read-only endpoint description used the already audited dump.
Atom-weighted minimum-image RMS displacement from step 0 to 1000 was 1.1933
Angstrom (O: 1.1222; H: 1.2273). The maximum endpoint displacement was 3.9991
Angstrom. These are endpoint geometry descriptors, not unwrapped diffusion
statistics or evidence of independent/equilibrated samples. No chemical-accuracy
claim follows from the thermostat or these displacements.

The source charges changed during MD, but those are stock warm-history solutions.
They are not candidate errors or the reference for the later fresh-fix snapshot
test. The next qualification must distinguish those two solve contexts.

## Evidence

- Final independent audit: `review/actual-source-v1/result.json`, SHA-256
  `afd22c70b8a6eb2763cb8eb1ebec9b5f53fbc67be4016cc8a401b38df2c9f508`.
- Saved state: `retrieved/run/state.dump`, SHA-256
  `7c32bd4f090331bb281486832eedf075a0755d9acb214ffe08f17e7db2897699`.
- Endpoint description: `review/geometry-description-v1/result.json`.
- Full source inputs, logs, process receipt, manifest and raw transport are
  preserved. The predecessor pilot and its audit failures were not altered.

## Critical assessment and next decision

This is useful data-generation progress. It establishes no new algorithmic gain,
speedup or publication-ready result. The earlier blocked policy still has only
one successful development-frame test, with the same update/checkpoint counts
as the full-row pairwise control and greater tree arithmetic work.

Next, qualify fresh-fix stock/exporter run-0 solves on this exact geometry,
independently reconstruct the complete periodic operator and qualify a new H32
reference. Then run the three unchanged policies on R1_1000 in the frozen order.
Do not reuse the development frame's matrix hashes, edge counts or reference.
Do not use MD warm-history charges as the fresh-fix nonperturbation oracle.

Any false first-online acceptance refutes this fixed policy's claimed reliability
on the tested case. Similar work to the full-row control is feasibility evidence,
not an improvement. A stable higher-accuracy checkpoint mechanism control and a
competent full-device solver baseline remain missing; they must be prospectively
designed, not added retrospectively to rescue this three-policy comparison.

Operation complete. No MD/source/SSH process from this operation remains active.
The VM was left on; no shutdown, cleanup or additional campaign was initiated.
