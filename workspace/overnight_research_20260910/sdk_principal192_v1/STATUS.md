# First native SDK-derived 192-row qualification: runtime timeout

One operation launched2026-09-09 23:00:36UTC. Compile exit0 in7.427474s.
The480s runtime watchdog terminated its own process group, with a490.003949s
receipt including termination. No full simulator trace was created; no trace
threshold, monitor or termination error was reported. Sim.log reached
3,594,426cycles and ended on the requestedSIGTERM.

All nine matrix fields, y sentinel and first s vector were independently
verified from11 raw captures containing32,320 staging words. The last host
stage is the first output D2H begin, after f_spmv was queued. No numerical
output or completed repeated-call result exists. The independent partial
audit is review/actual-partial-audit-v1/result.json.

This local adaptation of the pinned SDK source has not completed native
SpMV qualification. Input movement completed; the remaining failure is in
kernel progress or command completion under this run. A timeout alone does
not establish deadlock or slow numerical performance. Source risks and their
limits are documented in review/SOURCE_PROGRESS_REVIEW.md and PORT_RISK_MAP.md.
The next operation is a fresh bounded observer-only diagnostic, not a retry
or an alteration of these preserved files.
