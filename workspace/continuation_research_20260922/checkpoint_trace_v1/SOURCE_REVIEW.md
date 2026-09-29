# Checkpoint progress trace: local source review

This separate diagnostic derives from the exact three-H checkpoint probe. No
compiler, simulator, SSH operation, or native numerical check is performed by
the source generator or its tests. All earlier versions remain unchanged.

## Why this diagnostic

The parent unblocks the command stream only after its terminal collective.
Consequently, its first queued readback cannot identify an intermediate stall.
The ordered Hq path also serializes Kahan accumulation across all 50 columns
within each of 30 row bands. Elapsed simulator cycles alone do not establish
whether that computation is progressing or waiting indefinitely.

The earlier two-update grid pilot fixed `h_mode` to zero at compile time. Its
successful ordinary SpMV execution does not validate the Hq branches. A source
review found no definite mode-transition defect; changing communication or
arithmetic before locating the current execution stage would be speculative.

## Instrumentation

The SDK 2.10 simulator printing interface is documented at
https://sdk.cerebras.net/csl/code-examples/tutorial-topic-13-simprint.html.
Each marker ends with a newline to flush it to `sim.log` before program return.
Two `noinline` helpers use fixed strings and `print_u16_decimal`; there are no
format strings, extra arrays, exports, fabric messages, or scientific-state writes.

| Marker | Meaning |
| --- | --- |
| `QTR R 1 0` | Root entered the start function |
| `QTR R 2 phase` | Root entered a completed SUM/terminal callback |
| `QTR R 3 value` | Root launches H; value = 2 * epoch + mode |
| `QTR R 4 value` | Root entered H completion; same packed value |
| `QTR R 5 epoch` | Root passed Q_READY consensus, immediately before carry |
| `QTR R 6 reason` | Root is about to unblock the terminal command stream |
| `QTR C 1 owner` | Sampled PE entered valid Hq compute_block |
| `QTR C 2 owner` | Sampled PE finished local accumulation, before send/commit |

Carry owner is `50*y+x`, sampled at x = 0, 12, 25, 37, 49 on every row y = 0..29.
The intended rejected-checkpoint path emits 300 carry and 40 root markers. The
normal event-2 phase sequence is:

`100,0,1,2,3,4,5,6,7,30,8,9,10,11,12,13,20,21,31,22,23,24,25,26,28,4,5,6,7,30,101`.

Markers describe control reachability. Phase and H-completion markers precede
their numerical/invariant checks and are not success certificates. Cross-row
ordering is unconstrained. A missing later sample can mean work in an intervening
column; it is not sufficient evidence of deadlock. A stopped run cannot advance
any farther regardless of its final stage. Trace timing is diagnostic only and
must not be reported as a solver-performance comparison.

## Source and test results

Only `solver_math.csl`, its embedded kernel fragment plus one wrapper marker,
and `source/hypersparse_spmv/pe.csl` change. Removing the recorded instrumentation
recovers every parent source byte. Matrix modules, inputs, routes, numerical
order, restart policy, thresholds, and ABI version 2 are preserved.

Ten offline tests passed in `tests-v2`. The earlier `tests-v1` failure exposed
mixed LF/CRLF edit anchors and remains preserved. Both full and selected source
generation passed. The selected eight-owner image contains 1492 stubs and must
never run. Its purpose is compilation and static inspection only.

## Required next gates

The trace manifest schema is `qeq-checkpoint-progress-trace-source-v1`.
Compile/static adapters must admit that exact schema and new manifest hashes.
Named storage and ABI are unchanged, but emitted code and stack may grow.
The 48128-byte static ceiling and 1024-byte reserve remain unchanged. A selected
compile, followed by full all-owner inspection, is necessary before runtime.
No fit, native execution, solver convergence, or scientific improvement is claimed.
