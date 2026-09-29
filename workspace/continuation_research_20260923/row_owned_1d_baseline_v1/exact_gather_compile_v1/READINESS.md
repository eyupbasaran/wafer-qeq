# Prospective standalone exact-gather compile

This directory currently contains a local deriver and synthetic tests only.
Operational controls may be generated only after the actual `full_compile_v2`
operation has complete returned evidence and its exact receipt is acknowledged.
An acknowledged, terminated compiler/preflight failure is a valid predecessor;
missing retrieval, unresolved termination, missing ACK or active work is not.
No default receipt or assumed successful result is provided.

The candidate is `exact_gather_operator_v1/candidate-v1`, manifest
`efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580`.
The parent is the preserved one-H SUM-gather operator. Only `kernel.csl` changes.
The layout, both collective sources, all 1,000 CSR modules, initializer manifest,
matrix array archive, 26-readback ABI, geometry, epoch1/mode0 admission, full-row
Neumaier arithmetic and timing envelope remain unchanged. The exchange finishes
both async streams before entering row arithmetic. The old GATHER scalar
callback is now rejected, since the new exchange owns that completion.

The source review found no concrete blocker. Current SDK task/queue/color
reservations, compiled footprint and native progress remain unqualified. The
source-order model is not a compiler or router model. This compile is intended
to answer admission and fit, not accuracy or speed.

The compile adapter retains the standalone compiler arguments, two workers,
1,200-second compiler bound, 1,380-second runner, 1,440-second outer operation,
1,800-second transport and 2,400-second deadline. It retains the complete
1,000-image ELF/CSR initializer checks and 1,024-byte static reserve. It has no
SDK runtime session, retry, cleanup or shutdown operation.

Fresh identity:

- Job: `qeq-row-owned1d-exact-gather-compile-v1-20260923`
- Namespace: `/home/ubuntu/qeq-row-owned1d-exact-gather-20260923-compile-v1`
- Compiled status: `PASS_COMPILED_ROW_OWNED1D_EXACT_GATHER_OPERATOR`

`tests-v4` passes 13 tests. The suite executes every qualification lookup/gate,
all package-path reads, bootstrap/ACK code generation and syntax checks, exact
candidate/schema checks and 1,000 synthetic ELF payload checks. Predecessor tests
cover successful compile, failed preflight, failed postcompile gate and a
known-terminated compiler timeout, plus broken custody/ACK/count mutations.

Earlier tests are preserved: `tests-v1` used an incorrect success-status name in
the synthetic fixture; `tests-v2` passed the initial 12-test suite; `tests-v3`
exposed an incorrect expected package count in an added test (1,011 actual,
1,012 expected). Both failed checks were test-expectation errors. The final
qualification map, executed loop and generator all bind `tests-v4/result.json`.

Once the parent operation has an actual acknowledged receipt, the parent agent
may run `python -B derive.py --prior-receipt ACTUAL_SHA256` in a fresh bounded local
capture, inspect `changes.diff`, then run `control.py prepare --prior-receipt
ACTUAL_SHA256` and `control.py review`. These commands have not been executed by
this sub-agent. No operational control or receipt was manufactured by the tests.
