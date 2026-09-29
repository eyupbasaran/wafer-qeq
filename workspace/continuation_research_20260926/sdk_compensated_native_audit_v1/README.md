# Compensated SDK terminal audit

This local auditor preserves the authenticated ordinary SDK outer audit's custody, complete inventory, actual compile receipt/ACK, runtime archive, process termination, simulator-fatal, initialized-ELF replay, all-owner numerical/history/status and root-clock checks. New candidate, policy, harness and runtime controls are pinned independently. It dispatches no operation or acknowledgement.

`single` is the post-retrieval audit before actual runtime acknowledgement. Its result requires that acknowledgement and does not release a completed native result. `final` additionally joins the actual captured runtime ACK and exact transport source.

```text
python -B audit_native.py single --runtime-root ABSOLUTE_RUNTIME_FOLDER --admission ACTUAL_ADMISSION_JSON --admission-sha256 ACTUAL_ADMISSION_SHA --preparation-sha256 FROZEN_PREPARATION_SHA --output preack-v1.json
python -B audit_native.py final --runtime-root ABSOLUTE_RUNTIME_FOLDER --admission ACTUAL_ADMISSION_JSON --admission-sha256 ACTUAL_ADMISSION_SHA --preparation-sha256 FROZEN_PREPARATION_SHA --output release-v1.json
```

Outputs must be fresh files directly in this auditor directory. SHA values must come from actual preserved admission and prospective preparation records.

Only RUNTIME_FOLDER/bootstrap.py and RUNTIME_FOLDER/launch-v1/remote-source.py can use the 96 MiB read allowance. Both must exactly match the bytes/SHA recorded in the independently SHA-bound preparation document. Other default reads retain 64 MiB; explicit archive limits remain 768/516 MiB. The ordinary runtime's historical bootstrap identity is not reused.

The compensated tree uses the same exact gamma117 inequality as a common empirical output acceptance criterion. The ordinary accumulation-depth theorem is not asserted for this tree. Epoch identity is supported by source/input/lifecycle histories, not independently proved by the close q55/q48 numerical outputs. A release covers this two-call simulator operator observation; it is not a full-solver, hardware, universal repeated-call or publication claim.

Tests are synthetic local structural/negative checks. They create no native records and execute no compiler, SDK or remote operation.
