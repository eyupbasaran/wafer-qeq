# Matched exact-gather simulator test

Root launched one bounded simulator operation on 23 September 2026, approximately 03:23 UTC. The existing terminal session is **34992**. Resume that process; do not relaunch or open another experimental SSH connection while it is unresolved.

The standalone exact-gather compile succeeded: receipt `863498a3bf74864b7105716a2c808b3310c0ddc79b180c9840adc50f1887d234`, 2,039 retrieved files, 1,000 compute images, all CSR initializer checks passed. Compiler wall time was 432.800 seconds; complete operation/retrieval was 471.141 seconds. The maximum low-memory end across all images is 35,952 bytes. This is a static-fit result, not numerical or runtime acceptance.

The receipt was acknowledged and the shutdown timer cancelled. Local runtime preparation and payload review passed in preserved `preparation-capture-v1` and `review-capture-v1` directories. Root and an independent local reviewer checked the adapter. The VM remains on.

This runtime uses the same saved q55 input, complete-row Neumaier arithmetic, five simulator threads, 26 readbacks and eight sampled vector replicas as the preserved SUM-gather baseline. The communication engine is the changed component. One SDK session and one external start are permitted; no compiler, retry, cleanup or physical-wafer execution is involved.

- Namespace: `/home/ubuntu/qeq-row-owned1d-exact-gather-checkpoint55-20260923-runtime-v1`.
- Job: `qeq-row-owned1d-exact-gather-checkpoint55-runtime-v1-20260923`.
- Limits: runtime 5,400 seconds, runner 5,580, outer 5,640, transport 5,880; deadline 6,300 seconds.
- Prospective output criterion: all 3,000 output words must have SHA-256 `8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60`, in addition to the unchanged independent numerical checks. Expected outputs are only in the local final auditor, never in the device package.

After complete retrieval, inspect the actual operation, raw-session and custody records. Acknowledge the actual receipt using the generated no-retry acknowledgement tool, verify shutdown remains cancelled, then run `exact_gather_runtime_tools_v1/finalize.py` in a fresh bounded local capture. Never print an `EVIDENCE` base64 line from the transport log.

Any accepted timing comparison remains a single matched operator observation, not a full-solver, hardware, generalization or publishability claim.
