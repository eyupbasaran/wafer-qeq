# Native compensated SpMV: lower error with a higher instrumented cost

10 September 2026. One compiler invocation and one simulator session completed.
The fixed ten-call protocol passed, followed by independent exact FP32 stage
replay of all eight matrix-vector products. Standard Neumaier compensation
reduced maximum output error by 25–50% on the three fixed inputs. Its measured
instrumented interval was 94.6% longer than ordinary arithmetic.

This is a validated engineering baseline for subsequent research. It is not a
new summation algorithm, a complete QEq result or a demonstrated optimization
of accepted-solve cost. Current evidence does not establish a paper contribution.

## Matched comparison

Both modes run in the same binary with the same matrix, ownership, packet
widths, routes and observation interface. Both explicitly round FP32 products.
The compensated mode changes local directional accumulation, directional merge
and final-owner accumulation. It still sends one FP32 word per partial.

The fixture is a 192-by-192 principal matrix with 7,180 represented entries,
distributed over 8-by-8 PEs with 3 output rows per PE. The s/t inputs are preserved
from the earlier qualified fixture. Input q is the first 192 components of the
previously accepted R1_1000 pairwise charge vector, frozen before execution.
It is a charge-derived arithmetic input; the principal submatrix and this
vector are not a complete 192-atom QEq system.

Errors below are max_i |computed(Hx)_i - exact(H32*x32)_i|, evaluated against
exact dyadic products and sums. They are matrix-vector output errors, not
charge errors, gradient residuals or chemical accuracy measurements.

| Input | Ordinary maximum error | Neumaier maximum error | Reduction |
|---|---:|---:|---:|
| s | 1.747526822e-5 | 8.686987757e-6 | 50.3% |
| t | 1.268415475e-5 | 9.472303308e-6 | 25.3% |
| q | 1.727325207e-6 | 1.036312483e-6 | 40.0% |

| Mode | Measured interval, cycles | Work-call observations |
|---|---:|---|
| Ordinary FP32 | 58,371 | s, t, q, repeated q |
| Neumaier FP32 | 113,574 | s, t, q, repeated q |
| Wrapper-only control | 8,191 | Before and after the work calls |

The ratio 113574/58371 is 1.945726. These are same-root READY-to-DONE simulator
intervals, including paid input transpose and diagnostic writes. They are not
uninstrumented SpMV timings or physical-hardware measurements. The wrapper-only
interval is reported as observed; it is not subtracted to fabricate a pure
kernel timing. This scalar compensated implementation is not a lower bound on
the cost of all compensated implementations. Earlier binary timings are not
used as a speedup denominator. Changing arithmetic also changes instruction
timing and may affect arrival order. Replay follows each mode's observed order;
this comparison measures the implemented modes, not an isolated summation
change with an artificially fixed arrival schedule.

Each q mode was repeated once in the same session; all output bits and measured
intervals matched within that mode. This is a limited repeat/reset check, not a
statistical distribution over independent runs. s/t have one observation per
mode. The fixed order was not randomized.

## What was validated

The saved-only audit v3 passed with 363 retrieved files, 229 raw records,
231,104 staging words and 269 ordered host-operation receipts. It reconstructs
all 7,180 matrix coordinates and values and independently replays directional
sums/corrections, merged partials, observed owner addition order and final
outputs for each of the eight products: 1,536 output scalars across 64 PEs.
Every replay passed the declared normal-or-zero FP32 arithmetic contract.

Owner logs establish expected partial-value multiplicities by direction and
row, with actual addition order. Identical values arriving from the same
direction do not establish a unique sending-PE identity. The numerical replay
and clock reconstruction are independent implementations; pure protocol
validation and the preserved static ELF parser are explicitly reused.

All 78 pre-runtime ELF records reparse unchanged, including 64 compute images.
Compute-image static ends range from 27,632 to 29,328 bytes. The maximum across
the 78 images is 35,952 bytes, below the 49,152-byte static bound. These are static
address ends, not measured peak memory. Stack, spills and dynamic placement
remain outside this proof.

The three post-runtime generated ELFs are separately hash/byte-range inventoried.
Their loader semantics are unverified. In particular, the routes file has a
PT_LOAD header with 6 file bytes and 2 memory bytes, while default.elf has a
49,152-byte low-address PT_LOAD without allocated section-table entries. We do
not convert those observations into a complete post-materialization SRAM-fit
or overwrite-safety claim. The same routes file is byte-identical to the earlier
qualified native192 capture.

## Failures and resource accounting remain visible

Two local saved-audit versions stopped before arithmetic: v1 applied the
pre-runtime allocated-section rule to generated auxiliary ELFs; v2 imposed a
conventional filesz<=memsz rule on their unverified loader format. Their code,
captures and failure explanations remain in review/AUDIT_V1_FAILURE.md and
review/AUDIT_V2_FAILURE.md. The tested v3 changes only auxiliary inventory;
none of the numerical checks, device code or inputs changed. No remote retry
followed either failure.

The device operation returned normally in 342.125 seconds: compilation 34.9804 s
and simulator orchestration 301.7702 s. These wall times describe resource use,
not algorithm performance. Logs record no timeout, trace files, monitoring
errors or surviving owned descendants. The successful local audit child used
2.671875 CPU seconds and 2.744473 wall seconds under its 120-second watchdog.

A late review found an unbounded wait after kill in the local launcher's timeout
branch. It was not exercised by this normal return. The frozen launcher remains
unchanged; a future launcher must correct/test that branch before reuse.

## Decision

The accuracy improvement is real on this small fixed fixture, but it does not
yet justify the observed cost. Compensation remains a necessary standard
control, not our novelty. No complete projection/norm/neutrality decision,
iterative recurrence, accepted full QEq solve or trajectory was run here.

The next useful development test is a separately frozen consecutive-frame
comparison with competent history prediction, uniformly accurate checkpoints
and anchored increments. Charge all initialization, operator differences,
refreshes and reductions. Stop that direction if ordinary warm starts remove
the opportunity or incremental bookkeeping costs more work than it saves.
See NEXT_DECISION.md for the proposed source window, fairness requirements and
remaining choices to seal before outcomes. No source-window operation has
started, and the separate five pending cold-start samples remain pending.

## Evidence identities

- Package: 2e97151612818c6ba6680da67eb8779430ef495715bcce32d131a03351bc6020
- Retrieval manifest: a0dc7a5e5185e912f2f660d2672ea12742f76d6d67a6c7a5d977bdb6fb70f2cb
- Successful audit: review/actual-v3/result.json,
  SHA d5b95534787589cf4dd50107af28c0a8fd7aac6485e9ec3cb83e515aa53cd182
- Raw protocol results: device-evidence-v1/runtime-output/result.json.
- Static records: device-evidence-v1/memory.json.

All launch, package, source, failed and successful audit versions remain
preserved. Earlier reports/presentations were not edited. No physical hardware,
cleanup, installation or VM shutdown occurred. No process from this bounded
operation remains active according to its normal-return/owned-process receipts.
