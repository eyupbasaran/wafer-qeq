# Update after the matched-geometry scalar SUM measurement

The qualified40x25 simulator microbenchmark now measures1/2/3-lane SUM body
intervals of4,018/4,020/4,022 cycles. Its READY-to-DONE wrapper intervals are
8,779/8,831/8,878 cycles. Each of the three retained repeats has the same result.
All1,000 PE outputs passed validation; the clocks are root invocation-to-callback
intervals, not an all-PE completion maximum or a statistical uncertainty bound.

Source: `row_owned_1d_baseline_v1/scalar_sum_40x25_runtime_control_v1/finalize-bound-v1/stdout.txt`,
status `PASS_NATIVE_SCALAR_SUM_MICROBENCHMARK`, runtime receipt
`1c2fed0006c14ceac87cecc3302804df38d3312abfd428eebbf072506a9e9e1c`.
The existing historical20-frame phase counts remain unchanged in
`result-v1/result.json`; no trajectory was rerun.

Using those counts gives these **conditional SUM-only credits**:

| Historical comparison | Body-cost substitution | Benchmark-wrapper substitution |
|---|---:|---:|
|Hybrid versus projected linear-q|12,734,010 cycles|27,845,654 cycles|
|Pure auxiliary versus projected linear-q|18,757,600 cycles|41,021,048 cycles|
|Pure auxiliary versus hybrid|6,023,590 cycles|13,175,394 cycles|

These columns are separate scenarios, not lower/upper bounds. The wrapper has
benchmark-specific READY/DONE work; a real solver has its own reductions, guards,
local vector work and setup. Legal packed phases are not automatically identical
to current guarded native scalar calls.

Let Co and Ca denote the still-unmeasured, matched complete-solve costs per
ordinary and accurate H application, and deltaV the difference in omitted work.
Pure auxiliary minus linear-q is

`704*Co + 20*Ca - 18,757,600 + deltaV`

under the body scenario, or the same expression with41,021,048 credited under
the wrapper scenario. Pure auxiliary minus hybrid is

`523*Co + 53*Ca - 6,023,590 + deltaV`

or13,175,394 credited under the wrapper scenario. Auxiliary must recover its
extra724 or576 H applications through these finite reduction savings.

For scale only, if all H applications had one common cost and deltaV were zero,
auxiliary would need that cost below about25,908 (body) or56,659 (wrapper) cycles
to beat linear-q. Against hybrid the corresponding thresholds are10,458 and
22,874 cycles. No actual1D H cost is substituted into the historical20-frame
trajectories here. In particular, the older242,147/345,282-cycle2D operator
pair is not relabelled as a measured1D pair.

The current full3000 source's two observed early H intervals are451,744 cycles,
about89.7% of the503,742/503,612-cycle interlaunch intervals. This is partial,
input-specific progress with validation and gather included; it is not a bound
on historical products or an accepted-solve timing. It nevertheless makes the
H subphase profile the stronger immediate engineering decision. The SUM result
does not support prioritizing a pure-auxiliary rewrite on communication savings
alone. Keep a matched auxiliary comparator, but first establish an accepted solve
and reduce the dominant H path with matched correctness checks.
