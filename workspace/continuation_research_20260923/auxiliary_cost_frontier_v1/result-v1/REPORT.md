# The auxiliary formulation remains unpriced, not disproved

The saved evidence cannot rank complete native solvers. The matched3,000-row operator pair exists, but an independently qualified40x25 scalar-SUM timing does not. The old8x8 timings cannot fill that gap. Unpriced vector, guard and setup costs also leave the total cost difference without a finite evidence-backed interval.

## A useful conditional threshold

As an explicitly illustrative substitution, use ordinary H=242,147cycles and accurate H=345,282cycles from the matched saved-q55 2D operator pair. These are one instrumented interval perarm, not pure arithmetic costs, distributions or bounds for all inputs. The historical accepted host trajectories used CSR ordinary products and full-row Kahan checkpoints; changing them to the measured kernels can change both endpoints and counts.

| Historical full window997-1016 | OrdinaryH | AccurateH | PackedSUM phases | H-only proxycycles |
|---|---:|---:|---:|---:|
| reliable_auxiliary | 1,532 | 140 | 3,444 | 419,308,684 |
| linear_q | 828 | 120 | 8,112 | 241,931,556 |
| hybrid | 1,009 | 87 | 4,943 | 274,365,857 |

Assuming equal cost S for every packed phase and equal omitted costs(deltaV=0), the pairwise break-even values are:

| Window | Candidate minus comparator | Extra H-proxycycles(A) | Saved phases(N) | Break-even S=A/N |
|---|---|---:|---:|---:|
| bootstrap | hybrid_minus_linear_q | 37,882,563 | 453 | 83,625.97 |
| bootstrap | reliable_auxiliary_minus_linear_q | 67,971,553 | 759 | 89,554.09 |
| bootstrap | reliable_auxiliary_minus_hybrid | 30,088,990 | 306 | 98,330.03 |
| evaluation | hybrid_minus_linear_q | -5,448,262 | 2,716 | -2,005.99 |
| evaluation | reliable_auxiliary_minus_linear_q | 109,405,575 | 3,909 | 27,988.12 |
| evaluation | reliable_auxiliary_minus_hybrid | 114,853,837 | 1,193 | 96,273.12 |
| all | hybrid_minus_linear_q | 32,434,301 | 3,169 | 10,234.87 |
| all | reliable_auxiliary_minus_linear_q | 177,377,128 | 4,668 | 37,998.53 |
| all | reliable_auxiliary_minus_hybrid | 144,942,827 | 1,499 | 96,693.01 |

A positive difference means the candidate is more expensive. It wins only when A-N*S+deltaV<0. Negative break-even means it already has a lower H proxy and fewer phases in that historical window, before omitted costs.

Against allthree historical choices, the full-window equal-S/zero-deltaV scenario selects linear-q below the hybrid/linear crossing, hybrid until the auxiliary/hybrid crossing, then auxiliary. Beating linear-q alone does not make auxiliary the best choice. These crossings are conditional scenario boundaries, not measured speedups.

## Honest intervals and distinct reduction widths

For any prospectively justified S in[Slo,Shi] and deltaV in[Vlo,Vhi], the difference interval is[A-N*Shi+Vlo, A-N*Slo+Vhi]. Neither interval is presently measured. Each method has nonnegative omitted costs, but their difference can have either sign and has no supplied finite bound; settingdeltaV=0 is an assumption, not cancellation.

The complete saved schedules give these exact widthcounts:

| Method | One-lane | Two-lane | Three-lane |
|---|---:|---:|---:|
| reliable_auxiliary | 3,204 | 180 | 60 |
| linear_q | 7,144 | 848 | 120 |
| hybrid | 4,426 | 430 | 87 |

Thus auxiliary minus linear equals177,377,128 -3940*S1 -668*S2 -60*S3 +deltaV under the stated H proxy. Auxiliary minus hybrid equals144,942,827 -1222*S1 -250*S2 -27*S3 +deltaV. Counts were reconstructed from saved source-conditioned phase catalogs and reconciled to the original logical-sum and phase totals.

## Exclusions that prevent a misleading conclusion

- The8x8 packing intervals10,654/7,665/6,113cycles include wrappers. Neither direct substitution nor subtraction/division creates a40x25 SUM latency.
- The69,068cycle scalar/checkpoint-like test processed3,000entries on64PEs. It is not a40x25 reduction measurement and its strict exact-bit numeric qualification failed at one sqrt.
- The1D exact-gather accurateH interval502,320cycles lacks a matched1D ordinary interval. Mixing it with the2D ordinary242,147cycles silently changes ownership, arithmetic and timing boundaries.
- Repeating a standaloneH interval may repeatedly charge wrapperwork that a resident solver shares. Excluding finite checks in only one arm is equally invalid.
- The historical20-frame trajectories, private predictors, strict5e-7online gate and full-rowKahan arithmetic differ from the current cold solver and recent1e-6online controls. Neighboring frames are not independent chemical generalization.
- The ledger covers a legal macro-operation packing schedule, not the optimal possible schedule; it gives no credit for a different batched two-RHS algorithm.

