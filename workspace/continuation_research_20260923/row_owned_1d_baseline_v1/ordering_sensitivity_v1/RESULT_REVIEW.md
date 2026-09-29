# Frame 998 ordering sensitivity: audited result

Recorded 23 September 2026 after the fixed six-case batch and its independent audit. These are local host arithmetic models, not native simulator timings.

## Outcome

Both pairwise and Neumaier checkpoint summation meet the frozen endpoint requirements in all three tested coordinate orderings. Ordinary summation meets them in none of the three. Two ordinary cases reach the 200-update cap; the identity-order case returns a candidate that fails the charge-error requirement.

The identity ordering also removes the observed work-count advantage of Neumaier over pairwise. The two methods each use 47 Krylov products, four checkpoint products and 502 logical scalar sums. The experiment therefore supports retaining both stable methods for a measured native comparison.

| Ordering | Checkpoint summation | Final outcome | Krylov updates | Checkpoint Hq | Total H products | Logical sums |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Seed 0, retained | Ordinary | Iteration cap; endpoint fails | 200 | 42 | 242 | 2,298 |
| Seed 0, retained | Pairwise | Accepted | 51 | 6 | 57 | 556 |
| Seed 0, retained | Neumaier | Accepted | 47 | 4 | 51 | 502 |
| Identity, new | Ordinary | Online return; charge error fails | 51 | 6 | 57 | 556 |
| Identity, new | Pairwise | Accepted | 47 | 4 | 51 | 502 |
| Identity, new | Neumaier | Accepted | 47 | 4 | 51 | 502 |
| Seed 1, new | Ordinary | Iteration cap; endpoint fails | 200 | 48 | 248 | 2,340 |
| Seed 1, new | Pairwise | Accepted | 50 | 6 | 56 | 546 |
| Seed 1, new | Neumaier | Accepted | 47 | 4 | 51 | 502 |

The first three rows are preserved results joined to their original canonical audit. They were not rerun. The last six rows were fixed before execution; all six are retained. Counts include checkpoints and failed/capped outcomes. There is no accepted-solve speedup ratio against the failed ordinary cases.

## What the failed online return means

Identity-order ordinary summation reports an online residual of approximately 8.4731e-7. Independent evaluation gives a projected relative residual of 8.669898200281243e-7, also below 1e-6. Scaled neutrality is 2.35407352346235e-9, below 2^-24. The maximum absolute charge error is 1.1223678196836673e-6, exceeding the separate 1e-6 limit by 12.24%.

This is an online return that fails the broader charge-quality requirement. It is not a falsely accepted true-residual test. Even exact evaluation of this endpoint's residual would pass the same residual threshold. More accurate checkpoint summation alone does not certify the maximum charge error. A residual-to-error bound or another independently validated charge-error estimator would be needed for that guarantee.

The 1e-6 maximum charge-error limit is an inherited numerical acceptance allowance. The reviewed experiment documents do not derive it from a force, energy or molecular-dynamics requirement. The excess is 1.223678196836673e-7 elementary-charge units; it is not a 12.24% error in the physical charges. No physical consequence has been established. The source solver's numerical 1e-6 tolerance uses a different weighted-residual criterion and is not the same quantity. Keep the frozen failure classification without calling it a demonstrated chemistry failure or relaxing the limit after observation.

Residual and maximum charge error also rank the accepted identity-order results differently. Pairwise has residual 8.991794544786408e-7 and charge error 7.403491066870771e-7. Neumaier has residual 7.150525270585283e-7 and charge error 8.501314548992056e-7. Neumaier cannot be called uniformly more accurate.

## Reference and interpretation limits

The existing reference solves the stored FP32 matrix and FP32 electronegativities in double precision. It is a reference for the represented problem. It is not a solution of the original coefficients before rounding. The source-matrix precision diagnostic is a separate exploratory follow-up; it must not overwrite these acceptances or their original definitions.

All orderings describe the same previously used 3,000-atom frame. A coupled row/column permutation also changes global reduction association and the order of both Hp and Hq arithmetic. The outcome cannot be attributed to Hq ordering alone. Three orderings are not three independent chemical systems, and Neumaier's equal counts across them do not prove general order independence.

The current host experiment uses the prospectively fixed online threshold 1e-6. The separate strict native source retains 5e-7. These results do not qualify the strict native solver. Logical sums are not measured physical communication phases. Different checkpoint kernels can have different cycle costs, so fewer products or sums do not establish native speedup.

## Evidence

- New plan: `fc39235e98f60d8c2c76c70c8677bbeda483e885ee4ffa7a64ee74d040e09776`.
- New canonical audit: `535d735ca1302cd712b133439e63b42ec8b7844db5ce1f85817c550b74f795d7` (`audit-result-v1.json`). All six outcomes audited; four accepted.
- Retained seed-0 audit: `5e8a6126d78746c67fc839000d5ca24a029619223984c007ecab3e4b5fdbec7d` (`../arithmetic_generality_design_v1/audit-result-v1.json`).
- Separate read-only review verified 84 size/hash bindings across the new and retained evidence.
- The audit independently replays scalar/vector recurrence conditional on saved Hp/Hq, and verifies endpoints against the represented-system reference. It does not independently replay every H product.

This is useful new robustness and stopping-policy evidence. It does not yet provide a publishable end-to-end Cerebras result.
