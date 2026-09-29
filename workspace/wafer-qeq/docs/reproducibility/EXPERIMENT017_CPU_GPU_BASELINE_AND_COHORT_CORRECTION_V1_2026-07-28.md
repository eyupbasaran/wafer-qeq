# Experiment 017 CPU/GPU baseline and cohort correction v1

Date: 2026-07-28

Status: **prospective, outcome-free, owner-review-pending, and inactive**.

This document is a pre-freeze correction candidate. It does not amend an
existing freeze, authorize implementation on protected inputs, authorize
payload acquisition, authorize validation or blind execution, authorize use
of a GPU or WSE-3 allocation, or report a performance result. Activation
requires the owner and external prerequisites listed below plus a separately
sealed machine-readable protocol.

## Decision and current evidence state

CPU/GPU performance-baseline readiness is **RED: no eligible CPU or GPU timing
evidence exists**.

The repository currently contains:

- a dense NumPy FP64 fused two-right-hand-side Jacobi-PCG reference in
  `src/waferqeq/pcg.py:23-150`;
- dense FP64 KKT and direct-dual correctness oracles in
  `src/waferqeq/direct.py:11-60`;
- a 32-atom synthetic milestone that records iterations and numerical errors,
  but no elapsed-time endpoint, in
  `experiments/000_cpu_oracle/RESULTS.md:22-47`;
- NumPy as the only required numerical dependency and SciPy as an optional
  formal dependency in `pyproject.toml:11-26`;
- a historical FP32 WSE profile with replacement interval 8, iteration cap
  128, `rtol=1e-5`, and `atol=1e-7` in
  `experiments/006_cho105_sparse_wse/run_m3_pcg_full_solve.py:37-44`; and
- no CUDA, HIP, Kokkos, PETSc, production LAMMPS executable, sparse native
  CPU benchmark, GPU benchmark, or retained CPU/GPU timing record.

All proposed real-chemistry systems remain unacquired or ineligible under
`docs/reproducibility/CHEMISTRY_ACQUISITION_AND_QUALIFICATION_2026-07-27.md:70-85`.
The existing five-seed design at lines 136-174 is not carried forward as a
confirmatory performance design. Existing CHO105 and Gate E artifacts remain
development or historical evidence under their current custody restrictions.

The intended physical target and its no-result state remain those in
`docs/paper/EXPERIMENT017_ACCEPTANCE_SCORECARD_V1_2026-07-27.md:20-30`.
This correction adds no result to that scorecard.

## Exact baseline arm universe

Every arm consumes the same canonical frame identity and reports the same
external numerical endpoints. An implementation name is not evidence that an
arm satisfies its contract.

| Arm | Required implementation and role | Timing eligibility |
| --- | --- | --- |
| `REF64` | Independently assembled FP64 KKT solve where tractable and a stricter-tolerance FP64 sparse iterative reference at larger sizes | Correctness only; never a performance denominator |
| `CPU-PROD` | Pinned stock LAMMPS `qeq/reaxff/omp dual`, with one development-selected MPI-rank, OpenMP-thread, binding, and NUMA configuration per frozen size tier | Eligible only after build, numerical, timing, and hardware qualification |
| `GPU-PROD` | Pinned stock LAMMPS `qeq/reaxff/kk`, which processes S and T in parallel, with explicit-matrix and `matfree` candidates only when the selected source version officially supports them | Eligible only after build, numerical, timing, and hardware qualification |
| `CPU-SAME` | Optimized sparse fused two-RHS Jacobi-PCG implementing the `P32-isolation` contract on the same full CPU node as `CPU-PROD` | Same-algorithm architecture control |
| `GPU-SAME` | Optimized CUDA, HIP, or Kokkos sparse-matrix/two-column application plus fused PCG reductions implementing `P32-isolation` | Same-algorithm architecture control |
| `WSE-C` | Strongest qualified SDK/global-collective complete-QEq control | Mandatory WSE control |
| `WSE-P` | Best qualified exact planar complete-QEq implementation | Mandatory WSE mechanism control |
| `WSE-G` | Graph-selective sparse dual-RHS complete-QEq implementation | Mandatory WSE mechanism control |
| `WSE-A` | Frozen model-selected hybrid and proposed arm | Proposed WSE arm |

