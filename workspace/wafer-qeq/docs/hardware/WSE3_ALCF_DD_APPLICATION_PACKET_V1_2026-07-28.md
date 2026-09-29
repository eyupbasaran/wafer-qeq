# WaferQEq ALCF Director's Discretionary application packet v1

Date checked: 2026-07-28

Status: **DRAFT / NOT SUBMITTED / OWNER-AND-PI REVIEW REQUIRED**.

This is an additive planning packet. It changes the preferred access route
only after review; it does not edit or revoke earlier frozen records. It
authorizes no application, email, account request, upload, allocation
consumption, or hardware execution.

## Route decision

Use the Argonne Leadership Computing Facility (ALCF) Director's Discretionary
(DD) program as the **primary route** for a bounded physical WSE-3
compiler-readiness pilot.

The decision rests on current official evidence:

- ALCF's AI Testbed guide tells researchers seeking Cerebras CS-3 access to
  submit a project proposal through the DD program.
- The DD page lists Cerebras as an available AI accelerator. It describes
  small, rolling, usually three-to-six-month startup awards for computational
  readiness; universities, industry, and government researchers may apply,
  and DOE sponsorship is not required.
- ALCF's system guide describes a cluster containing four physical CS-3
  wafer-scale engines.
- Most importantly for WaferQEq, ALCF's CSL guide documents low-level device
  code placed and routed over WSE processing elements, distinguishes
  Simulator Mode from Appliance Mode on actual Cerebras hardware, and gives
  WSE-3 hardware instructions using `--arch=wse3` and
  `simulator=False`.

The custom-CSL conclusion comes from the CSL guide, not merely from the
generic CS-3 system overview. This is public evidence that the requested
capability exists at ALCF; it is not evidence that WaferQEq has an award,
account, queue entitlement, supported-version guarantee, or permission to
publish every compiler artifact.

EIDF/EPCC and direct Cerebras remain fallbacks. This packet does not contact
or close those routes.

## Access, nationality, open science, and cost

ALCF identifies itself as a DOE Office of Science User Facility. DOE's current
user-facility FAQ states that such facilities are open to interested
potential users without regard to nationality or institutional affiliation,
allocate resources through merit review, and do not charge user fees for
non-proprietary work intended for open-literature publication. Proprietary
work requires full cost recovery.

That general basis must be combined with the ALCF-specific facts:

- the DD page expressly covers university, industry, and government
  researchers and says DOE sponsorship is not required;
- the DD award remains competitive and readiness-dependent;
- an award precedes individual account access; and
- every foreign national must obtain the required Argonne/DOE authorization,
  including an active ANL-593, before using ALCF resources.

Therefore, this route is **worldwide-facing but not automatically worldwide
approved**. A professor and collaborators outside the United States may be
proposed, but nationality-neutral user-facility policy is not an account
approval, export-control clearance, visa finding, guaranteed processing time,
or exception to DOE and Argonne rules. ALCF must approve the project and each
account. The institution and PI must be prepared to supply the identity,
citizenship, employment, passport, CV, and other documentation ALCF lawfully
requests.

WaferQEq will be proposed as non-proprietary open science. The expected basis
is **no ALCF user fee for awarded non-proprietary work whose results will be
published**, not "free hardware on demand." Before submission, the PI must
confirm the applicable user agreement and that this DD/AI-Testbed request has
no program-specific charge. Travel, local labor, institutional compliance,
data preparation, and unrelated cloud costs are outside that statement.
WaferQEq will not request proprietary treatment.

## Professor and PI role

The preferred PI is a real professor or equivalently authorized faculty
researcher at the submitting institution:

| Field | Required entry |
| --- | --- |
| Professor/PI | `[FULL LEGAL NAME, ACADEMIC TITLE]` |
| Institution | `[LEGAL INSTITUTION NAME, COUNTRY]` |
| Institutional email | `[EMAIL]` |
| Department/group | `[DEPARTMENT OR LAB]` |
| Technical lead | `[NAME, TITLE, INSTITUTION, COUNTRY, EMAIL]` |
| Other members | `[NAMES, INSTITUTIONS, COUNTRIES, ROLES]` |
| Proposed start | `[DATE AFTER READINESS GATES]` |

The professor is not a nominal sponsor. The PI must:

1. own the scientific scope and truthfulness of the proposal;
2. approve and oversee project membership and account requests;
3. maintain account approvals and foreign-national documentation as required
   by ALCF policy;
4. secure institutional open-science, software-license, data, security, and
   export-control review;
5. accept negative results and the fail-fast stop rules;
6. ensure that allocation use remains within the awarded scope; and
7. approve the exact final submission and archived submitted copy.

The technical lead may implement and operate WaferQEq, prepare manifests, and
coordinate reproducibility artifacts. Those activities do not transfer the
PI's accountability.

### Concise professor pitch

