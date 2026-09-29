# Morning research decision

Draft at 03:54 UTC, 10 September 2026. Experimental work remains bounded by
04:45 UTC wrap / 05:00 UTC finish. This document is not a publication claim.
The authoritative captured evidence and changing operation state are in STATE.md.

## What changed our assessment

1. **Use the competent standard SpMV baseline.** On the fixed 192-row slice,
   with the same row-owned input/output interface, the SDK-derived implementation
   uses34,564 simulator cycles. Our selective row-halo implementation uses
   161,770–164,859. The4.68–4.77 ratio includes real initialization, validation,
   synchronization and input redistribution. This is a useful implementation
   improvement from adopting a stronger established baseline. It is not a new
   algorithm, an isolated routing comparison, or a full-QEq speedup.
2. **Compare solutions at a common quality target.** Standard direct constrained
   CG uses34.75–36.61% fewer counted scalar H applications than ordinary dual
   PCG in the two audited FP64 controls, including their reference certificates.
   The update counts differ by only1–3 pair rounds. A paired dual implementation
   could share communication; these counts do not decide device latency.
3. **FP32 stopping is a real implementation issue.** A fixed CPU-only maintained
   projected-CG policy with complete-row pairwise checkpoint products returned
   at58 updates and passed the prespecified represented-H32 stationarity,
   charge-error and scaled-neutrality gate without reference feedback. Its CSR
   checkpoint control reached200 updates and failed charge error. Both fail the
   older absolute-neutrality threshold. The checkpoint summation and residual
   replacement are established methods; the result is a one-frame feasibility
   observation, not a method novelty or a speedup.

Independent audits, full raw captures and negative cases are preserved. Passing
an audit establishes the stated numerical and custody checks; it does not prove
that a scientific question is important, a baseline is complete or a paper is novel.

## Where the supervisor's criticism stands

| Question raised | What is now explicit | Remaining gap |
|---|---|---|
| How are matrix rows and vector values partitioned? | Actual row-owned and2-D ownership formulas, a concrete PE example, input transpose and returned output ownership | Full resident solver integration under the selected2-D backend |
| What does the SDK do? Is our comparison competent? | A corrected SDK-derived2-D component completes all products; common-interface timing includes transpose | Full-source device completion; unchanged stock-SDK equivalence is not claimed |
| Can ordering reduce remote work? | Identity, Morton and strength-three controls have explicit subscriber/packet counts; strength-three improves both saved convergence and traffic | METIS comparison is incomplete; variable-cardinality backend support remains absent |
| What fraction of CG is SpMV, reductions or other work? | Historical CHO105 whole-loop profile exists; current component intervals and phase boundaries are qualified | No integrated full-loop profile for the new water/native solver |
| Are105 atoms too small? | The source now has3,000 atoms and1,259,866 stored H entries; full CPU solver trajectories are audited | Device timing is still a192-row slice; one initial frame cannot establish scaling or trajectory robustness |
| Is this a chemistry contribution or an SpMV exercise? | The numerical work evaluates constrained charge stationarity, charge error and neutrality | No force/energy sensitivity or chemically justified tolerance; current evidence primarily supports an HPC implementation study |

## Direction and rejection criteria

The next research question is whether a checkpoint accumulation policy that fits
native2-D ownership can support reliable resident FP32 QEq stopping at a common
true-quality target, with an acceptable complete-solve cost. This is currently
an implementability question in our prototype. Novelty still needs comparison
with stable/reliable-update and communication-reduced QEq solver literature.

The immediate arithmetic gate uses all seven saved checkpoints, a fixed40-column
block hierarchy and unchanged thresholds. It cannot prove a new solver trajectory:
changed checkpoint residuals would change restart directions. If the accepted
58-step state loses its online acceptance, preserve that failure and stop this
association branch tonight. Do not search more trees or relax the threshold.

Passing the arithmetic gate would justify one prospective blocked-checkpoint
solver screen, then a separately reviewed device implementation. It would not
justify calling the policy a cheap native drop-in. A naïve local128-leaf tree
for all120 block rows alone needs61,440B/PE. Row-at-a-time processing reduces
tree workspace to512B but requires a suitable input-storage/streaming design;
the existing native input stream delivers three-value segments. Output-owner
merge buffers and global scalar reductions add further cost.

Before presenting a publishable improvement, require a functioning integrated
baseline, common independently checked charge quality, all maintenance work in
the measured interval, held-out matrices/frames, and a clear advantage over
competent standard controls. A simulator-only paper must state that limitation
and avoid physical-chip performance or energy claims.

**Current judgement:** the project has a clearer baseline and a concrete numerical
feasibility result. These are substantive research progress. They do not yet
constitute a strong publishable result. Do not revive the losing custom schedule
or claim novelty merely because it is implemented on Cerebras.
