# Paired CG versus BiCGStab SPD scaling summary

| Case | Pair | z | N | Iter. CG/BiCG | SpMV CG/BiCG | Reductions CG/BiCG | Cycles CG/BiCG | CG/BiCG cycle ratio | BiCG/CG speedup | Pair valid |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| fixed_4x6_z4 | 20260720T132428Z-5aa209e9 | 4 | 96 | 9/6 | 10/13 | 19/31 | 47561/61970 | 0.767484 | 1.30296 | yes |
| fixed_4x6_z8 | 20260720T132505Z-68f173a7 | 8 | 192 | 9/6 | 10/13 | 19/31 | 59180/77222 | 0.766362 | 1.30487 | yes |
| fixed_4x6_z16 | 20260720T132548Z-08f36852 | 16 | 384 | 10/6 | 11/13 | 21/31 | 90811/107723 | 0.843005 | 1.18623 | yes |
| fixed_4x6_z32 | 20260720T132644Z-660941dd | 32 | 768 | 10/6 | 11/13 | 21/31 | 141961/168726 | 0.84137 | 1.18854 | yes |

Each row is one matched simulator pair. Compile and host-wall fields are retained in the solver CSV but are not used to rank solvers.
