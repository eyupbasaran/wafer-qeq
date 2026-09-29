# Experiment 001 summary

| Case | N | RHS status | q status | Iterations | Max charge error | Fresh residuals | Simulator cycles |
|---|---:|---|---|---:|---:|---|---:|
| diagonal-one-iteration | 4 | ['converged', 'converged'] | valid | 1 | 3.973643e-08 | [1.3328003749250113e-07, 2.1073424255447017e-08] | 7078 |
| diatomic-exact | 2 | ['converged', 'converged'] | valid | 2 | 4.635917e-08 | [5.057621821307283e-07, 9.06402249678704e-08] | 4888 |
| fixed-hardness-chain-16-frame-0 | 16 | ['converged', 'converged'] | valid | 4 | 2.682864e-07 | [1.1466195713681113e-05, 1.4486720222489279e-06] | 116091 |
| fixed-hardness-chain-32-frame-0 | 32 | ['converged', 'converged'] | valid | 4 | 4.416658e-07 | [1.6947283912008895e-05, 2.223560890823971e-06] | 373167 |
| fixed-hardness-chain-8-frame-0 | 8 | ['converged', 'converged'] | valid | 3 | 3.448481e-06 | [9.539237086926878e-05, 3.324446771368321e-06] | 27087 |
| independent-mask-8 | 8 | ['converged', 'converged'] | valid | 1 | 3.688363e-09 | [0.0, 5.390225437085726e-08] | 14485 |
| spectral-stress-kappa-1e+02 | 16 | ['converged', 'converged'] | valid | 55 | 2.691831e-06 | [2.949398402049142e-05, 2.8294657297360916e-05] | 1016399 |
| spectral-stress-kappa-1e+04 | 16 | ['max_iterations', 'max_iterations'] | linear_solve_failed | 1024 | n/a | [6.284929734789383e-05, 0.0002344473877830574] | 18730142 |