On development parents only, the native control envelope must also test
separate classical PCG, simultaneous/fused PCG, and PIPECG or another
communication-reduced CG when its mathematical and numerical contract is
legal. The strongest eligible method is selected by the rule below. iEL-SCF,
particle-mesh QEq, and other changed scientific methods are context, not
substitutes for an algorithm-matched arm.

### Allowed same-arm omission proof

`CPU-SAME` may be omitted only if `CPU-PROD` proves all of the following;
`GPU-SAME` has the identical rule relative to `GPU-PROD`:

1. exact canonical operator, right-hand-side, and initial-state input bytes;
2. the complete `P32-isolation` storage, arithmetic, accumulation, and
   reduction profile;
3. the same fused two-RHS recurrence, Jacobi preconditioner, replacement
   interval, iteration cap, and stopping rule;
4. independently replayed iteration, stop, residual, and charge traces on
   every development qualification fixture;
5. no extra method-specific preprocessing or transfer outside the charged
   timing region;
6. source, build, compiler, linked-library, executable, and hardware hashes;
   and
7. a pre-validation independent review receipt that explicitly authorizes the
   dual role.

Failure or absence of any item retains the separate `SAME` arm. An omission
cannot be chosen after validation or blind results are observed. `REF64`,
`CPU-PROD`, `GPU-PROD`, and the four WSE arms have no analogous omission rule.

## Numerical contracts

### `P32-isolation`

This is the primary algorithm-isolation profile for `CPU-SAME`, `GPU-SAME`,
and all WSE arms. Before validation it must bind:

- exact canonical FP32 operator, right-hand-side, parameter, and starting-state
  bytes;
- FP32 state and operator storage;
- every multiplication, accumulation, dot-product, norm, and global-reduction
  precision and order policy;
- fused two-RHS classical PCG semantics with independent convergence masks;
- Jacobi preconditioning;
- cold-neutral, previous-candidate-frame, and projected-extrapolated start
  adapters, with previous-candidate-frame as the primary causal mode;
- candidate values for development qualification only: replacement interval
  8, maximum 128 iterations, `rtol=1e-5`, and `atol=1e-7`; and
- exact nonfinite, curvature-loss, breakdown, replacement, convergence, and
  failure dispositions.

The numerical values above inherit the historical WSE profile only as
prefreeze candidates. They become authoritative for the new cohort only after
development qualification, owner review, and external sealing. All arms use
one frozen profile; a per-arm tolerance chosen to improve timing is forbidden.

### `P64-production`

`CPU-PROD` and `GPU-PROD` use the selected stock LAMMPS build's FP64
production semantics. They receive the same physical frame, atom order,
parameters, total charge, and causal charge-space start as `P32-isolation`.
Their internal stopping interpretation may differ from the native profile, so
development may select one LAMMPS tolerance that meets or exceeds the common
external quality gate. The selected tolerance and maximum-iteration count are
then frozen for both production arms before validation.

`P64-production` is a time-to-validated-solution comparison, not an
identical-arithmetic comparison. Its results may not be used to attribute a
difference solely to hardware or routing.

### Common external quality gate

Every retained frame in every arm must pass:

- fresh independently recomputed residuals for both S and T systems;
- signed and absolute total-charge error;
- constrained KKT stationarity, feasibility, and scaled backward error;
- maximum, RMS, and element-stratified charge error against `REF64`;
- QEq energy error;
- nonfinite, breakdown, convergence, iteration, and stopping checks; and
- the prospectively selected force, energy-component, and trajectory
  observables for that chemistry regime.

Thresholds remain null until development-only numerical qualification and
chemistry review. They must be sealed before validation. A different
iteration count across hardware is retained and reported; it is not silently
forced to agree. Simulator-to-physical transfer retains the stricter identity
requirements in
`experiments/007_wse3_hardware_validation/SIMULATOR_TO_HARDWARE_PROTOCOL_V1.md:24-52`.

## Timing contracts

All input parsing, output formatting, and file I/O occur outside measured
regions. Each timed region starts and ends at a documented synchronized event.
Asynchronous CPU, GPU, or WSE work that has not completed at the end event is
inside the interval.

