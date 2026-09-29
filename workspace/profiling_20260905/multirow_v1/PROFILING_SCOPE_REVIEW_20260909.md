# Profiling scope and the advisers' questions

Final update: both campaigns are now complete. Macro profiling passed all
gates. The matched SpMV campaign passed science and exact-repeat checks but
failed the differential-overhead gate (2.465433 percentage points versus two).
Its instrumented local SpMV shares are 10.3315% for R1 and 28.7781% for R3.
These remain diagnostic observations; fully qualified matched SpMV attribution
is still open. No new campaign or 48-hour research effort was started. The
following table preserves the earlier pre-result scope review.

Status at 11:15 UTC on 9 September 2026. Macro profiling is complete; the final
matched local-SpMV campaign is running. This note separates the current
profiling deliverable from the later research effort.

| Adviser question | Evidence available | Remaining limitation |
| --- | --- | --- |
| Where does the full PCG solve spend time? | Validated six-stage macro partition for R1 and R3, including all updates, refreshes and final charge checks. | Stages include work, waiting, checks and trace recording. |
| Is almost everything local SpMV? | Accepted R3-only loop pilot: 28.78% of instrumented local time. Matched R1/R3 measurement is currently running. | No final R1 share or matched loop comparison is claimed yet. |
| Does gathering less expensively improve the whole solve? | R3 P-gathers are 43.03% shorter, while the new OFF whole solve is 18.736% longer than R1. | This comparison changes ownership, PE count and collective geometry together. |
| Can a PE own several rows/atoms? | Three consecutive rows on each of 35 PEs have passed the same solver/chemistry checks as the one-row control. | One three-row layout does not establish optimal partitioning or scale. |
| What does partitioning/reordering change? | Host identity/RCM audit records remote-vector demand, neighbor owners and load. Identity R3 leaves 95.55% of numerical off-diagonal entries remote. | No reordered device implementation, sparse halo or overlap speedup has been measured. |
| What does the SDK implement? | Source comparison and a fair SpMV ownership/redistribution contract exist; adapted hypersparse source compiled. | There is no validated SDK runtime/performance baseline yet. |
| Does this generalize beyond the small chemistry system? | No new evidence in this profiling campaign. | Larger genuine systems and physical hardware remain unmeasured. |

## Completion criterion

A passing final matched local-SpMV comparison completes the basic
whole-solver/stage/local-loop profiling readout. This wording does not claim
that every scalar operation, vector update or network wait is separately
timed. A failed overhead or validation gate remains diagnostic-limited. The
scope will not be enlarged or its gates relaxed to obtain a positive result.

Pure network timing and causal critical-path analysis are deeper diagnostics.
They should be requested when they change an implementation decision. External
baselines, larger datasets, partition/halo implementations and their measured
speedups belong to the later research phase. The 48-hour effort has not started.

The current numerical path deliberately retains trace recording and numerical
guards. For example, the P-update stage records p and Ap, prepares local dot
products and error flags, performs scalar AllReduces, updates x/r and evaluates
the residual. Its remainder after the vector gather must not be labeled pure
SpMV, and its remainder after local SpMV must not be labeled communication.

## Sources

- raw_timeline_v1/README.md and analysis-v1/analysis.json.
- spmv_profile_v1/INDEPENDENT_RESULT_REVIEW.md.
- spmv_profile_v2/PLAN.md and current deploy-v1.json.
- solve_v1/INDEPENDENT_RESULT_REVIEW.md.
- ../partition-audit-v1/audit-v1.md.
- ../sdk_spmv_baseline_v1/CONTRACT.md and
  stage_c_v2/compiler_diagnostic_v1/analysis.json in that baseline directory.
- device_v1/package-v1/repo/experiments/006_cho105_sparse_wse/pe_multirow_control.csl,
  particularly fused_spmv, gather_p, prepare_php_scalars and process_php_scalars.

An independent read-only review confirmed this scope distinction. No report or
presentation has been modified, and no new research campaign is initiated by
this note.
