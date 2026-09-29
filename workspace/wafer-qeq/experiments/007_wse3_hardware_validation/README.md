# Experiment 007: physical WSE-3 validation

Status: **design and access-request stage; no physical WSE-3 result**

This experiment will validate the final WaferQEq implementation on physical
WSE-3 hardware. It must not begin retained timing until:

1. the graph-selective sparse-exchange method and strongest WSE baseline are
   frozen;
2. the target system, SDK, firmware, allocation, timing APIs, and permissible
   performance counters are known;
3. timer-free compile, mapping, resource, and numerical qualification passes;
4. the preregistration draft is resolved and renamed to
   `HARDWARE_VALIDATION_PREREGISTRATION_V1.md`; and
5. the exact retained schedule and its hash are frozen.

Files:

- `HARDWARE_ACCESS_BRIEF.md`: superseded historical one-page request; do not
  submit it. Use
  [`../../docs/hardware/ALCF_DD_WAFERQEQ_SUBMISSION_TEMPLATE_2026-07-26.md`](../../docs/hardware/ALCF_DD_WAFERQEQ_SUBMISSION_TEMPLATE_2026-07-26.md)
  for future ALCF work.
- `HARDWARE_VALIDATION_PREREGISTRATION_DRAFT.md`: unresolved prospective
  design. It is not yet a preregistration.
- `SIMULATOR_TO_HARDWARE_PROTOCOL_V1.md`: portability, equivalence, timing,
  validation, and sealing rules.
- `hardware_validation_contract_draft.json`: machine-readable unresolved
  fields and provisional decision gates.

Gate E-A remains the simulator evidence anchor. Experiment 007 will not
retroactively turn Gate E invocations or rectangles into hardware/statistical
samples.
