# Two-PE repeated horizontal framing replay

## Question and scope

Can the native horizontal header/rows/values transfer mechanics correctly send four changing coaches, including nonzero memory offsets and alternating-buffer reuse, in isolation? Does matching both payload operand extents change that result?

The preceding64-PE diagnostic authenticated25 cases where a receiver logged a header above24 while the corresponding sender declared6–15. Those observations motivate this test but do not establish a cause. No scientific computation, timing comparison, PCG or performance claim is part of this replay.

One compiled binary supports two predeclared arms: mode0 retains the original descriptor extents; mode1 matches the two payload operand extents. Run each arm once in a separate fresh simulator session, epoch1, with a90-second runtime bound. An incomplete first arm does not authorize reusing its live state or retrying it. The parent owns compilation, resource gate, launch and retrieval; this design itself performs no remote operation.

## Preserved mechanics and deliberate simplifications

The route is one westbound neighbor link from source `(1,0)` to sink `(0,0)`, color6. This matches the affected native even-source/odd-sink route color, although replay coordinates are local0/1. Only the source transmits and only the sink receives; no application-level wait cycle is introduced. Both routes and queue colors are configured at comptime. The host loads identical run configuration, calls blocking `prepare` across both PEs, validates the prepared run-configuration echo, and only then calls `start`. Prepared status and history values below specify device state; this driver does not retrieve them before start. It validates all completed outputs after start.

| Resource | Native westbound mechanics retained |
|---|---|
| Source output | Queue4, explicit UT2 |
| Source descriptors | Destination DSR2, source-1 DSR3 |
| Sink input | Queue7, implicit UT7 from the fabric operand |
| Sink descriptors | Destination DSR1, source-1 DSR7 |
| Task IDs | TX19, RX17 |
| Headers | One u16, one-element memory and fabric descriptors |
| Row payload | `@mov16`, selected memory length and optional u16 offset |
| Value payload | `@mov32`, selected memory length and optional f32 offset |
| Completion | Asynchronous transfer callback advances the next task state |
| Buffers | TX1,0,1,0; RX0,1,0,1; reuse occurs after local transfer completion |

Memcpy uses its existing system resources; this replay introduces no message-passing module, collective, clock or alternate completion mechanism. The installed simprint helper adds no fabric resources but changes instruction scheduling. The replay preserves transfer operations, not the64-PE binary's exact instruction schedule or register pressure.

In mode0, payload TX uses a fabric-output descriptor with extent1 and a memory source with the actual payload length. Payload RX uses a fabric-input descriptor of the received length and a24-element memory destination. In mode1, the TX fabric extent and RX memory extent are set to the same payload length. Header operations, routes, queue/UT/DSR IDs, source data, offsets, buffers and callbacks are identical across arms. This is one descriptor-length-consistency hypothesis; a difference would not yet identify TX versus RX as the responsible side.

The replay removes the original bidirectional/multihop pipeline and numerical accumulation. Data are generated deterministically before each coach rather than arriving from a preceding PE. Therefore, success in both modes would reject this minimal reproduction, not prove the larger implementation correct.

## Four exact coaches and payload

The first three lengths/offsets reproduce the observed sender `(4,5)` sequence preceding a corrupted third header. A fourth coach exercises the other buffer again.

| Zero-based coach | Length | Source offset | TX buffer | RX buffer |
|---|---:|---:|---:|---:|
| 0 | 11 | 0 | 1 | 0 |
| 1 | 12 | 3 | 0 | 1 |
| 2 | 9 | 1 | 1 | 0 |
| 3 | 7 | 2 | 0 | 1 |

Each selected source buffer has24 elements. At source index i, row value is `23-i`; f32 value is created by bitcast from `0x3f800000 + ((coach+1)<<12) + i`. There is no floating-point arithmetic. Payload contains indices `offset .. offset+length-1`. All are within24, distinct and exactly specified.

Before each receive, its selected24-element row buffer is filled with u16 `65535`, and its value buffer with bit pattern `0xdeadbeef`. The complete24-element buffers are captured after row/value completion, so the host verifies both the active prefix and untouched tail. Source histories capture the complete source buffer; they are not truncated to the transmitted subrange.

## ABI and expected outputs

Compile entry: `device/layout_halo.csl`, parameters `width:2,height:1`. The layout selects `pe_replay.csl`. Expected fabric allocation is the parent's usual9-by-3 with core offset4,1, subject to the normal compiler/static gate.

All exported arrays use u32 transfers. Per-PE extents:

| Name | Words | Meaning |
|---|---:|---|
| run_config | 2 | H2D epoch,mode; echo remains unchanged |
| status | 8 | completion,epoch,mode,role,completed coaches,transition count,clamp count,error count |
| header_history | 4 | TX declared or RX actual header, one per coach |
| rows_history | 96 | Four consecutive complete24-element selected row-buffer snapshots, u16 zero-extended |
| value_history | 96 | Four complete24-element selected value-buffer snapshots, bitcast u32 |
| transition_history | 64 | Four stages per coach, four words per stage: stage,buffer,raw header,offset |

Role is1 for source x1 and0 for sink x0. Completion is0 while unfinished,1 when locally finished without header/control error,2 when finished with error. **Completion1 alone is insufficient:** the host must compare every header, row/value word, untouched tail and transition field.

Prepared status is `[0,epoch,mode,role,0,0,0,0]`. Every history word is `0xdeadbeef` before start. Clean final status is `[1,epoch,mode,role,4,16,0,0]`.

On source, every header is its declared length; every stage's offset is the coach's source offset. Sink stage0 has raw-header65535; stages1–3 have the actual received header and offset0. Stages0/1/2/3 represent before header, after header, after rows, and after values respectively. Internal TX state4 is represented as final stage3 in the record.

Sink rows for j<length must equal `23-(offset+j)` and remaining rows must equal65535. Sink values for j<length must equal `0x3f800000 + ((coach+1)<<12) + offset+j`; all remaining values must retain `0xdeadbeef`. Source snapshots retain the full24-element source formula at every index.

## Containment and failure interpretation

The sink logs and stores a received header before any containment branch. A header differing from the predeclared length increments its sticky error count. If it exceeds24, the sink increments clamp count and uses that coach's predeclared expected length solely to avoid creating an unbounded receive descriptor. A wrong header within0..24 remains the effective length; length0 follows the native explicit skip/reactivation path.

This containment is an error-path deviation from the original native code. Any header mismatch or clamp invalidates that arm even if later tasks finish. Completion after containment does not demonstrate recovery, correct framing or equality of mechanisms after corruption. A timeout remains a timeout; bounded logs retain the last observed stage and the host retains the prior prepared run-configuration capture and any later completed captures.

Each PE emits at most16 `QEQFR epoch x mode coach stage buffer raw_header offset` records. Fixed u16 fields bound application text to54 bytes per record, or1,728 bytes across two PEs. Existing runtime/log/trace watchdogs remain appropriate; this source bound is not a filesystem quota. No per-word or wait-loop logging occurs.

## Decision table

- Original fails and equal extents passes: supports an extent-related interaction in this replay; it does not prove which side caused the64-PE failure or establish a production fix.
- Both pass: this replay does not reproduce the larger failure; investigate omitted concurrency, forwarding, buffer handoff or compiler context.
- Both fail: inspect first differing header/word/stage; do not infer performance or retry unchanged.
- Original passes and equal extents fails: reject the proposed equality change for this tested context pending diagnosis.

Any future native repair requires a separately reviewed fresh source and complete192-row numerical qualification before it can be timed.
