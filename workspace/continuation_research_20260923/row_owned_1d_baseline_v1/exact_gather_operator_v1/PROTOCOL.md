# Standalone exact-gather communication ablation

This candidate is a one-product source derivative of the exact frozen standalone1D parent, manifest `3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98`. It is not a full solver. One cold start performs one mode0, epoch1 H product on the40x25 geometry, with three complete CSR rows per owner. The exported ABI, all1,000 matrix modules, layout, and both scalar-collective sources remain unchanged. Only the kernel changes.

The source uses the reviewed exact-copy engine from `exact_gather_source_v1/review-v1`, manifest `2699e0ef1690dfbd5d662e9c82a683b097f062db57ef792437d7d857e89565a2`. Its resident/pilot guards are replaced with standalone epoch1/single-completion guards. Every transfer descriptor, route, queue/task/DSR allocation, directional ordering and retirement rule is retained. The existing all-owner offline model evidence is reused, not rerun or tuned.

All input/CSR/finite checks, 3,000-word zero fill, owner seeding and signed-zero canonicalization are preserved. Full-row Neumaier arithmetic, input/output/status exports, PRECHECK/READY/DONE and timing boundaries are unchanged. Both exact exchange streams must retire before arithmetic. Imported current SDK resource reservations and static fit remain unqualified until a future compile. No native speed or accuracy result follows from local generation.

## Prospective matched q55 gates

The future one-product comparison must use exactly the existing q55 owner-word sequence, SHA-256 `91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa`. It must retain the baseline's numerical gates and raw input/output/status/counter checks.

Add a strict transport-ablation gate: all3,000 returned output words, in the existing owner-major uint32 order, must be bit-identical to the preserved ordinary-SUM-gather1D baseline. The expected full output-word SHA-256 is `8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60`. This is a local audit expectation; no expected products or q55 words are compiled into kernel source or matrix initializers. Because transport canonicalizes zeros and row arithmetic is unchanged, this tests a stronger invariant than merely passing a numerical tolerance.

The same eight complete native gather replicas may be inspected using the existing26-D2H plan. They do not establish correctness of every one of the1,000 replicas. Independent output acceptance remains distinct from complete-gather/persistence qualification. Clock differences apply only to the preserved READY-to-DONE envelope; simulator host latency and the first D2H wait must be reported separately. Exactcopy's known payload reduction is not a speed prediction.

## Local evidence and next admission

First run source tests, then freeze into one fresh `candidate-v1` and verify its closed inventory. Preserve the baseline and the full resident preview. Matrix arrays and initializer manifest are copied byte-for-byte from the parent. Existing source-order evidence covers all1,000 owners and all3,000 words per replica, four schedules and two distinct inputs, including signed zeros and both stream retirement orders. It uses atomic rendezvous copying rather than flit-level simulation. The model drains events before the second epoch; native inter-call ordering instead relies on the actual DONE collective fence. The standalone candidate permits only one epoch.

A new compile must establish route/task/resource admission, all1,000 exact CSR initializers, and static memory with the existing reserve before any new runtime can be considered. Compilation and runtime are separate future operations. This preparation performs no SSH, compiler invocation, simulator run, cleanup, or VM action.
