# ALCF Director's Discretionary proposal: WaferQEq

Date prepared: 2026-07-26

Status: submission template, not submitted. Replace every `[REQUIRED: ...]`
field, obtain PI and institutional approval, reconcile the request with the
allocation form's current accounting units, and perform the final checklist
before submission.

This document supersedes numerical resource estimates in earlier internal
access-request drafts. It intentionally does not invent CS-3 allocation or
storage units. The project team must confirm the correct units and amount with
ALCF before copying this draft into the request form.

## Administrative information

| Field | Proposal entry |
| --- | --- |
| Project title | **Certifying compilation of recurring irregular micro-multicast for wafer-scale scientific kernels** |
| Principal investigator | `[REQUIRED: full name and title]` |
| Institution | `[REQUIRED: legal institution name]` |
| Institution type | `[REQUIRED: university / industry / government agency]` |
| Country | `[REQUIRED: country]` |
| PI email | `[REQUIRED: institutional email]` |
| Technical contact | `[REQUIRED: name and email]` |
| Project members and roles | `[REQUIRED: names, institutions, countries, and roles]` |
| Requested start date | `[REQUIRED: date]` |
| Requested duration | `[REQUIRED: three to six months]` |
| Requested platform | Cerebras CS-3 through the ALCF AI Testbed |
| Related allocation or project | `[REQUIRED: identifier, or "none"]` |
| DOE sponsorship | Not required by the DD program; `[REQUIRED: disclose any actual sponsorship]` |

