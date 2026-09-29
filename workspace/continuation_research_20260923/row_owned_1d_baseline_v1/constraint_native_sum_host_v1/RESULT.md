# The accepted host outcome survives the SDK SUM association

The one fixed frame997/seed0 run completed normally and passed the independent
FP64 endpoint gates. It required52 updates, five accurate checkpoints and57 H
products, matching the earlier NumPy-SUM residual-update control.

| Endpoint quantity | NumPy SUM control | Source-defined SUM control |
|---|---:|---:|
| Projected relative residual | 3.53294e-7 | 3.62043e-7 |
| Maximum charge error | 3.36415e-7 | 4.05060e-7 |
| Scaled neutrality | 5.53976e-9 | 2.61769e-9 |

Both have262 logical SUM lanes and205 prospective phases. The latter count
excludes native guard/status/transport costs. No native-call or timing saving
is established. The source-defined control includes local three-row left sums,
the40-wide SDK row order and25-high column order. Six source/oracle tests passed,
including exact agreement on three benchmark lanes and12 adversarial full vectors.

The saved endpoint and source/trace census audit passed. Full numerical recurrence
replay for this arm remains a separate check. The model does not reproduce CSL
division, square root, task execution or native timing. This remains one cold
water3000 frame and an established2001 constrained-CG method.

Plan SHA:b938295e5f1bb1aa4112d3de6520c6aa10dd0ea914e12fa01d03b00c390cafbb.
Result SHA:7fac942905bbe62eeb62e3b829374624b6c57a8a86c4da20f825f9c1813391ef.
The one run took9.09operational host seconds under the120s watchdog; no retry.
