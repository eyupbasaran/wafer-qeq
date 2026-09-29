# Directional host convergence screen

All four prespecified cases completed once and passed the independent saved-evidence audit (`PASS_ALL_FOUR_HOST_DIRECTIONAL_SOLVER_SCREENS`). The audit is recorded in `audit-result-v1.json`; its source SHA-256 is `d26f2541c4a6cbc3a3fbfddb0ad6d0ac301680de4d009ad42092be2ab91c8c3a`. The plan SHA-256 is `b81517d7d59f962449c0598cb63b191c7a6f465978ef34ba597078ac44874ce9`.

The 3,000-row frame997 matrix, single-pass inner projection solver, online gate and independent endpoint thresholds were unchanged. The checkpoint-only policy uses ordinary CPU CSR for search products and directional Neumaier accumulation for checkpoint products. The all-products policy uses the directional model for both.

| Policy | Tested associations | Updates | H products | Logical scalar SUMs | Independent projected residual | Maximum charge error |
|---|---|---:|---:|---:|---:|---:|
| Checkpoint only | north/ascending; south/descending | 56 each | 62 each | 494 each | 3.6001e-7 | 2.8745e-7 |
| All products | north/ascending; south/descending | 56 each | 62 each | 494 each | 3.9637e-7 | 3.1091e-7 |

Each case performs six checkpoints. Scaled neutrality passes the unchanged 2^-24 gate. Absolute charge-sum errors are approximately 9.805e-6 and 6.258e-7 respectively; the historical 1e-10 absolute diagnostic fails and is not the acceptance gate.

These are host arithmetic-association screens. The global ascending/descending owner order does not reproduce the native own-block-first rule for most rows. Native collective arithmetic, division/sqrt, arrival scheduling and device convergence are not represented. The independent audit replays scalar/vector recurrence conditional on saved H products; it does not independently recompute every H product.

Compared with the earlier canonical full-row Kahan checkpoint case, these cases require one extra update and one extra H product (56/62 versus 55/61). They support feasibility under different accumulation groupings; they establish neither a speedup nor the necessity of compensation. A source-informed ordinary-arithmetic control is still required. No cases were omitted or rerun.