## Decision

Do not port the auxiliary solver solely from this calculation. First measure1/2/3-laneSUM completion costs at40x25 using the intended resident collective, preserving guards and separately timing local projection/validation work. This is the highest-value missing measurement for the formulation question. A complete accepted resident solve remains necessary for any application-level claim.

If those costs and bounded omitted-cost differences lie below the hybrid/linear boundary, the historical projected linear solver is favored by this scenario. Above that boundary, the existing auxiliary-seeded projected hybrid is the first alternative to test; pure auxiliary requires the much higher auxiliary/hybrid crossing. Apply the same improvedH kernel and acceptance opportunity to every comparator. No endpoint or trajectory rerun occurred here.

## Reproduction and sources

Run analyze.py with a fresh --output directory. The accompanying JSON contains exact source paths, byte counts, SHA-256 identities, all group calculations and scope flags. Inputs were checked before and after the calculation. No solver, reference, matrix product, compiler, simulator or network operation was invoked.

- `continuation_research_20260923/auxiliary_phase_ledger_v1/result-v1/result.json`: `232502b393b752e66acf60394164788b36896543a869ac3698a647121c564b0c` (272317bytes).
- `continuation_research_20260911/native_checkpoint_v1/phase_ledger/evidence-v2/result.json`: `a16838b7d023beab09185a57877f2767c91b7e5812c0aaf80251b931ca8bbabb` (92041bytes).
- `continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/paired-comparison-v1.json`: `83cb59d1fa7f19cf7a9e15b5a797e5326b5b01d75e2bd2ea83f75c5062475b81` (4660bytes).
- `continuation_research_20260911/native_reduction_packing_v1/comparison-v1.json`: `6fd0ad72a097003fbf307dccba1a79a6fe12bcc7a4ad8af03548b40d86a69603` (1197bytes).
- `continuation_research_20260911/native_checkpoint_scalar_v1/review/device-evidence-v1/result.json`: `c80e9ff54229675f64ed6be00443d363b10a64b6530f22eb9fee5e46f29ab12b` (12913bytes).
- `continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_comparison_v1/result-v1.json`: `7d2df17644b127f4b4e637d15cee526635b61c244b1a185de765dc998ba63143` (27184bytes).
- `continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/final-audit-v1/result.json`: `a250f4d3c6be321e4c68cc4d603c661f74ac6affd11e5d091ea15febd82a068b` (2434bytes).
- `continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/runtime_control_v1/runtime-v1/retrieved/output/call-1-protocol.json`: `cce51f3f86d07f7825b0ab76cbc6cf4f635f695e48da30c5cc5ae7196ff962ae` (159bytes).
- `continuation_research_20260923/compensated_checkpoint_screen_v1/final-audit-v1/result.json`: `33f6bc95cd7d28ae3135ef829dbfb5d7e4e35b32049d26df3803c49b82e0aadf` (2415bytes).
- `continuation_research_20260923/compensated_checkpoint_screen_v1/runtime_control_v1/runtime-v1/retrieved/output/call-1-protocol.json`: `d212c48bcc459c645868ca6a7d042113bc9944abb2c6ce762cedbe39b4d6d465` (159bytes).
- `continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/paired-comparison-capture-v1/result.json`: `74634defa7dc02415e0bfd679981af87100e159ff975836b04be66b8f95c212a` (457bytes).
- `continuation_research_20260911/reliable_auxiliary_v1/PLAN.md`: `c13e5079ee1a1ca138601e34e5fdc291ce79e69dd47a53806c1de74cd5cb2740` (6352bytes).
- `continuation_research_20260911/linear_q_v1/candidate/core.py`: `0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a` (15975bytes).
- `continuation_research_20260923/auxiliary_phase_ledger_v1/PROTOCOL.md`: `2c0667bb9aa584c0a8600dc71212ae182b0d0846c30a91be0842356555ce7a1f` (2727bytes).
- `continuation_research_20260911/native_checkpoint_scalar_v1/RESULT.md`: `97ecb215d26c73343812de2bf246787f7f1a0ce4a04493a6b22f0f5150ab2239` (6980bytes).
- `continuation_research_20260911/native_reduction_packing_v1/RESULT.md`: `624fa248de1024a07b910b25a749254043cce7577529f37abaddecf592e80647` (5281bytes).
