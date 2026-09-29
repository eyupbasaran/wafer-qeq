# Version 2 evidence and figure notes

This version extends the preserved morning_report_v1. All v1 identities and QA
below refer to that earlier version, not to the modified v2 source/PDF.
V2 adds fp32-addendum.tex from resident_fp32_stopping_v1/review/actual-audit-v1/
result.json, SHA c1d3484010d25e7fccba2630f8765ef13edd7bd561f1e235e925aca7c54094fe.
Root read the complete actual-audit README and independent CORE_REVIEW.
All258updates/52checkpointschecked; noactualsolverrerun. Pairwisefirstonline58
passesnewscaledgate,CSR200capfailsmaxq. Bothfailoldabsolute1e-10. Reportuses
exactfirstreturnnotearliestofflinepass48. Counts633reductions,58+7H,
10731000treeadds. No measuredfailed-versus-successspeedupratioisreported.
V2 final source/value/style/render QA is complete. All five final-v1 pages were
rendered110dpi and visually inspected by root after two successful LaTeXpasses.
The final log contains no Overfull/Underfull/Warning. Numeric wording was
independently reviewed; CPU-only scope, cap checkpoint and nonterminal restart
wording were clarified. The device paragraph matches the separate actualaudit.
Final PDF308192B SHA619dca27251d66254e796d038828df853c87741affb1ed46e46286d0a8a876c2.
report.tex SHA241111f3260c0eb8f8ecdc924f39eb6c056f8431151e914c01ce070d54a4cf57;
fp32-addendum.tex SHAa8f2fc1aa68ed73c03de7378790e44763ffa675c746ca9c3119e46c341902e73;
solver-results.tex unchanged139159c74623f1453d5905f8832cd98abe14524c211351c05d4362a4499ac5fc.

The new four-row simulator paragraph is supported by
overnight_research_20260910/device_row_tree_v1/review/actual-audit-v2/result.json,
SHAab8017076e20ddf5986b8691f987d561d73619e7f5017648c64c56eaf6c9af4a.
Auditorbeebaf68ded13051ab6ce683f8ad79fa9ef9eb014ea0d6754aa8cc2c54c8c782.
All24rawrecords/41120words,16480outputwords,38SDKoperations/84stages PASS.
Rows0/1499/2999/1431 have430/426/433/445 active coefficients, allwidth512.
Independent rational binary32 oracle checks products, all tree nodes, prefixes,
status and input custody. Two arithmetic epochs are bit-identical. No subnormal
or negative-zero values occur; smallerwidth/unusedtail tests were synthetic only.
Compute staticends18624B; notstack or nativecoallocation. No timings were added
to the report because the operation measured only host orchestration durations.
The original v1 actualaudit rejected its own eight-file package assumption;
it and the unchanged device capture remain preserved. The v2 local-only fix
admits exactly the separately reviewed PLAN and SOURCE_REVIEW metadata files,
after four synthetic inventory mutation groups. No source/device/SSH retry.

Fresh research update, separate from every earlier professor report and slide
version. Paths below are relative to the workspace unless otherwise stated.
No new reference solve, source experiment, network request or external sharing
is performed by report assembly. No source or captured output is modified.

## Scope and model

The general quadratic and neutral constraint describe the exported QEq model.
The actual source units, cutoff, atom count and initial-frame limitations are
in water3000_source_qualification_20260909/v1/validation-v1/validation.json,
read directly. It records cutoff0..10Angstrom, chargeelementarycharge,
energyelectronvolt, timestep0,3000atoms and628433offdiagonalhalfedges. The
source's qualification itself did not certify SPD or chemicalaccuracy. Later
independent KKT reference work is distinct and used by saved solver controls.

Canonical H64 NPZ SHA256:
7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236.
The192row principal test uses the corresponding representedH32 values;
it is neither a complete fullsource charge solve nor an independent workload.

## Figure1: matrix and vector ownership

Source: overnight_research_20260910/native192_rowowned_timing_v1/PLAN.md,
SOURCE_REVIEW.md, simulator_driver.py and actual-v1 independent audit.
All were read by root; the device source was also independently reviewed.
At PE(x,y), rowowned index24y+3x+lane; nativeinput24x+3y+lane.
Matrix2Dblockrows24y..24y+23,columns24x..24x+23. For(x,y)=(2,5),
matrixrows120..143,columns48..71, outputrows126..128. The custom samePE
owns complete rows126..128. Blockgridcells24x24; rowstrip3rows tall.
Shading encodes storage regions, not nonzero density. This is exact index
arithmetic, not new source scientific execution. Inputtranspose source(x,y)
to(y,x) gives56offdiagonaltriplets168values,8localtriplets. ActualallPE
row/nativeinput bits and packets were audited rather than inferred fromfigure.

