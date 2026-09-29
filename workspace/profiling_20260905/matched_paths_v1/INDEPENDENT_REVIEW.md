# Independent review: matched optimized control/exact paths

Reviewed 2026-09-05. Evidence: `evidence-v1`; frozen package: `package-v1`;
saved analysis: `analysis-v1/analysis.json`. This review used read-only local
checks and wrote only this note. It made no VM connection or experimental run.

## Gate decision: validated comparison; SDK control wins

Both paths use the same qualified `allbuffers` binary and unchanged PCG
settings. The **legacy Gate-C M3 exact path takes 41,151 more full-solver
cycles**, or **5.264181% more than the SDK-AllReduce control**.

| Path | First full-solver cycles | Repeat cycles | Sum of 43 gather envelopes |
| --- | ---: | ---: | ---: |
| Optimized SDK control | 781,717 | 781,717 | 255,119 |
| Optimized legacy M3 exact | 822,868 | 822,868 | 295,797 |

The percentage uses control as denominator:
`100 * (822,868 - 781,717) / 781,717 = 5.264181282996276`.
The exact/control cycle ratio is `1.0526418128299628`. The analyzer's
negative cycle-reduction value and speedup below one have the correct signs.

This result concerns the `solve_exact` entrypoint in the frozen
`pe_m3_pcg_full_solve_allbuffers.csl`, derived from the legacy Gate-C M3 full
solver. **Later co-packed exact variants were not measured in this campaign.**

## Independent checks completed

- Reran the complete analyzer locally. Its returned result matches the saved
  analysis exactly, including all original scientific, pair, repetition,
  source, build, SDK, input, command, and completion gates.
- Independently compared dtype, shape, and raw bytes for all 14 scientific
  fields across all four captures: `x`, `residual`, `z`, `p`, `ap`,
  `fresh_residual`, `q`, `diagnostics`, `metrics`, `stats`, `status_words`,
  `p_trace`, `ap_trace`, and `active_trace`. All are bitwise identical.
  The original strict signed-zero comparison policy remains active.
- Verified the distinct expected audit vectors: control
  `[0,43,43,0,0]`; exact `[1,43,0,43,0]`. These audit differences are
  intentional and are excluded from cross-path scientific parity.
- Independently decoded the three-word 48-bit timestamps with scalar integer
  arithmetic and the frozen `20 - x - y` reference correction. The resulting
  `max(end) - min(start)` values reproduce all four whole-solver totals.
- After subtracting one common whole-start origin per capture, every PE's
  whole start/end and all 43 gather start/end records match its same-path
  repeat exactly. The checks cover inter-PE skew and timing distribution,
  beyond matching aggregate cycle counts.
- Independently recomputed every gather envelope. All 43 control envelopes
  are 5,933 cycles; all 43 exact envelopes are 6,879 cycles. Exact adds
  946 cycles per recorded envelope, giving a summed difference of 40,678.
- Confirmed the qualified shared post-load build hash, reconstructed pre-load
  hash, source hashes, frozen parent evidence, and all 282 package files.
  The four command/log records show the intended control/exact/exact/control
  sequence, successful exits, and no automatic retry. Preflight records no
  compilation and a null physical endpoint. Completion records all four
  captures; no root or capture failure file exists.

## Interpretation limits

The 43 gather intervals begin after vector preparation and include scheduling
and waiting. They exclude other solver communication. Their summed
cross-PE envelopes are partial diagnostics, not an additive causal
decomposition of the full solver. In particular, the 473-cycle difference
between the whole-solver delta and summed-gather delta should not be assigned
to a specific remaining phase from these data alone.

The local buffer-fill optimization remains a measured engineering improvement.
After applying it fairly to both paths, this older exact communication path
still loses to the optimized SDK control on CHO105 frame zero, 15-by-7 PEs,
in the Fabric Simulator. The comparison does not establish physical hardware
performance, larger-system scaling, or algorithmic novelty. Two deterministic
repeats per path support repeatability for this fixed case.

## Provenance anchors

- Complete retrieved archive SHA-256:
  `2cf86a9774f3d62d484be1d81b155a1e9eec6a165fe4474c91b0de40c81f46f5`.
- Saved analysis SHA-256:
  `3452c01c181a3424ac5f2eb2b073cd0efbe2c9c6c79ae11c90551e2cde902f82`.
- Frozen matched package manifest SHA-256:
  `6d58216f8d7a7dab458471b58d2a13328d840591781c4d8f1f9c6460da763b1f`.
- Shared optimized post-load build SHA-256:
  `ce5d89b374892576240c690090bd5a2746e2c3ec8751f689e4216ad66f5b94fe`.
- Scientific source: `package-v1/repo/experiments/006_cho105_sparse_wse/pe_m3_pcg_full_solve_allbuffers.csl`.
- Scientific gates: the packaged `run_m3_pcg_full_solve.py` functions
  `validate_single_capture`, `validate_control_and_exact`, and `_replication_gate`.
- Reviewable aggregate: `analyze_matched_paths.py`, `analysis-v1/analysis.json`,
  and `analysis-v1/gather_events.csv`.
