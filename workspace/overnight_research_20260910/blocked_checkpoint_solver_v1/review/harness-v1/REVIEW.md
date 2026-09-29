# One-case process and source-isolation gate

The final launcher and case driver have no identified prelaunch blocker. This review performed no actual source preparation, saved-state evaluation, trajectory, SSH operation, compilation or simulator run. The parent owns the prospective source operation and its independent audit.

## Frozen files

| File | SHA-256 |
|---|---|
| launch_once.py | cb9af597b0746d9bb287ff0b2bbc8708aa6cb59847cecaaa46b351c0c017bbc4 |
| driver.py | 39074901938f39ab5b5d327f20f2a1deeaf902198dd1241cf37a00ed6b02b92f |
| core.py | d8b43c4e6d767c1c33ce14914249af48cf211661099a6fc789079da54e0233e3 |
| blocked_model.py | 6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452 |
| prospective PLAN.md | 9bbf2656e9374ed46388ac48bbd2f3f3aabb8a605f157b9f6080d79ca6ed2535 |

The launcher is a narrow derivative of the independently tested association launcher. It imports only standard-library modules and hashes the reviewed source files; it does not import NumPy/SciPy or load scientific arrays. One fixed driver process receives a fresh output path, a bounded allowance and the inclusive prior ledger. There is no retry, alternative arm or continuation.

The required, hash-bound budget ledger records the latest resident balances after the association audit. It has a closed schema and is checked before and after the child. Prior preparation/test costs are subtracted once. The source allowance is at most30 seconds and also bounded by the remaining60-second aggregate, remaining resident balances and cutoff. Ten seconds for bounded cleanup plus one second for terminalization are reserved in those limits. No operation starts at or after04:30 UTC.

Exactly one Popen is used. There is no implicit context-manager wait. Timeout or interruption triggers one kill attempt and a wait bounded at10 seconds. Termination uncertainty, missing CPU accounting or a nonzero exit fails the gate and preserves capture. Windows GetProcessTimes records complete child CPU while the handle remains available; final aggregate CPU includes parent and child. Missing CPU is charged the entire allowance. These checks do not constitute an OS-enforced process-tree or memory quota. The reviewed driver creates no subprocesses; numerical libraries are constrained by the single-thread environment.

The complete driver was read. Its bundle verifier authenticates the original manifest and its original script identities, rather than relabeling the bundle as newly generated. Only the exact H32 CSR and the exact chi/B/w keys are loaded. The source process reads no H64, reference charge or audited residual. It retains full or partial traces, guards sampled process/output size, uses the preserved numerical-breakdown class and distinguishes that disposition from infrastructure/custody failure. A completed process or valid cap/breakdown disposition is not a successful scientific endpoint; the independent audit remains required.

## Tests and charged cost

- `evidence-v1`:10 tests passed. Tool-observed outer wall0.3833751 s; full parent plus tiny-child CPU0.21875 s.
- `evidence-v2`:11 tests passed after final source pins and cleanup reserve. Tool-observed outer wall0.6403983 s; full parent plus tiny-child CPU0.50000 s.

Total review-test cost is1.0237734 s outer wall and0.71875 s CPU, including both tiny local sum children. Neither child loaded project data. Tests cover single-Popen success/failure, timeout and bounded reap, ambiguous kill/wait, unavailable CPU, cutoff, no-clobber, invalid source/ledger metadata, positive closed-schema balances, distinct30/60-second limits, whole-process accounting, and a mocked driver bundle failure proving no solver invocation. All test receipts are preserved. The parent proposed a conservative8-second pre-source charge for all agents' new preparation/tests; this review's share is below that envelope.

The full independent trajectory/endpoint audit and its budget deduction remain separate gates. A passing CPU case would test feedback from blocked checkpoint residuals into the preserved recurrence. It would not establish a native-device solver, compiled memory fit, timing improvement or publication novelty.
