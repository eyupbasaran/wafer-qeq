# Stored SpMV work and instrumented local duration

Question: how does the distribution of stored off-diagonal loop work align with
measured local SpMV duration across physical PEs in the matched R1/R3 captures?
The figure is descriptive; no fitted relationship or causal conclusion is added.

## Data and metric definitions

- Source: completed `spmv_profile_v3` primary analysis, passing independent raw
  recheck, and authenticated `captures/3-r1-on` and `captures/2-r3-on` raw/result
  files. Display one of the two exactly repeating ON captures per geometry.
- Grain: one physical PE; 105 R1 points and 35 R3 points. PEs are work-distribution
  observations, not independent timing replicates. All 140 points are retained.
- X: sum of canonical `row_length` entries owned by that PE, per SpMV call.
  Identity ownership gives rows `R*rank ... R*rank+R-1`. Cross-check the sum against
  `status_words[rank,2]`. These are stored off-diagonal ELL slots, including active
  numeric zeros; this is not mathematical nonzero count or communicated volume.
- Source semantics: frozen `pe_multirow_control.csl`, SHA-256
  `f0d11f33759857b43f7ff41e41541f3a245d365a74f7c58ec5e186c08ae325ea`,
  `fused_spmv`, lines 254–271. Its inner loop visits every slot below each owned
  row's `row_length`. Diagonal operations occur separately once per owned row;
  every slot updates both RHS accumulators.
- Y: sum of the 55 measured local SpMV intervals, in thousand cycles. This is
  instrumented ON timing, including local work, call/return and timed helper
  boundaries. Vector gathering is outside this envelope. No timer cost is removed.
- Scope: CHO105 frame zero, 46 PCG updates, 55 SpMV calls, Fabric Simulator.
  R1 and R3 also differ in PE count, mesh and FP32 reduction grouping.

## Validation before plotting

Require exact complete primary/independent schemas, analysis hash agreement,
the frozen package pin, all eight captures and four validated repeat pairs.
Match selected result/raw byte hashes to both receipts before parsing arrays;
load NPZ from those already-authenticated bytes with `allow_pickle=False`.
Check the exact 26-field core ABI, both geometries, immutable-input array hashes,
canonical 105 row IDs/lengths, physical-PE status and stats, 55 interval counts,
and local SpMV sums against the independently recomputed per-PE integers.
Instrumentation-gate failures remain visibly diagnostic-limited.

## Chart and delivery

Family: relationship/scatter, one shared linear scale with both axes starting at
zero. Blue circles identify R1; gold triangles identify R3. Use a compact legend,
quiet grid, white background and DejaVu Sans. Do not jitter, fit a line or add
correlation statistics. Coincident points can overlap; state this visibly and
record duplicate-coordinate counts in JSON.

Export one PNG and one SVG plus `chart_data.json` into an exclusive
`figures-work-*` sibling directory. JSON retains rank, coordinates, R, owned rows,
stored slots, 55-call slot visits, SpMV cycles, local whole cycles, local share,
all source hashes, and per-geometry count/min/mean/max summaries. Preserve input,
package, evidence, analysis and report versions. Reject optimized Python and
existing output paths. Actual rendered-size QA remains required before handoff;
do not render incomplete or synthetic campaign data as a result. No branding is
added to this external academic figure.
