# Geometric cold-solve screen, 26 September 2026

Both prospectively specified host cases passed the unchanged independent
endpoint criteria. Neither is a native simulator solve or a speed measurement.

| Host row policy | Updates | H products | Projected relative residual | Maximum charge error | Scaled neutrality |
|---|---:|---:|---:|---:|---:|
| Neumaier for Hp and Hq | 52 | 57 | 3.675046815e-7 | 3.960198853e-7 | 5.884727708e-10 |
| Ordinary Hp, Neumaier Hq | 52 | 57 | 3.335955444e-7 | 3.364152406e-7 | 4.342523174e-9 |

Each case has five checkpoints and 559 numerical scalar SUM calls. The strict
native controller would additionally perform safety agreements, giving 622
SUM calls for the same update/checkpoint counts. This is a controller-accounting
scenario, not an observed native trajectory.

The matrix is the same represented frame-997 H32, with the new geometric
permutation, sorted row order, three rows per PE and modeled 40x25 SDK ADD
association. Both start at q=0 with method-only chi/B/w. No previous endpoint,
q55/q48 vector or reference enters either candidate. Each ran once under its
own 120-second watchdog. The FP64 original-coordinate auditor independently
checked the endpoint and the frozen KKT reference. It did not replay every
intermediate vector or H application. Division and square root remain host
operations, and native equivalence is unproved.

The old ownership also needed 52 updates in the earlier host screen. Therefore
this result establishes feasibility for the new ownership on this one case;
it does not demonstrate fewer iterations. The selective case is a possible
future policy, not qualification of an ordinary-Hp native implementation.

## Sources and scope

- Protocol and source: `operator_source_v1/geometric_cold_screen_v2/`.
- Frozen plan SHA-256:
  `944a3f6cb459473d1676c99eadf22b5961fb94ea6e78aa7fd9545f5bf317b8d2`.
- Endpoints: `all-neumaier-audit-v1.json` and `selective-audit-v1.json` in that
  directory, bound to the actual saved candidate vectors and outer captures.
- Root corrected a pre-freeze late-exception bug identified by independent
  review: any exception now overrides an apparent numerical success; the
  auditor rejects a result carrying an error. Seven tests passed before freeze.
- Both late-status regression tests and the policy/input/custody review were
  complete before either scientific run. The preserved v1 draft was never run.

Validated within this host-screen scope. Full-solver native acceptance,
performance improvement, broader chemistry and publication readiness remain
unestablished. The analysis validation pass preserves these distinctions;
successful manifests or tests are not substitutes for those missing results.
