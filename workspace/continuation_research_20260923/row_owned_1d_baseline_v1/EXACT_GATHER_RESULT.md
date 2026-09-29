# Exact gather: matched single-operator result

Replacing the zero-filled SUM-allreduce gather with the exact-copy row/column exchange reduced the matched simulator interval from **661,728 to 502,320 cycles**, with all **3,000 output words bitwise identical**. This is a measured **24.09% cycle reduction**, or a **1.3173× ratio** of baseline to exact-gather cycles, for this one accepted Hq operation.

Both arms use the same frame997 represented FP32 matrix, seed0 permutation, fixed near-converged q55 input, 40×25 ownership, three complete CSR rows per owner, forward Neumaier row arithmetic, validation and five simulator threads. Each arm contains one cold SDK session and one H operation. This establishes a concrete operator implementation improvement on the tested case. It does not establish a full-solver speedup or a physical-hardware result.

## Independent timing and output check

| Matched arm | Root start | Root end | Difference |
|---|---:|---:|---:|
| SUM-allreduce gather | 11,115 | 672,843 | 661,728 cycles |
| Exact-copy gather | 11,102 | 513,422 | 502,320 cycles |

The raw timestamp triples are `[11115,0,0] → [17483,10,0]` and `[11102,0,0] → [54670,7,0]`, decoded as little-significance-first 16-bit words. The SDK column-major wire arrays independently decode to the saved capture arrays. All nonroot timestamp words are zero. The difference is 159,408 cycles; the percentage uses the baseline interval as its denominator.

The timestamp hooks are byte-identical: baseline kernel lines 140–144 and exact kernel lines 448–452. The shared allreduce module calls the hook immediately before the root broadcast at lines 482–489. Thus the interval includes the READY broadcast, zero-fill, gather, row arithmetic, local validation and DONE reduction up to its root broadcast. It excludes initial CSR validation/PRECHECK, the DONE broadcast/completion tail, host transfer and session startup. It is not a pure gather timer.

Raw input and output words were compared independently across both captures. The common q55 input hash is `91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa`; the common output hash is `8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60`. Both preserved independent numerical audits pass unchanged gates: projected product error 1.87061e-7 and host FP64 residual proxy 3.59862e-7, each below 5e-7. This proxy does not prove device-side solver stopping.

## Host waiting is a different measurement

The first post-launch D2H took 1,335.90 seconds in the baseline and 1,189.12 seconds with exact gather. It can include queued H execution, protocol waiting and input-vector transfer. It is not isolated compute time. Later readbacks took 990.24 and 974.22 seconds; eight sampled full-vector replicas account for 872.15 and 858.80 seconds of those totals. The complete driver sessions took 2,432.69 and 2,267.78 seconds. These host durations must not replace the device-cycle comparison or be extrapolated into a full-solver runtime forecast.

## Source and evidence binding

The compiled source manifests are `source_tools/candidate-v1/manifest.json` (`3f75ffd7…a6ac98`) and `exact_gather_operator_v1/candidate-v1/manifest.json` (`efb3d9c0…5fb2580`). Exactly one of 1,004 source files changes: `kernel.csl`. The other 1,003 files, including the layout, both SDK collective files and all 1,000 matrix modules, remain identical. The CSR validator, scalar FP helpers, complete-row arithmetic and timestamp callback bodies were independently compared and are identical. Both source/kernel identities were joined to their actual compile receipts.

The completed comparator is `exact_gather_comparison_v1/result-v1.json`, SHA `7d2df17644b127f4b4e637d15cee526635b61c244b1a185de765dc998ba63143`. It passed its bounded capture with returncode 0 and known termination. Its source hash is `cc78e39d304376aa0fec05fbbc8ce0efd66235f426a4e9a0bb438c1f0426bf0f`.

The exact-gather runtime receipt is `89403aecb10791d1b0d8e588d8a66d1a7e0ed2181ddd3c15bb23ac97361b6549`; its accepted final audit is `74e46fd10f4ace5b29191c555aed61be9fc086122d2df736470b626e69428f19`. The exact receipt is acknowledged, the shutdown timer is cancelled, and the ACK reports no live compiler/container/simulator process. The matched baseline receipt is `e97664e914cf54fa16d130ad0e3401a274578cac61be70a9103272b1f112dacc`.

## Limits and next decision

This is one accepted simulator run per arm on one matrix/checkpoint, with no measured variability. Eight vector replicas were read, not all 1,000; `complete_gather_verified` and `complete_runtime_matrix_persistence_verified` remain false. The full 3,000-word output equivalence and numerical screen are narrower, directly supported claims. No native full solve, general matrix coverage, hardware speedup or new collective algorithm is established by this result.

The next useful measurement is an independently accepted resident solve with paid startup and matched arithmetic/validation policies. The one-H result alone does not determine its H count, convergence or end-to-end advantage. This note was produced by local saved-evidence inspection only; no new scientific run or SSH connection was made.
