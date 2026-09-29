# Current evidence-backed findings — 2026-09-29

This is a navigation summary, not a replacement auditor or new scientific run.
Paths below are relative to `workspace/` in the archives.

## Accepted complete 3000-row cold solve

Frozen ABI27 dense vector exchange; original frame997 water3000; sparse CSR
matrix with 3000 rows and 1,259,670 nonzeros; 40x25 compute PEs, three rows/PE.
One simulator session, cold start, method input only, no uploaded reference
solution. Terminal reason1; 52 updates, five true-residual checks, 57 H
products, four internal residual-replacement restarts, 622 pilot SUMs.

| Independent gate | Observed | Limit |
|---|---:|---:|
| Projected relative residual against original H32 | 3.675046815132618e-7 | 1e-6 |
| Maximum charge error against preserved FP64 reference | 3.9601988532922405e-7 | 1e-6 |
| Scaled neutrality | 5.884727708241788e-10 | 2^-24 |

All pass. Online eta is 3.934254095838696e-7, below 5e-7. First Hp and final
Hq replay exactly from their captured operands. The complete trajectory is not
independently replayed; all retained readback/arithmetic caveats still apply.

The measured common-root bracket is 26,029,679 simulator cycles, from 3783 to
26033462. It includes cold setup and solver work, but excludes initial BOOT
reduction and terminal broadcast tail. Not host-to-return latency. The separate
post-setup bracket is 25,938,439 cycles with different endpoints. Orchestration
was 54,461.874154358986 seconds (~15h07m42s), not device performance.

Evidence: `continuation_research_20260928/dense_longrun_1700_v1/terminal_audit_v1/`.
The exact job's `retrieval-v1/retrieved/` tree contains 2108 receipt-listed files.
Receipt SHA256: `43116ec3763dd873d7936612f9e26c0985befdfe1136a49c79d1121c2ae12459`.
The scoped release status is
`PASS_INDEPENDENT_3000_ROW_COLD_SOLVE_ENDPOINT_WITH_CUSTODY`.
Raw auditor pending-custody flags were retained, not overwritten; a separate
outer join closes that scope. There is only one accepted full-size native run.

## Strongest accurate 3000-row operator control

| Two supplied H products, declared common-root bracket | Cycles |
|---|---:|
| SDK-derived parallel-Neumaier | 715586 |
| Custom geometric dense exchange, serial Neumaier | 792997 |
| Custom geometric sparse exchange, serial Neumaier | 887739 |

SDK uses 9.7618% fewer cycles than dense in this workload. These are supplied
q55/q48 vectors, NOT cold starts or SDK iteration counts. Do not multiply by
57/2 to invent a full solve. Matrix order/association/instrumentation differences
prevent attribution to one isolated mechanism. Ordinary SDK's 509463-cycle
case is quality-INDETERMINATE under the secondary screen, not a qualified
accurate full-solve control or proof of numerical failure.

Evidence: `continuation_research_20260926/sdk_compensated_comparison_v1/comparison-v1.json`.
Both later full resident SDK integrations failed compilation and retained zero
ELFs. These particular failures do not prove a fundamental SDK limitation.
See the 29 September `CONTROL_COMPARISON_FEASIBILITY_V1.md` for exact limits.

## Replicated CHO105 selective-accumulation result

Both policies keep FP32 arithmetic/storage. Ordinary Hp plus compensated Hq is
selective accumulation accuracy, not a half/single/double implementation.

| Implementation | Root cycles | Updates / H |
|---|---:|---:|
| Best preserved accurate ABI29 | 3708288 | 48 / 51 |
| Matched accurate ABI30, both runs | 3714513 | 48 / 51 |
| Selective ABI30, both runs | 3492173 | 51 / 55 |

All four ABI30 runs independently accepted and reproduced their respective
readbacks/cycles. Saving: 5.827891% versus best ABI29, 5.985711% versus matched
ABI30. ABI29 has one preserved run. Limited repeatability on one 105-row frame
is not a variance estimate, 3000-row selective result or generality claim.

Evidence: `continuation_research_20260928/selective_accumulation_review_v1/POLICY1_REPLICATION_CUSTODY_AND_FINAL_COMPARISON_V1.md`.

## Other useful/negative results not to omit

- Earlier exact-routing work reduced modeled traffic yet lost in simulator
  cycles; granularity, synchronization and task/code overhead matter. Early
  history is in `CEREBRAS_CHEMISTRY_RESEARCH_HISTORY.md` and `wafer-qeq/`.
- Temporal history: previous, linear, quadratic and cubic q predictors were
  screened with candidate-owned history. Cubic reduced evaluation H from 745
  to 566 versus linear across 16 frames (24.03%); with bootstrap, 948 to 760
  (19.83%). These are host logical H counts, not device timing. The first cubic
  evaluation needed 35H, failing the fixed <=12H native-feasibility gate.
  See `continuation_research_20260928/research_redteam_v1/SCREEN_RESULT.md` and
  prior `continuation_research_20260911/` history methods.
- Preconditioner, spectral, block and FSAI screens, including costs and
  rejections, are retained in the 23/26/28 September directories. Read them
  before proposing the same mechanisms again.
- A sufficient arithmetic range certificate failed on 22 of 52 search vectors
  in the retained host trajectory. That rejects the proposed certificate use,
  not necessarily the arithmetic itself. Guard removal was not authorized by
  passing two supplied charge vectors.
- Geometry-only SDK capacity changes did not establish fit. Code, task table,
  buffers, dynamic state and alignment cannot be replaced by matrix bytes alone.
- Older abstract scheduling/theorem/compiler claims in `wafer-qeq/docs/paper/`
  are separate from the September accepted numerical solve. Do not infer that
  a full solver validates all proposed scheduler claims or generic backends.

## Present conclusion

One accepted complete large simulator solve, a replicated modest small-case
optimization, and many informative negative/feasibility results exist.
No custom full-size speedup, physical-WSE result, broad chemical generality,
new numerical theorem or publication-ready contribution has been established.
The complete-control comparison and a generalizable mechanism remain open.
