# Independent matched multirow result review

2026-09-05. Review of the six completed simulator captures in `evidence-v1`. No remote connection, compiler, SDK runtime or PCG solver was executed during this result review. The only new outputs are this review and the exclusive independent-recheck JSON.

## Overall assessment: Share with caveats

**Validation passed. The R3 configuration is slower.** Grouping three consecutive CHO105 rows per PE on 35 PEs took **988,488 cycles**, compared with **832,521 cycles** for one row per PE on 105 PEs. The difference is **155,967 cycles, or 18.7343021977824% more cycles using R1 as the denominator**. Both repetitions reproduced the result exactly under the declared checks.

This is a validated multirow full-gather control and a negative latency result for this mapping. It demonstrates no full-solver speedup. Publication novelty, throughput under concurrent independent problems, and hardware performance are not established by this campaign.

## Matched experiment and outcomes

Both geometries used the same unchanged probe-qualified kernel source, frozen CHO105 frame-zero inputs, two RHSs, identity row ordering, FP32 arithmetic, Jacobi preconditioner and full-vector ADD gather. Full-solve settings were `rtol=5e-6`, `atol=1e-7`, maximum 128 updates, refresh interval 8 and total charge zero. Independent chemistry acceptance limits were unchanged.

The capture order was one-update R1, one-update R3, then full R1, R3, R3, R1. Two copied qualified build trees were reused immutably in six fresh simulator processes/output directories. No compilation was performed.

| Full-solve quantity | R1 | R3 |
|---|---:|---:|
| Rows per PE | 1 | 3 |
| Physical PEs / rectangle | 105 / 15x7 | 35 / 7x5 |
| Repetition 1, cycles | 832,521 | 988,488 |
| Repetition 2, cycles | 832,521 | 988,488 |
| Synchronized updates | 46 | 46 |
| RHS stopping updates | 45 / 46 | 45 / 46 |
| RHS refresh counts | 6 / 7 | 6 / 7 |
| Scaled KKT error, reported validator | 1.9302601146228707e-6 | 1.837897611639954e-6 |
| Scaled KKT limit | 5e-6 | 5e-6 |
| Chemistry acceptance | Passed | Passed |

All four full captures have stats `[46,45,46,0,0,0,6,7]`. The two diagnostic captures have `[1,1,1,7,7,5,0,0]`; those diagnostic statuses make no convergence or charge-reconstruction claim.

The charges are not bitwise equal across geometries. Their maximum absolute difference is **1.9818544387817383e-6**. Each geometry independently passes the same chemistry gates. Within each geometry, all **22 non-timing raw fields** are bitwise equal across repeats, and every reported relative timing quantity matches.

The primary denominator is this new 832,521-cycle R1 run. The older 781,717-cycle result uses a different source and stopping tolerance and is not a matched partitioning baseline. The earlier R3 failure at `rtol=1e-5` remains preserved; this campaign uses the explicitly selected common tighter tolerance.

## Independent verification

The reviewed packaged analyzer passed all six numerical/timing gates. The separate `recheck_independent.py` then passed on the retrieved raw data with `--analysis` reconciliation. It does not import the campaign driver, SDK or PCG reference.

- **Evidence integrity:** all 281 retrieval-manifest files have matching lengths/hashes, unique paths and complete directory coverage. All 282 archive members, including the retrieval manifest, match the extracted file bytes. The frozen package identity and returned source identities match.
- **Execution bindings:** six exact command argument lists, stage/entrypoint settings, log hashes, completion records, driver/reference identities, input hashes and raw/echo hashes reconcile. The two complete postload compiled inventories match both the preserved package and final retrieval.
- **Input and state checks:** all six uploaded input fields retain their exact frozen bytes, including predictor negative zeros. Metadata uses 105 physical records at R1 and 35 at R3. Diagnostic states and full x/q/metrics match independently computed prelaunch anchors. Row IDs, active masks, path counts, retained vectors and unused trace slots satisfy the declared contracts.
- **Independent timestamps:** Python integer arithmetic reconstructed the U48 reference correction, whole-solve envelopes and all gather intervals. The results exactly match the packaged analysis. Repeat checks use relative device timestamps, not VM process duration.
- **Independent charge stationarity:** the checker reconstructed H and chi from authenticated frozen ELL/RHS arrays and evaluated Hq+chi+lambda using `math.fsum`. It separately passed neutrality, stationarity and scaled KKT limits. Its stationarity norms differ from the NumPy-based validator by about `8.9e-16`; the scaled-error differences are below `1.7e-17`, consistent with FP64 summation differences. Other chemistry observables remain covered by the reviewed packaged validator rather than being recomputed by this checker.

The independent recheck returned `six-captures-independently-rechecked` with exit 0. No validation failure, retry or evidence rewrite occurred during this review.

## Narrow gather observation

| Measured interval | R1 | R3 |
|---|---:|---:|
| Each p-gather envelope, cycles | 5,921 | 3,372 |
| Number of p-gather events | 46 | 46 |
| Sum of those envelopes, cycles | 272,366 | 155,112 |

Every recorded p-gather event had the listed envelope within its geometry. The measured p-gather region became shorter while the whole solve became longer.

