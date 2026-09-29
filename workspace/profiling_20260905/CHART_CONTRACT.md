# Diagnostic chart contract

- Question: Which measured phases occupy the existing CHO105 control solver, and how much does recording the profile perturb total duration?
- Scope: frame 0, 105 PEs, 15 by 7 mapping, simulator, identical scientific inputs and stopping rules. Six validated captures; original/off/on each repeated twice.
- Surface: standalone scientific Matplotlib PNG and SVG stored beside the reproducible analysis. No presentation file is modified.
- Composition: ranked horizontal bars, all 15 exclusive categories grouped into six explicitly defined families. Values are percentages of summed instrumented PE-local duration, not percentages of the original uninstrumented envelope. Axis starts at zero.
- Overhead: exact original/off/on cycle values in the report table; two repeats are deterministic checks, not confidence intervals.
- Spatial diagnostic: 7 by 15 heatmap of per-PE collective interval fraction, with coordinates. This is launch-to-callback/completion time and includes waiting/scheduling; it is not pure network time.
- Palette: single blue root with neutral text/grid; sequential blue heatmap. Direct labels provide the numeric comparison without relying on color.
- Outputs: `phase_profile.png`, `phase_profile.svg`, and `chart_data.json` in an exclusive new figures directory.
- QA: validate the source analysis status; ensure the six groups partition all categories and sum to 100%; inspect the exported PNG for readable labels and caveats.
- Interpretation is deferred until validated evidence arrives. High overhead will be prominently disclosed and will limit inference about original phase shares.
