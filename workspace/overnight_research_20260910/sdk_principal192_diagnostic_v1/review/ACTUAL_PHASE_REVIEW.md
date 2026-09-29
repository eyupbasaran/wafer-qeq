# Independent review of the returned phase diagnostic

## Finding

The instrumented 192-row, 8-by-8 SDK-derived case reaches horizontal reduction on every PE. It does not complete the horizontal protocol within the bounded run. This localizes the observed failure beyond matrix upload, the vertical input trains, the selected local-compute call, and reset-completion gates. No definite source-level cause has been established. No numerical output or performance result is qualified.

The earlier concern about local computation selecting a cursor before the corresponding compute chain finishes is **not observed in this run**. Applying that guard would not be an evidence-supported repair of this particular stall.

## Evidence and custody

- `review/actual-phase-report-v1/report.json` authenticates the frozen package, local source/input, returned archive and 85 retrieved files. Package SHA-256: `7f23ce5ef408de58d1033acac6f71c334973d94ce17ebb9e258ee8a5823f146d`.
- Instrumented PE SHA-256: `4621d719e5de672f9ffaf5f5caf09e8d33ec9f58e4a75d889f9e46095f489c73`; original diagnostic fixture arrays SHA-256: `b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093`.
- `device-evidence-v1/sim.log`: 34,849 bytes, SHA-256 `c0362d551a8f340670ff4b3d3b14c840c10b991cb85f04f6464f2ff37b13ca53`.
- Compile exit 0 after 8.616 host seconds. Runtime exceeded its 180-second bound and was terminated/reaped, exit -9 after 190.008 host seconds. No trace/log-limit, monitoring, termination or inventory error is recorded.
- 951 valid phase records from all 64 PEs; no malformed records, duplicate/gapped per-PE sequence, invalid UTF-8, or cap marker. This is valid partial evidence, not successful execution.
- Last milestone is at simulator prefix cycle 227,706. SIGTERM is recorded at 1,292,401. The long interval without a milestone supports lack of high-level progress; it does not independently prove a hardware deadlock or identify the instruction executing during that interval.

## Local-compute and vertical checks

All 64 PEs record both RX completions, both reset requests and completions, local entry/exit, and reduction entry. North/south compute-completion event counts are 56 each because the corresponding eight boundary PEs have no remote work in that direction. Every reduction-entry payload is `(compute_north_count=0, compute_south_count=0, local_done=1)`.

For each event 11, the parser evaluates the frozen source loop against the authenticated local column dictionary and interval `[3*y, 3*y+3)`. All 64 selected cursors are in range; selected remaining-compute counts are zero; the source would consume every required local column, with no predicted negative input index. Empty local intervals are handled as empty sets. These are source-derived checks of the recorded cursor snapshot, not a direct observation of every arithmetic access or a proof about the earlier uninstrumented binary.

## Horizontal progress pattern

| Milestone | PEs observed |
|---|---:|
| Horizontal reduction entry | 64 |
| RX from east complete (westbound train) | 27 |
| RX from west complete (eastbound train) | 32 |
| TX east complete | 39 |
| TX west complete | 34 |
| Immediately before host callback | 3 |

Only `(x,y)=(5,1),(6,1),(7,1)` reach the final milestone. Left-hand PEs mostly complete the eastbound train and wait for westbound progress; right-hand PEs show the mirror pattern. Eight PEs have reduction entry as their last milestone: `(4,0),(3,2),(4,2),(4,3),(3,5),(4,5),(3,6),(3,7)`. At `(4,4)` only RX-from-east completion follows reduction entry. This spatial pattern points to the horizontal packet pipeline, but does not distinguish a blocked length receive, row/value transfer, buffer handoff or callback state from the existing milestones alone.

## Bounded source checks

Source locations below refer to `source/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl` in this diagnostic namespace.

Count erratum: an earlier draft of this note incorrectly said that each horizontal endpoint transmits seven coaches. The source's modulo-8 formulas give **one transmitted coach per endpoint**, while every PE receives seven. The corrected formula below and the subsequent horizontal diagnostic's 4,720-record normal bound use the actual source counts. This corrects the review text; no source or captured evidence was changed.

- The initial packet counts are consistent: each PE receives `x + (7-x) = 7` coaches; an interior PE transmits `(x+1) + (8-x) = 9` coaches, while each endpoint transmits one. The modulo-8 expressions suppress outward endpoint transmission. For each neighbor link, sender and receiver coach counts agree. A coach may contain zero payload elements; its length header still participates in this count.
- `start_reduce` (around lines 773–874) keeps westbound and eastbound buffers disjoint. West uses west/north arrays; east uses east/south arrays. TX and RX start on opposite buffers. The callback handoff releases only the completed buffer before toggling it.
- Horizontal RX state machines (around lines 1072–1267) issue one asynchronous transfer at a time per direction. Horizontal TX state machines (around lines 1336–1571) similarly chain header, rows and values. Zero-length branches explicitly reactivate the next state rather than issuing a zero-length transfer.
- Resource assignments do not expose an immediate concurrent collision: RX-east uses input queue/UT 7, destination DSR 1 and source-1 DSR 7; RX-west uses queue/UT 6, destination DSR 4 and source-1 DSR 6. TX-west uses output queue 4 with explicit UT 2, destination DSR 2 and source-1 DSR 3; TX-east uses output queue 5 with UT 3, destination DSR 3 and source-1 DSR 2. Equal numeric IDs in distinct DSR namespaces are not aliases. Vertical reuse precedes the recorded reset/computation completion gate.
- Adjacent parity-dependent horizontal colors agree and separate the two directions. No routing or queue change is justified by the milestone evidence alone.
- The inherited code uses fabric-output extent 1 with a variable-length source-memory DSD for row/value sends, and variable-length input-fabric DSDs with capacity-sized destination memory DSDs. This deserves a focused transfer-stage observation or tiny isolated semantics test; the public language pages checked do not settle every unequal-explicit-DSR operand-length detail. It is not sufficient evidence to assert that only one payload word was sent. Some multi-coach paths complete, and the pattern is also present in the pinned original source.
- Row-to-local-output index expressions rely on the unidirectional sorted-row invariant and do not independently guard both bounds. If headers/row data become corrupt, the current source could write out of range. Current logs contain no received row values or header lengths, so this remains a conditional risk, not an observed corrupt access.

Official references: [DSD operations and resource responsibilities](https://sdk.cerebras.ai/csl/language/dsds), [explicit DSR loading](https://sdk.cerebras.ai/csl/language/dsrs), [WSE-3 microthread selection](https://sdk.cerebras.ai/csl/language/microthreads_wse3). Those documents support separating queues, microthreads and explicit register lifetimes. They do not turn this local source audit into a device liveness proof.

## Next isolated diagnostic

Retain the exact matrix, first s vector, host echo/readback protocol and algorithm. Add bounded logs at horizontal state transitions only: before a ready/available header launch, after header completion, after row transfer, and after value transfer. Include direction, remaining-coach count, buffer index, current length, and TX offset. Never log each polling iteration. A hard per-PE cap and the existing simulator-log watchdog bound output.

This distinguishes a packet that never starts from an in-flight header/row/value transfer, and lets the next parse reconcile adjacent sender/receiver lengths and buffer alternation. No guard, extent, route, count or task-ID change should be combined with that diagnostic. Logging changes scheduling and can mask an ordering fault; a successful diagnostic would still require a separate uninstrumented qualification before benchmarking.

Review scope: local files and public primary documentation only; no SSH, compiler, simulator or device execution by this reviewer; no frozen source changed.
