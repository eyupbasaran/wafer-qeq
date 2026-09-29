# Temporal source lineage audit

This is a saved-data checker, with no source or candidate solver invocation. The main entrypoint is `audit_source.py`; its caller pins the retrieved manifest and the preserved two-state dump. All manifest files are hashed before and after the content checks. The remote manifest uses `size`, not `bytes`.

The first-stage PASS covers 21 matched stock/exporter observations (zero and 997–1016), 12 matched thermo records, preserved step-zero/1000 observable agreement, 20 authentic predictor histories, 19 exact cross-frame history links, atom IDs/types/geometry, source RHS signs, final auxiliary-history insertion and charge reconstruction. Source charge algebra uses an independent `math.fsum` ratio within the fixed tolerance; it does not claim the original source's accumulation order. Predictor reconstruction reports exact matches as well as the prospectively fixed 32-epsilon envelope.

The step-997 prehistory is observed from the continuously running fix. Its four preceding solves are outside this capture. Agreement at retained checkpoints does not establish bitwise equality at every unobserved step, nor does it certify thermostat state or equilibrium.

The `.wqeq` reader stops after the atom section and the edge header. Hashing the remaining bytes establishes custody only: off-diagonal inventory, coefficients, source true residuals, global definiteness and physical accuracy remain unqualified at this stage. A separate full sparse qualification must pass before candidate experiments use these operators.

Eleven synthetic groups passed in `tests-v2` (0.203125 process CPU seconds, 0.220285 internal wall seconds); the earlier seven-test receipt is preserved. The deliberately emitted `FAIL_PRESERVED` in the test console belongs to a negative empty-inventory test. No actual source outputs were evaluated by these tests. The entrypoint has a cooperative 120-second CPU/wall guard; the caller must also provide the existing whole-process watchdog.
