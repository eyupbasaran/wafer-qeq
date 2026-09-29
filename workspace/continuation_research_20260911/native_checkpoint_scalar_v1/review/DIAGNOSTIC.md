# Saved B scalar mismatch: first divergence at numerator sqrt

Read-only post-run inspection, with no oracle/arithmetic replay, H product,
solver, reference, or device rerun. Native epoch 2 is B, `hybrid-1010-03`.
The native NPZ and stored host case were authenticated against the existing
device/host audit custody maps before reading their scalar words.

Only scalar indices 4 and 6 differ, each identically on all 64 PEs (128 words):

| Index | Field | Observed bits / decimal rendering | Expected bits / decimal rendering |
|---|---|---|---|
| 4 | numerator `num` | `0x38854d50` / 6.356334779411554e-05 | `0x38854d51` / 6.356335507007316e-05 |
| 6 | `eta` | `0x350a6383` / 5.155381472832232e-07 | `0x350a6384` / 5.155382041266421e-07 |

Both observed words are one adjacent positive-binary32 step below the expected
word. All four means, denominator, and xi match exactly. All global packet
words match, including numerator-square input `0x318ad2da`
(4.040299650398538e-09) and denominator-square input `0x466d86c4`
(15201.69140625). The denominator output is `0x42f6971d`
(123.2951431274414) on both sides.

Thus the first observable arithmetic divergence is the numerator `sqrt32`
result, whose reviewed source calls SDK `math_lib.sqrt` on the exact matching
phase-3 global input. This localizes the discrepancy to that sqrt boundary; it
does not independently isolate the SDK implementation versus its lowering.
The later eta discrepancy follows a changed numerator. This read-only check
does not newly qualify division with that changed input.

The existing audit reports exact vector/local/global/gate fields for B and
all fields for A/A. B remains rejected on both sides: flags `[1,0,1,0]`.
The prospective exact-bit qualification remains **failed** despite no decision
flip. No tolerance relaxation or remedy is implemented here.

Custody:

- Native `runtime-output/raw/epoch-02.npz`:
  `3d0d318b93f707d41bb1c14b62247ac01eedec7ba15041307c00c9eceb847650`.
- Stored `host/evidence-v1/hybrid-1010-03.npz`:
  `dc4ca6960368b2b8ebb89d41f014965c4a7c2f3d4425b953cc6119dfdba47303`.
- Accepted host audit:
  `6c1fd43a76ae7b6b445ba511fb586ef178f897bc3656268282b60dde12da56bc`.

All original captures, failed exact audit, and frozen audit/source code remain
unchanged.
