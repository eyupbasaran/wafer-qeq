# Result review: call-site SpMV v3

Result review: passed, with the documented measurement caveats.

The unchanged packaged primary analyzer ran under Python 3.11 and independently
revalidated all 536 retrieved files, source/build bindings, command census,
scientific outputs, raw U48 timestamps and four normalized repeat pairs.
The separate checker recomputed raw timing integers, positive ordered contained
55-call envelopes, disjoint 46-call P-gathers, per-PE sums, repeat identities and
the fixed rational calibration gates. Its result agrees with the primary.

All five calibration gates pass. The signed timing changes are negative:
-0.862801% R1 and -1.356805% R3. The R3/R1 comparison changes by 0.591663 percentage
points, below two. This supersedes v2 only as the current qualified profile;
the exact failed v2 result remains preserved and diagnostic-limited.

A separate descriptive ELF inspection authenticated all 560 v2/v3 PE images.
OFF text is byte-identical across versions; ON function inventory and text size
differ. It does not establish a causal compiler-pass or cycle-cost explanation.
Negative ON/OFF changes must not be counted as a solver optimization gain.

The report reviewer recomputed chart regions directly from canonical per-PE
records and gather timestamps, rather than trusting only formatted charts:

- R1: 8,392,800 SpMV + 28,501,830 P gather + 49,763,759 Other = 86,658,389 local PE-cycles.
- R3: 9,398,983 SpMV + 5,412,820 P gather + 19,315,915 Other = 34,127,718 local PE-cycles.

The report's fractions, normalized bar widths, mean-duration labels, signed
calibration table and retained v2 failure all match. Macro-profile durations are
kept separate. The primary agent visually inspected the two standalone figures
and the final-context LaTeX figure. No pure-network, chemistry/MD remainder,
critical-path, scale, hardware or publication-novelty claim is supported.
