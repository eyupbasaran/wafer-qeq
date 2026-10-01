# Certified neutrality avoids twenty unnecessary corrections in the fixed-start qualification

Both policies complete all 420 prescribed endpoints, and all 840 returned
vectors independently satisfy the unchanged represented-equation quality
requirements. On the exposed AuO sequence, certified neutrality eliminates
twenty prefix corrections and their twenty extra H checks. No recurrence or
shared pre-correction trace divergence is observed. This establishes a narrow
solver-work consequence, not a general speedup or publication-ready novelty.

## Complete results

| Case | Paired endpoints | Legacy H products | Certified H products | Legacy corrections | Certified corrections |
| --- | ---: | ---: | ---: | ---: | ---: |
| Water3000 | 100 | 3,635 | 3,635 | 0 | 0 |
| CHO105 | 80 | 2,003 | 2,003 | 0 | 0 |
| AuO960 | 80 | 2,134 | 2,114 | 20 | 0 |
| FeOH3-105 | 80 | 1,305 | 1,305 | 0 | 0 |
| ZnOH2-105 | 80 | 1,207 | 1,207 | 0 | 0 |

H counts include all represented FP64 solver H calls and original FP32 H
checkpoint calls; these are host operation counts, not native WSE cycles.
Each of the five controls avoids one correction at each of AuO frames 6, 11,
12 and 13. These are four exposed frames, not twenty independent chemical
samples. The original uncorrected vectors already satisfied exact neutrality.
The certified policy retains them; it does not improve their pre-existing
mathematical accuracy. All 420 required certifications use interval acceptance,
with zero fallback in this chemistry population.

All 4,536 legacy trace arrays exactly match the qualified parent. Across the
two new policies, 4,116 shared arrays (excluding final_q and limiting checkpoint
arrays to the common pre-correction prefix) match exactly. There are no shared
trace divergences. Twenty final vectors differ because the certified policy
does not apply the legacy prefix correction. These counts are comparisons,
not independent problem instances or a full library recurrence proof.

The separate auditor checks 1,700 saved checkpoint scalar calculations and all
used interval-tree nodes. Post-run exact Fraction checks also verify neutrality
of all 840 final vectors. Independent worst errors across both policies are:
represented-equation residual 3.71593578820803e-7, maximum charge error
9.10043824742246e-8 and scaled neutrality 5.430719926487e-8. All original
independent limits remain unchanged. Not every saved H product is recomputed
bitwise, and no complete SciPy recurrence replay is claimed.

## Timing is descriptive only

The whole-shard bracket includes input loading, fixed-start loading and
predictor recomputation, factor/preconditioner construction, solving, filter
evaluation and in-memory traces, evidence serialization, orchestration and
terminal cleanup. It excludes interpreter startup/teardown and final terminal
serialization, which are included in the separate supervisor captures.
The narrower component aggregate is not substituted for complete cost.

| Case | Legacy whole-shard seconds | Certified whole-shard seconds |
| --- | ---: | ---: |
| Water3000 | 45.9484001 | 46.7351422 |
| CHO105 | 0.7215402 | 0.7705701 |
| AuO960 | 6.1237798 | 5.8288691 |
| FeOH3-105 | 0.6675647 | 0.7136638 |
| ZnOH2-105 | 0.6434806 | 0.7024126 |

One process pair per case cannot establish a speed effect. The candidate is
slower in four of these five descriptive pairs, while AuO has lower observed
cost and avoids work. Case-rotated method order and alternating policy order
are not within-case replication or randomization. Windows CPU timer resolution,
cache/thermal state, shared-host activity and heavy certificate tracing remain
limitations. Historical NumPy neutrality statistics are intentionally still
computed and paid in both policies. No production-optimized cost is inferred.

## Prospective scope and custody

The source/input freeze is
`d87d39863a24cba093422408aef1c16b1af80bc3824d849087a93c726a0c92e7`.
Synthetic-only qualification passed 30 endpoints, 324 exact parent-array
comparisons, 15 independently replayed certificates and explicit boundary /
residual-short-circuit tests before real execution. All ten science shards
and twelve audit shards completed without retry. Driver orchestration times
were 116.266 seconds for science and 71.906 seconds for audit, not solver latency.

Each paired arm/frame used the same exact historical q_initial and predictor
history. Returned new charges did not feed later starts. Thus this qualification
isolates current-frame gate consequences; it does not measure a deployable
own-history sequence or propagated benefit. All 84 chemistry frames are exposed.
Candidate inputs contain no reference or parent final output; auditors opened
separate references after every science shard had terminated.

The certified path changes neutrality adjudication only. Residual checks,
projection, solver recurrences, preconditioners, factor reuse, update/H bounds
and tolerances remain. This is not equal-arithmetic speedup. Initial residual
failures short-circuit the certificate. A genuine exact-neutrality failure
can still invoke the same single prefix correction at final return and pay
another H check. No such fallback repair was needed in this chemistry suite.

## Contribution boundary

The mechanism is now demonstrated inside five solver controls, not merely
on saved vectors: rounded neutrality causes avoidable accepted-solution work
on four exposed AuO frames. Filtered exact predicates themselves are established
numerical techniques. The remaining questions are genuinely unexposed chemistry,
own-history effects, matched fully paid replicated costs and QEq-specific
novelty. This result alone is not submission-ready. All earlier native speed,
PE-memory failure, strongest-control and case-specific CHO limits remain.
