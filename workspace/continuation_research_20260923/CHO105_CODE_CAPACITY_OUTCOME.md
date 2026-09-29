# Outlining FP32 helpers: measured code-capacity trade-off

23 September 2026. This is an engineering result on one complete CHO105 frame-zero cold solve, using the SDK Fabric Simulator. It is not a publication claim or a hardware benchmark.

| Measure | Accepted centered parent | Only fp_add/fp_mul outlined |
|---|---:|---:|
| Maximum compute-PE executable text | 39,316 B | 33,016 B |
| Maximum compute-PE allocated low-memory end | 44,384 B | 38,080 B |
| Resident solver interval | 4,963,799 cycles | 5,223,310 cycles |
| Useful Hessian products / physical traversals | 97 / 51 | 97 / 51 |
| Final independent projected residual | 2.1222044839e-7 | 2.1222044839e-7 |
| Maximum charge error against reference | 2.3059606913e-7 | 2.3059606913e-7 |

The prescribed 6,144-byte code-saving gate passed: 6,300 bytes of executable text were saved (16.024%). The resident interval increased by 259,511 cycles (5.228%). Every returned non-clock logical terminal array matched bit for bit, including q, scalar state, counters, and all CSR payloads. This does not establish whole-trajectory identity or peak dynamic stack use.

The unchanged gates accepted both solves: online residual target 5e-7; independent residual and charge-error gates 1e-6; scaled-neutrality gate 2^-24. Initial and final complete CSR readbacks matched. Clocks cover the same root-PE startup collective through final consensus and exclude host transfers and the local initialization preceding the initial timestamp. One observation per arm; no statistical speedup claim.

Decision: retain this as a memory-saving option when capacity is limiting. Keep the original centered implementation as its faster same-formulation baseline. No larger problem fit has been demonstrated. This standard compiler transformation is not a novel solver or a paper contribution by itself. The separate projected solver remains faster on this development case.

Evidence:

- Runtime receipt: `524aa965f054fdd714628c1e86c7c1459d8695285f158679792915404dbe9934` (126 preserved files; closed and acknowledged, shutdown cancelled).
- Native final audit: `a7c4edec6f2aaab57eb7fb043a4c97ceea9a6b9945c8961dd34452978a753d13`.
- Matched comparison: `row_owned_1d_baseline_v1/cho105_full_v1/helper_outline_runtime_comparison_v1/result-v1.json`, SHA `6dea714563e7efc531620e824f511155aa9582d6567844a49667c89214eea445`.
- Candidate and compile receipt: `75df98194c897b304d81012c5f8f39637b253b9cc601c9d1f1512ead5c3d471e`, `bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289`.

