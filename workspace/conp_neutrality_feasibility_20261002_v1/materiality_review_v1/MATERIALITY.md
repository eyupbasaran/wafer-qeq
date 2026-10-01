# CONP neutrality materiality review

The separate local feasibility remains **LEAD ONLY**. The observed source-level
ordering and independently reconciled scalar effects support an engineering
investigation, not a publication claim. The associated paper does not establish
that our roundoff-scale deviations have a material physical or computational
consequence. No native reproduction or longer campaign is admitted.

This addendum supplements, rather than replaces, `../DECISION.md`. All frozen
diagnostic results, numerical thresholds and original sources remain unchanged.
The original represented-FP32 application-need gate is still unpassed.

## What the paper establishes

The [version 2 paper](https://arxiv.org/pdf/2111.06704v2), equations 29-35 and
S8-S9, expresses neutrality as a charge correction using normalized inverse-matrix
row sums. Its common potential shift depends on total capacitance. Figure 5
compares constrained and unconstrained electrostatics, with 4,000 positional
samples per point; it is not a perturbation study at the code's `5e-14` threshold.
The verification discussion compares implementations that also differ in
electrostatic treatment. These results cannot isolate our later epsilon addition.
Two-step neutrality correction is already part of this prior work.

Our inference is therefore limited: physical importance of neutrality in general
does not establish physical importance of this particular tiny deviation. Neither
a model's relative force/energy accuracy nor its iterative tolerance is directly
comparable to an absolute net-charge error without a sensitivity calculation in
consistent units. We did not establish that the observed effect is harmless,
either; the required response data are missing.

## Why a better sum is insufficient

The pinned `fix_conp_ME.cpp` implements charge correction at lines 7264-7319
and unconditional positive epsilon addition at lines 7109-7122. Its reviewed
PCG, CG and inverse tails perform the addition after post-treatment. PPCG's
reviewed tail differs. These observations are specific to the older plugin,
not to current LAMMPS ELECTRODE.

The following is an exact accounting identity, not a new theorem, a measured
error bound, or a claim that a native run followed these values. Let `S` be the
exact sum of the represented electrode and electrolyte charges before correction;
let `s_hat` be the actual rounded branch argument and `c` indicate whether the
correction executes. Let `W` sum the represented correction weights, `R` sum all
rounding errors of the charge correction, and `T` sum the actual later changes
made by `reset_nonzero`. Then

`S_out = S - c*s_hat*W + R + T`.

On the correction branch this is

`S_out = (S - s_hat) + s_hat*(1 - W) + R + T`.

Thus exact classification of `s_hat` alone does not certify final neutrality:
the branch argument's provenance, weight normalization, arithmetic updates and
later writes all matter. On the skip branch, the later writes still matter.
For the preserved input examples, the independently verified `T` is exactly
the electrode count times `2^-52`; this identity is not universal over all
binary64 magnitudes and the inputs are not saved solved states.

For a future physical sensitivity assessment, the source's common shift is
`s_hat * inv_AAA_sumsum` in internal units, and the charge change uses
`AAA_sum1D`. Those arrays, the actual final state and the unit conversion are
needed before assigning a voltage/force/energy consequence. A net-charge total
alone is insufficient to recover the spatial response.

## Decision and minimum evidence needed

Do not invest in another exact-filter benchmark or full MD campaign from the
present evidence. Ordinary accurate summation already resolves the selected
input examples, and it cannot repair a later unconditional mutation.

The cheapest meaningful next evidence would be a saved, qualified native endpoint
containing charges immediately before post-treatment, its actual branch argument,
correction weights and capacitance factor, and charges after every later write.
It must identify the solver, source commit, compile options, precision, MPI
configuration and physical units. The application also needs an independently
justified final-state or observable-error requirement, not our old FP32 gate.

An isolated compiled reproduction could check path fidelity before any MD.
It would still not establish publication novelty, material physical error or
performance benefit. No local `clang++`, `g++` or `cl` was found on PATH or in
the checked common installation locations; this is not an exhaustive inventory.
No compiler was installed, and no program from the upstream repository was run.

If the effect is merely negligible roundoff, close this as an engineering
observation. Only a verified consequential failure against a defensible
application requirement would justify a new, explicitly bounded research
protocol with simple accurate controls. This feasibility approval does not
authorize that follow-on. The broader publication goal remains unmet.

## Source preservation and review coverage

- Source review observations were complete by 2026-10-01 23:45:18 UTC, inside
  the separate 2026-10-02 01:05:14 UTC cap. The two-hour bound is not a target
  to fill. No new numerical experiment, solver, MPI, MD, simulator or VM action
  occurred during this materiality review.
- Local paper: `2111.06704v2.pdf`, 2,953,524 bytes, SHA-256
  `df2b5381978afc64c374a1d97b516a764bc58d2172c19fb79e1f113074bd7f84`.
  Complete PDF pages 17-19, 26-27, 31-32, 38 and 51-52 were visually inspected,
  including Figure 5 and its caption. This is a targeted relevant-page review,
  not a complete 65-page novelty audit or replication of its experiments.
- Code: CONP/ME commit
  `551b0a9c96a9fbd529795da3b2c82b4c7cbe103a`; `fix_conp_ME.cpp` SHA-256
  `9093a36c03e7c034f6b2badf66ca23c89572f12b3e18029f581788f4b258e66d`.
  [Pinned source](https://github.com/kylincaster/LAMMPS_conp-ME/blob/551b0a9c96a9fbd529795da3b2c82b4c7cbe103a/src_mod/fix_conp_ME.cpp).
- A complete pinned-tree metadata read returned 75 entries with
  `truncated=false`. A filename search for dumps, restarts, matrices, weights,
  solved states and logs did not supply a qualified endpoint. Filename search
  is not proof that no useful state could exist elsewhere. The preserved
  `tests/samples/cg.txt` is an input template, not measured output; test scripts
  were inspected but not executed.
- Git should contain this note and the paper's URL/hash, not an unnecessary
  redistributed copy of the paper. The original 19-file study and its earlier
  Pro review packet remain unchanged.

Readiness: **Share with caveats** as a source-grounded engineering lead.
Not submission-ready; no new physical-failure, speedup or novelty claim.