> WaferQEq asks whether independently certified communication schedules for
> recurring irregular scientific kernels remain legal and beneficial on a
> physical wafer-scale engine. We have deterministic CPU oracles,
> independently checked schedule certificates, hand-written CSL controls,
> and SDK 2.10 Fabric Simulator evidence, but we do not call simulator cycles
> hardware performance. ALCF uniquely documents both custom low-level CSL and
> Appliance Mode on its physical CS-3/WSE-3 systems. We seek a small,
> three-month, fail-fast DD pilot: first establish source-to-device
> conformance, then calibrate simulator-to-device behavior, and only then run
> bounded complete charge-equilibration comparisons. The project will retain
> failures and release nonrestricted source, manifests, and results for open
> science, including a negative outcome.

## Copy-ready proposal outline

### Project title

**Certifying persistent irregular communication for complete charge
equilibration on WSE-3**

### One-sentence objective

Build and validate a resource-certified compiler for persistent, causal,
irregular few-word multicast, then test its benefit in complete
charge-equilibration (QEq) rather than in an isolated communication
microbenchmark.

### Scientific and computational need

Reactive molecular dynamics repeatedly solves QEq systems over sparse,
slowly changing interaction graphs. WaferQEq co-designs source-specific
multicast trees, heterogeneous payload packing, and causal communication
epochs. An independent checker verifies the emitted schedule before one
generic descriptor-driven CSL engine executes it.

CPU replay and Fabric Simulator are necessary for correctness and
development, but they cannot establish physical compiler placement, route
legality, device synchronization, run variability, or simulator-to-WSE-3
error. ALCF's documented custom-CSL Appliance Mode is therefore the smallest
credible facility path for the remaining readiness question.

### Current evidence boundary

The proposal may state:

- deterministic FP64 CPU correctness oracles and independent schedule replay
  exist;
- hand-written CSL QEq kernels have run under SDK 2.10 Fabric Simulator;
- content-addressed correctness, resource, failure, and transduction gates are
  designed; and
- simulator results are explicitly separated from physical WSE-3 evidence.

The proposal must also state:

- the generic descriptor-driven source is not yet accepted evidence unless a
  new trusted compile receipt closes that gate;
- no physical WSE-3 run, wall-time speedup, energy result, or allocation
  exists;
- CPU/GPU production timing baselines are not yet eligible; and
- complete chemistry cohorts remain conditional on chemistry and custody
  review.

### Work packages and stop rules

1. **Environment and line conformance.** Pin the facility-supported SDK,
   compiler, container, host, and appliance identities. Compile and execute
   the frozen line fixture; audit symbols, resource facts, status, trace, and
   poison-value readback. Stop physical work on any unexplained mismatch.
2. **Generic-engine conformance.** Run line, branch, congestion, and the
   hand-written complete-QEq golden control. Require exact independent
   readback and retained compiler headroom. A fixture-specific backend
   removes the generic-compiler claim.
3. **Simulator/device concordance.** Use a disjoint calibration set to
   estimate simulator-to-device cycle error and freeze warm-up, repetition,
   retry, and session rules. Calibration cannot tune on the blind cohort.
4. **Conditional complete QEq.** Only after the first three gates pass,
   execute the smallest counterbalanced same-algorithm and production
   comparisons with all schedule construction, upload, switching, fallback,
   and failure work retained.
5. **Report and release.** Distinguish CPU, Fabric Simulator, and physical
   WSE-3 evidence. Release permitted hashes, manifests, controls, failures,
   and analysis; report a negative or stopped campaign without substitution.

### Expected outcome

The deliverable is a defensible answer about whether certified persistent
communication transfers from a simulator to a physical WSE-3 for a complete
scientific kernel. A positive result supports a larger allocation proposal. A
negative result still produces reusable conformance fixtures and a measured
simulator/device discrepancy. This draft promises neither acceptance nor
speedup.

### Open-science posture

Use public, redistributable, or project-generated synthetic inputs for
bring-up. Do not transfer restricted chemistry, controlled code, private keys,
credentials, personal data, proprietary trajectories, or vendor artifacts
without redistribution permission. Publish nonrestricted methods and results,
subject to the user agreement and ALCF/Cerebras artifact rules, and use the
current required facility acknowledgment.

## Conservative exact resource request

The intended request is:

| Resource | Exact planning request | Constraint |
| --- | --- | --- |
| Award period | 3 months | Earliest start only after all submission gates |
| Physical accelerator | 20 CS-3 Appliance-Mode hours, one WSE-3 per job | Facility must confirm or mechanically translate the accounting unit before submission |
| Physical-stage split | 2 environment hours; 4 conformance hours; 4 calibration hours; 10 conditional QEq hours | Unused downstream hours remain unused after a failed gate |
| SDK/user-node access | Standard project access for CSL compilation and Fabric Simulator | No dedicated node or reservation requested |
| Project storage | 100 GiB | Sources, manifests, compile reports, traces, failures, and approved results |
| Data transfer | At most 20 GiB total planned ingress plus egress | Standard approved SSH/Globus path |
| Accounts | One professor/PI and at most two technical members | Each account separately approved; foreign-national authorization applies |
| Facility effort | One startup consultation and ordinary support | No request for staff to implement or tune the compiler |

