# Buffer-fill comparison figure

- Question: What is the whole-solver cycle effect of vectorizing the 210-lane buffers and then the 16-lane buffer?
- Data: six validated fresh-process captures, two per uninstrumented arm; CHO105 frame0, 105 PEs, unchanged science and original controls. Three categories are the complete planned ablation, not an undersampled trend.
- Renderer/surface: standalone scientific Matplotlib PNG/SVG, suitable for engineering notes and later slide reuse. No old presentation is changed.
- Chart: three horizontal bars in intervention order (baseline, vector210, allbuffers), zero-based cycle axis, exact cycle labels. Reference to baseline is explicit; repetitions are equality checks, not statistical confidence intervals.
- Palette: one blue root with neutral baseline, direct labels and order preserve meaning without color.
- Outputs: exclusive figures-v1 directory with solver_cycles.png, solver_cycles.svg and chart_data.json.
- QA: source analysis must be validated, both repeats equal, whole-cycle values positive. Inspect exported PNG before delivery. No result claim is written before evidence exists.
- Required caveat: one small system and one frame in the simulator; ordinary implementation optimization, not an independent chemistry or communication-algorithm novelty claim.
