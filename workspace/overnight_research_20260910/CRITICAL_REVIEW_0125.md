# Critical review at the full-source execution gate

As of 2026-09-10 01:25 Europe/Istanbul. This is an internal research decision
record, not a paper result or a replacement for the user's report.

## Assessment: share with caveats

The tiny and64PE transport/arithmetic correctness results are reproducible
engineering evidence. Their raw data and independent checks support the
stated scope. They do not yet answer whether the method improves QEq or
whether the research contribution is publishable. Fullwater execution is
pending; there is no comparative device-cycle result from this overnight work.

## Main risks and decisions

1. **A weak baseline could create a misleading result.** Native SDK2D matrix
   decomposition has different communication requirements from complete-row
   ownership. Qualify that control on the exact same matrix and vectors, with
   native input timing and solver-ready redistribution reported separately.
   A seven-point stencil or a host-pregathered product cannot replace it.
2. **The custom diagnostic performs extra work.** It computes both split and
   original-CSR products. This is useful for correctness, but a production
   comparison must remove or match the extra traversal. Twenty global phase
   barriers and fine-grained message overhead are plausible disadvantages.
   Their cost must be measured; packet-count reduction is not a cycle result.
3. **Standard methods may explain iteration gains.** The prior candidate
   matrix favored an ordinary strength-greedy block control. Repeat those
   fixed controls on the exact source with real QEq right-hand sides and true
   residuals. A repeated standard-method advantage is useful guidance and
   is not evidence of our novelty.
4. **Single-frame feasibility is insufficient for generalization.** The
   fullwater fixture is one qualified source frame. It establishes neither
   trajectory accuracy nor robustness over chemically different systems.
5. **Simulator feasibility and hardware performance are distinct.** Trace
   suppression removes large output files and reduces orchestration burden.
   It does not establish a physical-chip speedup. Static SRAM section checks
   do not certify dynamic stack safety or a complete solver's memory.

## Next decision points

First finish full-source custom and SDK-derived correctness/resource gates.
Classify failures from preserved receipts before selecting another run.
Then qualify matched production component timing, including layout conversion
where required. Avoid investing the entire night in a custom PCG integration
before knowing whether its communication choice is competitive.

A transport optimization that fails against the competent baseline should
not become the paper's headline. The larger question remains a measured
full-solver tradeoff between data distribution, preconditioner strength,
communication and memory under realistic reuse. Pursuing that question is
conditional on evidence; publication quality is not established tonight.

## Evidence used

- concurrent_v1/STATUS.md and independent actual checks.
- generic_spmv_v1/STATUS.md and raw20,032-word audit.
- generic_notrace_v1/review/actual-audit-v1/result.json.
- BASELINE_DECISION.md and sdk_baseline_v1/host/SOURCE_INVENTORY.md.
- water_spmv_v1/review/bundle-evidence-v1 and driver-evidence-v3.
- sdk_baseline_v1/review/bundle-audit-v1, NUMERICAL_BOUND_REVIEW.md and driver-tests-v1.

The validation checklist was applied to metric scope, comparable inputs,
numerical assumptions, independent recomputation and claim boundaries.
There are no quantitative figures to review at this gate. A publication or
speedup claim currently needs revision because the decisive comparisons and
full-solver measurements are missing; the bounded correctness claims above
can be shared with their explicit caveats.