This is a single-WSE, calibration-first pilot. It requests no four-system
parallel job, dedicated reservation, model-training service, broad parameter
sweep, proprietary service, energy instrumentation, or guaranteed queue
priority.

The phrase "20 CS-3 Appliance-Mode hours" is a planning quantity, not a claim
about ALCF's current accounting unit. Before submission, the current form or
ALCF staff must identify the official unit. Translate the 20-hour single-WSE
envelope conservatively into that unit, record the translation, and version
this packet. Do not submit an invented unit or silently expand the resource
envelope.

## Readiness gates before submission

Every checkbox must close before the PI presses submit:

### Authority and custody

- [ ] The professor/PI, technical lead, institution, countries, emails,
  project dates, and member roles are real and complete.
- [ ] The PI and institution explicitly approve a non-proprietary,
  open-literature project and the exact final text.
- [ ] The repository has an initial commit, license, immutable proposal tag,
  and externally verifiable timestamp; the current all-untracked state is not
  submission-ready.
- [ ] The exact submitted text and attachments will be archived after
  submission without credentials or sensitive identity documents.

### Technical readiness

- [ ] One frozen hand-written line fixture has a reproducible SDK 2.10
  compile, Fabric Simulator execution, exact readback, mutation rejection,
  and content hashes.
- [ ] The generic CSL source is described at its actual status; a source-only
  candidate is never described as compiled.
- [ ] CPU oracle, independent verifier, golden controls, failure ledger, and
  simulator/device transduction protocol pass their focused tests.
- [ ] Development, calibration, and blind identities are disjoint and
  content-addressed; no blind result has been opened.
- [ ] The CPU/GPU comparator plan and chemistry cohort correction are reviewed
  as prospective plans, not existing performance evidence.

### Facility and resource fit

- [ ] The live DD form still offers Cerebras CS-3 for the proposed period.
- [ ] ALCF confirms that arbitrary project CSL, WSE-3 Appliance Mode, the
  required cycle/status outputs, and permitted artifact export are in scope.
- [ ] ALCF's official accounting unit is recorded and the 20-hour envelope is
  translated without expansion.
- [ ] The 100-GiB storage and 20-GiB transfer estimates are checked against
  measured artifacts and current defaults.
- [ ] The supported SDK/compiler/runtime versions and queue/session limits are
  recorded; the proposal does not promise SDK 2.10 on the facility.

### Eligibility, accounts, and release

- [ ] The institution confirms that all software, data, and outputs are
  non-proprietary, licensable, publishable, and permitted under applicable
  export-control and security rules.
- [ ] The professor accepts PI responsibility for membership, account
  approvals, renewals, and foreign-national paperwork.
- [ ] Every foreign-national participant is prepared for ANL-593 and other
  account screening; no one is represented as preapproved.
- [ ] The applicable user agreement and the no-user-fee basis for this exact
  non-proprietary DD/AI-Testbed project are confirmed.
- [ ] Publication, acknowledgment, compiler-report export, and vendor
  redistribution constraints are recorded.

Any unchecked gate keeps the status **DRAFT / NOT SUBMITTED**. An award, if
granted, would still not activate physical execution; a separately reviewed
run packet must bind the supported facility environment and the exact awarded
scope.

## Official sources checked

Checked 2026-07-28:

- ALCF Director's Discretionary program:
  <https://www.alcf.anl.gov/science/directors-discretionary-allocation-program>
- ALCF AI Testbed access route:
  <https://docs.alcf.anl.gov/ai-testbed/>
- ALCF Cerebras CS-3 system overview:
  <https://docs.alcf.anl.gov/ai-testbed/cerebras/>
- ALCF custom CSL and Appliance Mode guide:
  <https://docs.alcf.anl.gov/ai-testbed/cerebras/csl/>
- ALCF allocation management:
  <https://docs.alcf.anl.gov/account-project-management/allocation-management/>
- ALCF foreign-national account process:
  <https://www.alcf.anl.gov/support-center/get-started/request-account>
- ALCF PI/account sponsorship policy:
  <https://docs.alcf.anl.gov/policies/accounts/account-sponsorship-retention-policy/>
- DOE Office of Science user-facility FAQ:
  <https://science.osti.gov/User-Facilities/Frequently-Asked-Questions>
- ALCF data policy:
  <https://docs.alcf.anl.gov/policies/data-and-software-policies/data-policy/>
- ALCF software policy:
  <https://docs.alcf.anl.gov/policies/data-and-software-policies/software-policy/>
- ALCF application portal:
  <https://my.alcf.anl.gov/accounts/>

No page visit, draft, or repository artifact is an application submission.

