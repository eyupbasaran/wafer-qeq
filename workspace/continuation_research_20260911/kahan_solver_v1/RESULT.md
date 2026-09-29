# Full-solver Kahan checkpoint control

11 September 2026. One local CPU numerical experiment on the existing R1_1000 water3000 geometry.

## Result

The Kahan checkpoint control returned an independently accepted solution after 55 updates and six checkpoints. The earlier full-row and blocked pairwise controls required 59 and 58 updates and seven checkpoints. This closes the missing full-solver standard-control test. It establishes a modest event-count reduction on one geometry; it does not establish lower execution time or a new algorithm.

| Checkpoint Hq method | Updates | Checkpoints | Restarts | All H products | FP32 scalar reductions | Max charge error (e) | True projected residual |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full-row pairwise | 59 | 7 | 6 | 66 | 643 | 3.29976e-7 | 3.88899e-7 |
| 40-block pairwise | 58 | 7 | 6 | 65 | 633 | 4.13154e-7 | 3.71283e-7 |
| Canonical-row Kahan | 55 | 6 | 5 | 61 | 596 | 3.18100e-7 | 4.08091e-7 |

All three meet the same current offline screens: true projected relative residual <=1e-6, maximum charge error <=1e-6 e, and scaled neutrality <=2^-24. Kahan's true scaled neutrality is 2.02989e-9. Its total charge is +2.98023e-6 e, so it still fails the old absolute-neutrality threshold of 1e-10 e. These screens do not establish force accuracy or molecular-dynamics fidelity.

## Controlled intervention and validation

The exact H32/chi32/Jacobi bundle, zero start, all Krylov products, recurrence, projections, checkpoint trigger, restart rules and online tolerances were preserved. Only checkpoint Hq changed to separately rounded FP32 products with canonical-row Kahan accumulation from zero. The subsequent addition of chi is unchanged. The candidate read no reference vectors or earlier trajectory.

Eight root synthetic tests passed. Eight independent review test groups passed after a preserved synthetic-only newline-identity check correction; no arithmetic or candidate change was involved. The one actual candidate and one actual audit both completed normally. The independent audit verified all 55 updates, six Kahan checkpoint products, saved vectors, work counters, restarts and the first-return decision. The prefix through update16, before the first changed checkpoint product, matches the preserved CSR run bit-for-bit.

The first current-gate-acceptable saved checkpoint occurs at update48, where the true residual is 8.87538e-7. That exceeds the fixed stricter online target of 5e-7. It does not justify retiming this solve as a 48-update result. The actual first online return is update55.

## Complete-work interpretation

| Arithmetic category | Full-row pairwise | 40-block pairwise | Kahan |
|---|---:|---:|---:|
| All coefficient multiplications in H products | 83,133,732 | 81,874,130 | 76,835,722 |
| Checkpoint tree additions or Kahan add/subtract operations | 10,731,000 | 12,698,938 | 30,230,448 |

Compared with blocked, Kahan saves four total H applications and 37 scalar reductions, but requires 17,531,510 more checkpoint add/subtract operations. Compared with full-row pairwise, it saves five H applications and 47 reductions while adding 19,499,448 checkpoint add/subtract operations. Neither policy dominates all work categories. Counts are logical arithmetic, not native instructions or network-collective timings.

Kahan's CPU model stores 20,153,632 bytes of extra NumPy grouping arrays and uses 24,000 bytes for its sum/correction arrays per call. These values exclude Python objects and transient gathers and do not describe a native per-PE memory footprint. Setup, tracing and serialization are included in the whole-process resource record. The candidate used 0.921875 CPU seconds and 1.0167534 wall seconds; the audit used 1.078125 CPU seconds and 1.642862 wall seconds. These single host observations are not performance benchmarks.

The native192 Neumaier timing ratio must not be used to price this full-row Kahan method. That is a different algorithm, ownership, matrix size and measured interval. The failed200-update CSR solve is also excluded as an accepted-solve speedup denominator.

## Decision

Keep Kahan as a strong standard numerical control. The modest reduction does not justify claiming a publishable optimization. It weakens the case that our specific blocked association is required for the observed progress.

Next: a short genuine consecutive-frame study should first measure competent previous-charge/history-predicted warm starts with accurate checkpoints. This can reveal whether there is enough remaining work to justify an anchored-increment method. A new method must beat that control at common quality after paying for anchors, differences, refreshes, communication and memory. One cold-start geometry cannot establish that opportunity.

The proposed source window remains history997--1000 and evaluation1001--1016. It has not been generated. The current exporter cannot be replayed unchanged: it writes a full operator at every invocation, producing approximately57GB through1016. A bounded output-only window gate is needed, preserving the same fix and its history from step0. Starting a fresh fix at997 or restarting the dump at1000 does not preserve that history.

## Evidence

- Candidate: evidence-v1/result.json, SHA25679af910cf8d0afac2fea11495dbe305e01f97d066f4f908729d10a381fa17b93.
- Vectors: evidence-v1/vectors.npz, SHA2566c4e5961bbed3bf861761da152037569800027ef05e9c33ac4ce41dd47dec447.
- Independent audit: review/actual-v1/result.json, SHA2569076f0ad3439788305fee56357b2d7701adafd1183a982805372d26ef2343b8b.
- Frozen experiment: PLAN.md; exact invocation in launch-v1/intent.json.
- Work interpretation: review/WORK_INTERPRETATION.md. Its contemporaneous 'quality pending' condition is now resolved by the passing independent audit above.
- Baselines remain in ../../continuation_research_20260910/r1_1000_policy_v1/.

No VM connection, compilation, simulator run, physical hardware, shutdown, cleanup, old evidence overwrite or report/presentation edit occurred. No candidate or audit process remains active. This did not start a recurring or48-hour campaign.