### `resident-complete-solve`

Begin after the sparse operator or matrix-free neighbor metadata,
preconditioner, both right-hand sides, complete start state, and selected WSE
schedule/descriptor are resident on the target.

Include:

- both S and T solves;
- every sparse application, local operation, reduction, barrier, convergence
  check, residual replacement, and breakdown check;
- charge-constraint scalar construction and final charge reconstruction;
- device-side selector or switch work required on every solve;
- completion/status publication; and
- the final synchronization needed to make status and charges readable.

End only when the complete solve has finished and immutable completion status
is available. Charge-vector transfer to archival host storage is excluded
from this region and reported separately. This region is diagnostic and may
not be called operational or end-to-end QEq.

### `operational-complete-QEq`

Begin with the next canonical frame's positions, atom types, periodic cell,
QEq parameters, and legal prior-frame state available in the application
memory domain used by that platform.

Include:

- per-frame neighbor and QEq-operator construction or validation;
- preconditioner construction or update;
- causal graph construction;
- schedule selection, verification, reuse decision, patch, rebuild, and
  fallback;
- every method-specific transform, cache lookup, failed candidate, and
  verifier call;
- required host/device or host/WSE per-frame transfers and uploads;
- all work in `resident-complete-solve`; and
- transfer and synchronization required to return validated charges and status
  to the application memory domain.

End only when the application can consume the validated charges and status.
This is the primary cross-platform complete-QEq endpoint.

### Charged, excluded, and separately reported work

Common content-addressed source verification, canonical atom ordering, and
offline cohort materialization are computed once and are free to all arms.
Executable compilation, link, program load, one-time force-field parsing,
allocation startup, and archival file I/O are excluded from both timing
regions but reported separately.

Every arm-specific preprocessing step is charged. Reused operators,
preconditioners, schedules, descriptors, or device state are free only after
their original construction and transfer have been charged to the same
causal parent sequence. No future frame, final trajectory length, blind result,
or retrospective best rebuild point may inform reuse.

Every eligible parent-size sequence reports both horizons:

- `H16`: the preselected contiguous 16-frame sequence used for the short
  resident and operational comparison; and
- `H64`: all 64 consecutive qualified frames, used for the primary
  operational amortization, break-even, and steady-state report.

Both horizons are mandatory. A favorable one may not replace an unfavorable
one. The single-frame cold result is a required diagnostic but not an
independent estimand. Schedule-management overhead below five percent is
tested on `H64`; without a complete `H64`, no steady-state or below-five-percent
claim is allowed.

CPU intervals require process affinity, fixed thread/rank counts, NUMA
placement, a barrier, and a monotonic clock. GPU intervals require explicit
device synchronization and both device-event and host-wall records. WSE
device cycles, loaded-kernel time, end-to-end host time, compile time, and
energy remain distinct. No Fabric Simulator host wall time may enter a
CPU/GPU/WSE speedup.

## Cohort contradiction closure

### Definitions

A **regime** is one prospectively qualified chemistry root and condition:
stable ZnOH or its prospectively declared alternate, moderate-churn CHO, and
reactive RDX. These three roots support only finite-cohort conclusions.

A **parent group** is
`chemistry-root x condition x independently generated trajectory seed` before
any deterministic size materialization. It is the resampling and
generalization unit. Every size descendant, frame, start arm, software arm,
hardware arm, repetition, and continuation stays inside its parent.

A **parent-size sequence** is one parent group materialized at one frozen size
by a chemistry-reviewed physical construction and equilibration protocol.
Size descendants sharing a parent are paired repeated measures, not
independent groups. Frames, atoms, iterations, PEs, GPU kernels, and technical
blocks are also not independent groups.

The corrected seed roles per regime are:

- seed indices 0-1: development;
- seed indices 2-3: validation; and
- seed indices 4-11: eight blind parent groups.

Thus the blind inferential population contains exactly
`3 regimes x 8 blind parents = 24 independent parent groups`. Development and
validation parents never enter blind estimates.

### Minimum ICS tier

The minimum compiler-centered ICS tier uses:

