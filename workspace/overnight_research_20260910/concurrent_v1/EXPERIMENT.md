# Concurrent-enabled paired SpMV correctness experiment

## Question

Can the installed SDK message-passing library correctly complete fan-in from
multiple sources under a role-disjoint bit-cut schedule while preserving the
exact paired SpMV results of the staged reference?

## Fixed inputs

Use the exact preceding spmv-fixture.json, SHA-256
88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db.
The matrix, four owners, three rows/owner, two RHS, three epochs, coefficients,
vector bits, CSR order and predeclared rounding bounds remain unchanged.
No output-dependent tolerance adjustment is permitted.

## Changed implementation

Each directed peer edge is assigned to its least differing owner bit and
source-bit orientation. Each phase has disjoint source and sink roles.
Sources send their phase's peer batches sequentially using completion callbacks.
Sinks drain exactly the known message count; arrival order is unconstrained.
Every PE finishes its local message operations before the existing collective.

The tiny graph has four phases: 0,2 to 1,3; 1,3 to 0,2; 0 to 2; 2 to 0.
The first two admit two sources and two packets per sink. The phase count and
collective count remain equal to the staged reference. A strict directed
matching alternative would need six rounds and was not selected.

The first payload slot identifies the expected data owner through the frozen
receiver map. This is an inferred application owner, not a network-header
source identity. Sender code and exact payload comparison establish the data
contract; no adversarial-network authentication claim is made.

## Acceptance and failure evidence

- Exact original thirteen readback arrays must agree with the verified baseline,
  including all 288 arithmetic values and independent FP64 error bounds.
- Added phase roles, masks, completion counts and arrival traces must match the
  host schedule; either valid ordering at a two-source sink is accepted.
- Unused arrival and payload slots retain their declared poison values.
- Physical receive callbacks advance the drain count even after invalid data;
  accepted-source masks are validated separately. No extra receive is posted
  in response to invalid data. Fixed authenticated sends remain at most nine
  payload words; oversized malformed packets are outside this safety claim.
- One compile, then at most one simulator session in a fresh namespace, with
  bounded timeouts and absolute overnight deadline. No blind retry.
- Preserve complete raw readbacks before validation, partial outputs on failure,
  process status/logs, compiled section inventory and authenticated retrieval.

## Interpretation limits and next decision

This test demonstrates completion with multiple enabled senders if it passes.
It does not by itself establish simultaneous payload movement, general fabric
deadlock freedom, performance improvement, full PCG, or novelty. No device-cycle
comparison is planned for this diagnostic version. The added traces are not a
scalable production memory layout.

Proceed to a generic, larger correctness case only after an independent raw
audit. A later performance comparison must use a common implementation and
matched diagnostics, matrix, ownership and arithmetic. Whole verified solve
cycles remain the scientific objective.
