# Independent rowscratch prelaunch review

No concrete prelaunch blocker was found in the reviewed source intervention and bounded host harness. This is an offline review, not a compiler or device qualification.

## Frozen identities

| Component | SHA256 |
|---|---|
| Modified native compute source | `c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3` |
| Driver | `26e02b7bd0a3d658ba2a073f11eb805e8be3a0262828285b1a065980e75693cb` |
| Runner | `bdf5f92ef97a4c6e189aaf41b96f4f81de2a2581df562d3e86d699fb7f2d3ee5` |
| Launcher | `b12456db6865e53a75c7a80baf13eabc877dda9787c0c2a502ff2de9c8986108` |
| Fixture manifest | `e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1` |
| Fixture arrays | `b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093` |

## Source review

Read the plan, source review, scratch declarations/helpers and full west/east TX state machines. The copy source mappings are west0→west, west1→north, east0→east and east1→south. Widened offset-plus-length guards precede each new copy. The bound covers the new accesses, not arbitrary corruption in the unchanged receiver or earlier state0 buffer indexing.

Each direction uses separate scratch, at most24 active u16 entries. Copying follows header completion and precedes the original asynchronous row transfer. That direction cannot prepare its next coach until the row and value callbacks complete and state4 releases/toggles the receive buffer. The opposite direction does not share scratch. Zero-length coaches use the existing skip/reactivation route. Numerical/f32 paths, TX DSR/UT/callback/priority and receivers remain outside the intervention. No exact physical base alignment or underlying compiler diagnosis is inferred.

The eleven-file inventory has precisely one changed source file. The driver and ELF helper are unchanged. The runner's `command()` AST exactly matches the qualified scalar-profile watchdog, including the1MiB sampled sim.log threshold.

## Local tests

Twelve copied independent native-driver tests passed against the exact frozen fixture. Coverage includes all native16-bit staging/low16 echoes, rectangular wire mapping, exact gamma34 rational-bound boundary, nonfinite/subnormal/dtype rejection, immutable matrix/input echoes, once-only output sentinel, s/t/s/t order, no host reset between calls, corruption/no-op rejection, constructor/load/run/launch/H2D/D2H/stop exceptions and preserved partial D2H capture.

Twenty orchestration tests passed using fake processes only. They check exact8×8/192 geometry/caps, one compile180s and conditional runtime480s, no invocation after deadline/low memory/static failure, wrong result/count rejection, trace rejection even after numerical PASS, one SSH/runner with no retry, local850s transport timeout capture, runtime TERM/KILL/reaping, monitoring exceptions and1MiB sim.log stop.

The first orchestration test capture has two test-environment NameErrors because the AST-only extracted prior watchdog classes lacked `signal` and `subprocess`. The test's injected globals were corrected; production sources were unchanged. Both timestamped captures and all local fixtures remain preserved. The extraction avoids importing the old module's filesystem setup or loading its unrelated device evidence.

- Driver test script: `4632e24bed4e47d47fb5d4f6892218a1585cf1c7607afe6c98e969dbacdbc51f`
- Final orchestration test script: `32909a748c947fd47a40b6015aaa5cf8dc6e6f0d52dafc101cedafa71def4276`

The remaining gate is actual fresh compilation/static inspection and all four bounded numerical calls with full raw custody. The source is a locally adapted SDK-derived baseline. Copy cost must remain in later timing. This review supports no stock-code equivalence, device speedup, fullwater generality, physical QEq result or publication claim.