## Figure2 and component table

Custom audit:
overnight_research_20260910/scalar_custom_timing_v2/review/actual-v1/evidence/result.json
SHA256 cf9a31776a2aa18878b0a036ec4f0db3ab94823d30c8cbfaf6e582b9d700814f.
Rowowned native audit:
overnight_research_20260910/native192_rowowned_timing_v1/review/actual-v1/evidence/result.json
SHA256 c26d00b7c79b98c781b65ad297d382484ae6eabef6e9872cb176cefdc4fc1bd2.

The raw fixture labels s/t denote two deterministic synthetic inputs, not QEq
auxiliary solutions or chemical RHS vectors. The report calls them A/B to
avoid confusing them with the dual-solver unknowns on page3. Generator:
sdk_principal192_v1/host/build_fixture.py, vectors A_i=FP32(1+i/256),
B_i=FP32((-1)^i*(2+((37*i)%257)/128)), i=0..191.
Four numerical custom observations in order(A,B,A,B):
164859,161770,161770,161770. Native34564,34564,34564,34564.
Customwrapperonly7621,7621; nativerowwrapperonly4278,4278. Values are whole
reference-PE release-to-completion-gather intervals; no no-op subtraction.
Comparison ratios:161770/34564 rounds to4.6803;164859/34564 rounds to4.7697.
The range is the observed fixed-call range, not uncertainty or hardwarevariance.
Different legitimate arithmetic orders/protocol/validationwork stayincluded.

Compute staticendmax25696Bcustom,26320Browownednative. Native81finalELFs
include64compute+14support+3runtimegenerated; allimagesmax35952B is not the
compute-only value. Staticends donotmeasurestack. Hostcompile/runtime durations
are not used as device performance in the report. No hardwarefrequencyconversion.

The nativeinputpreloaded control27490cycles is contextual only and omitted
from the mainchart because its ownership boundary differs. Its independent
auditSHA4a0ba607107dea6d1f49175e7e90ce059ee075b1548bf6cc5604c934e2bda2d5.
The7074difference acrosscompiledarms is not isolatedtransposecost.

## Profiling distinction

Newcustomphaseprofile:
overnight_research_20260910/scalar_phase_profile_v1/review/actual-v2/README.md
and evidence/result.json, hash9cf4434cf0329f354a9200b8666abbf8ba4e74b23d1435001f4ef61176a08a2a.
Repeatedlargestearlyrootwindows28679and33000 include multipleactivities;
no criticalpathshareor networkpercentage iscomputed. Instrumentationperturbs
fullinterval about0.70..0.71%, and rawnonclockoutputs staybitidentical.

Historicalreport report_20260909_latex_v7/report.tex SHA256
330a5fd012899ca8407ccf8bbf4af60c26bc32d87ab68587b1e464aeb893e397.
Root read it fully. Qualified CHO105 macro/localcallsite profiling is preserved;
it is a separate implementedsolver withothermatrix/ownership/clockdefinitions.
No old percentages are transferred to the newnative/waterbackend.

## Numerical and structural controls

Saved fullsource controls audit:
overnight_research_20260910/saved_control_accuracy_screen_v1/review/actual-audit-v1/result.json
SHA2568b76b91b9e2fc141b2bbb77c8a5d0e49d04fe25bc3ca1ef4ffd210d611aba0ef.
Full219updates/223checkpoints independently reconstructed. Sourcepaths,
sameH64KKTreferenceand4x1000ownerstructuralledgers were reauthenticated.
CaseorderJacobi,identityr3,Mortonr3,strengthr3; primary44/40/48/38,
sensitivity58/50/65/46. Every update also pays oneHchargecertificate.
No new source iteration is run by drafting the report.
Strengthdefinition read directly in water3000_memory_feasibility_20260909/v1/
count_partitions.py:58..85:lowestunassignedseed, growgroup bymaximumsum
|Hij|/sqrt(Hii*Hjj),lowestindextie. Three-rowgroups thencommonplacement.py:
periodicunwrap relativelowestmember,wrappedcentroid,10bit/axisMortonkey,
tiesminimumrowID,ownerx+width*y. Reportstatesmembershipandplacementseparately.

