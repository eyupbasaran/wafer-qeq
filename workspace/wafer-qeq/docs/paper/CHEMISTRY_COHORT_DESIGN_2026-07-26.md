# WaferQEq persistent chemistry cohort design

Date: 2026-07-26

Status: pre-data design candidate. This document neither freezes E5 nor
authorizes data acquisition, trajectory generation, tuning, or confirmatory
runs. Exact source commits, file hashes, thermodynamic protocols, sampling
intervals, and numerical gates must be frozen in a subsequent machine-readable
protocol before any validation or blind result is inspected.

## Purpose

The chemistry evaluation must test the mechanism that motivates WaferQEq:
many consecutive charge-equilibration solves over sparse, slowly or abruptly
changing neighborhoods. It must not use chemistry merely as a label on a
single communication trace.

The primary scientific question is:

> Can a verifier-safe persistent WSE communication schedule reduce complete
> dual-RHS QEq cycles while preserving charge, KKT, energy, force, and
> trajectory-level numerical behavior across distinct topology-churn regimes?

The experiment has three evidence levels:

1. independent host chemistry and linear-algebra validation;
2. compiler-generated WSE-3 Fabric Simulator cycles and state traces; and
3. physical WSE-3 measurements under a separately frozen protocol.

No level may inherit claims from a later level.

## Public source candidates

Use maintained LAMMPS examples as acquisition candidates because they include
inputs, structures, QEq parameters or ReaxFF parameter files, and explicit
literature provenance:

- stable water and interface candidates:
  `examples/reaxff/water`, `examples/reaxff/ZnOH2`, and
  `examples/reaxff/FeOH3`;
- moderate-churn hydrocarbon oxidation:
  `examples/reaxff/CHO`;
- reactive energetic materials:
  `examples/reaxff/RDX`, `examples/reaxff/HNS`, and the top-level RDX/TATB
  examples.

Repository:
<https://github.com/lammps/lammps/tree/develop/examples/reaxff>

LAMMPS documents that ReaxFF normally requires a QEq-style fix and that
`qeq/shielded` implements the same shielded QEq model as `qeq/reaxff` when
configured equivalently:

- <https://docs.lammps.org/pair_reaxff.html>
- <https://docs.lammps.org/fix_qeq_reaxff.html>
- <https://docs.lammps.org/latest/fix_qeq.html>

These are candidates, not yet frozen sources. Acquisition must pin an immutable
LAMMPS release or commit, retain original filenames and licenses, and record
SHA-256 digests for every input, structure, parameter file, and script. The
force-field disclaimer in each source README must be retained. No source may
be used outside the chemical regimes for which its parameterization is
documented without an explicit scientific justification and sensitivity
analysis.

## Cohort hierarchy

### Regime S: stable

Purpose: high schedule reuse, low neighbor churn, and a stringent numerical
drift control.

Candidate systems:

- bulk water;
- water/ion or water/oxide interface where the source parameterization
  supports it; and
- at least one nonreactive temperature/pressure condition.

The selected system must have charge or energy validation that is meaningful
for its published parameterization. “Stable” describes observed neighbor-list
and communication-demand churn, not an assumed chemical outcome.

### Regime M: moderate churn

Purpose: repeated reuse with localized schedule patches.

Candidate source:

- the public CHO example and the existing independently retained CHO105
  trajectory.

The final protocol must include a larger periodic system and conditions that
produce measurable but not catastrophic neighbor turnover. CHO105 remains the
golden source-exact differential; it cannot be the only system or the largest
result.

### Regime R: reactive

Purpose: frequent topology changes, reuse failure, and rebuild stress.

Candidate systems:

- RDX or TATB from the top-level LAMMPS examples;
- the versioned RDX parameterization and structure; and
- HNS only if its source README, parameterization scope, and generated
  trajectory pass an independent chemistry review.

Pilot conditions may locate a useful churn range. The exact temperature,
pressure, ensemble, equilibration, production window, and frame cadence must
then be frozen before validation/blind analysis. A visually dramatic reaction
is not itself a correctness result.

## Sizes and grouping

Target approximately 2k, 8k, 32k, and at least 100k atoms where source cells,
memory, and simulator limits permit. Generate sizes only by a documented
physical construction such as integer periodic replication followed by a
frozen equilibration protocol. Report exact atom counts; approximate labels
are presentation shorthand.

The independent unit is a complete
`source-system x condition x replication x trajectory-seed` group. All frames
from one group remain together. Adjacent frames, periodic replicas derived
from the same stochastic trajectory, and pilot continuations may not cross
development, validation, and blind cohorts.

Use at least three production seeds per regime. Seeds, thermostat/barostat
streams, initial velocities, and frame-selection offsets must be
domain-separated from compiler and scheduler seeds.

## Acquisition and trajectory freeze

For each group, retain:

- immutable upstream repository commit and release identity;
- original and normalized source-file hashes;
- LAMMPS version, build configuration, packages, compiler, and command line;
- force-field references and source README;
- initial structure and replication transform;
- ensemble, boundary conditions, timestep, cutoffs, neighbor settings,
  temperature/pressure schedule, equilibration and production lengths;
