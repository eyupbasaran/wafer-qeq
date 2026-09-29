# Deferred CHO105 compile controls

This source derivative admits only the two fixed complete frame-0 candidates (ABI5 strict P2, ABI6 known constrained-residual update). Both retain 5e-7 online stopping, the 200-update/400-H cap, and the original offline gates. No native operation is performed by source generation or tests.

Each arm compiles once for at most 600 seconds with two compiler workers. The detached publication limits are runner 780, outer 840, transport 1200 seconds, under the already qualified 19:00 UTC deadline. No retry, simulator call, cleanup or shutdown is introduced. ABI5 requires the actual acknowledged scalar SUM runtime; ABI6 requires the actual acknowledged CHO ABI5 runtime. A classified failed predecessor is preserved and may close custody; numerical success is not a queue prerequisite.

Every one of the 35 stored compute images must pass the unchanged 48,128-byte SRAM ceiling. A separate full payload proof matches all 35 authored three-array CSR initializers (13,860 elements, 41,720 bytes), including padding. The coordinate decoding remains descriptive. Runtime loading, actual placement, solver convergence, and performance remain unqualified.

The frozen candidate manifests retain an inherited `simulator_progress.root=[39,24]` metadata field. The reviewed CHO CSL uses `(6,4)`; this is a recorded metadata limitation, not a source change. Runtime parser admission must use the authenticated CHO source geometry.

After review and offline tests, source controls may be generated with `derive.py --abi 5` or `--abi 6`. Generation does not create `preparation.json` or a remote namespace. Only after the respective actual predecessor receipt and ACK exist may the parent invoke the selected arm's `control.py prepare --prior-receipt <actual SHA>`, followed by review and an explicitly scheduled launch. All original controls and evidence remain unchanged.
