# WaferQEq physical WSE-3 access inquiry draft v1

Date: 2026-07-28

Status: owner-fillable draft; not sent; not evidence of access.

Use this only after completing the bracketed identity and institutional fields.
Do not attach restricted chemistry payloads, credentials, private keys, or the
superseded 150-hour request.

## Shared technical summary

WaferQEq is a research project developing a resource-certified compiler for
persistent, causal, irregular small-payload multicast on Cerebras
wafer-scale meshes. The primary scientific workload is complete charge
equilibration (QEq) in reactive molecular dynamics.

We currently have:

- deterministic CPU reference solvers and independent schedule checks;
- hand-written CSL QEq kernels executed on the SDK 2.10 Fabric Simulator;
- exact content-addressed correctness and resource gates; and
- a descriptor-driven generic CSL source candidate that has not yet been
  accepted by `cslc` or executed on Fabric Simulator.

We are seeking a small physical CS-3 pilot to determine whether
compiler-generated schedules that pass simulator correctness and resource
gates also improve complete application execution on WSE-3. We will not
describe simulator cycles as physical-device performance.

## EIDF/EPCC draft

To: `eidf@epcc.ed.ac.uk`

Subject: CS-3 custom-CSL pilot inquiry for WaferQEq chemistry/HPC research

Hello EIDF team,

I am `[NAME, TITLE]` at `[INSTITUTION, COUNTRY]`. We are preparing a bounded
WaferQEq research pilot and are considering an EIDF project for approximately
20-50 CS-3 machine-hours, subject to your recommended accounting unit and
pricing category.

[Insert the shared technical summary.]

Before preparing a project application and cost estimate, could you confirm:

1. Would an accepted project execute custom CSL on physical CS-3/WSE-3 rather
   than being limited to simulator or model-training interfaces?
2. Are general Cerebras SDK/appliance-mode compilation and launch commands
   available to projects of this type?
3. Which SDK, compiler, and runtime versions are currently supported, and may
   a project pin the exact version used for a reproducibility campaign?
4. Which device cycle, status, compiler-resource, routing, and memory reports
   are available to ordinary users?
5. Can the queue support counterbalanced repeated runs, with failures and
   retries retained rather than silently replaced?
6. May users export source hashes, compiler reports, permitted binaries,
   logs, status records, and result artifacts for independent verification?
7. Subject to normal facility policy, may nonrestricted source and results be
   released with a peer-reviewed artifact?
8. How would `[INSTITUTION]` be classified for the reduced public-body and
   nonprofit rate, and what documentation would you require?

The pilot is fail-fast: line, branch, congested-mesh, and hand-written M4
conformance precede any blind QEq measurement. No restricted molecular
payload is needed for the initial conformance stage, and measured runs require
no external network access.

If this workload is in scope, we would appreciate the recommended application
path, allocation unit, minimum practical pilot size, lead time, and any
technical constraints we should incorporate before submission.

Best regards,

`[NAME]`  
`[TITLE / GROUP]`  
`[INSTITUTION]`  
`[AUTHORIZED EMAIL]`

## Direct Cerebras draft

To: `developer@cerebras.ai`

Subject: Request for short CS-3 appliance-mode custom-CSL research pilot

Hello Cerebras Developer team,

I am `[NAME, TITLE]` at `[INSTITUTION, COUNTRY]`. We are developing WaferQEq,
a resource-certified compiler for persistent irregular multicast, evaluated
on complete QEq in reactive molecular dynamics.

[Insert the shared technical summary.]

We are looking specifically for a short paid or sponsored physical CS-3
appliance-mode custom-CSL allocation, not Inference API or generic model
training credits. An initial 20-50 device-hour pilot, or your equivalent
allocation unit, would cover only fail-fast conformance, a frozen
simulator/device concordance set, and the smallest complete paired QEq blocks.

Could you confirm questions 1-7 from the EIDF draft, together with:

- whether such access is available directly or through a current partner;
- the appropriate commercial or research program;
- expected lead time and minimum allocation; and
- whether a Cerebras technical contact can review only target-specific
  compilation and measurement constraints.

We will retain failed runs and exact source/compiler/runtime identities, use
fair same-algorithm controls, and make no energy claim without
facility-supported measurement.

Best regards,

`[NAME]`  
`[TITLE / GROUP]`  
`[INSTITUTION]`  
`[AUTHORIZED EMAIL]`

## PSC eligibility inquiry

Send this short inquiry to `neocortex@psc.edu` only if there is a genuine US
academic or nonprofit applicant and PI:

> We are considering a non-proprietary WaferQEq Track 3 SDK proposal led by
> `[ELIGIBLE US APPLICANT/PI AND INSTITUTION]`, with collaborating researchers
> at `[NON-US INSTITUTION]`. Before preparing an ACCESS request, can non-US
> collaborators receive project user accounts and direct VPN/SSH access under
> the eligible PI's approved project? We need arbitrary custom CSL execution
> on the documented CS-3/WSE-3-backed resource rather than simulator-only or
> model-training access. Please also confirm the supported SDK version,
> allocation unit, artifact-export policy, and availability of device
> cycle/status data for reproducible repeated runs.

## Owner checklist

- `[ ]` Identity and institutional fields are accurate and authorized.
- `[ ]` EIDF rate category and maximum ex-VAT budget are approved.
- `[ ]` The current access-route decision has been reviewed.
- `[ ]` No restricted data, credentials, or unsupported hardware claim is
  attached.
- `[ ]` The same technical capability questions remain unchanged across
  routes.
- `[ ]` Responses will be retained with dates and converted into explicit
  pass/fail access gates before any physical campaign is frozen.

