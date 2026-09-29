# WaferQEq physical WSE-3 access route decision v1

Date checked: 2026-07-28

Status: current owner-action packet; not submitted; no allocation or hardware
access is claimed.

## Decision

Pursue three routes in parallel:

1. EIDF/EPCC as the primary route available to a non-US team;
2. direct Cerebras research access as a parallel sponsored or paid route; and
3. PSC Neocortex only through a genuine eligible US academic or nonprofit PI.

The public Cerebras Inference API and Training Cloud are not substitutes for
physical custom-CSL execution. They do not publicly expose arbitrary WaferQEq
CSL compilation, appliance-mode launch, or the required device measurements.

## Route 1: EIDF/EPCC

Verified public facts:

- EIDF advertises four Cerebras CS-3 systems and accepts project applications
  from academic, public-sector, and commercial organizations.
- Its documentation describes SSH access to CS-3 user nodes.
- The published reduced rate is GBP 52.68809 per CS-3 machine-hour for
  organizations EIDF classifies as both public body and nonprofit, including
  UKRI-fundable UK organizations; non-UK status is assessed under the cited
  European Commission definitions. The commercial or otherwise nonqualifying
  rate is GBP 105.37619, excluding VAT.
- At that qualifying reduced rate, 20 hours is approximately GBP 1,053.76 and
  50 hours is approximately GBP 2,634.40, excluding VAT.

Sources:

- <https://edinburgh-international-data-facility.ed.ac.uk/access>
- <https://docs.eidf.ac.uk/services/cerebras/access/>
- <https://docs.eidf.ac.uk/services/cerebras/connect/>
- <https://www.epcc.ed.ac.uk/sites/default/files/newsletters/EPCC%20Newsletter_97_AW_LOW.pdf>

Required confirmation before applying or paying:

- the allocation is on physical CS-3/WSE-3 rather than simulator-only service;
- custom CSL and the required SDK/appliance-mode commands are permitted;
- exact SDK/compiler/runtime versions can be pinned and retained;
- device cycle/status data needed by the frozen protocol are available;
- queue policy permits counterbalanced repeated runs;
- compiler reports, logs, binaries where permitted, and result artifacts can
  be exported for independent verification; and
- source and nonrestricted results may be released with the paper artifact.

Contact: `eidf@epcc.ed.ac.uk`

## Route 2: direct Cerebras

Cerebras publicly presents the SDK as supporting custom CSL and WSE-3
development and invites prospective HPC users to discuss fit. No public
self-service price or entitlement for arbitrary physical CSL jobs is posted.

Sources:

- <https://www.cerebras.ai/blog/supercharge-your-hpc-research-with-the-cerebras-sdk>
- <https://www.cerebras.ai/product-software>

Request a short paid or sponsored **CS-3 appliance-mode custom-CSL
allocation**, not generic API credits. Ask for the same seven confirmations
listed for EIDF.

Contact: `developer@cerebras.ai`

## Route 3: PSC Neocortex

Verified public facts:

- PSC documents access to one real CS-3/WSE-3-backed Neocortex cloud
  resource, remote over Cerebras VPN/SSH and distinct from simulator-only
  execution, plus a Track 3 general-purpose SDK/CSL path. The public
  documentation does not establish the system's physical location or
  ownership.
- Neocortex allocation requests are rolling and non-proprietary.
- For free use, the applicant must be a researcher or educator at a US
  academic or nonprofit research institution. A PI is required, may not be a
  student, and may be a postdoctoral researcher.

Sources:

- <https://www.psc.edu/resources/neocortex/allocations/>
- <https://portal.neocortex.psc.edu/docs/CS-3/system-specifications.html>
- <https://portal.neocortex.psc.edu/docs/CS-3/supported-applications/track3.html>
- <https://portal.neocortex.psc.edu/docs/CS-3/connecting-to-the-cerebras-cloud.html>

A genuine eligible US applicant and PI are required. The published page does
not say whether non-US collaborators may receive user accounts or direct
access; confirm that with `neocortex@psc.edu` before treating collaboration as
an access route. Do not use a nominal PI or imply eligibility the team does
not have.

## Minimum pilot request

Ask first for 20-50 CS-3 device-hours, or the facility's equivalent allocation
unit. The pilot is intentionally smaller than the superseded 150-hour planning
draft and has four fail-fast stages:

| Stage | Purpose | Stop condition |
| --- | --- | --- |
| Environment | Pin compiler/runtime and compile the line fixture | Custom CSL or required artifact export is unavailable |
| Conformance | Run line, branch, congested-mesh, and M4 differential fixtures | Any unexplained schedule/status/trace mismatch |
| Concordance | Execute a small, frozen simulator/device calibration suite | Required counters are unavailable or correspondence is unstable |
| Blind pilot | Run only the smallest complete paired QEq blocks | Correctness, custody, resource, or run-order gate fails |

The pilot does not authorize energy, full-wafer scaling, or general
chemistry-performance claims. Those require a separately frozen extension and
facility-supported measurement.

## One-page inquiry content

The inquiry should contain:

- one-sentence contribution: a resource-certified compiler for persistent,
  causal, irregular small-payload multicast, evaluated on complete QEq;
- current evidence: exact host oracles, independently checked scheduling
  certificates, hand-written CSL golden controls, and SDK 2.10 Fabric
  Simulator results;
- requested capability: custom CSL compile and physical CS-3 appliance-mode
  execution with stable cycle/status evidence;
- bounded pilot: 20-50 hours, fail-fast stages, no external network during
  measured runs, and no restricted molecular payload required;
- artifact plan: exact source and binary hashes, compiler/resource receipts,
  all failures retained, and simulator/device paired records; and
- explicit nonclaim: simulator cycles are not presented as physical WSE-3
  performance.

Do not attach the superseded 150-hour request. Do not claim that generated CSL
already compiles or that a physical allocation has been secured.

## Owner inputs

- PI or responsible researcher name, title, institution, and country:
  `[TO COMPLETE]`
- Contact email authorized for facility correspondence:
  `[TO COMPLETE]`
- Academic/public/nonprofit or commercial rate category:
  `[TO CONFIRM WITH EIDF]`
- Maximum pilot budget excluding VAT:
  `[TO COMPLETE]`
- Genuine eligible US collaborator for PSC:
  `[TO COMPLETE OR MARK NOT AVAILABLE]`
- Earliest acceptable project start:
  `[TO COMPLETE]`
- Permission to send the same technical packet to EIDF and Cerebras:
  `[OWNER DECISION REQUIRED]`

## Immediate action gate

No application or email is sent by this repository. After the owner completes
the fields above, prepare one byte-identical technical packet for EIDF and
Cerebras, with a PSC variant only if eligibility is real. Record each
facility's answers to the seven capability questions before selecting a route
or treating quoted hours as usable WaferQEq hardware evidence.

