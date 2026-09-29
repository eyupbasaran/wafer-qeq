# Directional Kahan-local screen passed with a smaller margin

All twelve fixed host cases passed the unchanged numerical screen. Twelve small
arithmetic/ownership tests passed before the single bounded run. No native
candidate was edited, compiled or executed.

The exact tested arithmetic is:

1. Separately rounded FP32 products feed independent north/south Kahan states.
2. Each direction returns its stored sum s alone. Its Kahan correction c is
   not a positive low component and is not added or subtracted at finish.
3. A fresh Neumaier state consumes exactly sN and sS, then returns FP32(s+c)
   as one block partial.
4. The owner uses Neumaier on all forty block partials and returns FP32(s+c).

The model preserves descending north and ascending south traversal, the two
fixed own-chunk assignments, and ascending/descending owner orders. All matrix
terms are counted exactly once in a direction and block.

| Fixed q55 grouping | Projected product error | Host FP64 residual proxy |
|---|---:|---:|
| Own chunk north; owner ascending | 3.5666901747e-7 | 4.6515435258e-7 |
| Own chunk north; owner descending | 3.5666901747e-7 | 4.6515435258e-7 |
| Own chunk south; owner ascending | 3.6103559543e-7 | 4.6858012405e-7 |
| Own chunk south; owner descending | 3.6103559543e-7 | 4.6858012405e-7 |

The maximum projected product error across q48/q54/q55 and all four groupings
is 3.6504031035e-7, below the unchanged 5e-7 budget. All fixed endpoint/proxy
classifications pass the existing auditor. The worst q55 proxy is approximately
3.142e-8 below its 5e-7 threshold, so the observed margin is smaller than the
prior directional Neumaier/Neumaier model's q55 proxy of 4.1074334203e-7.

The earlier nondirectional mixed-stage screen did not represent this exact
north/south finalization; its numerical margin must not be transferred here.
Agreement of the two owner orders in these outputs is an observation, not a
general order-independence claim. Mixed native own-chunk choices, task
interleaving, instruction fusion and actual device projection/norm arithmetic
remain untested by this model.

This result supports a separately qualified implementation option if needed.
It establishes no native speedup, compiled-memory saving, native accuracy,
complete solver behavior or novelty. Both variants still require the same
declared correction arrays; different instructions can change actual fit.

## Evidence

- `result-v1/result.json`, SHA256
  `b780855d18567dfaabe17bb1be4e503fb24ee8dfb23038e627d7ed585046b911`.
- Frozen `model.py`, SHA256
  `aa4e4324898733b11eea3b91f7f971f87d812e2a2d01efcf5294fe8deda56911`.
- `result-v1/modeled-products.npz`, SHA256
  `019593ba91d5211b632575168b6c38b3ca117c823c7263c7dc1f6c34d929c3fe`.
- `result-v1/directional-counts.npz` retains term accounting.
- `result-v1/q55-directional-states.npz` retains north/south sums, Kahan
  corrections and emitted block partials. Corrections are diagnostic only.
- `tests-v1`: twelve tests passed, including an adversarial example that
  distinguishes the correct two-word finish from incorrectly adding Kahan c.
- `execution-v1`: one child, exit 0, known terminated; 3.7914 seconds wall and
  3.7344 seconds CPU under the120-second watchdog. These are operational costs,
  not accelerator performance measurements.

Prior source, tests, results, reports and presentation versions are untouched.
