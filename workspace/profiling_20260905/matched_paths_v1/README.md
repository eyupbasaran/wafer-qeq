# Optimized same-image control/exact comparison

Status: complete. All four captures and the local analysis passed.

## Result

The optimized SDK-AllReduce control is faster than this legacy exact path. Exact uses 41,151 additional whole-solver cycles, or 5.264181% of the control's cycle count. This comparison yields no further speedup from switching to exact.

| Measurement | Optimized control | Optimized exact | Exact minus control |
| --- | ---: | ---: | ---: |
| Full solve, repeat 1 | 781,717 | 822,868 | +41,151 |
| Full solve, repeat 2 | 781,717 | 822,868 | +41,151 |
| Each of 43 nested p-gather envelopes | 5,933 | 6,879 | +946 |
| Sum of those 43 envelopes | 255,119 | 295,797 | +40,678 |

All 14 shared scientific fields are bitwise identical across the four captures. The mode-dependent audit fields match their original expected values. Both original pair checks, mode-specific chemistry and trace gates, frozen stopping/refresh stats, and common-origin repeat timing checks passed locally. No signed-zero normalization, tolerance change, compiler invocation, or capture retry was used.

The p-gather rows are partial interval diagnostics. They exclude preparation, x gathers and scalar reductions, and include scheduling/waiting. Their difference must not be described as pure network cost or an additive causal decomposition of the whole-solver difference.

All 168 retrieved files passed SHA-256 verification. Evidence archive SHA-256: `2cf86a9774f3d62d484be1d81b155a1e9eec6a165fe4474c91b0de40c81f46f5`. Results are in `analysis-v1/analysis.json`, `comparisons.csv` and `gather_events.csv`; raw captures, logs and the shared build are in `evidence-v1`. No campaign failure record is present. `INDEPENDENT_REVIEW.md` records the separate review.

The practical next step is a multiple-row control and a same-ownership sparse halo, not a performance claim for this legacy exact route. The new host-only packing module in `../multirow_v1` passed 11 tests, including bitwise input reconstruction and equality with qualified captured input hashes. Device transfer, multirow arithmetic, convergence and timing have not yet been tested.

## Question and scope

Compare `solve_control` and `solve_exact` inside the same qualified M3 `allbuffers` image after the local buffer-clear optimization. The measured case remains CHO105 frame zero on 15-by-7 PEs in the Fabric Simulator. The added phase profiler is disabled; the existing scientific checks and traces remain.

This is the legacy M3 Gate C exact 2-D owner-word allgather path. It does not test every later split/batched/co-packed variant or a new sparse halo. Both paths still retain full-vector staging. The current experiment does not resume any M4/Run003 sealed campaign.

The fixed order is `0-control`, `1-exact`, `2-exact`, `3-control`. Each uses a fresh runtime process, identical matrix/RHS/predictor bits, the same precision, Jacobi preconditioner, convergence thresholds, refresh policy and charge checks. Only the chosen solve entrypoint differs. No compilation is performed.

## Implementation and provenance

`build_driver.py` derives `generated-v1/run_matched_paths.py` mechanically from the frozen control driver. `generated-v1/driver.diff` and `driver_operations.json` record nine explicit changes: entrypoint/validator selection, a restricted CLI, guards, and accurate metadata. Six offline tests verify control/exact selection, unchanged solver/copy/capture operations and exact byte reversal. The original driver remains untouched.

- Parent zero-fill package manifest: `60e46123e5763670f0340f0fedc6a4b5284c3292198407eb326b0395d449e4a3`.
- Qualified shared post-load image: `ce5d89b374892576240c690090bd5a2746e2c3ec8751f689e4216ad66f5b94fe`.
- Original pre-load image: `b2977a36d7e31897a265998a6ba9597493840fd709addb8e61264235876361cc`.
- New driver: `26756e4b91e296d1a7cab76d1b3099810f955493b07d210ca97c6cebeff3319f`.
- New package: 282 files, 5,624,450-byte archive, SHA-256 `726b856dcc6ebc1538881615e00105787d7718c35499db608c89b1f0ac9c6944`.
- New package manifest: `6d58216f8d7a7dab458471b58d2a13328d840591781c4d8f1f9c6460da763b1f`.
- SDK image SHA-256: `4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a`.

The complete 126-file qualified image, including its three identified SDK-generated support ELFs, is copied into the fresh package without byte changes. The new controller replaces only the inherited orchestration file inside the new package; parent package files and previous evidence are preserved. The package includes exact parent analysis, build manifest, source manifest and materialization-reconciliation copies.

Remote namespace: `/home/ubuntu/qeq-matched-paths-20260905-v1`. Detached worker PID 7765 was launched at 2026-09-05 17:05 UTC. Before launch, the host had no visible compiler/simulator process and about 8.9 GiB free space. All 282 uploaded file identities, the shared build hash and SDK image hash passed preflight. The controller checks the full build before and after every capture, stops on failure, never retries, and creates exclusive capture/log files. No prior remote namespace is modified.

## Validation and retrieval

The analyzer uses the unchanged original mode-specific scientific validators and both original matched-pair checks. It requires strict bitwise parity of all 14 shared scientific fields; `path_audit` is checked separately against `[0,43,43,0,0]` for control and `[1,43,0,43,0]` for exact. No signed-zero canonicalization is allowed. Both repeats must preserve scientific state and corrected per-PE/gather timings after one common origin shift.

Whole-solver cycles are `max(corrected end) - min(corrected start)`. The 43 nested `gather_p` envelopes exclude buffer preparation and other communication. They include scheduling and waiting and are not pure network latency or an additive whole-solver decomposition.

The local analyzer checks source/package/build/input identities, successful completion, capture/log identities, path selection and no-failure records. Its 13 matched-path tests and nine reused timing tests passed before the result analysis. A two-repeat simulator check is not a hardware confidence interval.

The completed retrieval and analysis used these commands; rerunning requires fresh output names and must preserve the existing evidence:

```text
python -B profiling_20260905/matched_paths_v1/retrieve.py
python -B profiling_20260905/matched_paths_v1/analyze_matched_paths.py --root profiling_20260905/matched_paths_v1/evidence-v1 --package-root profiling_20260905/matched_paths_v1/package-v1 --output profiling_20260905/matched_paths_v1/analysis-v1
```

Do not relaunch the worker or overwrite an existing capture if a connection response is ambiguous. Inspect `launcher.log`, `completed.json` and `failure.json` read-only. An earlier captured failure is preserved rather than cleaned up.

## Decision rule

Report the measured direction, magnitude and repetitions, including a negative result. A faster result here would apply to this particular matched legacy pair and small simulator case. A slower result would limit this route, not rule out all sparse communication designs. Publication novelty, larger genuine systems, additional frames, and physical hardware remain unestablished.

The next architectural step is the separate host-only multiple-row packing foundation and the control/halo design in `../MULTIROW_DESIGN_REVIEW.md`. No multiple-row device execution is part of this campaign.