Dual common-quality control completed and independently passed:
dual_quality_matched_fp64_v1/batch-v1/batch.json
SHA2569b3e7a03e0e8476a3c921cac5e675824f0e1ff7ef0ca85b869ad767924397534;
review/actual-audit-v1/result.json
SHA256ab59fb7a2e2b6329864cd84007f9e6070b2562b0cb4eb4b2ba2ce6c533a70780.
Root read the complete actual-audit README.110checkpoints,108completepairs,
216auxiliaryupdates,92inputpins,allfirstcrossings andcountcategories passed.
Jacobi primary/sensitivity rounds45/61,H135/183;strength39/47,H117/141.
Projected corresponding updates44/58,38/46;H88/116,76/92. All include fresh
Hq certificates. (1-projectedH/dualH)*100 gives34.75..36.61% lower Hcount.
No paired-device latency, network-phase or newalgorithm inference. Full-source
actual cases6.977739900001325s,originalsharedremaining757.0021424980223s.

METIS partial audit1eb5b6697b1668e90cd4124af70f3f0385950e2cff3142961532387bf15243f2
in standard_partition_screen_v2/review/actual-partial-audit-v1. All six
adverse/incomplete case states remain visible. Exactthree bound separately
reviewed at review/EXACT_THREE_GRANULARITY.md. It bounds internalnnz only;
no claimofnoveltheorem,routecost or optimalpartitioning.

## Review and next action

Primary sources directly reopened2026-09-10 for report references:
- https://github.com/Cerebras/sdk-examples/tree/06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1/benchmarks/spmv-hypersparse
  OfficialREADME2Dgrids, distributedx/y; ourcorrectedportisnotstockequivalence.
- https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf
  Abstractandsections2..3 describeprojectedCG/scaledpreconditioners/feasibilityroundoff.
- https://par.nsf.gov/servlets/purl/10110353
  Directopeninitiallyfailed;primaryPDFsearchresultreturnedabstractandfirstpage,
  identifiesICS2019andPIPECG+singleallreduce+SAI. No numericalspeedupratioquoted.
  Thesearemethodoverlap/strongercontrolcaveats,notnoveltyorspeedupcomparisondata.

Root read DECISION_REVIEW.md and the complete V1-to-V3 correctiondiff from
overnight_research_20260910/morning_decision_review_v1. V3 SHA256
a216870c9781f69b6c4cb13e682ea4846d3f2650d9610dd20e7ca90a7a90a49f.
This informed withdrawing unsupported selective-overlap motivation and
separating measured baseline improvement from publication novelty. The strongest
next question is currently a falsifiable solver-feasibility study, not a promise
of a strong paper. Heldoutchemistrysystems/actualresidentFP32costremainneeded.

QA complete for final-v1: independent factual review in
review/architecture_claims_v1/REVIEW.md; root checked its requested reference,
grouping and partial-sum wording changes against source. All four final pages
were rendered at110dpi and visually inspected by root. Fourpages=3main+1appendix.
Two local pdflatex passes succeeded; final log has no Overfull/Underfull/Warning.
MiKTeX prints an update advisory; no installation/update was performed.
Text extraction and contrast/filler search completed. Genuine scientific scope
distinctions are retained; formulaic rhetorical constructions are absent.
Earlierfailed/spilled/draft renders remain preserved. No external sharing.

Final source report.tex SHA256f6adc61b3ff22747398ea85304cf4fd1dc298138ca3fbf6dcb3273a4d3b3550c;
solver-results.tex SHA256139159c74623f1453d5905f8832cd98abe14524c211351c05d4362a4499ac5fc;
final-v1/report.pdf SHA25650b8435083fe7c4ba013a3f608077166e61a724ba2fd652e2bb94589ec81a7ce.
# Version 3 late-result addition

The earlier frozen version2 is preserved in ../morning_report_v2/final-v1.
Version3 changes only the page1 execution label (FP64 controls, separate FP32
appendices) and adds the independently checked fixed-state block-association
appendix. No blocked-checkpoint solver trajectory has run. That optional source
operation was deferred at the prospective04:25UTC review cutoff.

Added source: ../native_checkpoint_association_v1/review/bounded-audit-v1/evidence/result.json
SHA256998adc70627944954fd0ffe5930dfca68d831391df22a1903c57fa4aeb807a9f.
Outer result: ../native_checkpoint_association_v1/review/bounded-audit-v1/result.json.
The independent reviewer checked every new numerical/caveat statement and the
page1 execution clarification. Their geometry clarification is included:
40x25 logical model PEs,120rows x75columns per PE, not the8x8 timing case.
Production14H plus audit14H-equivalents; no new trajectory/reference solve.

Historical version2 source notes follow.
