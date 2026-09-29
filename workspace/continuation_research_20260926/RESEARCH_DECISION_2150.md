# Research decision, 26 September 2026, 21:50 Istanbul

## Assessment

The comparison now includes a functioning SDK-based implementation. We have
better evidence than at the start of the window, but no demonstrated
publication-quality end-to-end improvement. The strongest immediate question is:

> Which implementation minimizes the cycles to an independently accepted QEq
> solution under the same memory, input and accuracy constraints?

This is a testable research question, not yet a novel contribution. Novelty would
require a demonstrated mechanism and a result that survives strong baselines
and additional representative inputs.

## What the current measurements establish

The three arms consumed the same two supplied checkpoint vectors. These are
operator measurements, not complete solves or repeated trials.

| Implementation | Common-root cycles, setup plus two H calls | Secondary projected-product error, q55/q48 | Maximum compute-PE static footprint |
| --- | ---: | ---: | ---: |
| Dense distribution, serial Neumaier | 792,997 | 1.871e-7 / 1.896e-7 | 34,080 B |
| Sparse halo, serial Neumaier | 887,739 | 1.871e-7 / 1.896e-7 | 34,944 B |
| SDK-based ordinary FP32 | 509,463 | 7.097e-7 / 7.024e-7 | 45,488 B |

The SDK arm uses 35.75% fewer cycles than dense distribution. Its two secondary
quality classifications are indeterminate against the fixed 5e-7 error budget.
The native product audit passed; this is neither a demonstrated solver failure
nor an accepted-solve speedup. Different partitioning, arithmetic and history
instrumentation prevent attribution to a single cause. Static footprints exclude
helper PEs and do not establish dynamic stack peaks or minimal vendor footprints.

Sparse halo is 11.95% slower than dense distribution for this pair. Reduced data
movement has not produced a timing advantage here. Do not continue optimizing
this configuration on the assumption that communication volume predicts speed.

The current full 3,000-row resident dense solver compiled successfully. All
1,000 compute PEs passed the CSR/static-memory replay; maximum section/PT_LOAD
endpoint is 46,000 B. It has not executed. Related full-source variants already
compiled previously, so this is integration progress, not a new memory-capacity
record.

## Strong baseline that must remain in the comparison

Our earlier SDK-derived parallel-Neumaier implementation already passed the
q55 secondary accuracy screen. Its matched one-call measurement was 345,282
cycles versus 242,147 for ordinary FP32. That earlier boundary differs from
today's setup-plus-two-call boundary. Doubling it would not create a matched
comparison. It nevertheless rules out claiming that only the new custom kernel
can achieve the required product accuracy.

## Next experiment priority

1. Put the existing accurate SDK-derived arithmetic into the same two-input
   harness, with matched timing boundaries, status handling and instrumentation.
   Keep the current acceptance thresholds. Check memory before native execution.
2. Qualify and run the compiled resident solver through its actual cold-start
   endpoint. Compare against an equivalently accepted accurate baseline before
   making a performance claim. Simulator wall time may be hours; the retained
   host ledger is not evidence of native convergence.
3. If a real advantage survives, test held-out frames and a second relevant
   system/size, then isolate mapping, summation and validation overhead by
   changing one factor at a time.

A matched accurate SDK arm that equals or outperforms the custom arm removes
the current custom-operator speed claim. A full solve that fails the unchanged
residual/charge tests removes that candidate from the accepted-time comparison.
An advantage limited to two supplied checkpoints remains a narrow observation.
These outcomes should change the plan rather than trigger threshold relaxation.

For the eventual solver comparison, include ordinary Hp with compensated Hq
alongside all-compensated arithmetic. The already-retained geometric host model
returned accepted endpoints for both policies in 52 updates and 57 H calls.
This supports testing the policy; it is not a new run, a native equivalence
proof, or a measured speedup. Selective accuracy itself has substantial prior
art, as noted in `PRIMARY_PRIOR_ART_2150.md`.

## Guard-removal branch: all-H proposal rejected by retained trajectory

The new exact-rational certificate proves a sufficient domain for separate
FP32 Neumaier operations: zero or 2^-28 <= |x| <= 2^32. Both supplied checkpoint
vectors pass. However, inspecting the retained host all-Neumaier cold trajectory
finds 900 input components below the lower bound across 22 of 52 search-direction
vectors. The smallest magnitude is approximately 1.3867e-11. All five retained
checkpoint charge vectors pass. This rejects using the current certificate for
every H call. It does not demonstrate actual arithmetic underflow: the sufficient
domain is conservative. Compiler contraction/reassociation and dynamic-fault
semantics remain separate issues. No host solver or SpMV was replayed.

Removing expensive checks could improve our implementation. A speedup against
our own heavily checked version would mainly establish validation overhead;
it would not establish superiority over a strong accurate SDK baseline. No
candidate changes or native guard-removal experiment were made today.

## Evidence

Paths are relative to this directory. Original evidence remains unchanged.

- `sdk_comparison_readout_v1/comparison-v3.json`
- `sdk_bridge_native_audit_v1/release-v2.json`
- `qeq_operator_quality_v1/sdk-v1.json`
- `prevalidated_executor_v1/native_audit/MEM_AND_CODE_REVIEW.md`
- `resident_compile_static_audit_v1/result-v1/result.json`
- `arithmetic_range_feasibility_v1/RESULT.md`
- `arithmetic_range_feasibility_v1/trajectory-domain-v1.json`
- `operator_source_v1/geometric_cold_screen_v2/selective-audit-v1.json`
- `operator_source_v1/geometric_cold_screen_v2/all-neumaier-audit-v1.json`
- Earlier baseline: `../continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/paired-comparison-v1.json`

The authorized window ends at 22:00 Istanbul. These priorities describe future
work; they do not authorize a new experiment window or an overnight run.
