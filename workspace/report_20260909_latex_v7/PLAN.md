# v7 report plan and completion record

Current status: finalized locally on 9 September 2026; not sent externally.
The root agent incorporated the completed v3 result, compiled twice and rendered
all eight pages. Pages 1, 2, 4, 5, 6 and 7 match earlier visually inspected renders
byte-for-byte; final pages 3 and 8 were separately inspected. Numerical content
review and final layout checks pass. The original source-only preparation plan
below is retained as chronology; its drafting blockers have been resolved.

## Final evidence and preservation

- Macro analysis: `9aeea5630945915a78e0e80361d53bc3bc42b5d4d15abdce240bba6998e9d5fd`.
- V3 analysis: `36f7994db2b9f7d2daf817fc3dbde694d17f9f750ec6c127e42d350409a71b00`.
- V3 independent check: `4aacfe45e550aa4e498a7cbf58ad144a3dc0fae123a4165ddade061fcd0eaefa`.
- V3 compiler inspection: `6acf113cdbfe819b119603d353d5ea3de70a106493818890ef9885b49be8903a`.
- Preserved v6 report source: `a630152f8adc5ba55008687d92037515847831dfe4a84bd7279bb6555bcae1fc`.
- New v3 figure uses a clearly labeled normalized 100% bar for each geometry,
  not the absolute-bar family of the separate standalone analysis figure.
  Mean local durations are printed at right; all parts share one capture.
- Old model/communication figure files remain byte-identical. Changes to existing
  report prose are confined to the profiling subsection; Appendix D is additive.
- No visible drafting placeholder, new solver-speedup claim or mixed-profiler
  decomposition remains. SDK runtime qualification remains explicitly pending.

## Requested shape and preservation

- Audience: technical advisers familiar with Cerebras and linear algebra. Question: what each PE owns, sends, receives and computes, and where the complete measured PCG solve spends time.
- Explicit delivery: preserve the supplied LaTeX/PDF source workflow. No HTML, MCP report, Sites publication, email or additional artifact format is requested.
- Three main-page structure remains defined by the existing page breaks: model; ownership/communication; measured results. Keep title `QEq (Charge equilibration) on Cerebras`, all existing sections, tables, equations, diagrams, source references and removals.
- Never restore the removed subtitle, an all-ones explanation, BiCG material, or other participants' results.
- Selective source copy only: `report.tex`, `figures/communication-paths.tex`, `figures/matrix-pattern.tex`. No PDF, ZIP, rendered images, logs or build outputs copied from v6.
- The only existing prose replaced is the stale profiling subsection. Appendix D is additive. Three main pages are the required rendering target, not yet a verified result.

## Technical-report structure mapping

1. Title: existing title preserved.
2. Technical summary: existing opening paragraph preserved; narrow implementation findings and unfinished external baseline remain explicit.
3. Key findings with evidence: Section 3 and existing cycle chart/table; new macro and diagnostic calibration tables in Appendix D.
4. Scope/data/metric definitions: Sections 1-3, Appendix A and the two distinct timestamp definitions in Appendix D.
5. Methodology: ownership equations, communication paths, PCG/validation Appendix B, and calibration Appendix D.
6. Limitations/robustness: existing limitations plus separate macro-passing and SpMV-v2-failing interpretation gates; numerical correctness kept separate.
7. Recommended next steps: retain the existing three questions.
8. Further questions: existing external-baseline, locality/scale and application-cost questions. v3 placeholder is local workflow state and must be replaced before delivery.

## Evidence read directly

- `../profiling_20260905/multirow_v1/raw_timeline_v1/analysis-v1/analysis.json`: comparison, per-run profile category means, nested per-PE P-gathers and calibrated whole envelopes.
  - SHA-256: `9aeea5630945915a78e0e80361d53bc3bc42b5d4d15abdce240bba6998e9d5fd`.
  - R1 ON means: setup 5017.019047619047, initial 10543, P update 570673, P gather 271446, refresh 69909, direction 169771, final 11930; total 837843.0190476191.
  - R3 ON means: setup 10244.771428571428, initial 13692, P update 713395, P gather 154652, refresh 94381, direction 147237, final 14701; total 993650.7714285714.
  - Remainder arithmetic: 570673-271446=299227; 713395-154652=558743. Differences: gather -116794, remainder +259516, combined P update +142722 mean cycles/PE.
  - ON/OFF: R1 5342/832521=0.6416654955250378%; R3 5161/988499=0.522104726459005%; differential shift 0.14105611616816155 percentage points. All five interpretation gates pass.
- `../profiling_20260905/multirow_v1/spmv_profile_v2/analysis-v1/analysis.json`: separate v2 calibration and descriptive local SpMV shares.
  - SHA-256: `745d5d1dceb51e8aaab2bad2dad5274e950d0536707d2281d453b641b420e57e`.
  - Whole OFF R1/R3 832521/988499; whole ON 837246/1014751.
  - Shares use `percent_of_summed_pe_duration`, not mean of local percentages: R1 10.331465490759172%, R3 28.77809180875819%.
  - Differential slowdown shift 2.465433312347528 percentage points >2: diagnostic-limited. No threshold or numerical acceptance change.
- Adviser intent: QEq-specific comments in the preserved Desktop transcript, especially 11:49-11:59, 12:12 and 12:16-12:20. Other-student and BiCG results are excluded.

## Table/visual contract

- Existing vector figures are copied byte-for-byte. No new chart family or palette is introduced.
- Appendix D tables serve exact stage/call and calibration lookup. This is an appendix audit layer; exact definitions and paired numeric columns are more useful here than another bar chart. Existing main-page bars retain zero-based axes.
- Each table has its denominator and interpretation in adjacent prose. Macro means, whole envelopes and separate v2 shares must stay distinct.
- No partial-maxima aggregation, VM wall-time metric, hardware confidence interval, pure-network label or causal decomposition is introduced.
- Current profiles are AllReduce-based controls, not a custom-route or official generic SDK SpMV runtime comparison. Time outside local SpMV is not automatically chemistry/MD time.

## Finalization blockers and required checks

1. Replace the explicitly marked v3 drafting placeholder using verified evidence, or replace it with an honest final unavailable/failed outcome. No placeholder may be delivered.
2. Update the main-page v3-pending sentence consistently.
3. Compile and render every page; confirm exactly three main pages before Appendix A, readable Appendix D tables, no clipping/overflow and no accidental empty pages. This stage intentionally does not compile.
4. Recheck all macro/v2/v3 values and source hashes; never combine different ON images in one additive figure.
5. Preserve all earlier versions. Verify original figures and all unrelated v6 text remain unchanged.

The report, validation, PDF and visualization skills informed preservation, explicit denominators, separation of descriptive and causal claims, and required final-context QA. User-selected LaTeX and source-only scope override generic HTML/publishing and immediate-render defaults.
