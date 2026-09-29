# Backend records

| Case | Backend | Iter | Cycles | Runtime (us) | Fresh rel. residual | Backward error | Probe |
|---|---|---:|---:|---:|---:|---:|---|
| fixed_4x6_z4 | collectives_2d | 6 | 105511 | 124.131 | 3.121e-04 | 8.664e-05 | True |
| fixed_4x6_z4 | sdk_allreduce | 6 | 63775 | 75.029 | 3.121e-04 | 8.664e-05 | True |
| fixed_4x6_z8 | collectives_2d | 6 | 120759 | 142.069 | 6.887e-04 | 2.344e-04 | True |
| fixed_4x6_z8 | sdk_allreduce | 6 | 79122 | 93.085 | 6.887e-04 | 2.344e-04 | True |
| fixed_4x6_z16 | collectives_2d | 6 | 151268 | 177.962 | 9.753e-04 | 2.681e-04 | True |
| fixed_4x6_z16 | sdk_allreduce | 6 | 109839 | 129.222 | 9.753e-04 | 2.681e-04 | True |
| fixed_4x6_z32 | collectives_2d | 6 | 212259 | 249.716 | 8.730e-04 | 2.460e-04 | True |
| fixed_4x6_z32 | sdk_allreduce | 6 | 171257 | 201.479 | 8.729e-04 | 2.459e-04 | True |
