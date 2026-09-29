# SDK native evidence release

`audit_native.py` is local and read-only except for one exclusive result JSON.
It never dispatches a run or acknowledgement. The frozen harness, workload and
gamma117 numerical rule are unchanged.

Two modes separate evaluation from actual result delivery:

- `single`: inspect a completed, fully collected SDK runtime before ACK. Success
  remains `PASS_SDK_TWO_H_LOCAL_AUDIT_PENDING_ACTUAL_ACK` and does not claim a
  released native result.
- `final`: repeat the full checks and require the actual runtime ACK source,
  intent, successful one-connection transport, captured response and receipt.
  Success releases one SDK simulator operator observation only.

Both modes require `--runtime-root`, `--admission`, `--admission-sha256`, and
`--output`. The output must be a new JSON directly inside this audit directory.
Example arguments, with actual paths/hashes supplied by the root operator:

```text
audit_native.py single --runtime-root RUNTIME_CONTROL_DIR --admission ACTUAL_ADMISSION.json --admission-sha256 EXACT_SHA --output sdk_bridge_native_audit_v1/preack-v1.json
audit_native.py final  --runtime-root RUNTIME_CONTROL_DIR --admission ACTUAL_ADMISSION.json --admission-sha256 EXACT_SHA --output sdk_bridge_native_audit_v1/release-v1.json
```

## Evidence joined

The audit authenticates the reviewed local dependencies and joins:

- Original full compile receipt, all source/compiled bytes, all-1,000-owner ELF
  initializer proof, source-only transpose proof, admission evidence and actual
  compile ACK.
- Exact runtime package, actual launch source/transport and owned process records,
  complete returned archive, closed receipt and preserved input identities.
- Known SDK termination, no surviving descendants/timeout/fatal flags, the
  retained bounded simulator log, no traces, and read-only replay of unchanged
  original ELFs plus the three generated auxiliaries. Generated auxiliary loader
  semantics and physical placement remain unproven.
- The unchanged local raw-wire audit: all 6,000 outputs, both epochs' complete
  state/transpose histories, inputs, nine static prefixes, and all-owner clocks.
- An extra source-implied interleaving check on the root PE's local and common
  clocks. This uses 48-bit modular differences on the same PE only.

Actual runtime ACK is mandatory only for final release. No test writes an
invented native admission, receipt or ACK into an actual run directory. Tests
use in-memory records and the earlier explicitly labelled synthetic capture.

## Interpretation limits

The SDK uses seed-0 2D matrix partitioning and ordinary accumulation. The current
row-owned pair uses geometric partitioning and checked Neumaier arithmetic.
Instrumentation also differs. A released SDK record is useful baseline evidence,
but this auditor makes no comparative speedup, full-solver, physical hardware,
publication or universal repeated-call correctness claim. The primary device
bracket omits host prevalidation/transfers, initial BOOT reduction and final
DONE delivery/history tail; the SDK's first history copy is included.

**The numerical gate does not independently establish epoch identity.** q55 and
q48 are close enough that swapping their outputs passes the frozen gamma117
quality rule. A synthetic swap-pass test records this limitation without
changing the workload or acceptance rule. Every release explicitly sets
`numerical_epoch_identity_proven=false`. Epoch sequencing still requires the
authenticated source plus exact input/x/transpose histories, status/lifecycle,
two native-entry/completion counters and clocks. These observations do not
constitute a general stale-buffer/repeated-call correctness proof.

The static policy excludes arbitrary post-admission matrix/metadata corruption.
Only the recorded static prefixes have before/after runtime observations;
unread tails and direct compiled transpose-plan placement are not claimed.