This interval starts after buffer preparation and ends at the gather callback. It excludes owner insertion, other vector gathers, scalar collectives, local arithmetic and control work. These measurements do not identify the component responsible for the slowdown. The experiment changes local granularity, PE count, reduction grouping and mesh topology together. A separate profile would be required for component-level attribution.

VM/simulator-process wall time is outside this comparison and is not device performance. No physical-hardware or energy result is inferred.

## Post-freeze provenance correction: historical raw captures exist

The frozen helper's `raw_historical_one_update_npz_available: false` and associated absence description were inaccurate. The initial search omitted ignored files. Four historical raw NPZs are present under:

`wafer-qeq/experiments/006_cho105_sparse_wse/results/m3-pcg-one-update-gateb-20260720d/captures/`

All four whole-file hashes match the authenticated `M3_PCG_ONE_UPDATE_RESULT.json` ledger. All **11 common non-timing fields** in each historical capture match both the current R1 one-update oracle and the newly retrieved R1 diagnostic capture bitwise: **26,145 FP32 slots and 1,260 uint32 slots per historical capture**. Explicit aliases are `r -> residual`, `p_next -> p`, `Ap -> ap`, and `status -> status_words`.

| Historical raw file | SHA-256 |
|---|---|
| `pair-a-control.npz` | `84eadccdf2118ef75ee9452d849c13d4d729068ecab0f33f11c101afccfcbb2c` |
| `pair-a-exact.npz` | `ceb3f54a53fb34ee02e4f1d7050440813bdfcf00df20e5b995477ea3a5749dcf` |
| `pair-b-control.npz` | `5367b90ee60fc7f24350984640bebbf3ab44854ae6ebaa53b95e8b93f03450f1` |
| `pair-b-exact.npz` | `24292c9bc1a9ea89f7082fca17910a7ccd24ecb0f47e2785b12b49168c7c21aa` |

This is an explicit correction to evidence availability and additional semantic validation. The historical files do not contain the complete new trace/echo ABI. Their timings are not used in the matched R1/R3 comparison. Frozen helper/source files and prior evidence were left unchanged.

## Confidence and limits

The evidence supports the exact, bounded correctness and simulator-latency findings above. There is no remaining blocker to sharing them with these caveats:

- One 105-atom system, one frame and one identity partition were tested.
- Two repetitions per geometry establish the observed repeatability, not a general performance distribution.
- R3 uses fewer PEs and takes longer for this single solve. Concurrent-problem throughput was not tested.
- The control still gathers the full 210-word vector. No sparse-halo improvement has been evaluated here.
- The source-preserving tighter tolerance fixes this campaign's acceptance issue; it is not a general stopping policy for other chemistry systems.

The validated R3 control can serve as the same-ownership baseline for later halo work. Its slower latency should remain visible in that comparison.

## Reproducibility and evidence identifiers

Paths below are relative to `profiling_20260905/multirow_v1/solve_v1`.

```text
python -B recheck_independent.py --package package-v1 --evidence evidence-v1 
  --analysis analysis-v1/analysis.json --output analysis-v1/independent-recheck-v1.json
```

The output is exclusive; the command intentionally refuses to overwrite an existing result. The line break above is for display; supply the arguments on one command line.

| Artifact | SHA-256 |
|---|---|
| `package-v1/package_manifest.json` | `56837b5f8b3174d67d8810793a19ed2b79a7126c746eedd5ed43748ed52dc9ad` |
| `evidence-v1.tar.gz` | `8be27f275fe85033146cf81dd4adc823fa11b407311ce0621683a863466929be` |
| `evidence-v1/retrieval_manifest.json` | `e6ebfbe050e99d510cb655a6681c951ca1cf5e914ec8eb6e92faabe56ca2f12f` |
| `analysis-v1/analysis.json` | `9ef71c08c510a19a6d7460bd40fff04e7768a0f3b450ed0cc69316214c7245ba` |
| `recheck_independent.py` | `5f837fe8466d85780881e94ca6ade2f1a758da8b776349fc33e1ef236444dcc6` |
| `analysis-v1/independent-recheck-v1.json` | `ee3b8a833df2a46e7275cb74b350cd7ef9f8c5b0d8939f51c14748c1580df619` |

| Raw capture(s) | SHA-256 |
|---|---|
| `one_update/r1/raw.npz` | `f65dac6c88e06079d64e05923e000e091d82b23a92fcea684d47e14f70d067a4` |
| `one_update/r3/raw.npz` | `bb381793e06973ee933fc1c7ae9b1d40e0edb56be112db44e79f00a01a2914dc` |
| `full/0-r1/raw.npz` and `full/3-r1/raw.npz` | `842993c726094a128ce164f3e6d08ecf154ab88af06a3a7a0aa80894c879d47c` |
| `full/1-r3/raw.npz` and `full/2-r3/raw.npz` | `602c1b75d0e6c7258c32284c42407232c7d1f1ca5f8b36eead370ec515eec30b` |

Raw-capture paths are under `evidence-v1/captures/`. The exact full-solve prelaunch hash computations were retained in the reviewer session and recorded as pins in the postlaunch independent checker; they are not misrepresented as a full hash table in the frozen prelaunch review.
