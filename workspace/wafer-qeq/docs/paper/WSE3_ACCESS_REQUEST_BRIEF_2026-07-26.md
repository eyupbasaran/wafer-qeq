# WaferQEq physical WSE-3 access request brief

Date: 2026-07-26

> **SUPERSEDED — DO NOT SUBMIT.** This dated brief is retained as historical
> planning evidence. Its 150 WSE-3-hour, 500 GB, and measurement-window
> quantities were not confirmed by a facility and are not approved allocation
> units or amounts. Prepare any future ALCF request from
> [the current ALCF DD submission template](../hardware/ALCF_DD_WAFERQEQ_SUBMISSION_TEMPLATE_2026-07-26.md),
> using only facility-confirmed units and quantities after PI and institutional
> approval.

Status: superseded internal planning draft; not submission-ready and not submitted.

## Project summary

WaferQEq is developing a certifying compiler for persistent, causal,
irregular small-payload multicast on Cerebras wafer-scale meshes. The
compiler constructs independently replayable communication schedules, lowers
them to CSL, and reuses them across repeated sparse scientific computations.
Charge equilibration in reactive molecular dynamics is the flagship
application; repeated sparse matrix-vector multiplication and unstructured
node-to-element exchange are independent generality workloads.

The requested physical WSE-3 allocation will answer one bounded question:

> Do compiler-generated persistent schedules that improve verified abstract
> communication structure and Fabric Simulator cycles also improve complete
> application execution on physical WSE-3, with predictable
> simulator-to-device error?

The project will not use host wall time, simulator output, or abstract epoch
counts as physical performance evidence.

## Why physical WSE-3 is necessary

The compiler can be developed and checked extensively in Fabric Simulator,
but four effects require an appliance:

1. the legality and resource behavior of the generated CSL image under the
   production compiler/runtime;
2. the relationship between simulated cycles and device cycles;
3. schedule-build, upload, patch, and switching overhead in a complete
   repeated workload; and
4. interference, run-to-run variability, and operational constraints that a
   simulator does not reproduce.

The ALCF CSL guide explicitly distinguishes Simulator Mode from Appliance
Mode and documents compiling and launching custom CSL against the physical
cluster:
<https://docs.alcf.anl.gov/ai-testbed/cerebras/csl/>.

## Readiness at application time

Completed foundations:

- content-addressed chemistry input with numerical provenance;
- a formal abstract causal multicast-packing-scheduling problem;
- exact oracle and independent MILP differential checks;
- 65 sealed development cases with zero oracle/MILP mismatches;
- a deterministic A1.1 fixed-tree compiler result on a 6,288-operation
  chemistry-derived schedule;
- independent schedule, lower-bound, and precedence-certificate replay;
- hand-written CHO105 CSL/Fabric Simulator kernels retained as golden
  controls; and
- a frozen scale/truth preregistration that prohibits retrospective metric or
  gate changes.

Physical execution will not begin until compiler-generated CSL passes line,
branch, congested-mesh, and M4 Fabric Simulator conformance with at least 30%
compiler-reported memory, instruction, and routing headroom.

## Requested allocation

Requested project period: **four months**, renewable only if the initial
gates pass.

Requested device time: **150 WSE-3 hours**.

Requested project storage: **500 GB**.

Requested support:

- custom CSL compilation and Appliance Mode;
- access to device cycle/status data available to ordinary projects;
- advice on production-safe resource and routing audits;
- if operationally possible, twelve stable two-hour measurement windows for
  the final counterbalanced blind campaign; and
- a technical contact for resolving simulator/appliance semantic
  discrepancies, not for application algorithm development.

The 150-hour request is divided as follows:

| Work package | WSE-3 hours | Purpose |
| --- | ---: | --- |
| Environment and three generic fixtures | 15 | Compile/run line, branch, and congested schedules; fail fast on legality |
| Generated M4 versus hand-written golden control | 20 | Differential traces, resource ledger, and cycle correlation |
| Twenty-four calibration points | 25 | Freeze measurement and simulator/device-correction protocol |
| Blind persistent QEq campaign | 55 | Counterbalanced compiler/control runs across larger preregistered pairs |
| Two non-QEq persistent workloads | 20 | Test whether the mechanism generalizes |
| Rerun and queue-loss reserve | 15 | Retain failures without silently dropping cases |
| **Total** | **150** | |

Unused hours will be returned. Failure of a prerequisite gate stops the
downstream campaign rather than consuming the full award.

## Physical experiment design

### Calibration phase

