# Exact model of the stopping contract

This note checks the algebra behind the OpenMM explanation using small deliberately constructed positive-definite systems and exact rational arithmetic. It is a reproducible explanation of an already observed defect, not another OpenMM experiment, an independent reproduction, a new CG method, or evidence of chemical impact.

## The constrained preconditioner

For a diagonal positive matrix D and total-charge constraint 1ᵀq = 0, the constrained preconditioning operator is

`M(D) = D − D1 (1ᵀD1)⁻¹ 1ᵀD`.

It is symmetric, maps vectors to the neutral subspace, and satisfies `M(sD) = s M(D)` for positive s. The source stores diagonal weights normalized to sum to one; that normalization allows its weighted mean to omit an explicit denominator. Changing those stored weights by a scalar without also changing the denominator is **not** a valid scaling experiment. The executable model includes the denominator, and an adversarial test confirms that omitting it after scaling breaks neutrality. This is an important qualification of the manuscript's general scalar-invariance argument.

Let `p = −M(D)g`, with `g = Aq − v`. The source-inspired recurrence uses `alpha = −pᵀg/(pᵀAp)` and `beta = (M(D)g_new)ᵀAp/(pᵀAp)`. In exact arithmetic, scaling D by s scales every p and Ap by s, leaves beta unchanged, and divides alpha by s. Consequently every charge update and charge iterate stays unchanged. Projection of a direction onto the neutral subspace is linear and preserves this relation. This is an elementary algebraic argument, not a floating-point invariance claim.

The source's secondary success test instead compares `||Ap||²` to `N tau²`. Its left side changes by s², although the charge trajectory and residual contract do not. Therefore that test can change a successful-return decision solely because an internal direction is normalized differently. Removing this success path is distinct from proving a robust finite-precision breakdown policy.

## Constructed counterexamples

All three systems below use zero initial charge, tau = 1/100 and four variables. Their operators are strictly positive definite. All quantities in the model, including the stopping comparisons, are rational and exact.

| Operator and target | Preconditioner | Projected residual mean square divided by tau squared at returned zero | Direction image test |
| --- | --- | --- | --- |
| A = I, v = (−3, −3, 3, 3)/100 | D = I/4 | 9 | Accepts zero |
| A = diag(1, 2, 3, 4), v = (−2, −1, 1, 2)/100 | Normalized inverse diagonal | 5/2 | Accepts zero |
| A = I/10, v = (−3, −3, 3, 3)/100 | D = I | 9 | Accepts zero |

Here the table uses the projected residual mean square, not its unnormalized Euclidean square. For the second example, the direction-image mean square divided by tau squared is exactly `11304/15625`, below one. It does not require a scalar operator or identical diagonal coefficients. The last example shows why disabling preconditioning is not a mathematical remedy for the stopping rule in general. It is not a claim that every physical electrode operator has that small curvature.

Replacing secondary success with explicit failure for nonpositive direction norm or curvature lets the three constructed systems reach the actual residual gate. This does not establish that such a replacement safely handles realistic floating-point breakdown, nearly singular systems, low precision or every supported platform. The separate native repair and static tests remain the applicable implementation evidence.

## Executable checks and their limits

The preexecution protocol registers three constructed failures, corresponding guarded solutions, and scalar invariance on eight deterministic small SPD matrices `GᵀG + I`. Their exact trajectories are checked at scales 1/64, 1 and 64. Nine unit tests passed. `RESULTS.json` saves all fractions and traces. `audit.py` separately checks the saved arithmetic, neutrality, true residuals, positive definiteness by exact LDL factorization, and matched scaled iterates without importing the model.

These eight matrices are checks of the algebra, not held-out physical systems, prevalence estimates or additional production defects. The exact model excludes PME and all rounding. It cannot explain every numerical event in the official wheel, replace the preserved native-gradient evidence, or cure the failed positive-gauge replay qualification. Zero new OpenMM endpoints were generated.

## Source correspondence

The read-only current-source checkpoint is commit `5ee2cba0ccbfe5e11cd9f814470aa2b454180927`; its local full-file SHA-256 is `9d7b8c42dd25aff5e5be9680696038862f0d5a5976fb397eccf725514014ee47`. The earlier source audit found the tested solver body unchanged from the pinned executed version. The current head itself was not executed.

| Current source lines | Role in the explanation |
| --- | --- |
| 248–257 | Inverse diagonal weights and normalization |
| 284 and 313–320 | External tolerance threshold and initial residual success |
| 331–350 | Constrained preconditioned direction |
| 364–373 | Direction-image secondary success |
| 375–387 and 460–469 | Alpha and beta recurrence |
| 422–441 | Projected residual check after an update |

[Versioned Reference source](https://github.com/openmm/openmm/blob/5ee2cba0ccbfe5e11cd9f814470aa2b454180927/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp). The exact model is source-inspired, not a formal verification or line-by-line executable translation of the entire library.

## Reuse

With ordinary Python 3 and no third-party packages, run `python -B test_model.py` from this directory. This runs only small rational calculations and writes no scientific output. The recorded one-attempt research driver is intentionally not rerunnable in place: its admission and results must never overwrite the preserved run. Re-execution of tests is not independent scientific replication.
