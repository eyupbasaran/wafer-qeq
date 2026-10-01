# Bounded endpoint correction fails to resolve the AuO neutrality gate

The prospective common correction policy passed the previously exposed AuO frame 6, then **failed at frame 13**. Two additional two-pass projections returned the exact same rejected vector. Independent evaluation still accepts that vector's residual, charge error and true neutrality. Repeating this deterministic two-pass operation cannot repair this particular gate rejection.

The five-case campaign remains **FAILED_OR_PARTIAL**: 914 of 2,100 planned endpoints were recorded, 913 passed the online gate, one was rejected and 1,186 were not run. All 900 completed water/CHO endpoints passed independent audits. AuO has only 14 projected-Jacobi records; its other arms, later repeats, FeOH3 and ZnOH2 were not run. There is no complete new-chemistry performance comparison, native speedup or publication-ready method.

## Frozen common policy

Every method uses the same reference-free correction rule. At a library/direct return only, when the unchanged online residual passes but neutrality fails, the solver may apply at most two additional two-pass FP32 charge projections, each followed by the complete original Kahan-H gate. It stops at the first full pass. A residual failure receives no correction retry. Initial checks, library-info rejection, independent accuracy conditions and thresholds are unchanged.

All extra projections, reductions and H products are counted and timed within `solve`. Every intermediate vector is retained. The original failed matched campaign is not modified or resumed. The new campaign retains its five arms, five balanced cyclic rotations, own accepted history, fixed factor reuse, 12 disjoint cost components and common input format. Its first failed timing shard stops all later timing launches.

Qualification included 15 engine checks, seven policy boundary tests, a 15-endpoint synthetic record-producing pipeline, all 84 input schemas, and the explicitly exposed saved AuO return. The latter is development evidence, not untouched validation. Water/CHO were already exposed, and AuO frames 0 through 6 had already been seen; all qualified input references remain separate from candidate loading.

Sources: [protocol](PROTOCOL.json), [freeze](FREEZE.json), [policy implementation](engines.py), [qualification](PIPELINE_QUALIFICATION.json). The full admission bound was 7,200 seconds before the 09:00 UTC research cutoff. Actual driver wall time was 233.611548 seconds; all 11 requested processes are known terminated.

## Completed case performance

Median setup-inclusive method seconds over five repeats:

| Arm | Water3000, 20 frames | CHO105, 16 frames |
|---|---:|---:|
| Projected Jacobi | 6.655187 | 0.058640 |
| Constrained Jacobi | 6.668771 | 0.056498 |
| Constrained FSAI | 5.988513 | 0.049308 |
| MINRES KKT | 6.369075 | 0.055276 |
| Direct Cholesky | 15.076800 | 0.041757 |

| FSAI versus | Water median saving | Water criterion | CHO median saving | CHO criterion |
|---|---:|---|---:|---|
| Projected Jacobi | 10.0174% | Fail | 15.9150% | Pass |
| Constrained Jacobi | 10.2006% | Fail | 12.7257% | Pass |
| MINRES KKT | 5.9751% | Fail | 10.7969% | Pass |
| Direct Cholesky | 60.2799% | Pass | -18.0827% | Fail |

The unchanged descriptive criterion requires every frame independently accepted, at least 10% median savings, every paired repeat faster, and nonoverlapping observed ranges. It is not an inferential significance test. Each water iterative comparison contains a slower paired FSAI repeat and overlapping ranges. CHO direct Cholesky remains faster than FSAI.

No extra correction was used on water or CHO. **All 900 saved traces are byte-identical to the preceding matched campaign**, and all recorded numerical operations, history, checkpoints and factors agree. Timing changes between these campaigns therefore must not be presented as an accuracy or algorithmic benefit of the correction policy. The new run does not supply new independent physical samples.

Sources: [all medians, repeats, components and comparisons](COMPLETED_CASE_SUMMARY.json), [900 parent trace identities](saved-comparison-v1/RESULT.json). Shared input conversion and manifest verification remain outside all arm timings; evidence serialization is separate. No timing subtraction or extrapolation is used.

## AuO correction outcome and fixed point

One extra full checkpoint was required at each of frames 6, 11 and 12; each then passed the online gate. Frame 13 used the two allowed extra checkpoints and remained rejected. The total extra work in the partial AuO trajectory was five two-pass projections and five full H checkpoints, all charged. No correction count or threshold was changed after this failure.

At frame 13, the FP64 library recurrence reports success after 36 updates. The full measured ledger is 37 FP64 H products plus four FP32 checkpoint H products. Its initial predictor fails residual; the library return and both extra corrections all report the same residual 4.315564865464694e-7 and neutrality 7.212785391175203e-8. Residual passes; neutrality exceeds 2^-24.

The returned vector has exact total charge `771 / 33554432`. Independent original-equation checks give residual 2.7437422388390695e-7, maximum charge error 8.927874073361153e-8 and scaled neutrality 5.4307199264870027e-8, all within the unchanged independent thresholds. All 14 partial AuO saved endpoints pass that independent quality calculation; this does not reclassify the final online rejection or establish a completed AuO sequence.

Both additional saved checkpoint vectors and H products equal the first rejected return bit-for-bit. A separate finite-arithmetic check confirms `P2(q) == q`. Consequently any number of further identical P2 applications, under this deterministic implementation, leaves the output and rejection unchanged. This is not an impossibility theorem for other correction methods or other reduction implementations.

Sources: [original frame13 rejection](evidence-v1/AuO-r0/projected-jacobi/frame-13/result.json), [all 14 partial diagnoses](partial-diagnosis-v1/RESULT.json), [exact cycle witness](saved-comparison-v1/RESULT.json), [cycle arrays](saved-comparison-v1/cycle.npz).

## Verification scope and next decision

Two disjoint water audits and one CHO audit validate the complete 900-endpoint union, original-equation accuracy, own-history provenance, checkpoint scalar arithmetic, factors and inverse applications, and all paid method ledgers. All pass. The frozen whole-campaign audit is not invoked as though missing endpoints existed; a separately saved scope-only wrapper checks only the completed cases. The former omitted-zero-counter defect was corrected before this campaign's freeze.

The independent partial AuO diagnosis checks exact sums and saved projection transitions, not a complete library recurrence or every H product. The preceding ten-state exposed replay used a separate Kahan implementation; that result is not silently extended to this frame13 trace. No external replication, native runtime, physical chemistry validation or general new-method novelty has been established.

The bounded repeat-projection hypothesis is **insufficient on its first extended trajectory**. Increasing its retry count is not a defensible next step at a proved fixed point. A next design would need a genuinely different, prospectively qualified correction mechanism or an explicitly distinct study of gate evaluation, retaining the original numerical conditions and every paid cost. Repeating only favorable cases or relabeling independently valid but online-rejected vectors as accepted is not permitted. The remaining task is scientific differentiation and coverage, not additional formatting or a guaranteed publication outcome.

## Complete preservation

The [access guide](README.md) identifies the complete incremental archive and its verifier. Every record, prepared source dependency, partial failure, qualification, audit, diagnosis and saved comparison is retained. Parent Releases, source qualification and the original matched campaign remain unchanged.
