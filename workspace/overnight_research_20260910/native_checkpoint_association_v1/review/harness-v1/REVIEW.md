# Independent method and execution review

The current source has no identified prelaunch blocker. This is a source review and a synthetic/mock test gate. No actual saved-state product, solver, SSH connection, compiler or simulator was executed by this reviewer.

## Bound source

| File | SHA-256 |
|---|---|
| evaluate.py | 323b5c6ef209f21552dac448b14d48013677b3568d126d863927a428eff17327 |
| model.py | 6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452 |
| EXECUTION_CONTRACT.md | b8118dbb0031a4e777b5565a55c6320ba522bdf0f85b44588ddd4815e8f9a6cb |
| launch_once.py | ef943c7fbf803f3829b583e305a2fe1084236e4c8061651a44b810076e528d5e |

The preserved original plan was read in full. The fresh execution contract prospectively records the parent-authorized refinement: 14 production products (seven complete-row controls and seven blocked probes), then 14 independent audit H-equivalents (seven independent blocked reconstructions and seven canonical H32-as64 products). The producer does not perform a canonical product. The independent audit supplies new residual-gap and true-quality results.

## Method scope

The seven fixed postprojection states are updates 16, 32, 48, 52, 55, 57 and 58. Complete-row products and all saved online fields must match the authenticated earlier evidence bit for bit before the corresponding blocked probe is accepted. The vectors, matrix, thresholds and checkpoint selection remain fixed. There is no new iterate, projection of q, trajectory or selection of a favorable stopping checkpoint.

The blocked model uses ordered local column blocks, FP32 products, padded adjacent local trees and an ordered padded tree over 40 block partials. The current native kernel's north/south accumulation and horizontal arrival order differ. A successful saved-state probe does not show that a blocked solver reaches the same state in 58 iterations, that the actual native kernel uses this association, or that its scratch fits the compiled device.

The source now inventories local tree storage per PE across its 120 rows, one-row scratch, and the 75-value input component. The 480/768-byte final-output partial arrays are only components. Simultaneously storing local trees for many rows can cost much more, and row-at-a-time trees require ordered local access/input retention absent from the current three-value trains.

## Budget and process gate

The evaluator's Guard checks inclusive prior plus process-import CPU and active wall, source pins, sampled memory, output size and the absolute cutoff. These are cooperative sampling checks, not OS resource quotas.

The new outer launcher imports no numerical package or scientific array. It authenticates the evaluator/model/execution contract and starts exactly one fixed evaluator process with single-thread environment settings. It uses a bounded initial wait, one kill attempt and a bounded 10-second reap on timeout or interruption. It does not use a Popen context manager or retry. Uncertain termination, CPU-measurement failure, nonzero exit or invalid evidence stops the gate. Missing child CPU is charged the entire allowance. Windows GetProcessTimes is queried while the process handle remains available; final accounting adds full parent and child CPU without double-counting child wall time.

Timeout cleanup can exceed the scientific allowance; that is retained and fails the final budget gate. This is not an assertion of instantaneous termination or an OS-enforced process-tree quota. The reviewed evaluator creates no child processes. The parent will charge a conservative one-second postproduction tail before the independent audit to cover final receipt serialization/process exit.

## Synthetic evidence and costs

- `evidence-v1`: preserved initial eight-test result failed only because two test expectations incorrectly named AssertionError where the production guard raises ValueError. Production code was unchanged. Internal wall 0.3536598 s; full process CPU 0.390625 s.
- `evidence-v2`: corrected eight guard/authentication/no-clobber tests passed. Internal wall 0.3512183 s; full process CPU 0.390625 s.
- `launcher-evidence-v1`: seven launcher tests passed. They cover timeout, ambiguous kill/reap, unavailable CPU, nonzero exit, cutoff, bad pins, invalid priors and existing capture preservation. One actual local child computed `sum(range(10000))`; it did not load project data. Internal wall 0.1699921 s; parent CPU 0.171875 s and child CPU 0.046875 s.

The three tool-observed outer durations total 1.4525774 s; total full CPU including the tiny child is 1.000000 s. All failed and successful tests remain in the ledger. The parent proposed a conservative eight-second pre-source charge covering these and the other agents' tests; this review's share is below that allowance. Actual evaluation and independent audit remain separate required gates.
