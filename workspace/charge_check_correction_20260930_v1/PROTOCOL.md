# Reference free charge check feasibility

This local feasibility study follows the exact-checked residual counterexamples.
It tests a known staggered-error-correction bound on the same two exposed QEq
matrices and all fifteen fixed vectors: seven real endpoints and eight algebraic
stress vectors. No new physical/native solve or acceptance-policy change occurs.

## Fixed candidate and controls

The checker receives H, chi, input q, original FP32 Jacobi reciprocals, the
saved first-frame FP32 FSAI factor G, its ordering, and the previous diagnostic
constants C and max(abs(z)). It must not load reference charges, KKT solution,
true error labels, or a full inverse. A separate preparation stage supplies
only a whitelist of arrays and a separate post-run auditor reads references.
The prior C and z constants remain uncertified binary64 estimates: all bounds
and acceptance decisions in this experiment are provisional diagnostics.

Start correction t=0. At every step k=0,1,2,3,4 calculate
r=P(H(q-t)+chi), s=sum(q-t), and
B=max(abs(t))+C*norm2(r)+zmax*abs(s).
If C,zmax were valid upper bounds in exact arithmetic, B would bound the
maximum charge error relative to the exact neutral KKT solution. The current
study does not yet provide rounding enclosures or certified constants.

For each k below four update
t <- t + M r + u*(s-sum(M r))/d,
where u=M1 and d=sum(u). Test exactly two M choices: the frozen Jacobi inverse
diagonal and G-transpose times G from the frozen first-frame factor. Apply
saved FP32 coefficients using host binary64 arithmetic. No damping, adaptive
step, parameter search, factor rebuild, or use of q-reference is allowed.
Use all fifteen vectors for both controls. Report all steps, including failures;
the primary checkpoints are 1,2,4. Do not stop early on success or alter inputs.

## Evidence pins

Compact input manifest:
`31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a`.
Prior residual study manifest:
`c5a2a2a9bd811e9dd3de734dd6dc356239b6ed769ecfe38b249ca06bcd6e6c48`.
Water first-frame G archive:
`2f8bde9a76803e2c47100f17abe11df9e08dcee6f4555a8462c11619007505b3`.
CHO first-frame G archive:
`701ada4f4c3cf123571f13a696011c707656cef849e2a960f420eeb7e907db6a`.
Verify the factor construction's original matrix matches the checker matrix,
not just its dimension. Preserve original coefficient bits and permutation.

## Cost and decision criteria

Count every H product, both factor products per M action, factor setup for M1,
Jacobi products, scalar sums, norm reductions, maxima and divisions. Distinguish
setup reused across vectors from work per checked vector. Also retain factor
construction cost from the historical run, input loading, checker work,
serialization, and the prior dense inverse setup needed to obtain constants.
Historical timings and current diagnostic timing are not one matched benchmark;
none may be converted to native cycles or used to claim a speedup.

The primary feasibility gate is that all seven real endpoints obtain B<=1e-6
by checkpoint four with zero provisional accepts among the eight stress
vectors. Compare Jacobi and FSAI at every fixed checkpoint. A passing gate
means only that it is worth investigating an actual rigorous/cost-effective
checker; it does not establish one. Failure consumes this exact four-step
candidate, not every possible error estimator.

Preserve candidate t, r, s and B at every step. A separate auditor must check
the recurrence, matrix/factor identity, counts and reference-relative errors.
Use three separately capped local children (preparation, candidate, audit),
each no more than 180 seconds wall/CPU. No automatic numerical retry, hidden
correction sweep, new chemistry, hardware work, or weak acceptance gate.

## Known mathematics and publication boundary

[Minamihata et al. 2013](https://www.reliable-computing.org/reliable-computing-19-pp-127-141.pdf)
review staggered correction in Theorem 4.2 and equations 6 and 7. Combining an
approximate error correction with a residual remainder bound is established
methodology, not our invention. Their H-matrix-specific verification results
do not automatically apply to our QEq H or its saddle-point KKT matrix.
Potential value here would require a cheap valid bound, fully charged advantage
against the strongest accurate control, and independent system coverage. All
three remain unresolved before this experiment.

Root works locally and solo under the existing overnight authority ending
2026-09-30 05:00 UTC. This protocol grants no new native campaign or extension.
