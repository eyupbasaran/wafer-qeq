# Why fewer H products did not yield robust total host savings

The saved costs identify a concrete offset, not a numerical failure: fixed-cubic
FSAI's solve component is shorter than Jacobi-cubic's in all six case/repetition
comparisons, but additional non-solve costs consume most or all of that saving.
On water3000 they consume **81.74–84.87%**; construction alone consumes
73.21–78.20%. On CHO105 they exceed the solve saving in two of three repetitions.
The original complete-cost performance gates remain failed.

This is retrospective accounting of instrumented Python/SciPy host records,
not an optimized CPU benchmark, native timing, causal diagnosis or a new solver.
No science or timing campaign was repeated. The arithmetic equality below was
reconstructed from all 648 original records and checked independently with
Decimal arithmetic. [Analysis](analysis-v1/result.json) and
[independent check](audit-v1/result.json) retain the source identities.

## The solve saving and its offset

Compare complete matched sequences, including all original startup costs:
20 water frames or 16 CHO frames per arm/repetition. Define S as baseline solve
time minus candidate solve time; O as candidate non-solve time minus baseline
non-solve time. Then candidate total minus baseline total equals O minus S.
Positive total difference means FSAI is slower. Seconds below are rounded to
six decimal places; the executable check uses the original precision.

| Case | Repeat | Solve saving S | Non-solve difference O | Total difference O minus S |
|---|---:|---:|---:|---:|
| Water3000 | 0 | 1.786848 | 1.482360 | -0.304488 |
| Water3000 | 1 | 2.065660 | 1.753041 | -0.312619 |
| Water3000 | 2 | 2.074337 | 1.695516 | -0.378821 |
| CHO105 | 0 | 0.022951 | 0.027193 | +0.004242 |
| CHO105 | 1 | 0.115269 | -0.043669 | -0.158937 |
| CHO105 | 2 | 0.103110 | 0.121671 | +0.018561 |

The ten original components are grouped into five disjoint buckets. Negative
entries below favor FSAI. Each row sums to the total difference above; no
nested H, SUM, preconditioner or checkpoint timer is added again.

| Case and repeat | Input and ordering | Factor construction | Operator setup | History | Solve |
|---|---:|---:|---:|---:|---:|
| Water 0 | +0.041477 | +1.308080 | +0.133315 | -0.000511 | -1.786848 |
| Water 1 | +0.017900 | +1.570386 | +0.165673 | -0.000918 | -2.065660 |
| Water 2 | -0.021848 | +1.622035 | +0.096220 | -0.000891 | -2.074337 |
| CHO 0 | +0.001441 | +0.016277 | +0.009522 | -0.000046 | -0.022951 |
| CHO 1 | -0.058379 | +0.015914 | -0.000768 | -0.000435 | -0.115269 |
| CHO 2 | +0.008002 | +0.076018 | +0.037623 | +0.000029 | -0.103110 |

For water, the small observed all-cost advantage is therefore not inconsistent
with a much larger solve-component saving: constructing the first reusable
factor dominates the offset. This describes only the observed finite sequence.
It does not establish a longer reuse horizon, unattended MD validity or the
cost of a native factor implementation.

## The favorable CHO repetition is not an isolated algorithm measurement

CHO repeat 1 contributes the apparent 64.3899% ratio-of-medians improvement.
Its fixed-cubic sequence is executed at block position 7; Jacobi-cubic follows
at position 11, after two fresh-factor blocks. The other paired comparisons
place Jacobi-cubic before fixed-cubic. This matches the frozen rotation, not
randomized contemporaneous pairing. All 18 blocks are retained in the result.

In that favorable repeat, input loading, ordering and Jacobi reciprocal setup
collectively cost FSAI 0.058379 seconds less than the baseline. Those operations
do not become fewer because FSAI uses fewer Krylov products. The shared
preprocessing therefore supplies a substantial part of the measured advantage,
in addition to the shorter solve component. The records also show larger
preprocessing and construction costs in later CHO blocks, although repeated
operation counts and saved arithmetic traces agree.

This is evidence of timing variability and a comparison-design limitation,
**not proof** of thermal throttling, CPU contention, caching effects or a causal
execution-order effect. No per-block frequency, load, thermal, scheduling or
CPU-time telemetry was recorded. Campaign-wide wall/CPU values cannot recover
that missing detail. The median paired saving remains -5.1706%; two of three
actual fixed-cubic totals lose. The original gate is not weakened or replaced.

## Operator setup alone is insufficient in the recorded accounting

As an explicitly hypothetical sensitivity, remove only any positive
fixed-cubic minus Jacobi-cubic operator-setup difference from the fixed total.
This does not model all possible caching designs and does not assert the
reduction is attainable. It changes no recorded measurement.

For water, resulting paired savings would be 6.7856%, 6.3607% and 6.3924%; the
ratio-of-medians saving would be 6.3924%, below the original 10% condition, and
the full gate would still fail. For CHO, the sensitivity makes all three pairs
positive, but repeated ranges still overlap and the original full gate still
fails. Thus this isolated recorded setup gap cannot, by itself, rescue the
complete-cost evidence. Treating a solve-only result as total acceleration
would conceal precisely the measured tradeoff.

The implementation implication is limited: a future performance claim must
account for factor construction/reuse, per-frame preparation, reliable timing
and all communication/fit costs, not just lower H counts or setup caching.
Such a candidate needs a new prospective comparison; this analysis authorizes
no new native run or altered numerical/timing contract.

## Reconciliation and limits

All 360 water and 288 CHO records are hash-bound to the previously checked
terminal/source chain and independently accepted endpoint records. The
analysis validates complete populations, exact execution order, all original
disjoint components, all whole-sequence ledgers, deterministic work counts and
the two unchanged strong gates. The separate checker reads each raw record
with Decimal arithmetic and recomputes every displayed difference and both
hypothetical gates without importing the analysis implementation. Six small
synthetic accounting tests pass. Neither checker measures time independently.

Campaign accounting remains intact: water's 381.883319 seconds comprise
302.944919 method, 74.695401 evidence and 4.243000 residual orchestration;
CHO's 10.232320 seconds comprise 6.950087 method, 2.439352 evidence and
0.842881 residual orchestration. The latter terms are preserved separately,
not silently absorbed into or subtracted from the original method metric.

No unseen workload, factor-construction replay, native solution comparison,
publication-quality method or production performance is established. The
earlier full host arithmetic replay strengthens numerical evidence but does
not remove this performance/measurement limitation. Source records and prior
failed gates remain unchanged.
