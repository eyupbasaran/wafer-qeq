# Draft only: Reference constant-potential solver can return above its RMS tolerance

This text has not been posted or sent. Maintainer contact remains an owner
decision; the local research authorization does not post this draft.

## Minimal report

With unmodified OpenMM 8.6.1 on Reference, I can reproduce a successful charge
return that is inconsistent with `ConstantPotentialForce`'s RMS potential-error
tolerance. A small attached public-API reproducer uses two fixed Gaussian
electrode planes, a neutral charge constraint and the default `1e-4 kJ/mol/e`
CG tolerance. It performs no integration or force/energy evaluation.

At 20000 particles, changing the half-potential by `8e-4 kJ/mol/e` around a
1 V half-bias produces word-identical complete charge vectors in warm PCG.
For an unchanged operator and constraint, the projected residual difference
is the negative projected target difference. Two tolerance-valid endpoints
cannot differ by eight tolerances at the same charge vector. Thus at least one
return violates the stated contract, without needing an electrostatic oracle.

The same registered experiment at 18432 particles changes the charges, as do
the unpreconditioned controls at both sizes. Three separate process repetitions
are word-identical within each group. That is same-host reproducibility only.

## Suspected mechanism

The pinned `ReferenceConstantPotentialCGSolver::solve` marks convergence when
`sum((A*p)^2) <= N*tol^2`, before updating the current charges. For equal
diagonals, the normalized preconditioner is `I/N`. A uniform neutral mode of
curvature `lambda` then predicts an early exit for residual amplitudes between
`tol` and `N*tol/lambda`. The tested 8-tolerance warm step has a predicted
boundary near 18502 particles, bracketing the two new sizes.

A second official Reference challenge with slightly unequal widths and a
common 10 V target offset also finds a warm **unpreconditioned** CG residual
failure, for both bias signs. Therefore the proposed workaround is not simply
to disable preconditioning. A diagnostic indicates common-mode contamination
of `-p^T g` can make a poor first step followed by the small-`A*p` successful
exit. That is not a fully qualified official in-process trace: three of four
replays match the registered numerical gate and one narrowly misses it.

## Supporting evidence and caution

Full native PME re-evaluation identifies 44 tolerance violations among 504
distinct preserved response endpoints in the targeted studies. These are
designed fixtures, not a failure-rate estimate. The independent direct-Ewald
cross-check is kept separate from native PME and from exact pair witnesses.
A one-file Reference causal intervention corrects the original targeted
failures and passes 68 selected upstream static calls, but is **not** offered
as a production-ready fix.

I noticed the earlier discussion about retaining the small-step check to
avoid rare NaNs and failures, especially in single precision. A safe resolution
may need a true-residual-qualified return and explicit breakdown/restart or
failure behavior rather than merely removing that safeguard. I would welcome
guidance on the intended contract and on suitable cross-platform regression
coverage.

The optimized CPU plugin and a separate water-response executable were blocked
by local application control; no bypass was attempted. No CPU/GPU/MD result,
production-trajectory impact or error in published science is claimed.

## Files to attach if the owner chooses to report

Use the four small files under `openmm_warm_pair_artifact_20261002_v1` and the
compact exact output/metadata, not the entire private research archive.
Private repository URLs are not assumed accessible to maintainers. Any public
sharing or license choice requires the owner's decision. The broader technical
note and complete private evidence can support follow-up review.
