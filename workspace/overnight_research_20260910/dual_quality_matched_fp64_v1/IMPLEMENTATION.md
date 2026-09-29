# Quality-matched dual FP64 controls: implementation handoff

The two-case implementation is frozen and its local tests passed. The independent numerical and input/harness reviews found no concrete blocker. This handoff precedes actual source execution; the implementing agent has performed no source preparation, source trajectory, SSH, compiler or SDK operation for this screen.

## Fixed comparison

The cases are `jacobi` and the previously saved `strength_greedy_r3`. Both use the authenticated canonical H64, source chi, same-H64 charge reference and unchanged block-Cholesky convention. Separate ordinary PCG recurrences solve `Hs=-chi` and `Ht=-ones`; the reconstruction is `u=sum(s)/sum(t)`, `q=s-u*t`, with KKT multiplier `lambda=-u`.

Every completed pair round receives a fresh true charge certificate. The primary and sensitivity gates require true projected stationarity and maximum charge error at 1e-6 and 1e-8 respectively, together with absolute neutrality at 1e-10. Auxiliary freezing uses the prospectively fixed true relative residual threshold 1e-12. False recursive candidates continue without replacement or restart. Full vector states, certificates, arithmetic counts and partial failed rounds are retained.

This compares standard host FP64 algorithms at the same charge-quality gates. Scalar Hessian products and pair rounds remain separate. Neither quantity establishes Cerebras latency. All charge-certificate and auxiliary-freeze Hessian products are counted.

## Frozen source identities

| File | SHA-256 |
|---|---|
| `PLAN.md` | `19c7c6b0e94adef0aebadf4f50f1f760ce561462c8495f188481f60e2079bf22` |
| `PLAN_V1_PRESERVED.md` | `0aeb0ee243622ad65c7f0c90786fba7d075f3c69b57303982e7f79fddb5f5d19` |
| `base_contract.py` | `b6b1045b814cc94ba8f29324f4dbda71074e6a2087e8c02bd836c2d0141897cf` |
| `dual_core.py` | `4af5c40aa1aec4457650a2bbd162049e899848fd0d67ab0a0b577b4c23da11d1` |
| `inputs.py` | `a9639c6800e9bdc1ee788c673d5effa3c38315486c59756005603d941b357e68` |
| `screen.py` | `9611416a57d5bf05f4cce10a7e0bc7d7c7f6ca17df6966e9c7f1df9f79dea0bf` |
| `test_core.py` | `cae186f890cde7f3e532e9337ff85b435fb0f9a90ada4c306da0474e477d09ed` |
| `test_harness.py` | `b002a90aef4d32b09d5eaf50833c525ce3e4e99331b4e24ecd7653859c3ddf8a` |

The base contract is an exact copy of the prior saved-control implementation. The preserved plan differs from the approved plan only in approval status and the explicit multiplier-sign clarification; numerical settings were preserved.

## Local evidence and independent review

- `tests-core-v1`: 11 synthetic tests passed, including true freezing, false-candidate continuation, first joint crossings, counters, partial rounds, curvature failure and writer failure.
- `tests-harness-v1`: eight synthetic/fake test groups passed. These cover fresh-file identity, prior-budget continuity, complete tiny traces and fail-closed handling of caps, frozen endpoints, wrong identity, malformed/missing results, nonzero exit, launch failure and timeout.
- `review/core-independent-v1`: four independent synthetic spy tests passed, checking actual operator/preconditioner/reduction calls and milestone snapshots.
- `review/CORE_REVIEW.md` and `review/INPUT_HARNESS_REVIEW.md`: independent source review found no concrete blocker.

No full-water trajectory is represented by these tests.

## Parent execution interface

Use Python 3.11 with `-B`. First run `screen.py prepare --output <fresh-preparation-directory>`. Review the resulting `preparation.json`, including every pinned input, script identity and inherited ledger. Then, if that preparation passes review, run exactly once:

```
screen.py batch --preparation <fresh-preparation-directory>/preparation.json --preparation-sha256 <reviewed-sha256> --output <fresh-batch-directory>
```

The batch launches `jacobi`, then `strength_greedy_r3`; progression requires a returned true sensitivity success with exact case/preparation identity and exit zero. Every other endpoint stops progression and preserves its capture. The parent should not launch `case` separately or retry a failed case.

The original shared allowance remains 900 seconds: partition work consumed 126.38024930197571 seconds and the prior saved controls consumed 9.639868300000671 seconds, leaving 763.9798823980236 seconds before this batch. New case allowance is at most 120 seconds each and 240 seconds total. Sampled 2 GiB RSS and aggregate-output guards supplement the child timeout. Timer and resource checks are bounded safeguards, not claims of instantaneous peak usage.

All six adverse METIS case states remain in the new preparation and batch. `standard_partition_comparison_complete=false` remains mandatory. This screen neither repairs that incomplete comparison nor supplies evidence for a novel algorithm. Actual traces and their ledger require independent post-run auditing before drawing a comparative work conclusion.
