# QEq research-window outcome — 23 September 2026

Scientific outcome recorded before the 22:00 Istanbul deadline. Operational
deadline closure is recorded separately below when it occurs. All earlier
sources, failures and user artifacts are preserved.

## Bottom line

We did not obtain a publication-ready result in this window. There is real
implementation and validation progress, but no demonstrated new large-system
end-to-end speedup or sufficiently established systems contribution.

| Finding | What the evidence supports | What remains unproved |
|---|---|---|
| Corrected complete CHO105 solves | Projected 3,267,182 versus centered auxiliary 4,963,799 resident cycles; both pass independent endpoint gates | This reproduces a prior single-development-case advantage. It is not a new algorithm, hardware result or general formulation ranking. |
| Descriptor packing, all 14 fixed cases | Processing alone is 1.77–3.87 times faster; full measured segment sums increase 10.76–31.87%; exact words and clocks pass | No network, complete operator or solver speedup. This checked implementation is rejected for speed-first promotion. |
| Static halo plan for all 20 water3000 frames | Exact coverage, coefficients, addresses and descriptor programs independently checked; geometric one-RHS traffic is 60.656% below full distribution | The union uses the whole known 9.5fs development window. No online prediction, amortized timing or newly linked full-operator fit is shown. |
| Chunk64 arithmetic alternative | Source, oracle and mock-driver tests pass; independent review found no concrete arithmetic/DSR blocker | Uncompiled and unrun natively. A natural CSL/SDK-style arithmetic baseline still needs qualification. |

## The practical research decision

Stop promoting isolated copy or communication-volume improvements as the main
result. The next substantial milestone is a complete 3,000-row operator
comparison, followed by an independently accepted complete solve. Compare a
corrected dense distribution against an integrated one-RHS sparse halo on the
same ownership, matrix, vectors, arithmetic and safety contract.

Before timing, require actual linked code, CSR, metadata and live buffers to fit
on every compute PE. Charge immutable-topology setup explicitly and retain
changing-vector, epoch, buffer-retirement and numerical acceptance checks. A
setup-plus-two-changing-vector test is the first bounded integration falsifier;
two calls are not a forecast of production amortization. The current scalar
helper is a correctness reference, not a demonstrated best SDK baseline.

Reordering, inspector/executor reuse, vector copying and established projected
CG formulas are prior techniques. A potential paper would need a demonstrated
joint capacity/performance decision or another concrete contribution, competent
comparators, accepted-solve costs and genuinely new structures beyond the used
development systems. The existing evidence does not yet meet that standard.

## Evidence locations

Paths are relative to this research directory.

- `row_owned_1d_baseline_v1/cho105_full_v1/rx_ut4_formulation_comparison_v1/OUTCOME.md`
- `row_owned_1d_baseline_v1/packing_tax_falsifier_v1/scalar_dsd_comparison_v1/OUTCOME_1835UTC.md`
- `row_owned_1d_baseline_v1/packing_tax_falsifier_v1/independent_clock_audit_v1/result-v1.json`
- `row_owned_1d_baseline_v1/temporal_union_halo_v1/OUTCOME.md`
- `row_owned_1d_baseline_v1/row_product_chunk_probe_v1/SOURCE_FREEZE.json` and `READINESS_V2.md`
- `row_owned_1d_baseline_v1/row_product_chunk_probe_v1/BASELINE_COMPETITIVENESS.md`
- `row_owned_1d_baseline_v1/VALIDATION_LIFECYCLE_REVIEW_1853UTC.md`
- `REDTEAM_1845UTC.md` for primary-source overlap and the next integration test.

## Operational state before the deadline

The last simulator operation completed normally; all 427 returned files were
verified, acknowledged, and the shutdown timer cancelled. Its receipt is
`35bbf877747c618c2603e74f8f874e3794d954846770bbf190a31340d28f0c47`.

At approximately 18:55 UTC, the final read-only observation reached the expected
VM boot `41b13af5-1e8d-451a-95b9-897015cb561b`. The worker was no longer live,
all guarded jobs were received, the guard was idle, and shutdown was unarmed
with a null deadline. Observation:
`row_owned_1d_baseline_v1/packing_tax_dsd_runtime_control_v1/progress-v4`,
stdout SHA-256 `0368fd8b8116d3d573ff24740a8545e773981a33091c2ddea5c3c8c0d6f08a10`.

No automatic VM stop was scheduled for 22:00. The VM was deliberately left on.
The research heartbeat is to be paused at the authorized deadline; no further
scientific operation is admitted after that deadline under this window.

## Deadline closure

At 19:00 UTC / 22:00 Istanbul the authorized research window ended. The app
confirmed `qeq-bounded-experiment-continuation` is PAUSED at approximately
19:00:29 UTC. No new scientific operation was launched after the deadline.
All subagent work is complete. The VM was not shut down; there is no experiment
left running from this window. Future research requires a new continuation from
the user rather than treating this expired window as open-ended authority.