ALCF describes Director's Discretionary (DD) awards as rolling, year-round
awards that are usually three to six months, renewable, and open to university,
industry, and government researchers without requiring DOE sponsorship. The
program lists Cerebras among its available AI accelerators. See
[the official DD program page](https://www.alcf.anl.gov/science/directors-discretionary-allocation-program)
and [ALCF allocation guidance](https://docs.alcf.anl.gov/account-project-management/allocation-management/).

## Short project summary

WaferQEq investigates a certifying communication compiler for recurring,
source-specific, heterogeneous micro-multicast on wafer-scale meshes. The
compiler jointly selects multicast trees, co-packs small payloads, and
schedules causal communication epochs under explicit route, queue, color,
link, and local-memory constraints. It emits a schedule and compact certificate
that are checked independently before lowering through one descriptor-driven
CSL execution engine.

The flagship scientific workload is repeated charge equilibration (QEq) in
reactive molecular simulation. QEq repeatedly applies sparse operators and
communicates several small fields over a slowly changing interaction graph,
making persistent communication schedules potentially valuable. Repeated
sparse matrix-vector multiplication is an independent generality workload.

The central hypothesis is that joint tree-packing-scheduling reduces complete
device cycles relative to the strongest legal equal-budget decompositions, and
that the improvement survives schedule construction, upload, patching, reuse,
and complete QEq execution. A narrow formal separation construction currently
shows that fixed-tree batch-first optimization can be arbitrarily worse in
causal depth; the broader compiler and performance claims remain unproved.
ALCF resources are requested to establish compiler legality, validate
simulator-to-device transfer, and conduct a bounded calibration-first physical
campaign. Negative results and failed gates will be retained and reported.

## Scientific and HPC objectives

The project asks four falsifiable questions:

1. Can one generic descriptor-driven CSL engine faithfully execute
   independently certified line, branch, congestion, and chemistry-derived
   communication schedules?
2. Does jointly optimizing multicast trees, heterogeneous co-packing, and
   causal epochs outperform the strongest predeclared equal-budget controls,
   including adapted decoupled synthesis pipelines and the full eight-cell
   tree/packing/scheduling factorial?
3. Do reductions in a verified abstract objective predict complete Fabric
   Simulator cycles, and with what uncertainty?
4. Do simulator improvements survive on physical CS-3 for complete recurring
   QEq and repeated sparse execution, including schedule-management overhead?

The proposed contribution is not a new QEq numerical method, a first WSE
compiler, a first multicast primitive, or a first sparse WSE kernel. The
candidate contribution is the combination of:

- a causal multicast-packing-scheduling formulation for overlapping
  source-specific terminal sets and heterogeneous few-word fields;
- a joint optimizer with explicitly charged, equal-budget comparisons;
- a lightweight independent certificate checker;
- translation validation from schedule bytes through compiled image and
  runtime readback; and
- evidence that the same mechanism benefits complete recurring chemistry and
  a non-QEq sparse workload.

## Why leadership-class CS-3 resources are necessary

CPU-only execution and host-side schedule replay cannot establish production
route legality, compiler resource placement, device synchronization, actual
cycle behavior, or simulator-to-device error. Fabric Simulator is appropriate
for debugging and prospective validation, but it cannot establish physical
run-to-run behavior or complete appliance overhead.

The ALCF CSL guide states that the Cerebras SDK supports:

- **Simulator Mode**, for testing and debugging without physical hardware; and
- **Appliance Mode**, for compiling and executing on the physical
  wafer-scale cluster.

See [ALCF's official CSL guide](https://docs.alcf.anl.gov/ai-testbed/cerebras/csl/).
The ALCF AI Testbed currently lists Cerebras CS-3 as available through an
allocation request and routes proposals through the DD program; see
[the official AI Testbed page](https://www.alcf.anl.gov/alcf-ai-testbed).

Physical CS-3 is requested only after simulator and correctness prerequisites
pass. The physical campaign will test production compiler/runtime legality,
complete application behavior, schedule-management overhead, variability, and
the error of simulator-based predictions. A failure at an earlier gate stops
downstream device work rather than consuming the full award.

## Current readiness and evidence boundary

The project is ready for a bounded compiler-readiness phase, not for a physical
performance claim.

Completed source-level foundations include:

- a formal causal multicast-packing-scheduling problem and a narrow
  fixed-tree batch-first separation result;
- deterministic host-side schedule, descriptor, and image construction;
- independent structural and semantic replay for the frozen three-PE causal
  line;
- a source-only Experiment016 CSL candidate with a content-addressed ABI,
  poison-value relay fixture, deterministic emitter, mutation tests, and a
  pinned semantic authority; and
- prospective protocols for equal-budget controls, full-factorial ablation,
  objective transduction, persistent QEq, and physical calibration.

The following evidence does **not** yet exist:

- acceptance of the generic Experiment016 source by `cslc`;
- an authenticated compiler-fact and symbol audit;
- Experiment016 Fabric Simulator execution or cycle measurements;
- physical WSE-3 execution;
- an implemented and validated production A2 joint optimizer;
- a trusted A2 Linux execution/evidence path; or
- a held-out A2 or complete-QEq performance result.

The current A2 activation, scope, budget, runner, and record machinery is a
development-only structural scaffold. Every current runner receipt is
evidence-ineligible. No validation or held-out result will be represented as
confirmatory until the external trust root, immutable byte resolution, budget
binding, privileged Linux isolation, and evidence-bundle verifier are
implemented and independently reviewed.

No held-out A2 data will be inspected as part of proposal preparation,
onboarding, compiler bring-up, or calibration.

## Work plan for a three-to-six-month award

The exact calendar will be mapped to the approved award period. Downstream
milestones are conditional on the preceding gate.

### Milestone 1: environment and trusted line qualification

Target period: first month.

- Record the facility SDK, compiler, container, host, and appliance versions.
- Compile the frozen Experiment016 three-PE line with the supported SDK.
- Audit the complete compile tree, compiler-origin rank/route/resource facts,
  exported symbols, and content digests.
- Perform exact untimed upload, launch, status, trace, and poison-value
  readback.
- Demonstrate fail-closed rejection of altered source, compile artifacts,
  symbols, descriptors, inputs, outputs, and runtime receipts.

Advance criterion: one content-addressed source-to-runtime chain passes; the
terminal poison changes only through the two-hop relay; independent readback
agrees; every prescribed mutation is rejected. No timing claim is made at this
milestone.

### Milestone 2: generic CSL engine conformance

Target period: months one and two.

- Extend the same layout, PE state machine, ABI, compiler-fact importer, and
  audit path to branch and congested schedules.
- Add a chemistry-derived CHO105-scale fixture without introducing a
  fixture-specific algorithm.
- Compare generated execution with an equivalent hand-written golden control.
- Retain at least 30 percent compiler-reported headroom for each frozen local
  memory, instruction, routing, and queue resource whose capacity is available
  from compiler facts.

Advance criterion: exact independent readback and event replay agree on every
fixture; illegal mutations fail before launch; all resource-headroom gates
pass; generated execution is within 10 percent of equivalent hand-written
cycles. A separate kernel per fixture ends the generic-backend claim.

### Milestone 3: development optimizer and equal-budget controls

Target period: months two through four, using development cases only.

- Implement the joint tree-packing-epoch optimizer and every predeclared
  control adapter.
- Execute all eight tree/packing/scheduling factorial cells.
- Bind each attempt to immutable input, method, executable, budget, worker,
  and retry identity.
- Compare with exact small-instance results and an independent checker.
- Validate real Linux resource accounting and isolation before any
  confirmatory use.

Advance criterion: exact small-case agreement, deterministic traces, complete
method applicability, independent certificate replay, and equal-budget dry
runs pass. Missing controls or an ineligible receipt prevent central
comparisons.

### Milestone 4: validation-only simulator transduction

Target period: months three and four.

- Freeze compiler sources, controls, binaries, measurement code, and
  validation manifests.
- Replay the frozen optimizer and controls through the same compiled generic
  engine.
- Use three cold repeats and retain all failures and retries.
- Test whether abstract objective ordering predicts complete simulator cycles.

Advance criterion: sign concordance is at least 0.80 in each workload family;
the whole-group bootstrap lower 95 percent endpoint is at least 0.60 in each
family; and each family geometric-mean cycle ratio is below one. Failure stops
blind A2 work and triggers either a newly frozen device-aware objective on a
new untouched cohort or a claim narrowed to the abstract problem.

### Milestone 5: complete simulator application

Target period: months four and five.

- Run complete dual-right-hand-side QEq under identical arithmetic,
  convergence tolerances, and correctness criteria.
- Cover stable, moderate-churn, and reactive interaction regimes at multiple
  sizes.
- Account for schedule build, upload, patch, selection, rebuild, switching,
  and reuse without future-frame information.
- Run repeated sparse SpMV through the same engine as an independent
  generality workload.

Advance criterion: the strongest compile-legal control is beaten by at least
20 percent in complete simulated cycles in at least two chemistry regimes;
the pooled upper confidence bound is below one; management overhead is below
5 percent; and the non-QEq workload improves by at least 10 percent. Otherwise
the end-to-end or generality claim is narrowed.

### Milestone 6: physical calibration and blind campaign

Target period: final one to two months, only if Milestones 1-5 pass.

- Run a small, disjoint calibration set to determine repetitions, session
  handling, warm-up treatment, retry rules, and simulator/device error
  reporting.
- Freeze binaries, compiler/runtime configuration, manifests, run order,
  correctness thresholds, exclusion rules, and analysis code.
- Execute the untouched physical workload set in randomized,
  pair-counterbalanced sessions.
- Export content-addressed run records and compare complete physical outcomes
  with simulator predictions.

Advance criterion: at least 1.25x complete-QEq speedup on at least 80 percent
of larger preregistered workload/size pairs; workload-cluster bootstrap lower
95 percent confidence bound above one; and median simulator-to-device cycle
error no greater than 10 percent. If the gate fails, simulator findings are
reported explicitly and hardware-throughput claims are omitted.

## Resource request

The proposal requests access to the following resource classes. Quantities
must be entered only after ALCF confirms the current accounting units and the
team completes the line-qualification estimate.

| Resource class | Requested use | Amount |
| --- | --- | --- |
| Cerebras SDK development environment | `cslc`, supported container/runtime, compiler artifacts, host wrappers, and Fabric Simulator debugging | `[REQUIRED: confirm whether and how this is accounted]` |
| Cerebras CS-3 Appliance Mode | Bounded conformance, disjoint calibration, and conditional blind application sessions | `[REQUIRED: facility-confirmed unit and amount]` |
| User/management-node access | Compilation, audit, preprocessing, orchestration, and analysis | `[REQUIRED: facility-confirmed unit and amount, if separately requested]` |
| Project storage | Sources, immutable manifests, compiler trees, inputs, traces, readback, failures, and analysis artifacts | `[REQUIRED: measured need in the form's unit]` |
| Data transfer | Import public/synthetic inputs and export approved reproducibility artifacts | `[REQUIRED: confirm default or requested service]` |

### Estimation method

Before final submission, the team will:

1. measure source, compiled-tree, trace, and analysis artifact sizes on the
   local source-only fixture;
2. obtain one representative supported simulator compile/run estimate;
3. estimate each conditional work package from the number of frozen cases,
   repetitions, controls, failures retained, and a separately identified
   contingency;
4. ask ALCF whether CS-3 use is accounted in system-hours, jobs, sessions, or
   another unit; and
5. enter only the facility-confirmed unit and defensible amount in the form.

The request is calibration-first. Broad sweeps will not be queued before the
line audit establishes legality and representative resource use. Unused
allocation will not be consumed merely to exhaust the award.

### Requested facility support

- Confirm that custom CSL development, Fabric Simulator, and CS-3 Appliance
  Mode are in scope for the requested project.
- Confirm supported SDK/compiler versions and the authoritative compiler
  resource reports.
- Advise on production-safe inspection of rank placement, routing, symbols,
  status, trace, and cycle data available to ordinary projects.
- Confirm the accounting unit and reasonable scale for a conditional
  calibration-plus-blind request.
- Advise on stable measurement-session practice and simulator/appliance
  semantic discrepancies.
- Review the data, export-control, and artifact-export plan before physical
  execution.

The project does not request facility staff to implement the optimizer,
construct favorable controls, or select outcomes.

## Calibration and blind protocol

Three non-overlapping data roles are mandatory:

1. **Development:** source tests, compiler bring-up, debugging, control
   implementation, and resource tuning. These cases can never become
   confirmatory.
2. **Calibration:** physical cases used only to select repetitions,
   warm-up/session handling, failure and retry mechanics, and
   simulator/device-error reporting. Calibration cannot change the optimizer,
   controls, workload cohort, primary metric, success thresholds, correctness
   tolerances, or analysis family.
3. **Blind evaluation:** untouched workload/size pairs whose identities and
   immutable manifests are released only after the calibration protocol,
   binaries, run order, and analysis are frozen and independently activated.

The blind campaign will:

- randomize and counterbalance compiler/control order within workload pairs;
- analyze workload groups rather than treating correlated trajectory frames
  as independent samples;
- retain warm-ups, failures, retries, timeouts, and exclusions with
  predeclared reason codes;
- use identical numerical arithmetic, convergence criteria, and device
  placement wherever the comparison permits;
- forbid future-trajectory information in schedule reuse and patch decisions;
- report both complete application cycles and schedule-management overhead;
  and
- preserve negative and null outcomes.

No blind data will be opened because of allocation expiration, queue
availability, or a failed earlier gate.

## Correctness and kill gates

| Gate | Evidence required to continue | Mandatory stop or claim reduction |
| --- | --- | --- |
| Source-to-runtime authority | Trusted compile-tree audit, compiler-origin facts, exact status/trace/output readback, mutation rejection | Any unverifiable source, image, symbol, input, output, or runtime binding stops execution evidence |
| Generic engine | One engine handles line, branch, congestion, and chemistry-derived schedules with frozen headroom | Fixture-specific kernels or resource failure removes the compiler-backend claim |
| Numerical correctness | Frozen residual, total-charge, charge-vector, KKT, energy, and available force checks pass | Any unexplained correctness failure invalidates the affected performance comparison |
| Equal-budget comparison | All registered controls and eight factorial cells execute under the same charged budget and independent checker | Missing incumbent, ineligible receipt, or verifier error fails the central comparison |
| Objective transduction | Validation-only concordance and simulator-cycle gates pass | Do not inspect blind A2; redesign on a new cohort or narrow to abstract CMPS |
| Complete application | Complete QEq and management-overhead thresholds pass | Do not promote batch/epoch reductions into application-speedup claims |
| Physical result | Counterbalanced blind campaign meets the speedup and simulator-error thresholds | Report simulator-only evidence; omit physical throughput and energy claims |

No direct energy claim will be made without a facility-supported direct energy
measurement and a separately frozen protocol.

## Data, software, export-control, and security plan

### Data classification

The intended project data are public or project-generated synthetic molecular
systems, sparse matrices, schedule descriptors, CSL/Python source, compiled
artifacts, runtime traces, and numerical outputs. The project requires no
patient data, personal data, controlled unclassified information, classified
information, ITAR data, UCNI, NNPI, weapons-design data, proprietary molecular
trajectories, or restricted model weights.

Before submission, the PI and institution must confirm:

- `[REQUIRED: no intended input, source, dependency, or output is
  export-controlled]`;
- `[REQUIRED: no prohibited or sensitive data class is present]`;
- `[REQUIRED: every dependency and dataset has a license permitting its use
  on ALCF]`; and
- `[REQUIRED: the intended public release is compatible with institutional,
  facility, and vendor terms]`.

If that review changes the classification, the project will stop and consult
ALCF Support before transferring data.

ALCF states that its network is an open-research environment, data is not
encrypted at rest, default permissions can be group/world readable, sensitive
data classes are prohibited, and export-controlled code is currently
prohibited. See the
[ALCF Data Policy](https://docs.alcf.anl.gov/policies/data-and-software-policies/data-policy/)
and
[ALCF Software Policy](https://docs.alcf.anl.gov/policies/data-and-software-policies/software-policy/).

### Transfer and storage

- Transfer only allowlisted, content-addressed inputs and source closures.
- Use facility-approved SSH or Globus endpoints; enable encrypted Globus
  transfer when required and supported.
- Store executable/configuration material in the location recommended by
  ALCF and measured run artifacts in the assigned project space.
- Set restrictive project `umask` and UNIX permissions explicitly; do not rely
  on defaults.
- Keep credentials, API tokens, SSH keys, and one-time passwords outside the
  repository, manifests, logs, and exported bundles.
- Do not depend on external network access during measured runs. If dependency
  retrieval is necessary during setup, follow ALCF's documented proxy and
  software rules, then freeze the dependency closure before measurement.
- Maintain an off-facility backup of irreplaceable source and manifests;
  facility project storage is not treated as the sole archive.

ALCF documents transfer through its managed Globus endpoints at
[Using Globus](https://docs.alcf.anl.gov/data-management/data-transfer/using-globus/).

### Export and publication

The intended exports are source, canonical manifests, compiler/resource
reports that ALCF permits users to publish, simulator/device aggregate
measurements, readback, failures, and analysis artifacts. Before export:

1. remove credentials, internal hostnames, session identifiers, access tokens,
   and facility-only dashboard links;
2. verify licenses and redistribution rights for compiled/vendor-derived
   artifacts;
3. ask ALCF Support whether any compiler, routing, trace, or appliance
   metadata requires redaction;
4. export only through approved transfer mechanisms; and
5. hash and inventory the released bundle independently.

Results will acknowledge ALCF according to the facility's current
acknowledgment policy. Hardware details will be limited to information the
facility permits projects to disclose.

## Reproducibility deliverables

Subject to facility, vendor, and third-party licensing rules, the project will
release:

- the generic CSL fixtures and compiler lowering interface;
- immutable workload, method, budget, run-order, and schedule manifests;
- the independent schedule/certificate and evidence-bundle verifiers;
- exact simulator/device calibration pairs and uncertainty analysis;
- complete failure, retry, fallback, and exclusion records;
- the strongest legal equal-budget control implementations; and
- scripts for rebuilding tables and figures from approved exported artifacts.

The release will distinguish source-level tests, Fabric Simulator evidence,
and physical CS-3 evidence. It will not relabel one evidence class as another.

## Expected outcomes and broader impact

The primary deliverable is a rigorous determination of whether certifying,
persistent joint communication compilation is viable for recurring irregular
scientific kernels on a wafer-scale mesh. A positive result would provide a
reusable compiler and evidence methodology for chemistry and sparse
applications. A negative result would identify where abstract scheduling
improvements fail to survive compiler, simulator, or physical execution and
would still yield reusable conformance fixtures and simulator/device
calibration data.

The DD award would establish computational readiness for a larger scientific
campaign only if the stated gates pass. This proposal does not promise a
publication, speedup, or future allocation award.

## Risks and fallback plan

- **The source does not compile or bind to trusted compiler facts.** Stop
  performance work and reduce the result to a host-side scheduler plus a
  documented backend failure.
- **The generic engine requires fixture-specific programs.** Remove the
  generic compiler-backend claim.
- **Abstract improvements do not predict simulator cycles.** Do not open blind
  A2; freeze a new device-aware objective on a new cohort or publish only the
  abstract separation.
- **Complete QEq overhead erases kernel gains.** Report the negative
  end-to-end result and do not claim chemistry acceleration.
- **Simulator gains do not transfer to CS-3.** Publish the measured
  simulator/device discrepancy and omit physical speedup claims.
- **Access ends before blind execution.** Preserve the frozen protocol for a
  later allocation; do not use calibration cases as substitutes.

## Copy-ready resource justification

> WaferQEq requires Cerebras CS-3 because the central questions concern
> production CSL compiler legality, wafer-scale route/resource placement,
> device synchronization, complete recurring-kernel cycles, and
> simulator-to-device error. These cannot be established by CPU replay alone.
> We will use the SDK simulator for prospective debugging and validation, then
> consume physical resources only after a trusted three-PE compile/readback
> audit and generic-engine conformance pass. The physical campaign is bounded,
> calibration-first, disjoint from the blind evaluation, and stops at any
> failed prerequisite gate. Requested quantities will be entered in the
> facility-confirmed accounting units after a representative compile/run and
> artifact-size measurement.

## Submission checklist

### Identity and authorization

- [ ] PI name, title, institution, country, and institutional email are final.
- [ ] Technical contact and every team member, institution, country, and role
  are final.
- [ ] PI confirms eligibility and responsibility for project accounts.
- [ ] Institution approves the proposed work and public-release posture.
- [ ] Preferred three-to-six-month start/end window is entered.
- [ ] No proposal has been submitted or represented as PI-approved without
  explicit PI authorization.

### Scientific content

- [ ] Summary fits the current request form's word or character limit.
- [ ] Claims match the current repository evidence on the submission date.
- [ ] Experiment016 status still says source-only unless real compile evidence
  has since been independently audited.
- [ ] A2 still says development-only unless every production trust and runner
  gate has since passed.
- [ ] No held-out outcome has been inspected or inserted.
- [ ] Complete-QEq and physical speedups remain targets, not results.

### Resources and feasibility

- [ ] ALCF confirms custom CSL, Simulator Mode, and Appliance Mode are in
  scope.
- [ ] Current facility accounting units are confirmed.
- [ ] Device, development, storage, and transfer quantities are derived and
  entered; no guessed units remain.
- [ ] Resource estimate includes controls, repetitions, retained failures, and
  a separately labeled contingency.
- [ ] Facility support requests are reasonable and specific.

### Data, software, and security

- [ ] PI/institution verifies that no prohibited, sensitive, or
  export-controlled data or software will be used.
- [ ] Dataset, source, dependency, and redistribution licenses are recorded.
- [ ] Storage locations, retention, off-facility backup, and transfer method
  are confirmed.
- [ ] Restrictive permissions/`umask`, credential handling, and log
  sanitization are documented.
- [ ] ALCF Support reviews any uncertainty about compiler/trace export.
- [ ] Publication and ALCF acknowledgment plans are confirmed.

### Protocol integrity

- [ ] Development, calibration, and blind manifests are disjoint and
  content-addressed.
- [ ] Freeze and independent-activation authority is identified.
- [ ] Counterbalanced run order, retries, failures, exclusions, and
  statistical analysis are frozen before blind release.
- [ ] Correctness, resource, transduction, application, and physical kill
  gates are unchanged.
- [ ] The team accepts simulator-only or negative reporting if a gate fails.

### Final submission

- [ ] Every `[REQUIRED: ...]` placeholder has been resolved.
- [ ] Every external link was rechecked against the live ALCF site.
- [ ] The final text was reviewed by the PI, technical lead, and institutional
  export/security contact.
- [ ] A PDF or immutable copy of the exact submitted text and attachments will
  be archived after submission.

## Official sources checked on 2026-07-26

- [ALCF Director's Discretionary Allocation Program](https://www.alcf.anl.gov/science/directors-discretionary-allocation-program)
- [ALCF AI Testbed](https://www.alcf.anl.gov/alcf-ai-testbed)
- [ALCF allocation management guide](https://docs.alcf.anl.gov/account-project-management/allocation-management/)
- [Getting Started with Cerebras CSL](https://docs.alcf.anl.gov/ai-testbed/cerebras/csl/)
- [ALCF Data Policy](https://docs.alcf.anl.gov/policies/data-and-software-policies/data-policy/)
- [ALCF Software Policy](https://docs.alcf.anl.gov/policies/data-and-software-policies/software-policy/)
- [ALCF Globus transfer guide](https://docs.alcf.anl.gov/data-management/data-transfer/using-globus/)
- [ALCF Facility Policies](https://docs.alcf.anl.gov/policies/)

