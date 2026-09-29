# Native 192-row diagnostic event contract

## Purpose and proposed operation

Locate the last completed phase of the SDK-derived native SpMV port on the exact 192-row, 8-by-8 fixture. The preceding run verified all input readbacks, then timed out after its first SpMV launch without returning a result. This revision adds observations only. It does not repair the suspected local-compute ordering dependency or change arithmetic, descriptors, routing, queue/task allocation, callback conditions, exports, or input/output ABI.

Proposed operation: one fresh namespace, one compilation with the same parameters, the existing static-memory gate, then at most one simulator session and **one first `s` product**. Retain all initial matrix, sentinel and first-vector readbacks. If it completes, retain the existing exact fixture-bound numerical validator and final input/matrix readbacks appropriate to that one call. If it times out, preserve partial raw captures and `sim.log`; classify the last observed events without treating them as a numerical result. Root owns the final host contract and transport authorization. This source preparation did not launch anything.

Use suppressed full simulator traces and the existing owned-process deadline/termination controls. A bounded observation window, such as 180 runtime seconds, can provide phase evidence; it is not a promise that the instrumented kernel will finish. Monitor `sim.log` independently with a conservative sampled size threshold (for example 1 MiB), retaining the distinction between a sampled threshold and a hard disk quota. No automatic retry or cleanup is part of this proposal.

## Source custody

Only `source/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl` changed.

- Original SHA-256: `1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472`.
- Diagnostic SHA-256: `4621d719e5de672f9ffaf5f5caf09e8d33ec9f58e4a75d889f9e46095f489c73`.
- The other ten source files are byte-identical to `sdk_principal192_v1/source`.
- `review/verify_logging.py` removes the helper, diagnostic call setup and 19 event call sites and checks exact equality with the original normalized source text. Its result is `review/source-checks.json`.
- The diagnostic imports the authenticated installed `<simprint>` library. Inspected source SHA-256 values are `3d25d88aa0b45e571f2f8ace3484c3791eda78e04b650584b0809fe4ede5d279` for `simprint.csl` and `6d19377c4aa868dbc309ca3e32ada3fa8536afd75fb87e59e57291ac6c180923` for its internal module. Captures are in `../simprint-inspection-v1`.

The inspected implementation uses the simulator printing instruction, with no fabric routes, task bindings or asynchronous DSD operations. Its `fmt` appends a newline, flushing the message. Its decimal formatter requires u16/u32; every field here is u16. Actual compiler support and static fit still require the build gate.

## Record format and hard bound

Each application message has the form:

```text
QEQPH call sequence x y event a b c
```

All eight fields are unsigned 16-bit decimal values. `x,y` are logical kernel coordinates, not physical fabric coordinates. `call` starts at 1 and increments at `spmv` entry; it saturates at 65,535. `sequence` is local to a PE and call, starts at 1, and never exceeds 32. The proposed one-call operation does not exercise call-ID saturation or repeated-call behavior.

Formatting uses multiple simulator-print instructions and per-PE print buffers. Do not infer a globally atomic cross-PE event order from file order; classify records using their PE, call and local sequence.

The helper returns immediately once 32 records have been emitted. Record 32 uses event **65535** regardless of the requested event, signaling that the log's event detail is capped. No extra marker is emitted. Thus even repeated unexpected callbacks cannot exceed 32 records per PE per call. Missing later records after a cap marker cannot be interpreted as missing execution.

Each application payload is at most 54 bytes, including its newline, because it contains a fixed six-character prefix and eight at-most-five-digit values. For 64 PEs and one call, the hard source-level limit is 2,048 records and **110,592 application bytes**. Simulator-added prefixes and general logs are excluded from that byte count and require a separate file-size monitor. Normal control flow emits 18 records on interior rows and 17 on the first/last row: the zero-receive side marks computation done in initialization without invoking that side's compute-done callback.

The diagnostic adds two u16 globals (four source-level data bytes before alignment), the helper, one format string and call-site code. These are not a compiled memory estimate: code, constants, compiler temporaries and stack require the actual ELF/resource gate.

## Event map

Direction names follow the source: RX north receives the south-going train; RX south receives the north-going train. West-bound coaches arrive from the east.

| ID | Meaning and location | a | b | c |
|---:|---|---|---|---|
| 1 | `spmv` entered, coordinates set | local nnz | local distinct columns | local distinct rows |
| 2 | Initialization complete, before activating vertical receives | remaining RX south | remaining RX north | local nnz |
| 3 | RX-north chain complete | remaining RX north | remaining south compute | south cursor |
| 4 | RX-south chain complete | remaining RX south | remaining north compute | north cursor |
| 5 | North compute-done function entered | remaining north compute | remaining RX south | north cursor |
| 6 | South compute-done function entered | remaining south compute | remaining RX north | south cursor |
| 7 | North reset request path entered | remaining TX north | remaining north compute | north cursor |
| 8 | South reset request path entered | remaining TX south | remaining south compute | south cursor |
| 9 | North reset-complete path entered | remaining TX north | remaining north compute | north cursor |
| 10 | South reset-complete path entered | remaining TX south | remaining south compute | south cursor |
| 11 | Local computation selected a train, before using its cursor | 0 north / 1 south | selected remaining compute | selected cursor |
| 12 | Local computation body returned | north cursor | south cursor | local-done flag |
| 13 | Horizontal reduction entered | remaining north compute | remaining south compute | local-done flag |
| 14 | RX-east horizontal completion | remaining RX east | remaining TX west | RX-east state |
| 15 | RX-west horizontal completion | remaining RX west | remaining TX east | RX-west state |
| 16 | TX-east horizontal completion | remaining TX east | remaining RX west | TX-east state |
| 17 | TX-west horizontal completion | remaining TX west | remaining RX east | TX-west state |
| 18 | Immediately before final host callback | remaining RX east | remaining RX west | iteration counter after decrement |
| 65535 | Event-detail cap reached | attempted event's a | attempted event's b | attempted event's c |

There are no prints in waiting loops, per-nonzero arithmetic, or per-payload transfer loops. Event 11 has two mutually exclusive source call sites. Event IDs do not prescribe one global ordering: asynchronous receive/compute/reset completions can interleave. In a successful normal call, expected event uniqueness and local sequence continuity can be checked per PE; a cap marker or duplicate terminal event is diagnostic evidence, not a reason to manufacture a successful sequence.

## Interpretation rules

1. Event 1 establishes that the device entered `spmv`; host entrypoint return does not.
2. Events 3/4 distinguish receive-chain completion from compute-chain completion (5/6). Event 11 records the exact selected count/cursor at the call site. A positive selected count supports the suspected ordering concern in this instrumented execution; it does not by itself prove an out-of-range access or reproduce the old failure. The cursor and authenticated local column dictionary must also be inspected.
3. Events 7/8 establish entry into the reset-request path. Events 9/10 establish the subsequent local completion path, including the boundary-row no-send branch. They do not independently prove remote switch state.
4. Event 13 establishes entry into reduction. Events 14–17 establish local horizontal completion functions. Event 18 precedes the host callback; completed host readback remains necessary to establish command-stream completion.
5. Interpret absence conservatively. A timeout or an unflushed/truncated file can hide later events. A visible cap marker explicitly prevents completeness claims beyond its prefix.

Printing changes instruction count, static layout and callback interleavings. It can mask or expose an ordering defect. Successful instrumented execution does not retrospectively qualify the previous binary; diagnostic cycle/wall-clock values are not native performance measurements.