Use 24 non-blind calibration points only to choose repetitions, cooldown,
queue/session handling, and simulator/device error reporting. Calibration
cannot change the compiler objective, workload cohort, baseline, correctness
tolerances, or success thresholds.

### Frozen blind phase

After calibration:

- freeze binaries, compiler configuration, workload manifests, run order,
  correctness thresholds, and analysis code;
- randomize and counterbalance compiler/control order within workload-size
  pairs;
- retain warm-ups, failures, retries, and excluded runs with explicit reason
  codes;
- never mix future trajectory information into schedule reuse decisions; and
- analyze by workload group, not by treating correlated frames as independent
  samples.

Primary advance gates:

- complete-QEq speedup of at least 1.25x on at least 80% of larger
  preregistered workload/size pairs;
- workload-cluster bootstrap lower 95% confidence bound above 1.0;
- schedule-management overhead below 5%;
- simulator/device cycle error at most 10% median and 20% p95; and
- all preregistered residual, charge, KKT, energy, and available force checks
  pass.

No energy claim will be made without direct facility-supported measurement.

## Controls

Every proposed schedule will be compared against the strongest legal control
available at the same compiler budget:

- the hand-written CHO105 CSL kernel where semantically equivalent;
- compiler-generated A1.1 fixed-tree scheduling;
- XY/YX or shortest-path tree-then-pack scheduling;
- unbatched causal scheduling;
- dense collective behavior where legal; and
- rebuild, patch, and reuse arms for persistent workloads.

A reduction in host batches is reported as structure only unless it produces
a compiler-generated simulator-cycle reduction and then a physical
application-time reduction.

## Reproducibility and facility impact

The project will publish, subject to facility security rules:

- the generic CSL fixtures and compiler lowering interface;
- content-addressed workload and schedule manifests;
- simulator/device calibration pairs and error analysis;
- failures, fallbacks, compiler/resource reports, and negative results; and
- a reproducible artifact containing the strongest legal control.

No proprietary molecular data or restricted model weights are required.
Workloads are small scientific kernels and public/synthetic molecular
systems. The project does not require external network access during measured
device runs.

## Application routes verified on 2026-07-26

### ALCF Director's Discretionary program - recommended primary route

ALCF currently lists Cerebras CS-3 as available through an allocation request
and accepts AI Testbed proposals through its Director's Discretionary program
year-round:

- <https://www.alcf.anl.gov/alcf-ai-testbed>
- <https://www.alcf.anl.gov/science/directors-discretionary-allocation-program>
- <https://docs.alcf.anl.gov/ai-testbed/>

The DD program is open to university, industry, and government researchers;
DOE sponsorship is not required. Published guidance describes small,
typically three-to-six-month awards. This route is therefore the primary
recommendation for a custom-CSL compiler study.

### PSC Neocortex through ACCESS or NAIRR - eligibility-dependent route

PSC currently lists Neocortex CS as an active production ACCESS resource
powered by CS-3/WSE-3:

- <https://operations.access-ci.org/node/946>
- <https://www.psc.edu/resources/neocortex/allocations/>
- <https://portal.neocortex.psc.edu/docs/allocations.html>

PSC states that free Neocortex projects must be non-proprietary and led by an
eligible PI at a US academic or nonprofit research institution; students
cannot serve as PI. If the project team does not satisfy that rule, it should
not attempt to route around it. Use ALCF or add a genuine eligible research
collaborator with scientific and supervisory responsibility.

## Fields the project owner must complete

- Principal investigator name, title, institution, and country:
  `[TO COMPLETE]`
- PI eligibility for ALCF:
  `[TO CONFIRM]`
- PI eligibility for PSC/ACCESS:
  `[TO CONFIRM OR MARK NOT ELIGIBLE]`
- Project members and roles:
  `[TO COMPLETE]`
- Prior Cerebras/CSL experience:
  `[INSERT SDK version, Fabric Simulator campaigns, and relevant results]`
- Institutional data/security review:
  `[TO COMPLETE]`
- Preferred four-month start window:
  `[TO COMPLETE]`
- Facility contact history or collaborator:
  `[OPTIONAL]`

## Go/no-go before submission

Submit this request only when:

1. the PI and institutional eligibility fields are correct;
2. the repository has a stable baseline commit and public/private artifact
   location suitable for facility review;
3. the generic CSL line and branch fixtures compile in Fabric Simulator;
4. requested hours are reconciled with the facility's accounting unit; and
5. the project owner agrees that a simulator-only result remains the final
   claim if physical access is unavailable or hardware gates fail.
