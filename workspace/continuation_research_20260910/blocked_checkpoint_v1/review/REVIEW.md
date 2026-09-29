# Fresh-session independent audit adapter

The old overnight experiment remains unchanged. This directory contains the new custody/resource adapter and byte-identical copies of the numerical trace checker and segmented-CSR block-tree checker.

The adapter anchors all historical numerical inputs, reference evidence and prefix traces under `overnight_research_20260910`. It binds the new plan,180-second ledger, producer identities,12:00 UTC source cutoff and explicit one-second source terminalization charge. The separate audit allowance is at most60seconds; all test/source costs must be included in the root-supplied cumulative prior. A reviewed outer wrapper must enforce the timeout, known termination and full child CPU before accepting this audit.

The new exact evidence ABI check rejects unknown keys, missing fields, incorrect scalar/vector shapes and incorrectly shaped block partials. Optional histories depend on the recorded update, checkpoint, preconditioner, beta and restart counts. The numerical algorithms and thresholds are unchanged.

The sampled Windows RSS and output guards run before input access and during the unchanged trace checker at updates and checkpoints. Pure resource-boundary tests and a mocked Windows sampler failure passed. These are sampled2GiB bounds, not protection against every transient allocation between samples. The outer wrapper is needed for stalled calls. Successful audit metadata records the actual Python, NumPy, SciPy, executable and platform versions.

## Synthetic evidence

- `resource-inventory-tests-v1`: five groups passed, including valid zero-update and optional-array branches, unknown/missing keys, malformed partial shapes, dtype corruption, sampler success/failure, CPU/wall limits and2GiB boundaries.
- `trace-tests-v1`: four groups passed on a synthetic3000-entry diagonal only, including exact blocked partials, cap/zero branches, negative mutations and preserved core recurrence.
- `custody-tests-v1`: two groups passed for process disposition and prefix mutations.

Three invocations reported1.34375 whole-process CPU seconds before terminal writes. Measured combined outer-wall duration was1.8541169seconds. Charge a conservative3seconds of CPU and active wall, including terminal writes, within the reviewer15-second allowance. No actual source matrix, saved source trajectory or numerical reference arrays were loaded in these tests; no actual scientific audit or solver was run.

## Interpretation and remaining launch gate

The model reconstructs row/block segments independently of the producer's sparse column slices. Ordinary CSR products and scalar primitives still use NumPy/SciPy; this is independent control/data-path verification, not a second low-level arithmetic library or formal rounding certificate.

The complete-trace success path supports an actual first candidate or cap, with source custody and every completed recurrence/checkpoint checked. Numerical-breakdown partials are preserved but are not presented as fully audited completed traces. Fixed-source prefix comparison requires reaching update16; shorter adverse cases need a separately scoped disposition. A false online candidate remains a scientific failure even when its evidence audit passes.

Before root launch, fill and verify the final source-launcher pin, freeze the actual-auditor hash in the outer audit wrapper, and complete the parent's read-through. The actual outer source-result hash and cumulative audit priors are bound only after the sole source operation finishes. No retry is authorized by this review.