- the 24 blind parent groups above;
- two frozen size cells per parent;
- 48 blind parent-size sequences; and
- 16 preselected performance frames per sequence, or 768 nested performance
  frames.

This tier may support a finite-cohort compiler and complete-QEq evaluation
only after all backend, baseline, and chemistry gates pass. Two sizes do not
support a scaling claim. Without physical WSE-3, CPU/GPU wall time is context
only and the paper must label WSE results as Fabric Simulator results.

### Credible SC tier

The minimum SC-oriented tier uses:

- the same 24 blind parent groups;
- at least three prospectively frozen size cells per parent;
- a small qualification size, a materially separated middle size, and a
  qualified large size of at least 100,000 atoms where the chemistry and
  target permit;
- 72 blind parent-size sequences; and
- 16 preselected performance frames per sequence, or 1,152 nested performance
  frames, plus every sequence's complete `H64`.

The SC tier additionally requires physical WSE-3, one complete modern CPU
node, one current datacenter GPU, and the full accelerator-node configuration
available to the study. Three sizes are a minimum opportunity to test
scaling, not proof of scaling. A scaling claim additionally requires the
prospectively defined trend and utilization gates to pass.

Exact atom counts, state points, construction transforms, and size IDs remain
null until chemistry review. Approximate labels cannot authorize generation.

## Chemistry producer and performance-baseline version separation

The chemistry producer remains exactly:

- LAMMPS tag `stable_22Jul2025_update4`;
- commit `611ca3b7f8525ba802373b04f9e3d632d515f7e3`; and
- the exporter and qualification boundary already named by
  `docs/reproducibility/CHEMISTRY_ACQUISITION_AND_QUALIFICATION_2026-07-27.md:112-134`.

The official stable documentation lists `qeq/reaxff/omp dual`, states that
`qeq/reaxff/kk` always solves S and T in parallel, and does **not** list the
`matfree` keyword:

- <https://docs.lammps.org/stable/fix_qeq_reaxff.html>
- <https://docs.lammps.org/stable/Speed_kokkos.html>

The current official documentation lists `matfree` only for
`qeq/reaxff/kk`:

- <https://docs.lammps.org/fix_qeq_reaxff.html>
- <https://docs.lammps.org/Speed_kokkos.html>
- <https://docs.lammps.org/Build_extras.html>

Therefore `stable_22Jul2025_update4` may not be described as the matrix-free
Kokkos baseline.

The outcome-free resolution rule is:

1. Never regenerate, relabel, or mutate chemistry-producer evidence to obtain
   a newer performance implementation.
2. Retain the producer-version explicit-matrix `/kk` build as a mandatory
   development candidate.
3. Owner review may nominate one newer immutable LAMMPS release or commit as a
   performance-baseline candidate only.
4. The newer candidate is eligible only if its source/build custody closes and
   an independent differential proves identical canonical operator action,
   right-hand sides, charge convention, frame membership, and common external
   numerical-gate acceptance.
5. On development parents only, compare eligible explicit-matrix and
   officially supported matrix-free candidates under the same hardware,
   timing, and tuning budget.
6. Freeze one `GPU-PROD` implementation per size tier before validation. If
   the newer candidate fails eligibility, use the producer-version
   explicit-matrix implementation and report that `matfree` was unavailable.
7. Never switch versions or implementation mode in response to validation or
   blind performance.

This separates immutable chemistry provenance from a stronger contemporary
performance baseline without laundering a version change into the producer.

## Tuning, repetitions, and statistics

Only development parent groups may choose:

- CPU MPI ranks, OpenMP threads, affinity, NUMA policy, and eligible LAMMPS
  CPU style;
- GPU count, ranks per GPU, neighbor-list mode, GPU-aware MPI setting, native
  launch parameters, and eligible explicit-matrix versus matrix-free mode;
- native separate, simultaneous, fused, and legally communication-reduced CG
  candidates;
- warmup count and objective environmental invalidation thresholds; and
- one configuration per hardware class and predeclared size tier.

Primary selection is the fastest configuration that passes every common
external quality gate and resource constraint. Selection uses equal tuning
budgets and development parents only. Validation checks the frozen
implementation and timing machinery; it cannot select or retune a method.
Blind parents are executed once under the sealed choices.

