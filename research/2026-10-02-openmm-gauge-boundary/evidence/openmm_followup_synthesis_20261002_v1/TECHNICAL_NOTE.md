# Size-predictive and gauge-sensitive stopping-contract failures in constant-potential charges

Working technical note, 2 October 2026. This is an internal research draft,
not a submission, accepted paper or claim of established priority.

## Abstract

This technical note describes a reproducible numerical-contract defect in the
OpenMM 8.6.1 Reference implementation of constant-potential electrode charges.
A secondary convergence exit tests the image of a search direction rather
than the requested potential-gradient residual. Its interaction with a
normalized diagonal preconditioner predicts a size-dependent region of false
acceptance. Unmodified official-library calls, matched source builds, an
isolated causal repair, exact charge-vector witnesses and two complementary
residual evaluations support this mechanism. Evaluation of 504 distinct
static response endpoints finds 44 native PME tolerance violations. The
source-built repaired PCG endpoints in that cohort all pass, but an additional
official-library challenge also finds two unpreconditioned CG violations.
A source-derived boundary predicts the presence or absence of an exact
charge-pair contradiction at two previously unexecuted sizes; all twelve
method/size/process classifications match, with three repeated contradictions.

The demonstrated consequence is an incorrect small-signal response around a
nonzero operating bias, not a large absolute charge error or a measured MD
effect. The experiments concern deterministic ideal-vacuum electrodes on one
host. Selected upstream static tests pass for both builds. A planned
water-response extension was blocked before execution and supplies no result.
The contribution is a candidate software-verification case study; it is not
a new general PCG algorithm, a production-ready repair or a publication claim.

## Question and external numerical contract

For fixed particle positions, a constant-potential calculation minimizes a
quadratic electrostatic energy over electrode charges. Write

\[
E(q;v)=\tfrac12q^TAq-(b+v)^Tq,\qquad \mathbf1^Tq=Q.
\]

Here the fixed charges and external field contribute to `b`, while `v` gives
the specified electrode potentials. With `P=I-11^T/N`, the constrained
stationarity residual is `r=P(Aq-b-v)`. Its RMS is `||r||/sqrt(N)`. Charge
neutrality alone is a different condition and cannot certify this residual.

OpenMM's [pinned API documentation](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/openmmapi/include/openmm/ConstantPotentialForce.h)
specifies an RMS electrode-potential tolerance in kJ/mol/e. The constrained
[Reference implementation](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp)
uses the projected gradient for its initial and iterated residual checks.
Our principal tests retain the default tolerance `tau=1e-4 kJ/mol/e`.
The contract is therefore supplied by a maintained external implementation,
not invented by this project to distinguish its own solvers.

