# ALCF Cerebras CS-3 Director's Discretionary request — draft

> **SUPERSEDED — DO NOT SUBMIT.** This dated internal draft is retained as
> historical planning evidence. Its 25–50 system-hour estimate was not
> confirmed by ALCF and is not an approved request amount or accounting unit.
> Prepare any future request from
> [the current ALCF DD submission template](ALCF_DD_WAFERQEQ_SUBMISSION_TEMPLATE_2026-07-26.md),
> using only facility-confirmed units and quantities after PI and institutional
> approval.

Status: superseded internal draft; not submission-ready and not submitted.

## Project

**Title:** Certifying compilation of recurring irregular micro-multicast for
wafer-scale scientific kernels

**PI:** [name, title, institution, country]

**Technical contact:** [name, email]

**Requested period:** [3–6 months]

**Platform:** Cerebras CS-3, including custom CSL compilation and appliance
execution

## Scientific and systems objective

We are developing a certifying compiler for recurring, source-specific,
heterogeneous micro-multicast on a wafer-scale mesh. The compiler jointly
selects multicast trees, co-packs heterogeneous payloads, and schedules causal
communication epochs. Every emitted schedule is independently verified before
lowering.

The flagship application is repeated charge-equilibration communication in
reactive molecular simulation. A repeated sparse matrix-vector workload is
included to test whether the contribution generalizes beyond chemistry.

## Why CS-3 is required

The decisive questions cannot be answered by CPU execution alone:

1. Does one descriptor-driven CSL engine faithfully execute independently
   certified schedules?
2. Do abstract reductions in occupied communication epochs predict complete
   CS-3 device cycles?
3. What are the resource, synchronization, and management costs at realistic
   wafer-scale placements?
4. Do the resulting schedules improve complete repeated QEq and sparse SpMV
   execution rather than only a host-side surrogate?

Fabric Simulator will be used for debugging and prospective validation. CS-3
is requested only for a small calibration set followed by a frozen,
counterbalanced physical campaign.

## Current readiness

- A fixed-width little-endian descriptor ABI, independent host verifier, and
  deterministic image emitter are implemented.
- A source-only three-PE causal relay CSL candidate and exact poison/readback
  kill test are implemented.
- Execution remains disabled until a content-addressed SDK 2.10 compile audit
  passes; no hardware result is claimed.
- Equal-budget control, cohort, statistical, and simulator-transduction
  protocols are being frozen before confirmatory execution.
- All surviving code, manifests, failures, and analysis artifacts will be
  retained for an open reproducibility package, subject to facility and vendor
  redistribution rules.

## Proposed milestones

1. Compile audit and three-PE causal relay validation.
2. Line, branch, and congestion fixtures with exact readback and mutation
   rejection.
3. Validation-only abstract-objective-to-device-cycle transduction.
4. Frozen QEq and sparse SpMV calibration cases.
5. Blinded, counterbalanced physical repetitions and simulator/device error
   analysis.

## Initial resource request

We propose a calibration-first request of **25–50 CS-3 system-hours**, plus
the associated user-node compilation and artifact storage needed for custom
CSL development. The final number should be revised with ALCF staff after the
three-PE compile audit establishes compile time, queue behavior, and per-case
runtime. We will not queue broad parameter sweeps before that calibration.

## Expected output

The project will produce an independently checkable compiler artifact, a
generic CSL execution engine, complete negative and failed-run records, and a
research paper on certifying communication compilation for wafer-scale
scientific workloads. Hardware claims will be limited to measurements actually
reproduced on CS-3.

## Submission checklist

- [ ] Real PI and technical-contact information
- [ ] Institutional approval and open-science confirmation
- [ ] Exact requested dates and system-hour estimate
- [ ] One-page project summary adapted to the ALCF form
- [ ] Readiness evidence from the SDK 2.10 compile audit
- [ ] Data/software management and export-control review
- [ ] Facility acknowledgment and publication plan

Official routes checked 2026-07-26:

- ALCF AI Testbed access:
  https://docs.alcf.anl.gov/ai-testbed/
- ALCF Director's Discretionary program:
  https://www.alcf.anl.gov/science/directors-discretionary-allocation-program
- ALCF CSL guide:
  https://docs.alcf.anl.gov/ai-testbed/cerebras/csl/