The retained candidate is 30 complete technical blocks per
parent-size-horizon-arm. A calibration-only reduction to 20 is permitted only
if its denominator and precision justification are externally sealed before
any validation timing. A block is complete only when every required arm for
that platform is present, qualified, and environment-valid.

For each arm, parent, size, and horizon:

1. aggregate the frozen frame times within each complete technical block using
   the arithmetic mean of log times;
2. take the median block summary;
3. form workload-paired log ratios from arm medians;
4. aggregate size descendants within their parent before inference; and
5. give equal weight to each parent and then each regime.

Cross-platform comparisons are workload-paired, not falsely described as
same-session paired. Within-platform arm orders are counterbalanced.

The prefreeze analysis candidate uses 100,000 stratified whole-parent PCG64
bootstrap replicates, seed `20260728`, and two-sided percentile 95% intervals.
Resampling occurs within regime. Holm correction covers the three
regime-specific claims and the separately stated CPU and GPU comparisons.
Frame-weighted, atom-weighted, iteration-weighted, or repetition-weighted
statistics are secondary diagnostics only.

Every requested parent, size, frame, horizon, arm, and block remains in the
ledger. Missing, interrupted, nonfinite, nonconverged, numerically rejected,
or environment-invalid runs are never silently removed, imputed, or replaced.
A missing or quality-failing arm invalidates the complete comparison block.
The primary performance gate requires 100% common numerical acceptance.
A separately sealed intention-to-treat sensitivity assigns differential
failure an unfavorable result; it cannot rescue the primary gate.

## Prospective success and failure gates

The following are thresholds, not observed results:

1. Every arm passes 100% of the common numerical gate on the retained
   population.
2. `WSE-A / WSE-C` complete-QEq cycles are at most 0.80 in at least two
   qualified regimes, with the pooled whole-parent upper 95% bound below 1.0.
3. On physical WSE-3, operational complete-QEq speedup of `WSE-A` is at least
   1.25 relative to each frozen production CPU and GPU comparator, each lower
   95% whole-parent bound exceeds 1.0, and at least 80% of eligible larger
   blind parent-size pairs improve for each comparator.
4. Schedule construction, verification, selection, patch, rebuild, transfer,
   upload, and switching consume less than 5% of `H64`
   `operational-complete-QEq` time in every regime claimed persistent.
5. The SC scaling gate requires a prospectively specified nonregression trend,
   utilization report, and complete full-GPU-node comparison; merely having
   three sizes does not pass it.

Failure dispositions:

- no physical WSE-3 means no CPU/GPU/WSE wall-time speedup, throughput,
  full-wafer scaling, or energy claim;
- no full accelerator-node result means no SC-scale GPU comparison;
- failure against either production comparator forbids claiming speedup over
  that hardware class;
- differential numerical failure stops the primary performance claim;
- failure of the five-percent gate forbids a persistent operational-overhead
  claim;
- failure of the internal WSE cycle gate narrows the work to mechanism or
  compiler evidence; and
- the minimum ICS tier may never be reinterpreted as evidence of scaling.

## Owner and external prerequisites

Before implementation touches protected chemistry, acquisition, validation,
blind timing, GPU timing, or WSE execution, all of the following must close:

1. real author identity, initial repository commit/tag, and an externally
   verifiable immutable timestamp;
2. project license plus item-level chemistry, exporter, and SDK
   redistribution decisions;
3. explicit owner approval for chemistry acquisition, trajectory generation,
   paid compute, GPU use, and physical WSE-3 use;
4. chemistry-domain review of each root, condition, force field, size
   construction, and observable gate;
5. exact CPU, GPU, and WSE hardware-access records plus exclusive-run policy;
6. immutable LAMMPS producer and performance-baseline source/build closures;
7. machine-readable arm, cohort, numerical, timing, failure, and analysis
   schemas with independent verification;
8. development-only power and timer calibration plus externally sealed
   validation/blind partitions; and
9. a final owner-reviewed activation receipt that states exactly which tier is
   authorized.

This document authorizes no execution, acquisition, upload, external message,
allocation expenditure, validation access, or blind-result access.

