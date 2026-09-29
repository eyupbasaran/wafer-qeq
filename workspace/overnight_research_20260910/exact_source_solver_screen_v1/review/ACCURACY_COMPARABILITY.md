# Solver-screen accuracy and comparison review

The saved results support fewer scalar CG updates for the standard strength-six control. They do not yet establish faster computation or equal charge accuracy at the same auxiliary residual tolerance.

Independent review verified all 36 result/vector hashes, recorded operator/preconditioner counts, encountered positive curvatures and true residuals. Recomputed residuals matched the saved arrays exactly. Four Jacobi/strength-six RHS pairs were checked against the preserved direct reference; details are in `accuracy-v1/result.json`. No new solve or parameter search was performed.

| Method | Auxiliary relative tolerance | Separate s/t updates | Maximum charge error versus KKT reference |
|---|---:|---:|---:|
| Jacobi | 1e-6 | 44 / 34 | 2.12147e-6 |
| Strength-six | 1e-6 | 33 / 25 | 1.04199e-5 |
| Jacobi | 1e-8 | 58 / 50 | 2.93405e-8 |
| Strength-six | 1e-8 | 44 / 37 | 4.89384e-8 |

At 1e-6 the strength-six charge error is about 4.9 times larger. All four pairs are essentially neutral, so neutrality alone would conceal the difference. These are numerical errors in the source model's charge units, not measured chemical errors.

## Charge algebra and reference independence

The authenticated raw convention is `Hs=-chi`, `Ht_raw=-1`. Define `u=sum(s)/sum(t_raw)`, `lambda=-u` and `q=s-u*t_raw`. With true residuals `r_s=-chi-Hs` and `r_t=-1-Ht_raw`,

`Hq + chi + lambda*1 = -r_s + u*r_t`.

The saved pair calculations use this sign convention correctly. The identity agreed within 4.1e-14 in the four checks. Different residual directions and cancellation in the combination explain why a shared auxiliary residual threshold need not imply a shared charge error.

The preserved reference uses SuperLU on H for the auxiliary vectors and a separate augmented-KKT factorization for q. Their charge agreement is approximately 5.3e-15; the canonical KKT stationarity residual is approximately 5.4e-14. This is an independent numerical-solver cross-check. Both calculations share the same qualified operator and source data, so they do not independently validate the chemical model. Successful LU also supplies no SPD certificate.

## Common gate required before a device comparison

Freeze a **model-level charge-accuracy contract** before observing device results:

- `max_i |q_i-q_reference_i| <= tau_q`, in charge units.
- `|sum(q)-Q| <= tau_Q`, using a specified accumulation precision.
- A common scaled KKT stationarity/backward-error bound `tau_K`, evaluated from the true residual, with the same norm and denominator.

Choose the thresholds for the intended scientific use with the supervisors. The present evidence does not justify calling any particular charge tolerance physically sufficient. Energy/force or trajectory sensitivity against a tighter reference is required for that stronger claim. Do not choose thresholds retrospectively just to make one method pass.

For the current device operator, build the numerical reference for the identical H32 coefficients; separately report the H32-versus-H64 model/quantization error. If the scientific target is H64 source accuracy, the total error against that source reference must satisfy the common budget. The present CPU 1e-8 auxiliary threshold is not evidence that an FP32 device solver can attain it.

Report both separate scalar counts and the actual paired execution policy. Include preconditioner setup/application, reductions, ownership conversion, validation products and any extra six-row block communication in device cost. Current block-six results do not establish that six-row preconditioning is local or resident on the existing three-row-per-PE backend. The older primary 5e-6 counts and current 1e-6 counts are different stopping contracts; the main analysis handles their reconciliation.

The validation skill guided this review toward the actual charge-accuracy claim, reference independence and prospective comparison criteria.
