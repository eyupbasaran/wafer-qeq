# Matched multirow full-solver comparison

This campaign compares one CHO105 row per PE on 15-by-7 PEs (R1) with three consecutive rows per PE on 7-by-5 PEs (R3). Both use the unchanged probe-qualified control-only compiled images and retain the full 210-word vector gather.

## Completed result

R3 is **18.7343% slower** than the matched R1 control: 155,967 additional full-solver cycles. All six staged captures passed. Both full-solve repeats per geometry reproduced all 22 non-timing fields bitwise and all relative timing records exactly.

| Measurement | R1: one row/PE, 105 PEs | R3: three rows/PE, 35 PEs |
|---|---:|---:|
| Full solve cycles, repeat 1 | 832,521 | 988,488 |
| Full solve cycles, repeat 2 | 832,521 | 988,488 |
| Synchronized PCG updates | 46 | 46 |
| Each of 46 p-gather envelopes, cycles | 5,921 | 3,372 |
| Scaled KKT backward error | 1.9302601e-6 | 1.8378976e-6 |
| All unchanged chemistry gates | Pass | Pass |

The p-gather envelope decreases by 43.0502%, while the full solve takes longer. These nested intervals cover gather launch-to-callback only and exclude preparation, scalar collectives and local arithmetic. They establish a narrower gather improvement; they do not explain the complete slowdown or measure pure network latency. No additive phase attribution is inferred from this comparison.

Both layouts have stats `[46,45,46,0,0,0,6,7]`. Their charge arrays are not bitwise identical; the maximum absolute difference is `1.9818544387817383e-6` elementary charge. Each candidate separately passes the same source-charge, rounded-KKT, neutrality, stationarity, energy, dipole and fresh-residual gates. Equal iteration counts alone are not the acceptance criterion.

The local packaged analyzer revalidated actual raw state/traces, immutable inputs, complete compiled inventories and all timing checks. The 281-file evidence snapshot is `evidence-v1`, archive SHA-256 `8be27f275fe85033146cf81dd4adc823fa11b407311ce0621683a863466929be`. Analysis SHA-256: `9ef71c08c510a19a6d7460bd40fff04e7768a0f3b450ed0cc69316214c7245ba`.

The separate independent rechecker also passed: archive member bytes, command/input/image bindings, Python-integer U48 timing, numerical anchors, charge stationarity/neutrality and repeats reconcile. It does not run the SDK or a PCG solver. `analysis-v1/independent-recheck-v1.json` has SHA-256 `ee3b8a833df2a46e7275cb74b350cd7ef9f8c5b0d8939f51c14748c1580df619`; `INDEPENDENT_RESULT_REVIEW.md` explains its scope and the historical provenance correction. Other chemistry observables are covered by the packaged validator and are not independently reimplemented in this second checker.

The campaign is complete, with no retry, failure record, new compilation or physical execution. No further capture is scheduled. The VM itself has not been shut down.

### Decision

Keep R1 as the faster control for this system and setting. R3 is now a qualified multirow control, but it is not a performance improvement or a publication result. The source establishes increased local work and changed collective topology; this campaign does not isolate their individual cycle costs. A targeted matched profile and a properly adapted official SpMV baseline are more informative next steps than assuming that fewer PEs or more local rows will help. A same-ownership sparse halo remains unimplemented.

## Campaign contract

Full solves use common `rtol=5e-6`, `atol=1e-7`, maximum 128 updates, refresh interval 8 and total charge zero. The chemistry acceptance limits are unchanged. This common setting was selected from the preserved two-value host pilot; the original-tolerance R3 KKT failure remains preserved in the parent device campaign.

The declared sequence is one-update R1, one-update R3, then full R1, R3, R3, R1. Each capture uses a fresh simulator process and output directory. The two copied compiled trees are reused only with unchanged complete inventories. Both diagnostic captures must pass before the full phase. The diagnostic entrypoint has its own fixed single-step settings and makes no convergence claim.

All 26 offline tests passed (nine numerical-reference tests and 17 mock-driver tests). The independent source review passed. Both packaged local one-update preflights passed before deployment. These local results are software qualification; actual device acceptance is recorded separately.

## Preservation and identity

- Remote namespace: `/home/ubuntu/qeq-multirow-solve-20260905-v1`.
- Launch record: `deploy-v1.json`; initial worker PID 10329.
- Package: 360 inventoried files, archive SHA-256 `c3b584bcd475bdca12f54c30c2671aaff09df78b8c76bc26ce044cf2f368eede`.
- Package manifest SHA-256: `56837b5f8b3174d67d8810793a19ed2b79a7126c746eedd5ed43748ed52dc9ad`.
- `PLAN.md`, `OFFLINE_QUALIFICATION.json` and `INDEPENDENT_PRELAUNCH_REVIEW.md` record the predeclared settings and checks.

The campaign performs no compilation, automatic retry, cleanup or physical hardware execution. Original sources, evidence and presentation versions are unchanged. Do not redeploy or overwrite the campaign namespace or its local package.

### Post-freeze provenance correction

The frozen historical-qualification helper reports `raw_historical_one_update_npz_available: false`. A later search including ignored paths found four historical NPZ captures under `wafer-qeq/experiments/006_cho105_sparse_wse/results/m3-pcg-one-update-gateb-20260720d/captures/`: `pair-a-control`, `pair-a-exact`, `pair-b-control` and `pair-b-exact`. The absence statement was incorrect; the original search had missed these files. The prelaunch gate used the preserved device hash records, not these raw NPZs. The frozen files are left unchanged. Direct historical raw parity is an additional post-freeze check and is recorded separately in the independent result review.

## Interpretation

The matched timing denominator is the new R1 full solve at the same tolerance as R3. The old 781,717-cycle measurement used a different source and tolerance and is not a matched denominator for this experiment.

The comparison changes local row count, PE count, local FP32 grouping and mesh topology together. The full-solve interval includes the existing checks and trace work; host transfers and startup are outside it. Nested gather envelopes exclude preparation and other communication. The measured difference does not isolate a pure network or partitioning effect.

Two repeats on CHO105 frame zero provide a bounded simulator repeatability check. They cannot establish general scaling, sparse-halo benefits, hardware performance, energy efficiency or publication novelty.

### Source-grounded cost changes

| Component | R1 | R3 |
|---|---:|---:|
| Physical PEs | 105 | 35 |
| Consecutive rows per PE | 1 | 3 |
| Full-vector collective width, FP32 words | 210 | 210 |
| Owner values inserted per PE per gather | 2 | 6 |
| Replicated vector storage per PE, bytes | 840 | 840 |
| Combined p/Ap trace storage per PE, bytes | 2,048 | 6,144 |

The total row and ELL-slot workload per SpMV is unchanged. Each R3 PE processes the sum of three row lengths and folds three local scalar contributions before the same vendored row/column collective. The dimensions change the number of collective participants. Vector operations, row checks and charge construction also process three local rows. These facts describe work and storage, not predicted cycle savings.

In `../device_v1/pe_multirow_control.csl`, ordered SpMV is at lines 254-271, the full gather at 275-291 and 331-345, and local scalar folding at 241-250. Direction/Ap trace writes lie inside the whole-solve timing boundary. Initial trace clearing precedes it (1280-1297), and final status metadata follows its end (299-308). The source-based interpretation was independently checked against the exact probe-qualified source identity.
