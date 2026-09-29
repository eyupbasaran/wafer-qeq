# Temporal predictor screen: useful standard control, native window still fails

The fixed two-sequence FP32 screen completed once in36.7384outer wall seconds,
exit0, known termination, no retry. Seven predictor tests passed before the
candidate work. All40returned endpoints meet the unchanged posthoc represented
residual<=1e-6, max charge error<=1e-6 and scaled-neutrality<=2^-24 gates. Both
complete candidate sequences finished and were saved before any reference data
were opened. Full independent recurrence replay was not performed.

| Own-history predictor | Paid bootstrap H | Evaluation H,16frames | Evaluation H/frame | All20frames H |
| --- | ---: | ---: | ---: | ---: |
| Previous charge, preserved control |208|803|50--53|1011|
| Linear charge, preserved control |203|745|45--47|948|
| Quadratic charge, new |194|621|38--41|815|
| Cubic charge, new |194|566|34--38|760|

The cubic rule saves24.03%of evaluation H applications relative to the existing
linear control, or19.83%including paid bootstrap. These are logical operator
counts, not execution-time improvements. Ordinary and compensated H calls have
different costs; predictor arithmetic, stored history, transfers and controller
cost remain relevant. Extrapolation is a standard technique, with no algorithmic
novelty claim.

The first evaluation frame1001 requires38H with quadratic and35H with cubic.
Both fail the prospectively frozen<=12H native-feasibility screen. Later frames
also remain above it. Do not increase predictor order adaptively or choose a
lucky frame. This closes the proposed temporal shortcut for the present native
window; it does not prove other histories, integrators or systems cannot help.

Worst endpoint metrics over all20frames:

| Predictor | Relative projected residual | Max charge error | Scaled neutrality |
| --- | ---: | ---: | ---: |
| Quadratic |4.717797918e-7|4.393655098e-7|2.909803464e-8|
| Cubic |4.291153624e-7|3.899128836e-7|2.616422613e-8|

At first evaluation, online initial residual is approximately0.00102729for
quadratic and0.00034251for cubic. Thus higher-order prediction improves the
initial guess but still leaves substantial correction work. FP32 history noise
can be amplified by these coefficients; this limited successful sequence is
not a stability theorem or chemical/MD accuracy test. The20snapshots belong to
one previously used prescribed trajectory. Candidate charges did not drive it.

Candidate sources use the unchanged qualified original-order FP32 host core,
SciPy CSR Hp and full-row Kahan Hq. Current geometric/SDK native associations
differ. Neither these counts nor the all-endpoint pass predicts native behavior.

Evidence:

- `screen-capture-v1/result.json`: one180s-bounded process, PASS/rc0/terminated.
- `screen-result-v1/result.json`, SHA256
  `2cb96b918c4cb8a8d24421de0567ae5740e64d0e6215e1ee13d0ce23cd250825`.
- `screen.py`, SHA256
  `c4db35b680a91a6b0ae8e5a5103fa170dbd7e4c85d7a83b3c7a00d82428b1d3e`.
- `SCREEN_PLAN.md`, SHA256
  `99a97b126f2ad4fbdf2d84255df89d593ebfca70f00184873f7025785295e8a9`.
- Per-frame core traces and predicted/final q retained under
  `screen-result-v1/order-2` and `order-3`.

No remote operation, native compiler/runtime, source trajectory generation,
reference solve, threshold change, cleanup or VM operation occurred.
