# A looser online threshold did not rescue the naive full-row P2 case

The sole new case reached the200-update cap. Its true residual and maximum
charge error still fail the unchanged `1e-6` offline gates. Raising only the
online threshold from `5e-7` to `1e-6` therefore did not remove the observed
checkpoint-arithmetic advantage in this fixed frame997/full-row P2 comparison.

All rows below use cold q=0, the same H32/permutation/preconditioner, period16,
cap200 and original P2 recurrence. The prior strict and selective outcomes are
reused through their frozen evidence, without rerunning them.

| Hp / Hq arithmetic | Online threshold | Outcome | Updates / Hp | Hq | Total H | Logical SUM | True relative residual | Maximum charge error |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Naive / naive, preserved | 5e-7 | Cap; offline fail | 200 | 32 | 232 | 2,228 | 2.6830e-6 | 3.5109e-6 |
| Naive / naive, new sensitivity | 1e-6 | Cap; offline fail | 200 | 43 | 243 | 2,305 | 1.9805e-6 | 2.9745e-6 |
| Naive / Neumaier, preserved | 5e-7 | Accepted | 52 | 5 | 57 | 559 | 3.4566e-7 | 4.0915e-7 |

The new terminal scaled neutrality is `1.8506e-8`, below the unchanged `2^-24`
gate. Its online residual is `1.6507e-6`; it did not return an online candidate.
The relaxed threshold also changes when checkpoints are triggered, producing a
different trajectory with11 more checkpoints/restarts and77 more logical SUMs
than the strict naive case. This is a fresh sensitivity run, not reclassification
of a saved strict-policy endpoint. All243 requested products completed, and the
literal reduction count is `10*200 + 4 + 7*43 = 2305`.

This falsification test rules out one simple explanation for the matched result:
relaxing this specific online threshold alone was insufficient. It does not show
that compensation is universally necessary, or that selective compensation is
the cheapest implementation. The earlier owner-first ordinary sensitivity runs
passed, under different product grouping and recurrence policy. Pairwise and
blocked FP32 row accumulation also remain strong, untested alternatives **within
this matched full-row P2 comparison**; prior tests under other solver policies do
not settle their accepted cost here. A capped run is not a valid speedup
denominator, and these logical counts are not native cycle measurements.

The source process terminated normally with exit2 for the scientific cap after
35.90 seconds, inside the120-second bound; there was one attempt and no timeout.
The independent audit completed successfully with one audited outcome and zero
qualified outcomes. Its FP64 represented-H endpoint and reference-charge checks
are independent; vector/scalar replay remains conditional on saved Hp/Hq and
does not recompute every product. There is no new native result or physics claim.

Read-only review rehashed40 plan/source/input/prior-output/capture joins and
checked the saved counter/audit agreement. No scientific case or auditor was
rerun during this review. Evidence:

- Plan: `d855294622e1d7191de3934495cb311231ac8d7629399ef45273eed575563145`.
- Audit result: `d92f61d2052bfdb3c1dd6d3e854b259fe92e56e2e3bee2903b7a1f8bb68e44dd`.
- Audit capture: `50420e094f3b0e1d80d8378041aa40c191ce58b5453f4a564b565d574c1584cc`.
- New vectors: `3209d48727df46a3d4f9d0db949b522e9daf75038c65d8d5e851bab5d6d30d58`.
- Prior pair: [matched arithmetic result](../full_p2_arithmetic_ablation_v1/RESULT.md).
