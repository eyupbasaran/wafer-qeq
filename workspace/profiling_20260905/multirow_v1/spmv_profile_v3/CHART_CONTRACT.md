# Matched local-SpMV figure contract

Surface: standalone PNG/SVG scientific figure for the existing LaTeX workflow.
No existing report or presentation is changed. Plot only a completed primary
analysis whose hash matches a passing independent check.

Question: how much instrumented physical-PE time belongs to the local SpMV
call-site envelope, the recorded P-vector gather, and remaining work in R1/R3?
Takeaway is determined from validated values, not assumed before measurement.

Family: composition, absolute stacked horizontal bars. Two intentionally fixed
configurations and three disjoint same-capture regions; adding configurations
would expand the experiment. Means use 105 or 35 physical PEs respectively.
The axis begins at zero and uses thousand cycles. Segment labels show the
corresponding ratio of summed PE durations, with the denominator stated.

The 55 local SpMV call-site intervals include call/return and timed helper
boundaries. Their recorder stores follow each end timestamp. These intervals
and the 46 P-gather intervals are disjoint. All other
time is obtained by same-PE subtraction and checked nonnegative. Nine X-vector
gathers remain inside "Other work / waiting". No scalar-only/network-only
estimate, cross-PE critical-path reconstruction or cross-profiler stacking.

Palette: two non-neutral roots, blue local SpMV and gold P gather, plus grey
other work. Hatching and direct labels provide non-colour distinctions.
White background, DejaVu Sans, neutral title, readable annotations. Print
instrumentation gate status and ON/OFF overheads prominently, even on failure.

Output: fresh figures-v1, PNG plus SVG and chart_data.json with exact cycle
totals, PE counts, denominator fields and source hashes. Inspect the exported
PNG before handing it off. No OpenAI branding in this external academic figure.
