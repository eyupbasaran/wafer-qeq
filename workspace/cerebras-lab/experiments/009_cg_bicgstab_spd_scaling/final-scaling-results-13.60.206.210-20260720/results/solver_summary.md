# CG and BiCGStab solver-level scaling summary

| Case | Pair | Solver | z | N | Iter. | SpMVs | Reductions | Cycles | Device us | Fresh rel. L2 | Backward error | Success |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| fixed_4x6_z4 | 20260720T132428Z-5aa209e9 | cg | 4 | 96 | 9 | 10 | 19 | 47561 | 55.9541 | 0.000437608 | 0.000104759 | yes |
| fixed_4x6_z4 | 20260720T132428Z-5aa209e9 | bicgstab | 4 | 96 | 6 | 13 | 31 | 61970 | 72.9059 | 0.000312145 | 8.66318e-05 | yes |
| fixed_4x6_z8 | 20260720T132505Z-68f173a7 | cg | 8 | 192 | 9 | 10 | 19 | 59180 | 69.6235 | 0.000934392 | 0.000287029 | yes |
| fixed_4x6_z8 | 20260720T132505Z-68f173a7 | bicgstab | 8 | 192 | 6 | 13 | 31 | 77222 | 90.8494 | 0.000688697 | 0.000234418 | yes |
| fixed_4x6_z16 | 20260720T132548Z-08f36852 | cg | 16 | 384 | 10 | 11 | 21 | 90811 | 106.836 | 0.000757959 | 0.000267363 | yes |
| fixed_4x6_z16 | 20260720T132548Z-08f36852 | bicgstab | 16 | 384 | 6 | 13 | 31 | 107723 | 126.733 | 0.000975346 | 0.000268104 | yes |
| fixed_4x6_z32 | 20260720T132644Z-660941dd | cg | 32 | 768 | 10 | 11 | 21 | 141961 | 167.013 | 0.000702141 | 0.000321721 | yes |
| fixed_4x6_z32 | 20260720T132644Z-660941dd | bicgstab | 32 | 768 | 6 | 13 | 31 | 168726 | 198.501 | 0.000872952 | 0.000245925 | yes |

Device microseconds are the cycle count divided by the 850 MHz reference clock; they are not an independent timing observation.
