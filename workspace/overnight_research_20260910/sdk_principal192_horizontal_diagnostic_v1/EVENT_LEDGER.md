# Horizontal coach diagnostic: source and event contract

## Scope

This is an observation-only descendant of `sdk_principal192_diagnostic_v1`. The exact 192-row matrix, first s input, host echo protocol and single SpMV invocation should remain unchanged. The source only adds horizontal state-transition logs, makes the prior milestone helper's event ID a runtime u16, and raises the shared event cap from 32 to 128. The algorithm, guards, arithmetic, buffers, queue/color/task/UT/DSR assignments and exports are unchanged.

`review/verify_logging.py` removes all observations and reconstructs the normalized uninstrumented PE exactly. It also checks the ten other source files are byte-identical. `review/source-checks.json` binds final source hashes and cap checks. No compiler or simulator execution is part of this source audit.

The installed `<simprint>` implementation was authenticated in `simprint-inspection-v1`: module SHA-256 `3d25d88aa0b45e571f2f8ace3484c3791eda78e04b650584b0809fe4ede5d279`, internal SHA-256 `6d19377c4aa868dbc309ca3e32ada3fa8536afd75fb87e59e57291ac6c180923`. It uses simulator-print assembly, without adding routes/tasks/DSRs. Print formatting still consumes instructions and can change scheduling.

## Records

Existing milestones retain `QEQPH call sequence x y event a b c` and event IDs 1–18, with event11's two mutually exclusive call sites. See the preceding `sdk_principal192_diagnostic_v1/EVENT_LEDGER.md` for their unchanged meanings.

New records are `QEQHC call sequence x y event remaining_count buffer length offset`. All nine fields are decimal u16. The same per-PE call and sequence counters are used by both record families. There is no global ordering assertion across PEs. The print helper performs multiple simulator-print instructions, so parsers must preserve malformed/interleaved fragments rather than silently repairing them.

| Direction / task | Before header launch | After header / before rows | After rows / before values | After values / before completion bookkeeping |
|---|---:|---:|---:|---:|
| RX from east, westbound | 20 | 21 | 22 | 23 |
| RX from west, eastbound | 24 | 25 | 26 | 27 |
| TX west | 28 | 29 | 30 | 31 |
| TX east | 32 | 33 | 34 | 35 |

The first RX event is emitted only after its buffer is available, immediately before posting the header transfer. Its length is 65535 to mark **not yet received**, and offset is zero. Subsequent RX events carry the received length and offset zero. TX events carry the selected buffer's current length and signed-i16 offset converted to u16. Normal offsets are 0–24; unexpected u16 values above32767 can be decoded by subtracting65536 to preserve their signed interpretation. No additional indexing or length-dependent loop is introduced by logging.

Counts are captured before decrement, and buffers before toggling. TX zero-length packets still execute all four state transitions; rows and values are skipped through explicit reactivation, so their events mean arrival at that stage, not a nonempty fabric transfer. The same distinction applies to RX. No wait-loop iteration emits a record. A task waiting for a buffer may have its previous coach-completion event as its last event, with no next header event.

## Bounds

For x=0..7, each PE receives seven coaches. TX count is `(x+1)%8 + (8-x)%8`: one at each endpoint, nine at each interior PE. Thus each interior PE has at most64 new coach records plus18 prior milestones, giving82 normal records; x endpoints have at most50. y endpoints omit one prior zero-work compute milestone.

Across the 64 PEs: 448 TX and448 RX coaches produce3,584 coach records, plus1,136 normal prior milestones =4,720 expected records for complete normal execution. A shared saturating cap allows at most128 records per PE per call; the128th record's event is replaced with65535, and later records are suppressed. A cap marker may appear in either record family and must make the report explicitly truncated. Its other fields describe the attempted call site.

Worst-case application payload is60 bytes/record, so the hard application cap is491,520 bytes. Allowing32 bytes of simulator prefix per record gives753,664 bytes. These source bounds exclude general simulator logging and are not a hard filesystem quota; retain the1MiB sampled log watchdog and bounded retrieval. No data-dependent logging loop exists.

## Interpretation and proposed operation

The next bounded operation should compile this fresh source once and issue the same first s SpMV once. Keep initial matrix/input echoes and finite/error-bound checks unchanged. Retain the bounded runtime, no full trace, log-size monitoring, partial evidence capture and retrieval. The parent controls packaging and launch; this ledger does not authorize an operation itself.

After capture, authenticate source/package/log and reconstruct each task's per-coach transition prefix. Reconcile TX length with the adjacent RX length in FIFO coach order and infer the expected rows/length/offset progression from the frozen local row dictionaries. Verify count decreases by one only between successive complete coaches and buffer toggles exactly once. A missing next record identifies the last observed stage, not the exact stalled instruction. Header mismatch or impossible length supports a framing/buffer problem; matching headers with absent row/value completion localizes transfer progress further.

Do not combine a guard/extent/count/resource fix with this diagnostic. An instrumented numerical success could be sensitive to scheduling and would not qualify the original or a future uninstrumented benchmark. No algorithm improvement, latency or published-result claim follows from this source preparation.
