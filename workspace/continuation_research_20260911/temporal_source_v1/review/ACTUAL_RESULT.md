# Temporal lineage and observable audit: PASS

The saved-only audit completed once with normal process termination (3.578125 process CPU seconds, 3.628565 outer wall seconds). The result is `actual-v1/result.json`, SHA256 `184f8a666d007bbc02ea347c4b419a6e0369fb7362462a0fe1fc028f4334f736`.

All 20 atom/history prefixes and 19 consecutive history links passed. Both predictors matched the independently reconstructed FP64 expression bit-for-bit for all 120,000 values. The stock/exporter dumps matched bytewise and as parsed observations at zero and 997–1016. Both retained old observations, zero and 1000, also matched. Twelve thermodynamic observations matched. Maximum absolute total charge was approximately 3.81e-13 e.

The following are **source auxiliary matvec counts**, including each solve's initial residual product. They use the source's FP64 recurrence, genuine extrapolated histories and source stopping rule. They are not FP32 solver results, cycle measurements or a quality-matched speedup comparison.

| Step | Source s matvecs | Source t matvecs |
|---:|---:|---:|
| 997 | 15 | 10 |
| 998 | 15 | 7 |
| 999 | 15 | 10 |
| 1000 | 15 | 7 |
| 1001 | 16 | 10 |
| 1002 | 16 | 8 |
| 1003 | 16 | 10 |
| 1004 | 15 | 7 |
| 1005 | 15 | 10 |
| 1006 | 15 | 8 |
| 1007 | 15 | 10 |
| 1008 | 15 | 7 |
| 1009 | 15 | 10 |
| 1010 | 15 | 8 |
| 1011 | 15 | 10 |
| 1012 | 16 | 8 |
| 1013 | 16 | 10 |
| 1014 | 15 | 8 |
| 1015 | 15 | 10 |
| 1016 | 16 | 8 |

This gate does not inspect the sparse edge section, qualify matrix values, verify source true residuals, certify SPD or establish physical accuracy/equilibrium. Full sparse qualification remains necessary before the window enters candidate experiments. Step 997 prehistory is an authenticated observation of the live fix; its preceding four solves are outside this capture.
