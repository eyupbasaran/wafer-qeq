# Saved QEq observable sensitivity

All six predetermined endpoints were evaluated once and independently replayed.
The evaluator took 0.37 s; the independent saved-output audit took 0.51 s. Both
closed normally under 120-second bounds. No factorization, solver trajectory,
native operation, endpoint projection or tolerance change was performed.

The force below is **the negative coordinate partial derivative of the exported
QEq objective at fixed charge and cell**. It is not a full ReaxFF force or a
charge-response/MD validation. All differences use the original source-H64 reference.

| Saved endpoint | Signed raw energy gap (eV) | Quadratic term (eV) | Force-component RMSE (eV/angstrom) | Maximum atom force-vector error (eV/angstrom) |
| --- | ---: | ---: | ---: | ---: |
| Native ABI5, frame0 | +7.09033e-8 | 2.36058e-12 | 7.14493e-8 | 4.16894e-7 |
| Native ABI6, frame0 | +1.60709e-6 | 2.64981e-12 | 7.33936e-8 | 3.88547e-7 |
| Centered host, frame0 | +1.34712e-6 | 6.80461e-13 | 4.13365e-8 | 2.36178e-7 |
| Centered host, frame1 | +8.74448e-7 | 1.76120e-12 | 6.69436e-8 | 4.89303e-7 |
| Centered host, frame7 | -9.21715e-7 | 8.14659e-13 | 4.81264e-8 | 2.52130e-7 |
| Centered host, frame15 | -2.36368e-7 | 1.10490e-12 | 5.36931e-8 | 3.10996e-7 |

Absolute raw energy errors per atom range from 6.75e-10 to 1.53e-8 eV/atom.
The source-reference fixed-QEq-force component RMS is 0.03648–0.03738 eV/angstrom.
These are numerical magnitudes, not an established physical-accuracy threshold.

## The raw energy gap is dominated by the charge defect

For `e=q-q*`, the replay verifies

`deltaE = 0.5 e^T H e - lambda*sum(e) + e^T(Hq*+chi+lambda)`.

The last term is saved-reference roundoff. The signed neutrality contributions
for the table rows are respectively `+7.09009e-8`, `+1.60709e-6`, `+1.34712e-6`,
`+8.74446e-7`, `-9.21716e-7`, and `-2.36369e-7` eV. They dominate the quadratic terms.
The raw negative gaps on frames7 and15 do not show a better-than-reference solution.

Because the candidate charges are approximately, not exactly, neutral, adding a
constant `c` to every electronegativity changes the raw gap by `c*sum(e)`. Therefore
this raw gap is **not a gauge-invariant chemical-accuracy benchmark**. The quadratic
error contribution is invariant to that constant shift and is reported separately;
it is not described as a neutral-subspace optimum because raw q was never projected.
In particular, the larger raw ABI6 energy gap does not establish materially worse
physical accuracy than ABI5. The retained force errors are similar.

## Coefficient precision control and validation

Evaluating the represented-H32 reference under the original H64 model gives force
RMSE values of `1.70e-8`, `1.50e-8`, `1.04e-8`, and `1.51e-8` eV/angstrom for
frames0,1,7,15. Its quadratic energy contributions are `1.03e-13`, `1.03e-13`,
`6.03e-14`, and `9.15e-14` eV. This separates a nonzero coefficient-quantization
contribution from the saved solver endpoint error; it is not a new reference solve.

All 2,067/2,067/2,068/2,068 original half-edge records were retained. The independent
pair formula differs from exported coefficients by at most 4.66e-14 eV/e^2 and
the original matrix reconstructs bitwise. Recorded periodic displacement signs,
cell/cutoffs and distance margins passed. Toy central differences, action–reaction,
repeated-edge/self-image handling and the energy decomposition passed. A second
implementation used dimensional Horner evaluation, scalar edge loops and `math.fsum`
to replay the six endpoints and four H32-reference controls. No failure flags arose.

This shows that our already accepted endpoints have small errors in this specific
QEq contribution. It does not establish that 5e-7 stationarity is necessary, that a
looser policy would be adequate, or that full ReaxFF dynamics would be unaffected.
All four frames remain development examples. Existing acceptance results are unchanged.

Evidence: plan `9e02b7e5fe5f406c0b5ced5df7723a041a7c4ae3d73a625cd5b1507406d04a24`;
evaluation result `6ef051764afb03942215a7c72a972e931606cc859e87f0b64ff6b491b288b044`;
independent audit `d0a3922ce8cb5d9070dcb537bb1c94e9b9acc0d589d9db85b191e191a43c8d31`.
Raw q words, full force/error vectors and all retained reference vectors are in
`evaluation-v1/vectors.npz` (SHA `bf29cc4ebd31a1b6779bae0db2f8f0390d16425d3240f14e32c813a4f14adefc`).
