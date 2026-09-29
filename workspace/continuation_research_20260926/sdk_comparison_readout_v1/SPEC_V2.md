# Descriptive SDK comparison, version 2

This version preserves `compare.py`, its tests and `SPEC.md` unchanged. The first version required all secondary screens to pass before producing an artifact. That would omit a legitimate speed/accuracy tradeoff when the SDK satisfies its primary gamma117 gate but fails the separate product-quality screen.

`compare_diagnostic_v2.py` therefore requires the same actual final native SDK release, primary gamma117 pass, receipt/ACK, raw clocks, exact inputs and authenticated unchanged secondary screen. Missing or invalid native evidence still produces no output. No gate, input, threshold, controller or harness is changed.

## Secondary non-passes remain visible

The reader retains the frozen screen's exact decision labels: PASS, FAIL unsafe-endpoint risk, or one of its INDETERMINATE outcomes. It does not rename an INDETERMINATE result as a definitive failure. For comparison qualification, every non-PASS means `all_cases_pass_screen=false`.

The reader independently recomputes the frozen classifier's branch order, endpoint/proxy flags and margins from the report metrics. It rejects inconsistent decisions, inconsistent all-cases flags, altered thresholds, mismatched receipt/capture/input/product identities and changed report producers. Fixed-checkpoint metrics must also agree across all three arms. This consistency check does not replace the numerical screen's original FP64 computation; the screen remains an explicitly authenticated dependency.

If any arm does not pass the secondary screen, the output retains its integer cycles and observed ratios, with:

- `quality_comparable_under_secondary_screen=false` at comparison level.
- `quality_qualified_ratio=false` on each affected pairwise ratio.
- `accepted_solve_speedup=false` in every case, including all-PASS cases.
- The exact per-checkpoint quality decisions and measurements beside the timing data.

The wording is: **descriptive raw-cycle ratio only; the secondary product-quality screen did not pass**. A fast but insufficiently accurate operator remains relevant experimental evidence. It is not an accepted-QEq-solve speedup.

## Timing and interpretation

All timing definitions and confounds from `SPEC.md` remain in force: common-root BOOT-before-broadcast to second-DONE-before-broadcast is primary; complete post-SETUP and post-first-H-entry intervals are secondary. SDK's first history copy remains included. Host costs, the initial BOOT reduction and final delivery/history tail remain excluded.

Ratios compare whole instrumented implementations with different partitioning and arithmetic. They do not isolate partition, communication, arithmetic or hardware effects; establish optimal SDK tuning; prove general repeated-call correctness; or qualify a full solver. Nearby q55/q48 products still cannot establish numeric epoch identity under gamma117.

Use the same arguments as v1, but invoke `compare_diagnostic_v2.py` and select a fresh output path. Tests create no actual SDK release, receipt or ACK. Synthetic failed-screen cases remain in memory; existing accepted dense/sparse evidence is read only.
