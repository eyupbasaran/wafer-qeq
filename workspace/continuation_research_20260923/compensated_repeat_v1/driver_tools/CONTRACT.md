# Three-call driver contract

Local implementation only. No repeat native build or runtime is claimed. The
current single-q55 experiment is independent and remains untouched.

The fixed sequence is mode 0 at epochs 1, 2, 3 with inputs q55, q48, q55 in
one SDK session. Each call has explicit configuration/input H2D, verified and
saved configuration/input/poison D2H, one blocking `start`, and a complete
postcall snapshot. There are zero matrix H2D operations. Matrix prefixes are
checked before and after the session; full device-matrix persistence is not
claimed by prefix checks. Full ELF initializer verification remains a separate
mandatory prelaunch gate.

`derive.py` exclusively generated the preserved parent input/capture readers
and reversible protocol/operator adaptations. `helpers.json` records all
parent hashes, replacements and output hashes. The source candidate is pinned
to `8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a`.
The actual future successful compile receipt is required explicitly. No
synthetic receipt is accepted as an actual launch authorization.

## Native package and CLI

Package `driver.py` as `simulator_driver.py`, alongside `helpers.json`,
`operator_driver.py`, `protocol_validation.py`, `input_reader.py` and
`capture_reader.py`. Preserve exact bytes and authenticate all in the runtime
package. Also supply the actual compiled build, receipt, candidate manifest,
original input-only matrix fixture and frozen checkpoint fixture. No numerical
reference outputs are package inputs.

The outer custody checker expects this argument order:

```text
cs_python -B ROOT/simulator_driver.py
  --build ROOT/build
  --matrix-fixture ROOT/fixture
  --checkpoint-fixture ROOT/checkpoint
  --compile-receipt ROOT/provenance/compile-receipt.json
  --candidate-manifest ROOT/candidate-manifest.json
  --output ROOT/output
  --fixture-manifest-sha256 ACTUAL_FROZEN_FIXTURE_SHA
  --compile-receipt-sha256 ACTUAL_FUTURE_COMPILE_RECEIPT_SHA
  --candidate-manifest-sha256 8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a
```

The input-only fixture manifest remains
`1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4`.

Driver success is `PASS_REPEAT_CHECKPOINT_PROTOCOL_ONLY` with exactly one
runtime session and three entrypoints in `protocol`. A runtime wrapper should
use schema `compensated-repeat-screen-v1`, `start_entrypoints_max=3`,
`H_applications_max=3`, zero compiler calls and one runtime session; successful
wrapper status is `PASS_REPEAT_CHECKPOINT_READBACK_ONLY`. This document creates
no wrapper, retries or native operation.

## Returned evidence and independent audit

Eight raw snapshots are expected: initial matrix prefix, then input/call pairs
for epochs 1, 2, 3, and final matrix prefix. `capture.json` contains exact ordered
transfer/launch completion records. All per-call epoch, mode, body/native/
wrapper counters, cumulative errors, input ownership, controls and output
aliases are checked independently again by `audit_capture.py`.

Each epoch has `epoch-N-outputs.npz` containing only
`checkpoint_updates:int32[1]` and `hq_permuted:float32[1,3000]`, plus
`epoch-N-execution.json`. This avoids duplicate checkpoint identifiers inside
the unchanged unique-subset numerical auditor. Evaluate each epoch separately,
with the actual new compile receipt bound in that auditor. Do not change its
equations or thresholds. q48 may have a different saved-input endpoint
classification than q55; retain the original per-case interpretation.

`audit_output(...)` checks raw protocol, source/input/build bindings and every
exported output bit, but returns `native_execution_proven=False` without outer
custody. `audit(...)` additionally verifies the closed returned receipt,
successful known-terminated process, exact CLI, runtime scope and executed
helper identities. Its caller must first verify transport and exact ACK.
Acknowledgement and shutdown cancellation remain outside this read-only helper.

Repeated q55 bit equality is reported, not imposed. Distinct valid message
arrival associations can change floating-point bits; unchanged per-case
numerical gates determine acceptability. Protocol success alone is not a
numerical, timing, general-SpMV or full-solver claim.

## Local tests

`tests-v2` passes seven test methods, including multiple fault subcases, in
3.90 seconds. Tests use a fake SDK and fixed output sentinels without computing
Hq. They test source/build pinning, exact sequence, counters, input and output
readbacks, failures without retry, and closed raw evidence. `tests-v1` is
preserved; its failures were a fake-instance list reset issue between test
subcases, corrected before `tests-v2`.
