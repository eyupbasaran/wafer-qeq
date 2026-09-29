# Ordinary FP32 control and the selective accumulation claim

The missing ordinary FP32 control passed the unchanged CHO105 frame-zero cold
QEq endpoint contract. It used **3,492,203 common-root cycles**, compared with
the preserved selective result of **3,492,173**. The observed selective saving
is only **30 cycles, or 0.00085906 percent**. This does not establish a meaningful
selective-policy performance advantage. It is not a formal equivalence test.

The earlier 5.8279 percent saving against the best preserved accurate control
remains arithmetically correct, but ordinary FP32 obtains almost the same saving.
Do not present that accurate-only comparison as evidence that selective
compensation is necessary or superior to ordinary arithmetic on this case.

## Accepted results on the same development input

| Implementation | Root cycles | Updates | H products | True checks | Restarts | Saved runs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ABI32 ordinary Hp and Hq | 3,492,203 | 51 | 56 | 5 | 4 | 1 |
| ABI30 ordinary Hp and accurate Hq | 3,492,173 | 51 | 55 | 4 | 3 | 2 identical |
| ABI30 accurate throughout | 3,714,513 | 48 | 51 | 3 | 2 | 2 identical |
| ABI29 selector-free accurate | 3,708,288 | 48 | 51 | 3 | 2 | 1 |

All listed endpoints passed the same thresholds against the same represented
operator and reference. The prior controls are historical, not new simultaneous
matched repetitions. ABI32 preserves the arithmetic bodies, solver, geometry,
matrix, transport, timing markers and storage scaffold; it extends ABI30's
selector contract. This is not the fastest possible stripped ordinary binary.
One ordinary run is not a repeatability or generalization study.

The complete cold common-root bracket counts setup, solver, communication,
checks and restarts. It excludes the initial BOOT reduction and final broadcast
tail; it is not host-to-return latency. Runtime orchestration took
450.7837791520287 seconds, which is not a device-performance measurement.

Ordinary performs one more check and restart than selective, while selective
uses four compensated Hq products. These are observed operation counts, not a
causal per-operation timing decomposition or a prediction for other inputs.
Both selective comparisons remain below the predeclared 10 percent promotion
threshold. No confidence interval is inferred from identical simulator repeats.

## Numerical and custody qualification

The ordinary endpoint's original-order projected relative residual is
3.4417173555292165e-7, maximum charge error is 5.208843273651897e-7 and scaled
neutrality is 1.63093537499895e-9. Limits remain 1e-6, 1e-6 and 2^-24.
The online residual is 3.6290322213972104e-7 against the unchanged 5e-7 target.
The empirical first-Hp and final-Hq product gates also pass on the actual saved
operands. All 35 owners report ordinary entries 56 and compensated entries zero.

One full-image compilation and one simulator session were used. The 191-file
runtime receipt and every original package input were retrieved and verified;
the exact receipt was acknowledged once. The final read-only observation at
23:13:57 UTC on 29 September found the pinned boot, all 130 jobs received, no
science processes in the preserved census and shutdown unarmed.

The frozen numerical auditor was not changed after launch. A separate local
custody-join script needed two engineering corrections: a 63-character ELF hash
transcription and a missing Python module registration. Original scripts and
failure records are preserved; v3 completes the join. No native rerun, numerical
gate change, output correction or selective deletion occurred.

## Evidence and limitations

- [Frozen prospective protocol](PROTOCOL.md)
- [Saved-result calculations and exact input identities](comparison-v1/result.json)
- [Frozen numerical endpoint audit](terminal-audit-v1/result.json)
- [Complete runtime custody join](terminal-join-v1/result.json)
- [Preparation review and preserved test failures](LOCAL_PREPARATION_REVIEW.md)
- [Reproduction and archive boundaries](REPRODUCIBILITY.md)

These are simulator results on a previously exposed 105-row development frame.
There is no independent chemistry/system holdout, full-recurrence replay,
compiled division/sqrt accuracy certification, dynamic ELF-address replay or
physical WSE result. The ABI32 extension was reviewed by its author; the
independent mathematical reference is not an independent external reviewer.
The accepted 3000-row result and stronger accurate two-H controls are unchanged;
no custom full-size speedup follows from this experiment.

## Research decision

Close the frame-zero ordinary qualification. Do not repeat it or tune tolerances,
check periods or source parameters to recover a favorable selective result.
The numerical contract works, but a publishable acceleration contribution has
not been demonstrated. Share this record with these caveats, not as a paper-ready
speedup claim.

A further precision-policy study must include ordinary, selective and strongest
accurate controls, and ask a falsifiable reliability or cross-input question.
All existing CHO frames are development data. Any new native stage needs a fresh
prospective protocol, source/input/auditor qualification and complete resource,
runtime and evidence bounds fitting before 30 September 05:00 UTC. This result
does not itself admit another launch or extend the research window.
