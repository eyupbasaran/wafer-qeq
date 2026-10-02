# Contribution decision and decisive remaining gaps

## Current judgment

There is now a defensible current-software correctness result, not merely an
acceptance threshold invented by this project. The most promising framing is
**size and history dependent false convergence in constant-potential charge
solvers**, supported by a specific OpenMM Reference counterexample and repair.
The older CONP/ME stopping and setup-force findings can provide a second case
study, but must retain their legacy-version and static-only limitations.

This is not a new PCG method, a new theory of exact summation, a demonstrated
Cerebras speedup or an electrolyte simulation result. A software paper requires
more than enumerating test counts or attaching a large archive.

## Claims that can be defended now

1. A pinned unmodified OpenMM Reference implementation violates its documented
   potential-gradient tolerance on specific complete native fixtures. An
   all-zero return can be disproved exactly without another electrostatic code.
2. A secondary search-direction exit, interacting with preconditioner
   normalization, explains size dependence. Original-versus-isolated-repair
   experiments establish causality within the tested fixtures.
3. At a nonzero 1 V operating half-bias, retained charges can cause a spurious
   small-signal static response. The stronger step exceeds the allowed
   two-endpoint tolerance envelope. Absolute charge errors remain small.
4. An identical-charge pair at sufficiently separated targets supplies a
   one-sided consistency contradiction. It is a simple standard mathematical
   check, not a new theorem or general-purpose correctness certificate.
5. Old uniform-mode qualification failures remain visible. A separate full-
   vector physical-model readback closes that particular coverage gap, without
   pretending direct Ewald is an exact certificate of native PME.

## Claims that must not be made

- That all OpenMM platforms fail, or optimized CPU was successfully tested.
- That published chemistry, production MD, energy conservation or electrolyte
  capacitance is wrong; none was tested here.
- That the derivative error is a large absolute charge error or macroscopic
  hysteresis.
- That twenty overlapping contradictory pairs are twenty independent trials.
- That same-host original/wheel agreement is fresh-machine replication.
- That the patch has passed the entire upstream test suite or is production-ready.
- That ordinary residual checks, PCG scaling invariance, parallel-plate tests,
  metamorphic testing or exact rational arithmetic are new methods.
- That a private GitHub Release constitutes peer-reviewed publication.

## Why this may matter despite the Reference-only result

The error is in a documented numerical contract of a maintained implementation,
and Reference serves as a code and validation reference. This is a real
software-consistency consumer, unlike the unresolved need for the earlier
represented-FP32 neutrality predicate. The largest open question is whether
the mechanism supports a broad, useful verification contribution rather than
only a well-documented bug report. This is an inference to be reviewed, not a
conclusion established by the present experiments.

## Next tests that would change the decision

The useful next step is a bounded official-wheel retained-history check with
predeclared symmetry perturbations, not another large undirected campaign.
It can separate an original-build artifact from public-API behavior and test
whether unequal widths or a gauge shift remove the counterexample. It is
still Reference-only and cannot establish production relevance.

An independent user or maintainer reproducing the small example and reviewing
the source mechanism would be stronger external evidence than repeatedly
rehashing our own files. No upstream contact has been sent. Public submission
or messages require a separate human decision; the current autonomous local
window does not silently authorize acting on the user's behalf externally.

A platform run must respect existing application-control policy. The blocked
CPU plugin is not an invitation to change security settings or build a bypass.
Without an allowed maintained production platform or a justified application
measurement, production-impact claims remain closed.

If targeted review finds that the mechanism is already known, the contribution
should be narrowed to regression coverage or closed as a technical artifact.
Do not manufacture novelty by excluding strong controls or renaming known math.

## Relation to the preserved older research

The complete 3,000-row QEq solve remains an engineering success, not evidence
of full-size custom speedup. The accurate SDK-derived two-H control was faster.
The CHO105 saving was case-specific and later ordinary-control results weakened
its selectivity interpretation. Host certified-neutrality results use an
explicit project contract whose external necessity was not established.
Those findings are retained but are not the proposed contribution here.
