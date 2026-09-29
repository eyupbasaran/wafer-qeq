# Report source and design notes

## Job and chosen surface

Audience: Didem Unat and Daniele De Sensi, technically experienced readers.
Question: What problem is solved, what does each PE initially own, what must it obtain, and how do the compared communications differ?
Deliverable: user-authorized PDF, three main pages and two appendix pages. A native report surface overrides the generic HTML analytics default. The document workflow informed typography, but PDF is authored directly because this Windows bundled runtime contains no bundled LibreOffice. No installed desktop LibreOffice is used. PDF page renders own the shipping gate.

Technical report roles are deliberately reordered to match the professors' request: short technical summary; model and definitions on page 1; ownership/method and illustrative communication on page 2; measured results, uncertainty and next questions on page 3; structure, partition and validation details in the appendices. No executive summary page or cover page is added.

## Transcript routing

Source: C:/Users/eyupa/Desktop/Parcorelab Meetings - Sunumum, read completely as UTF-8 text.
Daniele 11:49:35–11:51:26: exact send/receive requirements and difference from SDK.
Daniele 11:55:47–11:56:31: initial and eventual data on each PE, a short written description.
Didem 11:41:14–11:41:18: matrix meaning; 11:52:42–11:54:54: row ownership and multiple rows.
Didem 11:56:33–11:58:59: dependency degree, source and correctness reference.
Didem 12:11:51–12:12:25: report on partition and work assignment.
Didem private follow-up 12:15:44–12:21:00: larger systems, locality/reordering, profiling, local/remote split, overlap and related work.
Saverio's poster after 12:00:33 is a different experiment and supplies no result to this report. No literal quotations from corrupted speech are used. The BiCGStab experiment is separately identified.

## Controlling local evidence

Paths below are relative to the Cerebras 2 workspace. Existing sources are read only.

- Model: wafer-qeq/src/waferqeq/{observables,direct,problem,reaxff_qeq}.py
- Exact export: profiling_20260905/package-v1/repo/data/generated/lammps-reaxff-cho105-exact-v1/{manifest.json,arrays.npz,source-evidence.npz}
- Sparse representation: wafer-qeq/experiments/006_cho105_sparse_wse/preprocess.py
- Ownership and reference: profiling_20260905/multirow_v1/solve_v1/package-v1/{packing,reference,reference_solve}.py
- Device: profiling_20260905/multirow_v1/device_v1/pe_multirow_control.csl
- Custom route stages and packing: wafer-qeq/experiments/006_cho105_sparse_wse/pe_m3_dual_rhs_batching.csl lines 610 and 747. On R1, 14 horizontal plus6 vertical stages; per direction two15-word transfers become one30-word transfer, with15 first-RHS followed by15 second-RHS values.
- Separate BiCGStab: cerebras-lab/experiments/010_bicgstab_collectives_2d/{DESIGN.md,RESULTS.md,results/paired_summary.csv,results/validation.json}. The short sidebar uses only its scope/resource explanation; its timing is excluded.
- Call counts: profiling_20260905/multirow_v1/profile_v1/profile_analysis.py
- Partition: profiling_20260905/partition-audit-v1/audit-v1.{json,md}
- Buffer clearing: profiling_20260905/zero_fill_v1/README.md
- Control versus exact: profiling_20260905/matched_paths_v1/README.md
- R1 versus R3: profiling_20260905/multirow_v1/solve_v1/README.md
- Unrolling: profiling_20260905/multirow_v1/unroll2_v1/README.md and analysis-v2/analysis.json
- Focused profiling: profiling_20260905/multirow_v1/spmv_profile_v1/README.md
- Accuracy criteria: wafer-qeq/experiments/006_cho105_sparse_wse/m1_reference.py
- SDK compile-only status: profiling_20260905/sdk_spmv_baseline_v1/stage_c_v2/compiler_diagnostic_v1/analysis.json

## Figure contracts

1. Pipeline diagram. Question: where do inputs, algebra and charges arise? Static PDF vector drawing, 524 pt wide; actual host/device responsibilities. Blue/neutral palette. No performance encoding.
2. Ownership example. Illustrative symmetric six-atom sparsity pattern with three owners and two rows each. Matrix and explicit per-PE required input sets. Blue marks same-owner coefficients, gold remote coefficients; dots and block boundaries also encode structure. Explicitly illustrative, not measured source data. Every nonzero and dependency is algorithmically constructed together.
3. Comparison horizontal bars. Exactly three controlled variants of one solver problem; source availability supports three categories, no synthetic fourth category added. Zero-based cycles axis, exact labels, common accuracy settings and repetitions; two nonneutral roots blue and gold. R1/R3 are matched; unrolled R3 versus R1 is explicitly historical. Other campaign baselines stay in a separate exact-lookup table because compounding or mixing them would be misleading.
A1. Matrix pattern and histogram. Actual 105x105 frame-zero support. Histogram has 105 observations, degree bins [10,20,...,80], count denominator=rows. Original indices retained. PDF vector marks, blue coupling and gold diagonal. No coefficients or whole dataset are exported.

## Internal claim QA

- Verify frozen array hash and counts at build time.
- Independently recompute all headline ratios in build_checks.json.
- Preserve distinction between 4,148 union off-diagonal slots and 4,134 numerical off-diagonal nonzeros in frame zero.
- No current exact path is labelled consumer-specific.
- Current allreduce-based control is not labelled official generic SDK SpMV.
- Partial phase measurements are not presented as a global critical-path decomposition.
- No hardware speedup, CPU speedup, throughput, energy or publishability claim.
- Prior presentation files and research evidence are not modified.
- Public background links checked on 8 September 2026. The report uses only concise, independently supported paraphrases.
- Independent code/math reviewer confirmed equations, ownership, toy dependency sets, union counts and gates. Its corrections distinguish the two buffer classes and the local row-loop interval.
- Independent transcript reviewer confirmed the report covers the professors' requested data flow, and required hypothetical selective exchange to be labelled explicitly.

## Final artifact review

The final PDF has five pages, with three main-report pages and two appendices. All five final page PNGs were inspected at1550-pixel page height. Matrix labels, histogram text, equations, table rows and footers are readable without clipping or overlap. Four public-reference hyperlinks are embedded. Main arithmetic and graph counts were recalculated from the preserved input. Confidence: suitable to share with the explicit simulator, single-frame and incomplete-external-baseline caveats retained. No VM connection, experiment, presentation edit or external sending was performed.
