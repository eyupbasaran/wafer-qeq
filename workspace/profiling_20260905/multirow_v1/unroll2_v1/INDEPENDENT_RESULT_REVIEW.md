# Independent result review: R3 two-slot unrolling

Result review: passed. Assessment: share with caveats.

Two-slot unrolling reduced the validated R3 whole-solve latency by 63,037 cycles, from 988,488 to 925,451 cycles: a 6.377113329% reduction and 1.068114897x speedup. Both repetitions reproduced each arm's result exactly. All 22 non-timing scientific fields remained bitwise equal to the frozen R3 parent, with 46 updates and unchanged chemistry gates. This is a measured local implementation improvement on the declared simulator workload.

## Verified comparison

| Variant | First capture | Second capture |
| --- | ---: | ---: |
| Fresh R3 control | 988,488 cycles | 988,488 cycles |
| R3 unroll2 | 925,451 cycles | 925,451 cycles |

The scheduled order was control, unroll2, unroll2, control. The fresh control exactly matches the historical R3 whole timing and complete raw NPZ hash; its original-baseline drift is zero. Latency reduction uses the fresh control denominator, `63037 / 988488`; speedup uses `988488 / 925451`. No profiled ON measurement is used as a baseline.

On 2026-09-06, I inspected the final analysis, correction record, independent checker source and output, and the retrieved raw captures. A separate read-only calculation decoded U48 timestamps with Python integers, checked positive ordered whole-contained intervals for all 46 P-gathers on each of 35 PEs, recomputed whole cycles, and verified exact normalized repeats. All four captures' 22 scientific arrays matched the authenticated parent in shape, dtype, and bytes. All eight raw/result file hashes agreed with both reports. These checks did not invoke a compiler, SDK, simulator, or new device run.

The final main analysis reports 204 authenticated retrieved files, both compiled-tree inventories, all exact command vectors, original inputs, full numerical validation, and section-fit checks. Maximum reported low-memory ELF high-water marks are 37,600 bytes for control and 36,544 bytes for unroll2. They describe allocated ELF layout, not a dynamic stack bound or explanation of the speedup. The unchanged full gate reports scaled KKT backward error 1.837897611639954e-6 and the original dynamic stats `[46,45,46,0,0,0,6,7]` for every capture.

## Local analysis correction

The original packaged analyzer stopped before creating `analysis-v1` because it demanded exact dictionary equality between locally recomputed and remotely saved chemistry reports. The failure was isolated to four derived FP64 rounded-KKT error summaries. Their largest absolute difference was 8.881784197001252e-16; the other scientific-report fields agreed exactly. This observation is consistent with host-side FP64 reference differences. The saved reports alone do not identify a particular library/backend cause.

The new local-only `analyze_v2.py` preserves and authenticates the frozen analyzer, applying two uniquely anchored reversible substitutions in memory. It replaces the cross-host report assertion with two complete exact comparisons: each recomputed local report against the recomputed local parent, and each saved remote report against the saved remote parent. I independently verified both exact equalities for all four captures during diagnosis and reviewed the adapter before its execution. No floating tolerance or chemistry threshold was introduced or relaxed. All original raw-array, full-validator, timing, inventory, and repeat checks still execute. The new correction record binds the preserved analyzer, adapter, executed source, and final analysis hashes. No packaged source or evidence was changed.

## Limits and interpretation

- The result covers CHO105 frame zero, identity ordering, three consecutive rows per PE on a 7-by-5 rectangle, FP32/Jacobi PCG, full-vector gather, the same stopping policy, and Fabric Simulator execution.
- The source change is sequential two-slot processing in the existing ELL loop. The measurement demonstrates an end-to-end implementation effect; it does not isolate an instruction-level cause or a new local SpMV phase duration. Compiler scheduling and layout consequences are included.
- Historical R1 remains faster at 832,521 cycles. This R3 candidate takes 92,930 more cycles, or 11.162481187% longer with R1 as denominator. R1 was not freshly rerun here; this is historical context, not a new counterbalanced geometry comparison or a new overall winner.
- Two identical repeats establish deterministic reproduction here, not a performance distribution. Zero control drift and the predeclared 1% gate do not prove absence of all timing bias.
- The independent checker validates raw clocks, bitwise science parity, and ratio arithmetic; it explicitly leaves package manifests, ELF qualification, chemistry thresholds, and solver-reference checks to the main analyzer. Its reused helper permits rounding tolerance for derived decimal-report comparisons, while raw clocks, counts, normalized repeats, and scientific arrays are checked exactly. My separate ratio calculation matched the reported values.
- This small loop optimization establishes no sparse-halo improvement, larger-chemistry generalization, physical-hardware speedup, or publication novelty by itself.

## Evidence bindings

- Final `analysis-v2/analysis.json`: `60e2149a4f8b7b35825a471f1fc94b0edd4bbced334690e8b11cb321f1d3a854`.
- `analysis-v2/independent-recheck-v1.json`: `a478217661f263ce6f86293d3741a3667fb0829568eeb8543bb422756d2eb31c`.
- `analysis-v2/analysis-correction.json`: `27daeb4c34a000c61e386912e760aeeab2bfe9b1d6e1e6e900760957036a01ad`.
- Retrieved archive: `f5cc6a359e8a652a4a8768cb895042d54813032f59d5a59d24548fa622f12241`.
- Frozen packaged analyzer: `66aefb79352965ebae6dbbca38a840596f3245d358c78bfd3689f1aaf244fc7e`.
- Control raw NPZ, both captures and original parent: `602c1b75d0e6c7258c32284c42407232c7d1f1ca5f8b36eead370ec515eec30b`.
- Candidate raw NPZ, both captures: `ac73f1c51a15c3407d2a72fa996ece3d51565824adde05abfc258d18db013131`.

No result blocker was found. The validation pass kept the actual R3 gain separate from historical R1 performance and preserved the documented analysis correction. Only this new review file was written.
