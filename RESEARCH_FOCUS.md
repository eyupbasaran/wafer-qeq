# Focus: strongest accurate SDK controls

This branch highlights the strongest preserved accurate controls and their
integration/feasibility limits. No new numerical validation is implied.

For the two supplied H products, the SDK-derived parallel-Neumaier control used
715,586 cycles, versus custom dense 792,997 and custom sparse 887,739. The SDK
control is faster. These supplied q55/q48 vectors are not a cold solve or an SDK
iteration-count measurement. Do not multiply the result by 57/2 to fabricate a
matched full-solve timing.

Both later resident full-SDK integration attempts failed compilation and retained
zero ELFs. These particular failures do not prove fundamental SDK inferiority.
The strongest-accurate-control full comparison remains missing.

Start with original paths:

- `continuation_research_20260926/sdk_compensated_comparison_v1/comparison-v1.json`
- `continuation_research_20260928/dense_longrun_1700_v1/terminal_audit_v1/CONTROL_COMPARISON_FEASIBILITY_V1.md`
- `continuation_research_20260928/sdk_geometry_capacity_v1/REPORT.md`

Use the Git path index for deduplicated aliases. Historical negative results,
measurement boundaries and failure evidence remain unchanged.
