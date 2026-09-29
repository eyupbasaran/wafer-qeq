# Stage-C v2 independent port review

2026-09-08. **Source-review decision: proceed to the single bounded compile and correctness operation, subject to the unchanged build and runtime gates.** This review performed no SSH connection, compilation, SDK import or simulator execution. V1 files and evidence remain unchanged.

## Observed v1 failure and v2 scope

The preserved v1 compiler log reports deprecated WSE-3 DSD `fabric_color` usage, followed by an LLVM/MLIR `StringAttr` assertion. The recorded compiler exit is 250; no runtime was invoked. The log does not prove that the proposed queue correction alone resolves the compiler assertion. V2 compilation remains the next empirical gate.

`port_output_queues.py` authenticates the complete 74-file v1 package through manifest SHA-256 `bca02be2a8ddb532ba1449eafe2999160858e901b7ad46c176820bcbf5e3b66a`, then derives eleven source files in memory. Exactly 37 reversible replacements affect the wrapper kernel and SpMV PE: 32 queue/API/comment replacements and five completion-guard groups. The layout, existing numerical buffers, exports, routing configuration, arithmetic expressions, fixture and numerical policy remain unchanged. Three boolean control-state variables and completion gating are explicitly added; this is not a byte-identical PE or an unmodified official SDK result.

## Resource mapping

Four output queues receive fixed colors at compile-time initialization. All eight deprecated DSD color properties are removed. Queues are not recolored between phases or calls.

| Send direction | Output queue | Send microthread | Destination DSR | Memory source DSR |
|---|---:|---:|---:|---:|
| North | 2 | 2 | 2 | 3 |
| South | 3 | 3 | 3 | 2 |
| West | 4 | 2, explicit | 2 | 3 |
| East | 5 | 3, explicit | 3 | 2 |

All nine west and nine east fabric-DSR loads explicitly select microthread 2 or 3. This avoids selecting the new output-queue number as the default microthread. Receive queues/microthreads remain 4/5 for the vertical phase and 6/7 for the horizontal phase. The input and output queue namespaces are distinct; send microthreads 2/3 do not collide with receive microthreads 4–7 or memcpy's reserved resources. Compiler validation remains required for the exact API and resource lowering.

## Completion ordering and repeated calls

The inherited `is_tx_north_done` and `is_tx_south_done` flags are set before the asynchronous switch-reset transfer is issued. They therefore describe reset requests at that point. A compute-completion callback can observe them while the reset is still pending. The previous phase predicate alone does not establish that shared send DSRs/microthreads are free. This is a source-level possible interleaving, not an observed device race.

The reviewed v2 guard closes that gap:

1. A vertical TX count reaches zero only after its data/advance transfer callbacks. The first `tx_*_done` call requests reset; the new completion flag remains false.
2. The completion flag becomes true only on the second `tx_*_done` callback. Interior rows reach it after reset transmission completes. Boundary rows, which send no reset, use the existing second local activation.
3. `compute_done` now requires both reset-complete flags, both vertical trains stopped, and local computation complete. It sets `reduction_started` before calling `start_reduce`.
4. Thus horizontal send tasks cannot reuse the vertical send DSRs/microthreads before those vertical callbacks complete. The latch prevents a late completion notification from starting the horizontal phase twice.
5. `zero_out_flags_and_data` clears both completion flags and the latch on every call. Existing initialization restores counts, input-vector cursors, working buffers and train state. Horizontal TX/RX state machines reach their reset states after completed transfers; the callback to the host occurs only after both horizontal trains finish.

The source ordering argument relies on the SDK's normal asynchronous-completion callback semantics. The host model does not establish actual fabric scheduling, successful reset delivery or compiler lowering. The unchanged eight-call runtime protocol, including its final repeated pair and inactive RHS, remains necessary to qualify observed behavior.

## V2 custody and orchestration

Reviewed `campaign_support.py`, `build_package.py`, and `remote_ops.py`. The helper authenticates v1 host-source bytes and only redirects their local output directory, remote namespace and the single probe namespace literal. The namespace is `/home/ubuntu/qeq-sdk-native-correctness-20260908-v2`; no v1 path is modified. A local target-only test confirmed the new host/namespace bindings without invoking a transport operation.

Packaging copies the exact five frozen runtime files plus authenticated Stage-A/B inputs. New source and revision provenance are separately recorded. Files, package/archive and deployment/evidence namespaces remain exclusive. Deployment requires the new read-only identity, SDK hash, disk and process-census probe. The reused worker retains one compiler invocation, at most one simulator session/eight calls, bounded timeouts, exact pre/post build checks and failure preservation. No cleanup, automatic retry, timing collection, PCG run or hardware endpoint is introduced.

## Local evidence and limits

The independent command `python -B -m unittest test_port_output_queues -q` passed all **16 tests**. The suite checks exact reversibility, source custody, four color bindings, all eighteen explicit microthread settings, unchanged arithmetic/routing/exports, and the completion-guard bindings. Its completion-only model checks all **1,260 valid event orders**, repeated initialization and late notifications, and includes a witness where the old predicate starts early. Boundary and asynchronous completion are abstracted to the same second-callback effect; this is not a scheduler or device simulation.

No source-review blocker remains. Actual compilation, allocated-section fit and the prespecified empirical numerical checks remain pending. Success would qualify only these fixed native correctness calls; it would not establish timing performance, full-PCG compatibility, a formal stack bound, or broad chemistry generalization. Any subsequent source change requires a focused review before package freeze.
