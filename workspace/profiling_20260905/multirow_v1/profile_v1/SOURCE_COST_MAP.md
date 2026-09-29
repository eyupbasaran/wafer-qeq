# Source-grounded interpretation aid

This is a static source map, not a measured decomposition or cycle prediction.

Reference: `../device_v1/package-v1/repo/experiments/006_cho105_sparse_wse/pe_multirow_control.csl`, SHA-256 `f0d11f33759857b43f7ff41e41541f3a245d365a74f7c58ec5e186c08ae325ea`.

| Work | R3 change per PE | Fixed work per PE/call | Original lines |
|---|---|---|---|
| Gather preparation | Inserts up to six owned FP32 values instead of two | Clears and communicates the same 210-lane vector | 275-291 |
| Fused two-RHS SpMV | Traverses three ordered ELL rows sequentially; slot count is the sum of owned row lengths | Same operations per row; same 105 global rows | 254-271 |
| Direction/Ap tracing | Writes six values per event instead of two | Mask, path counter and six timestamp words | 324-362, 513-519 |
| Scalar preparation | Forms three rows' contributions, with extra local FP32 additions and checks | 16-lane clear and the same scalar collective lengths | 212-250, 373-426, 523-546, 807-832 |
| Solver vector operations | Applies updates, Jacobi, direction, residual and charge work to three owned rows | Global row count, scalar decisions and callback structure | 610-641, 728-757, 889-926, 969-1012, 1080-1096 |

Trace-buffer clearing grows with R but occurs before the whole-solve start timestamp (1285-1297). Initial owned-row input validation occurs inside the timed interval (1345-1375). Final owned-row status bookkeeping occurs after its end timestamp (295-308).

R3 increases sequential work per PE while reducing the PE count and changing collective topology. The global row arithmetic is not tripled. Collective phase durations also include scheduling and rank waiting. A valid phase profile is needed before assigning the observed slowdown to any of these contributors.

## Static identity-layout slot counts

The hash-verified parent captures have identical canonical row-length arrays: 4,148 off-diagonal ELL slots plus 105 diagonal entries. These are executed storage-slot counts, including union slots whose value is zero in frame zero; they are not the matrix's mathematical nonzero count.

| Per physical PE | R1, 105 PEs | R3, 35 PEs |
|---|---:|---:|
| Minimum slots | 11 | 64 |
| Mean slots | 40.5048 | 121.5143 |
| Maximum slots | 67 | 196 |
| Population coefficient of variation | 0.3807 | 0.3642 |
| Maximum divided by mean | 1.6541 | 1.6130 |

R3's heaviest PE is rank 23 at (2,3), owning rows 69,70,71 with 66,64,66 slots. R1's heaviest is rank 86 at (11,5), owning row 86 with 67 slots. R3's mean load is exactly triple and its maximum is 196/67=2.9254 times R1's. Its relative imbalance is slightly lower. These static quantities do not establish a cycle-level cause or bypass the profiling-overhead gate.