This statement concerns charge-solver convergence. It is separate from the
heuristic PME discretization-error parameter, which OpenMM does not describe
as a rigorous per-case force-error bound. The [force documentation](https://docs.openmm.org/latest/userguide/theory/02_standard_forces.html#constantpotentialforce)
also explains the Matrix and iterative alternatives and the Gaussian electrode
model. We do not turn a solver-tolerance failure into an unmeasured force or
trajectory error.

A read-only upstream check at 05:58 UTC on 2 October identifies
[8.6.1 as the latest release](https://github.com/openmm/openmm/releases/tag/8.6.1).
The CG solver body on [default-branch commit 5ee2cba](https://github.com/openmm/openmm/blob/5ee2cba0ccbfe5e11cd9f814470aa2b454180927/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp)
is byte-identical, after newline normalization, to the tested pin's body.
That comparison does not substitute for running the current default branch.

## Mechanism and restricted analytical prediction

Before applying a CG update, the pinned Reference solver also accepts if

\[
\|Ap\|^2\le N\tau^2.
\]

This test can hold even though the current projected gradient fails the
residual test. A small direction image may signal numerical breakdown; it
does not establish that the current charge vector solves the equations.

For identical diagonal coefficients, Reference normalizes its diagonal
preconditioner to `I/N`. A scalar rescaling of a preconditioner leaves exact
PCG charge iterates unchanged, because the direction and step length scale
inversely. It does not leave a raw `Ap` threshold unchanged. In an ideal
uniform neutral two-plane mode of positive curvature `lambda`, a cold zero
start has residual RMS `|u|`, but its first PCG direction image has RMS
`lambda*|u|/N`. Thus the specific branch predicts

\[
\tau<|u|\le N\tau/\lambda
\]

as a false-success interval. Unpreconditioned CG replaces `N` by one in
this simplified cold-mode prediction. For a retained-history start, `u`
is replaced by the remaining mode residual `u-lambda*x_previous`.

These are applications of established constrained quadratic and Krylov
mathematics. They are not a new theorem of general numerical analysis.
They explain the symmetric cold and warm PCG cases; they do not, without
additional evidence, explain every finite-precision transition in the
unequal-width or shifted-potential challenges.

The earlier native size experiment tested three ideal geometries, five
sizes, two small target amplitudes, Matrix qualifications and original and
repaired CG/PCG arms. All 60 original iterative zero/nonzero classifications
matched the source-based prediction. Three original-PCG exact-zero failures
occurred at 8192 electrode particles; the isolated repair removed them.
The official-wheel extension reproduced six exact-zero failures across
equal and slightly unequal Gaussian widths. These are controlled verification
fixtures, not independent chemical samples.

## Exact counterexamples without an electrostatic oracle

Two restricted witnesses provide checks that do not inherit error from a
second electrostatic implementation.

If no fixed charges or external field are present and the returned charge
vector is exactly zero, then the residual is exactly `-Pv`. An excessive
target RMS directly disproves acceptance.

If two *complete, word-identical* charge vectors are returned at targets
`v1` and `v2`, with identical positions, operator, fixed charges and constraint,
then their residual difference is `-P(v2-v1)`. If both were within tolerance,
the triangle inequality would require

\[
\|P(v_2-v_1)\|/\sqrt N\le 2\tau.
\]

The artifact uses exact rational arithmetic on the represented target words
and requires full-vector equality, not rounded mean charges. A violation
proves at least one false acceptance in the pair. It neither identifies that
member nor certifies arbitrary unequal charge vectors. In the original
response cohort, twenty pairs exceed the boundary by at least one percent;
they overlap within only two sequences and must not be treated as twenty
independent experiments. The official equal-width warm sequence contains
two corresponding robust pairs.

### Prospective test of the predicted size boundary

Before executing either new size, the earlier geometry-C curvature
`lambda=2312.764540453786` and an `8*tau` half-potential step predict a
critical size `N=8*lambda=18502.1163`. We registered `n=96` and `n=100`,
corresponding to 18432 and 20000 electrode particles, with all other physical
and numerical settings unchanged. For each size, three separate official-wheel
process repetitions evaluated two warm PCG targets, two warm CG targets and a
cold PCG control at the second target: 30 endpoints in 18 Contexts, no MD.

| Previously unexecuted size | Predicted warm PCG behavior | Observed in three processes | Warm CG control |
|---|---|---|---|
| 18432 | Nonzero charge update | Nonzero update, all three | Nonzero update, all three |
| 20000 | Word-identical charges | Exact pair contradiction, all three | Nonzero update, all three |

All twelve method/size/repetition classifications matched the prediction.
The three 20000-particle contradictions each have a squared target-separation
ratio of approximately 16 relative to the two-tolerance radius. All six
registered cold-control charge comparisons passed, and complete charge words
were identical across repetitions within each group. These are three
same-host repetitions of one positive boundary example, not three chemical
discoveries or external reproductions. Only the sizes were prospective; the
geometry, amplitudes and mechanism were exposed. We did not evaluate a native
PME residual at these two new sizes, and a nonidentical-vector outcome is not
an acceptance certificate.

## Native PME evaluation of preserved response endpoints

The initial response study evaluated full charge vectors with an independent
direct-Ewald operator. That analysis addressed the failure of a stricter
uniform-mode prerequisite in ten sequences, without relaxing the old gate.
It found 15 violations among 324 endpoints. However, its physical-model
operator differed slightly from native PME: at 1 V, a curvature difference
contributes approximately `0.2111*tau`. It was not a certificate of the
implementation's actual residual.

The follow-up evaluates every saved vector with unchanged native Reference
PME derivative function bodies. A test-only friend declaration grants access
to the derivative function; no Context or charge solver is invoked. The
binary is linked with exactly one copy of that unchanged source unit.
Separate evaluator objects leave every input charge word unchanged. Three
small Matrix vectors and six analytic zero vectors qualify the readback.
All raw gradient components are saved, and the projected RMS is recomputed
with compensated host summation. This is a native-operator cross-check, not
an independent operator or interval proof.

| Preserved response group | Endpoints | Native PME violations | Largest RMS divided by tau |
|---|---:|---:|---:|
| Source-built original warm PCG | 54 | 15 | 8.000002 |
| Source-built original cold PCG | 54 | 0 | 0.0000011 |
| Source-built repaired PCG, warm and cold | 108 | 0 | 0.782376 |
| Source-built original CG, warm and cold | 108 | 0 | 0.766451 |
| Official-wheel warm PCG | 27 | 16 | 13.562795 |
| Official-wheel cold PCG | 27 | 0 | 0.000108 |
| Official-wheel warm CG | 27 | 1 | 7.251492 |
| Official-wheel cold CG | 27 | 0 | 0.000103 |

All 432 endpoints in this initial readback cohort are represented: 400 pass,
32 exceed `1.01*tau`, and none
are in the retained boundary band `(tau,1.01*tau]`. The numerical acceptance
threshold remains `tau`; the extra one-percent margin is only a conservative
violation-reporting band. These groups include exposed and closely related
fixtures, so the counts are not a software failure-rate estimate.

The largest source-order versus compensated-summation RMS difference is
`1.93e-10 kJ/mol/e`, far below the observed violation margins. One raw readback
record had 31120 rather than 32768 gradient entries and was rejected. A
separate readback of its nine-vector group preserved the old bytes and matched
the eight complete records exactly. The old file differs from the complete
file by precisely one missing 32768-byte block. The affected record's scalar
metadata also matches. The writer cause is unresolved; the replacement's
complete vector is used, and the failed analysis and discrepancy receipts
remain in the evidence. No charge solve was repeated for that recovery.

The official unequal-width, negative-bias, shifted-target challenge includes
a CG failure. Consequently, disabling preconditioning is not established as
a general remedy. A separately registered factorial extension adds 72 new
endpoints and compares two preserved corners without counting them again.
Of the new endpoints, 60 pass and 12 violate the native residual contract.
Thus the distinct 504-endpoint readback total is 460 pass, 44 violations,
and zero borderline cases. This total excludes the prospective pair-only
boundary study, diagnostic replays and counterfactual single-step evaluations.

## Common-potential shifts and a diagnostic mechanism

Under the total-charge constraint, adding the same potential to every
electrode adds a constant to the objective; it does not change its constrained
minimizer in exact arithmetic. At 32768 particles with widths differing by one
percent, the four-corner challenge varies the bias sign and a common 10 V
offset separately. Each warm group contains the same nine-point index sequence.

| Half-bias | Common offset | Warm PCG violations / 9 | Warm CG violations / 9 |
|---|---:|---:|---:|
| +1 V | 0 V | 4 | 0 |
| -1 V | 0 V | 4 | 0 |
| +1 V | 10 V | 7 | 1 |
| -1 V | 10 V | 8 | 1 |

All 72 cold endpoints in this four-corner comparison pass. The two warm CG
violations occur at the first changed target and have true residuals of
`8.698371568*tau` and `7.251491643*tau`. This isolates a common-shift-sensitive
effect in this fixture; it is not a failure-rate estimate or proof about every
potential offset. Reversing the bias with the same sequence-index convention
does not mirror the entire warm history.

An exposed-input diagnostic replays the unpreconditioned source algorithm
in Python scalar binary64 arithmetic, using the existing native derivative
reader. It starts from each official sequence's exact previous charge words.
The unchanged-alpha replay passes both predeclared numerical-correspondence
gates for three of four cases. The positive shifted case has a maximum charge
difference of `5.07e-12 e`, within its `1e-10 e` gate, but its residual differs
by `1.165e-8`, slightly above the `1e-8` gate. It remains an unqualified match;
we do not enlarge that gate or call this an in-process official-library trace.

Both shifted diagnostic replays take a poor first step, then encounter the
small-`Ap` successful exit. The source numerator is `-p^T g`, where `g` retains
the large common mode and the rounded projected direction `p` is not exactly
neutral. For the actual represented words, exact rational arithmetic splits it
into

\[
-p^Tg=-p^Tg_{\rm proj}-c\,\mathbf1^Tp+\epsilon_{\rm proj},
\]

where `c` is the represented projection offset. The projection-rounding
remainder is exactly zero for these four recorded inputs. In the positive
shifted replay, the projected contribution is approximately `+0.02097110`
while the common-mode term is `-0.02280234`; even the sign changes. The
negative shifted counterpart has a common-mode term of `-0.01900929`.
The unshifted common-mode terms are only about `5e-11` and `-5e-10`.
This is a loss-of-orthogonality mechanism amplified by the common potential,
not a newly discovered general property of floating-point arithmetic.

For these particular recorded words, the identity can be made more explicit.
Let `mu` be the exact mean of `g`, `delta=c-mu`, and `R^2` its exact projected
mean square. Since the subtraction remainder is zero here,

\[
-p^Tg=N(R^2-\mu\delta).
\]

Exact rational evaluation verifies this identity for all four diagnostic
inputs. The positive shifted case has `delta=-7.2100e-10` and a sign-flip
threshold `R^2/abs(mu)=6.6310e-10`; its dimensionless contamination
`mu*delta/R^2` is 1.08732. The negative shifted value is 0.90645, reducing
rather than reversing the first step. The unshifted values are of order
`1e-9` to `1e-8`. These are exact identities and observed coefficients for
represented diagnostic data, not an independently derived worst-case error
bound or a claim that the full official trajectory was reproduced bitwise.

A separately registered one-step counterfactual changes only the numerator
to `-p^T g_proj`. It keeps the recorded initial charges, direction, curvature,
operator, target and neutrality adjustment fixed. All four new native residuals
are below `3.50e-11 kJ/mol/e`, and all four charge comparisons to cold controls
pass. This supports the diagnostic mechanism but is not an official-library
patch or complete solver qualification. It does not repair the independent
PCG normalization/acceptance defect, and it does not erase the positive
shifted replay's failed correspondence gate.

## What the response error does and does not show

At 32768 particles around plate targets of minus/plus 1 V, original warm PCG
can alternate between zero and roughly twice the expected static charge
increment. For the larger probe, the plate-to-plate increment is
16.5828 microvolts. Two tolerance-valid endpoints in the qualified uniform
mode would permit a normalized secant error no larger than
`2*tau/abs(delta_u)=0.25`. The eight observed secants exceed that envelope.
The smaller probe permits an envelope of one and is not used to exaggerate
the derivative conclusion.

The largest earlier mean-mode charge error is approximately `3.46e-7 e`
per electrode particle, or `8.30e-6` relative at the 1 V half-bias. A large
relative error in a small finite difference is therefore not a large
absolute charge error. No electrolyte capacitance, equilibration, energy
conservation, chemical observable, macroscopic hysteresis or production
trajectory was measured. This experiment is a static numerical response test.

## Repair evidence and safeguards

The frozen one-file causal patch removes the small-`Ap` successful exit and
treats nonpositive or nonfinite direction norms or curvature as failure.
It preserves the actual projected-gradient checks. In the original matched
repair study it corrected thirteen exact-zero failures; 119 other endpoint
numeric records, including 36 stronger modern controls, remained unchanged.
The repaired retained-history cohort also passes the native residual check.

The additional regression run executes 34 selected upstream static function
calls per original/repaired build. All 68 expected calls pass with unchanged
assertions and zero attempted integration steps. Coverage includes ordinary
Coulomb cases, constraints, parameter updates, finite-difference gradients,
large neighbor lists and existing water/electrode reference-charge checks.
It excludes dynamics-dependent tests and is not the entire upstream suite.

This positive regression evidence is bounded by upstream history. In a
[July 2025 discussion](https://github.com/openmm/openmm/pull/4870#issuecomment-3058939014),
the implementation author retained both convergence checks to avoid rare
failures and NaN charges, especially in single precision. Simply deleting
the branch is therefore not a justified universal production recommendation.
A production design needs a residual-qualified successful return and an
explicit safe breakdown/restart policy. That design has not been qualified
here across platforms or trajectories.

The separate prospective 966-particle water-response program compiled, but
Windows Application Control rejected its first launch with error 4551.
It produced **zero qualification solves and zero of 288 planned response
endpoints**. The earlier, distinct upstream reference-charge tests do not
fill this missing response experiment. No security-policy change, renaming,
unblocking or rebuild to route around the rejection was attempted.

## Position relative to existing work

Residual norms and preconditioned norms are long-established distinctions.
For example, [PETSc's convergence documentation](https://petsc.org/main/manualpages/KSP/KSPConvergedDefault/)
explicitly identifies the norm used and returns convergence reasons. It is
background, not a claim of a PETSc defect or a claim that every library must
adopt the same norm. The present issue is disagreement with this particular
OpenMM interface and constrained implementation.

The electrode model, parallel-plane checks, finite differences, warm starts,
exact arithmetic and metamorphic testing are not introduced by this work.
The candidate contribution is the conjunction of an externally specified
contract, a current-library counterexample, a source-derived size dependence,
prospective boundary predictions, an observable numerical response consequence,
a gauge-sensitive diagnostic and a controlled causal repair with explicit
negative controls. Whether that combination is enough beyond
a well-supported bug report remains an external review question.

The examined [feature issue](https://github.com/openmm/openmm/issues/4863)
and [pull request](https://github.com/openmm/openmm/pull/4870) establish the
implementation context, not the novelty of our finding. Targeted public
searches did not identify an obvious equivalent report, but that search is
not exhaustive and establishes no priority claim. No upstream issue,
pull request or maintainer message has been submitted by this project.

## Reproducibility and unresolved scope

All successful native execution in this result used Reference on one Windows
host. The official wheel and original source build were previously compared.
The [Reference platform](https://docs.openmm.org/latest/userguide/library/01_introduction.html#platforms)
is a clear implementation baseline, generally not a production-performance
platform. OpenMM also [uses Reference in validation](https://docs.openmm.org/latest/userguide/library/07_testing_validation.html),
which gives the defect a concrete software-quality consumer without proving
production-science impact.

The new compact warm-pair artifact requires four small files plus an installed
OpenMM package, not a compiler or source build. Its 10 unit tests and two
same-host public-API qualifications pass: a 20000-particle contradiction and
the 18432-particle negative witness control. These ten qualification charge
calls are not added to the scientific response counts. Complete arrays and
settings remain available separately from the compact code.

The optimized CPU plugin was separately blocked by application control;
CUDA, HIP and OpenCL were not executed. Similar-looking source branches are
hypotheses, not platform results. No external machine or maintainer has
independently reproduced the examples. Private GitHub evidence archives
preserve sources, failed preparations, raw vectors, scripts and receipts;
archiving is not peer review and hash counts are not scientific merit.

The most decisive next evidence is independent reproduction and a maintained
platform/repair review under authorized security policy. A chemically relevant
static response or MD study would be needed for application-impact claims.
The current material is ready for focused technical review, with these gaps,
but should not be described as an accepted or guaranteed publishable paper.
