# BiCGStab results

| case_id | run_id | pe_grid | matrix_rows | matrix_nnz | condition_2 | iterations | convergence | final_xi | recursive_residual_l2 | recursive_relative_residual_l2 | recomputed_residual_linf | relative_backward_error | host_wse_linf_discrepancy | device_cycles | device_runtime_us | wall_seconds | sdk_success |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rectangle_4x6_z8 | 20260715T114640Z | 4x6 | 192 | 1136 | 8.67895699 | 6 | converged | 1.12776995 | 1.06196513 | 0.000688693942 | 0.317873001 | 0.000234418505 | 1.52587891e-05 | 77222 | 90.8494118 | 24.337524 | yes |
| square_5x5_z5 | 20260715T114607Z | 5x5 | 125 | 725 | 7.93984222 | 6 | converged | 0.280983359 | 0.530078634 | 0.000653038478 | 0.133586884 | 0.00014200453 | 7.62939453e-06 | 69223 | 81.4388235 | 23.738404 | yes |
