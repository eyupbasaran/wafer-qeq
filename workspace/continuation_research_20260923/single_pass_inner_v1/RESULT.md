# One-pass inner projections: frame997 CPU result

The fixed candidate passed the independent endpoint, event-ledger and
vector/scalar recurrence audit. It uses the same 55 updates, six paid Kahan
checkpoints and five restarts as the preserved cold-start control, with
110 fewer literal FP32 scalar reductions.

| Quantity | Original two-pass inner projections | One-pass candidate |
|---|---:|---:|
| Krylov products | 55 | 55 |
| Checkpoint products | 6 | 6 |
| Total H products | 61 | 61 |
| Literal scalar reductions | 596 | 486 |
| Updates | 55 | 55 |
| Restarts | 5 | 5 |

The reduction count falls by 18.4564%. Only the search-direction and recursive
residual mean-removal pass counts changed, from two to one. Initial and
checkpoint two-pass projections, curvature checks, matrix products, checkpoint
schedule, stopping thresholds and zero initial charge remained unchanged.

Independent represented-H32 endpoint metrics, evaluated in FP64 after undoing
the seed-0 permutation:

- Projected relative residual: 3.1612108744380543e-7, limit1e-6.
- Maximum charge error: 2.768105957784428e-7, limit1e-6.
- Scaled neutrality: 4.261354493215963e-10, limit2^-24.
- Absolute charge sum: -6.258487701416016e-7. The separately retained old
  absolute1e-10 neutrality diagnostic fails; it was not the acceptance gate
  for either arm and has not been substituted or relaxed in this experiment.

The source case ran once, reference-free, in a bounded local process. The
independent audit replayed the saved vector/scalar recurrence, including the
changed projections, checkpoint decisions, restarts and per-purpose counts.
It used saved Hp/Hq products rather than independently recomputing each one;
it does not claim complete floating-operation replay. Final accuracy was
independently checked against the preserved KKT reference and represented H32.

## Interpretation

This is a real reduction in solver operation count on one existing frame.
It is a standard numerical-policy simplification, not a new algorithm or a
publication-ready finding by itself. No matrix-product saving, measured
elapsed-time saving, native AllReduce count, hardware speedup or native
convergence claim follows. This host solver uses SciPy FP32 CSR for Krylov
products and canonical-row FP32 Kahan for checkpoints, not the running
distributed Neumaier implementation. Native reduction associations differ.

Four additional temporal frames (998,1004,1010,1016) are selected prospectively
for paired cold-start tests. Existing warm-start controls are unsuitable
denominators; both original and candidate must run once per selected frame.
These are correlated frames from one trajectory, not four independent workloads.
No extension source cases have run at this writing.

## Evidence

- PlanSHA: `5ceda552b77c96167a8f37d5b05f037df4ae8fba90bf9b3ee8de4b1696539039`.
- CandidatecoreSHA: `eb91cc621b2a1ffe6a8cc852bf4cc85ea425480ed5b8cc0f22976cc24ab4feba`.
- SavedvectorsSHA: `beb78be1c41f4f88941c286e18bf8a134f15644967b6a44dfef1d2c5065e3a59`.
- `case-capture-v1/result.json`: exit0, known terminated,0.9345 host seconds.
- `audit-result-v1.json`: PASS_SINGLE_PASS_ENDPOINT_LEDGER_AND_VECTOR_REPLAY.
- `audit-capture-v1/result.json`: exit0, known terminated,0.5725 host seconds.
- Nine source tests and seven independent-auditor tests passed.

Host durations describe experiment turnaround, not accelerator performance.
All original sources, results, reports and presentation versions are preserved.
