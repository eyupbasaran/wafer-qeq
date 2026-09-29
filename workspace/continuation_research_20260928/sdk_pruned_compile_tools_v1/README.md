# Compile-only transport source for the ABI28 dead-Q_READY prune

Source and tests only. No prepare/package, SSH, compiler or runtime operation
was performed by this task.

The adapter derives from the exact previous SDK resident compile adapter;
`control.py` is byte-identical to its previous counterpart. The compiler,
bootstrap, collector, receipt and acknowledgement implementations remain pinned
and unchanged. Local import tests confirm that the new adapter resolves the
new local `control.py` while retaining the original helper source paths.

Changed scope is limited to:

- Candidate manifest `316811350f0bdc109ab1a5a5a204e633ff8810e80ffd20d00453cbd30990f566`.
- Explicit verification of the candidate's one-block, 434-byte deletion and
  unchanged parent/ABI/input/measurement declarations.
- Namespace `/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v1`.
- Job `qeq-sdkresident3000-pruned-compile-v1-20260928`.
- A compile-only 1,680-second deadline-admission window, removing the old
  adapter's additional prospective-runtime allowance. Compiler timeout remains
  1,200 seconds; inherited supervisor and detached-child limits remain intact.
- The prepared-state gate also requires the exact new candidate manifest pin.

Deadline remains `1790629200` (28 September 2026, 21:00 UTC). Parameters remain
3,000 rows, 40-by-25 PEs, three local vector rows and the unchanged capacities.
Only the source tree and compile support can be packaged; no runtime fixture,
reference charge, solver driver or simulator entrypoint is added. Root alone
owns preparation, launch, observation, collection and acknowledgement.

Eleven local tests passed with subprocess and network constructors blocked.
Tests additionally block prepare/package/save/launch/collect calls. The
prepared-state tests use synthetic in-memory metadata only. Tests reject old
namespace/candidate pins, changed geometry, runtime-payload claims, and source
or manifest bit flips. They verify that the rendered remote compiler is byte
identical to the old adapter's compiler.

The first test run had one incorrect test assertion expecting a bootstrap
`signal.alarm(1680)`. The inherited implementation uses the 1,680-second
admission check and a 1,440-second child wait instead. The assertion was
corrected to those existing mechanisms; production code was not changed for
that test correction.

Pins:

- adapter.py: `59e1517d4d37cfa9b15b3d951d6206ad18ff4394de4e2282232b7dbef231d068`
- control.py: `d2955a89f81a2784cfac47ae05da4b37ece5be5d64564b311fda44f4fb0e22fb`
- test_adapter.py: `e9c550429838e3bc74fd521c7c730d3e80f5445e84200477eea382c4acbe6303`

An eventual successful compile would still require fresh all-image initializer
and full-build admission. This adapter does not claim a fit, complete solve,
numerical success or performance improvement.
