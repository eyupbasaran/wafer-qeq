# Scalar v2 source candidate

The prelaunch review of preserved v1 found that a PE could finish `mp.init`
and begin sending before a destination or transit PE initialized its MP routes.
This v2 adds one measured all-PE INIT collective after reset and `mp.init`.
The INIT completion is the sole entry to the existing no-op/body dispatch.
Both modes and failed READY paths participate. The timestamp hook skips INIT.
All arithmetic, twelve transport phases, message validation and fabric resources
are unchanged. No v1 file was changed and no v1 operation was launched.

| File | SHA-256 |
|---|---|
| device/pe_halo.csl | f5d6dabdb7f5b35bf8777ce36600aea833e87e8547ca3cab1cba5fdb8f79f5c5 |
| device/layout_halo.csl | 90b817af3fbafe024d8abeef0159dfeb1d9aac076e7336cf0e4a9b31f379d4c6 |
| device/third_party/cerebras_allreduce/pe.csl | 46594ffe75f5768b4cfb262e540d0a5c169afc5c0e809fa95366992f12ce7c35 |
| device/third_party/cerebras_allreduce/layout.csl | c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3 |

The two imported files remain byte-identical to qualified timing_wrapper_v2.
The only layout change from scalar v1 exports f32 `init_result[3]`.
PE changes add that array/pointer/export/reset, INIT phase and callback dispatch,
and exclude INIT from the two timestamp hooks. `body_calls` increments once,
in READY after reset, and the completed wrapper phase remains IDLE=2.

Eight grouped CPU-only tests passed in
`model-tests-20260910T001244200435Z/result.json`, zero failures/errors.
The test source SHA is
`2a1764e519665a26512383198d4642d6f9a63c62f1bf2355e522195186b2ee54`.
The tests independently check all7,180 coefficient/source identities, every
nonclock field of six abstract epochs, both receive orders, all384 exact
dyadic numerical oracles/bounds, malformed-message noncommit, uniform dispatch,
INIT branch ordering and unchanged imports/resources. The host abstract model
does not simulate fabric or asynchronous CSL instruction completion.

Frozen fixture v3 manifest SHA:
`70b5add760833a926174ea4c950798963b215205327a0454622c278c9a6c08a8`.
Arrays SHA:
`7013ffb77d0f877a6d74789c5f711d1af826d8884db32bb35581463310acc418`.
Expected `init_result=[64,64*epoch,0]` for every successful call, both modes.

The source declares38 arrays totaling2,896 bytes/PE: H2D1,956 bytes,
D2H856 bytes, private84 bytes. This excludes scalars, pointers, DSDs,
alignment, imported MP/reduction/memcpy state, generated code/routes and stack.
It is not a total-memory fit certificate.

An independent architecture review confirmed that the INIT collective resolves
the identified initialization ordering hazard. Actual compilation, callback/DSR
handoff, repeated starts, blocking receive progress, all outputs, all stored ELF
static bounds and timestamp endpoints still require the parent-owned operation.
No remote action or device execution was performed by this implementation task.