- QEq style, tolerance, maximum iterations, update frequency, and warning
  policy;
- all random seeds and their semantic roles;
- dump fields, cadence, units, atom ordering policy, and restart policy; and
- stdout, log, restart, and trajectory artifact hashes.

The acquisition tool must fail closed on a changed upstream file, missing
license/provenance, atom-ID duplication, nonfinite field, inconsistent box,
unsupported element, or QEq parameter mismatch.

## QEq extraction contract

For every retained frame, export enough information to reconstruct the exact
QEq problem independently:

- atom IDs, element/type, position, charge, periodic box, and boundary flags;
- electronegativity, hardness, shielding/orbital parameter, and total charge;
- the canonical neighbor pairs used by the QEq operator and their periodic
  images;
- diagonal and pair-interaction terms or an independently replayable
  matrix-free operator;
- both right-hand sides used by the dual-RHS constrained solve;
- the initial/warm-start vectors and stopping rule;
- LAMMPS-reported iteration/status diagnostics; and
- a canonical communication-demand graph derived without future-frame
  information.

Canonical atom order is ascending immutable atom ID. Pair order is canonical
`(min_id, max_id, image)` order. Conversion must round-trip a retained frame
and reproduce the operator action before the frame can enter a cohort.

## Numerical reference and gates

Freeze tolerances only after development pilots and before validation/blind
results. The final protocol must report, at minimum:

- independent recomputed residual norms for both right-hand sides;
- total-charge error;
- constrained KKT stationarity and feasibility residuals;
- maximum and RMS charge error against a float64 reference;
- electrostatic/QEq energy error;
- force error where the complete force contribution can be reconstructed;
- iteration count, breakdown/nonconvergence status, and nonfinite scans; and
- trajectory guardrails over a prespecified window.

Reference hierarchy:

1. a float64 independently assembled operator and constrained direct solve for
   sizes where it is tractable;
2. a float64 iterative solve with a stricter stopping criterion plus
   independently recomputed residual/KKT checks for larger cases; and
3. the source LAMMPS result as a software differential, not the sole truth
   source.

Every WSE result must satisfy the frozen per-frame numerical gate. A failed or
nonconverged frame is retained and reported; it may not be silently removed.
Performance summaries exclude a frame only under a prespecified estimand that
also reports the failure rate and treats differential failure as a failed
quality gate.

## Persistent scheduling arms

At each frame, compare:

- rebuild from scratch;
- exact schedule reuse with verification;
- causal patch with verification;
- reuse-until-invalid followed by rebuild; and
- an oracle retrospective reuse analysis reported separately and never used
  by the online algorithm.

The online policy sees only the current and prior frames. It may not use the
next frame, final trajectory length, future churn, or blind-cohort outcomes.
Record:

- demand additions/removals and changed payloads;
- retained tree, pack, and epoch decisions;
- verifier rejection reason;
- patch and rebuild counts;
- compile, verify, upload, switch, and device-cycle components;
- reuse lifetime and amortization denominator; and
- exact source/image/schedule hashes.

## Performance estimand

The primary simulator estimand is the paired group-level geometric mean of:

`cycles_A2 / cycles_strongest_compile_legal_control`

for complete QEq solves on frames passing the common numerical gate. The
strongest control is selected by a frozen development-only rule, not per blind
frame. Cluster bootstrap resampling is over whole trajectory groups.

Target gates:

- ratio at most 0.80 in at least two chemistry regimes;
- upper 95 percent group-bootstrap bound below 1.0 for the primary pooled
  estimand;
- schedule build, verification, upload, patch, and switching below 5 percent
  of amortized complete-solve cycles; and
- no differential convergence or numerical-quality regression.

Report frame-weighted summaries only as secondary diagnostics because long
trajectories must not dominate the inferential unit.

## Required controls

The compile-legal matrix includes:

- A1.1 fixed-tree scheduler;
- A2 joint compiler;
- XY, YX, shortest-path-union, and SFC tree-then-schedule controls;
- unbatched exact unicast;
- dense/row-column collective where semantically legal;
- hand-written CHO105 CSL golden control;
- schedule rebuild, reuse, and patch ablations;
- single-RHS versus dual-RHS treatment;
- warm versus cold numerical start; and
- CPU and GPU/LAMMPS context where an apples-to-apples complete-solve
  measurement can be obtained.

CPU/GPU wall time is not compared directly with Fabric Simulator cycles.
Cross-platform speedup requires physical WSE-3 elapsed-time measurements under
the later physical protocol.

## Stop rules

Narrow or stop the chemistry claim if:

- a source or force field lacks defensible provenance;
- the extraction cannot reproduce the source QEq operator;
- WSE and reference numerical gates disagree;
- reuse uses future information or mixes trajectory groups;
- schedule management exceeds 5 percent after the prespecified amortization
  window;
- fewer than two regimes show a meaningful simulated-cycle improvement;
- topology churn eliminates the intended persistent behavior; or
- a stronger compile-legal control removes the A2 advantage.

This cohort can support a chemistry/HPC paper only after the compiler and
generated-CSL gates pass. It cannot rescue a weak or nonexistent compiler
contribution.
