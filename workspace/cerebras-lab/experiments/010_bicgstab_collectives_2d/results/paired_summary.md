# Paired collective-backend comparison

A speedup above 1 means `collectives_2d` was faster. All ratios use device cycles.

| Case | Iter | SDK cycles | collectives_2d cycles | c2d / SDK | SDK / c2d speedup | Cross-solution L∞ | Valid |
|---|---:|---:|---:|---:|---:|---:|---|
| fixed_4x6_z4 | 6 | 63775 | 105511 | 1.6544 | 0.6044 | 1.907e-06 | True |
| fixed_4x6_z8 | 6 | 79122 | 120759 | 1.5262 | 0.6552 | 1.526e-05 | True |
| fixed_4x6_z16 | 6 | 109839 | 151268 | 1.3772 | 0.7261 | 1.526e-05 | True |
| fixed_4x6_z32 | 6 | 171257 | 212259 | 1.2394 | 0.8068 | 9.155e-05 | True |
