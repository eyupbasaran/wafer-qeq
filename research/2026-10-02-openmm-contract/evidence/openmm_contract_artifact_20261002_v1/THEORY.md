# Secondary exits and size dependent stopping

The following derivation explains a specific implementation defect. It is
an application of standard constrained quadratic minimization and PCG
scaling invariance, not a proposed new numerical algorithm or theorem of
general novelty. All numerical thresholds below refer to the pinned
implementation's kJ/mol/e conventions.

## The residual contract

For fixed particle positions, write the charge-dependent energy as

\[
E(q;v)=\tfrac12q^TAq-(b+v)^Tq,\qquad \mathbf1^Tq=Q.
\]

Here `b` contains the fixed-charge and external-field contributions, and
`v` contains specified electrode potentials. On the neutral subspace let
`P=I-11^T/N`. The stationary condition is `r=P(Aq-b-v)=0`; a requested
RMS tolerance requires `||r||/sqrt(N) <= tau`. Satisfying the charge
constraint alone does not establish this residual condition.

In the pinned [OpenMM Reference implementation](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp),
the initial and updated projected-gradient checks use this intended
threshold. A separate branch, however, sets `converged=true` if

\[
\|Ap\|^2 \le N\tau^2,
\]

before applying the next charge update. Small `Ap` is not evidence that
the current `r` is small. Treating an inability to take a numerically
safe step as successful convergence confuses two different conditions.

## Scalar preconditioner changes should not change the solution sequence

With a positive scalar rescaling `M^{-1} -> s M^{-1}`, standard exact
arithmetic PCG directions scale by `s` while step lengths scale by `1/s`.
Their product, and therefore the charge iterates, are unchanged. A
stopping check based only on the true residual preserves this invariance.
A check based on the unnormalized direction image `Ap` generally does not.
Raw residual and preconditioned norm distinctions are established
numerical-analysis background, not the novelty of this study.

For identical electrode diagonal coefficients, the implementation
normalizes its diagonal preconditioner to sum to one. Thus `M^{-1}=I/N`.
This normalization is harmless for exact PCG updates, but it divides
`Ap` by `N` in the secondary exit. The Reference implementation honors
the requested preconditioner even for equal electrode parameters; the
optimized CPU source has different activation logic. Executed Reference
results must not be generalized to all platforms from source similarity.

## Uniform planar mode prediction

Consider two equivalent periodic planes with opposite uniform charges,
no other charges, total charge zero, and targets `(-u,+u)`. In the
symmetry-reduced neutral mode, let the positive eigenvalue be `lambda`.
The correct per-particle charge amplitude is `x*=u/lambda`.

For a cold zero start the true RMS is `|u|`. With normalized identical
diagonal preconditioning, the first direction image has RMS
`lambda*|u|/N`. The erroneous branch therefore predicts false success
whenever

\[
\tau < |u| \le {N\tau\over\lambda}.
\]

The same condition for unpreconditioned CG replaces `N` with one. This
explains why a nearly singular overlapping-particle mode can affect both
CG and PCG, whereas replication of a well-separated planar geometry
can trigger the PCG branch without changing its per-particle physical
solution. The reference value of `lambda` is separately qualified by
small Matrix calculations and independent primitive-lattice Ewald sums.
The formula does not replace native testing or account for every
finite-precision state transition.

For warm starts in this ideal mode, replace `u` with the current residual
amplitude `u-lambda*x_previous`. The predicted false-success interval
can then retain a previous charge even at a large nonzero total bias.
This predicts history-dependent small-signal response; the separate
prospective static-response experiment tests that prediction. It does
not imply dynamic trajectories or macroscopic hysteresis.

## Exact witnesses without an electrostatic oracle

Two restricted checks avoid dependence on a second electrostatic
implementation. First, if `b=0` and an all-zero charge vector is returned,
the projected residual is exactly `-Pv`. This yields the zero-charge
counterexample used by the small reproducer.

Second, suppose the full charge vector is identical at two different
targets with the same `A`, `b` and constraint. Then

\[
r_2-r_1=-P(v_2-v_1).
\]

If both RMS residuals were at most `tau`, the triangle inequality would
give `||P(v2-v1)||/sqrt(N) <= 2*tau`. Violating this inequality proves
at least one false acceptance. It neither identifies the faulty member
nor applies to merely similar charges without an additional operator
error bound. The implementation therefore requires word-identical
charge vectors and uses exact rational differences of target words.

## Small signal error must be compared with the tolerance envelope

In the qualified uniform mode, two individually valid endpoint errors
can each shift the charge amplitude by at most `tau/lambda`. For target
separation `delta_u`, the normalized secant susceptibility consequently
has an allowed error envelope

\[
\left|\lambda{\Delta x\over\Delta u}-1\right|
\le {2\tau\over|\Delta u|}.
\]

A large relative derivative error alone is not proof of defective
stopping when a probe is too close to the tolerance. The static-response
analysis reports this envelope, absolute charge errors, actual microvolt
increments, cold controls and the isolated repair together. It does not
equate ideal-vacuum charge susceptibility to an electrolyte's thermodynamic
differential capacitance.

## Relation to established work

The role of electrode charge fluctuations, electroneutrality and the
empty-capacitor contribution to differential capacitance is established
in [Scalfi and colleagues](https://arxiv.org/abs/1911.09351).
Our empty periodic array is a numerical verification fixture, not a new
constant-potential model or a replication of their electrolyte study.

Historical predictions and incomplete convergence have also been studied
in induced-dipole models, including [Huang and colleagues](https://doi.org/10.1021/acs.jctc.3c00226).
The broad idea that an iterative electrostatic solve can create
history-sensitive errors is therefore not a new claim. That paper's
abstract was reviewed for this boundary; its numerical methods have not
been reproduced here.

Metamorphic testing and physical-consistency tests for scientific
software are likewise established. The possible contribution is a
precisely demonstrated current-library failure mechanism, a predicted
scaling law tested against native controls, a portable oracle-free
counterexample, and a causal repair. Whether this package constitutes a
publishable software-verification study still requires novelty review
and independent reproduction; it is not guaranteed by this derivation.
