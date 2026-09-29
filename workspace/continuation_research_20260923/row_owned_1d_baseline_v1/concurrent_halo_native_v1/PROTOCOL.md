# Small concurrent bitset/rank halo source preview

This implements the approved `mapping_bitset_screen_v1/NATIVE_PROTOCOL_PLAN.md` as an additive, uncompiled transport-only source. There is no matrix, SpMV, solver, TSC result, or performance claim. Source generation is not authorization to run the compiler or SDK.

## Frozen behavior

The mesh is 4×3 with three owned vector entries per PE. The exact demand table in `fixture.py` is the approved table. Every PE participates in three local horizontal and two local vertical stages. Send and receive streams progress independently; only their local retirement joins at a stage task. There are no global stage/source barriers. The existing SDK-derived PRECHECK/MAX, READY/ADD and DONE/ADD are paid once per call and use four exact integer-valued FP32 lanes. Collective resources are inherited unchanged, apart from mesh geometry.

Exactly three calls are planned in one future SDK session: `(epoch,RHS)=(1,1),(2,2),(3,1)`. The host waits for normal return and captures the complete call before uploading the next input. No repeat of a failed call is planned. Each call resets packet buffers, row/compact storage, validity and per-call counters; cumulative starts/completions and the last successful epoch persist. Root is `(3,2)` and final public phase is `IDLE=5`.

Four 25-u32 packet buffers are present. Rows and compact output use a fixed two-lane stride; packets contain only the active width. Both outgoing buffers are packed before either receive stream starts. Transit RX is preserved through both-stream retirement and next-stage packing. A receive descriptor uses authenticated expected counts, never its incoming header. Empty edges activate the next stream state without posting any receive. Headers are checked after complete RX and contain format, epoch, width, source band and entry count. Active zero is canonicalized to +0 at the owning PE; inactive lane and all compact padding must remain `0xdeadbeef`.

`prepare.py` copies the exact parent's route/resource block and the two pinned collective modules. It emits eight direct async DSD functions, each loading length-adjusted memory and fabric DSDs. No message-passing library, rank search, popcount, matrix arithmetic, or mutable routing is introduced. Scalar masks use a 12-position scan. Source compilation and finite-queue behavior remain untested.

## Inputs, outputs, and source custody

`prepare.py --output review-v1` is a no-clobber local generator. It requires the closed final source tests. Output `source/` contains exactly 16 files: kernel, layout, two unchanged collective modules and 12 unique owner-metadata initializers. `metadata.npz` and `initializer-manifest.json` specify every initialized mask/rank/count/owner-tag byte, symbol and coordinate. Future compiled validation must check all 12 destinations and every actual stored compute image; it must retain the 1,024-byte reserve and report code/task/DSD/data footprint.

The local `local-only-oracle.npz` is **not a device input or package file**. It holds the full independently reconstructed expected readbacks for local validation. No expected payload is embedded in a source initializer. Only `input_bits` and `run_config` are uploaded at runtime, once per call. The immutable source metadata is compiled in and must be read before the first call and after the final call.

The 18 exported arrays are listed in `prepare.EXPORTS`, including full compact output (30 u32/PE), full row storage (24 u32/PE), owner input, configuration, both validity words, full static metadata, all header-history slots, all guard returns and all 40 status words. `fixture.check_capture()` requires the exact complete set and compares **every** bit, including inactive lanes and padding. It deliberately returns `native_execution_proven=False`: only a future outer receipt/source/build/session/ACK join can prove native custody. Snapshot equality by itself cannot do so.

## Status ABI

| Index | Meaning |
|---|---|
| 0–5 | started, returned, errors, public phase, epoch, RHS |
| 6–10 | PRECHECK callback, READY callback, DONE callback, horizontal stages, vertical stages |
| 11–18 | TX posts/completions, RX posts/completions, TX/RX words, TX/RX skips |
| 19–22 | TX/RX header counts, compact entries written, last successful epoch |
| 23–29 | busy, send/receive retired, axis, send/receive state, stage pending |
| 30–32 | root-only PRECHECK/READY/DONE pre-broadcast callbacks |
| 33–39 | ABI=1, cumulative starts/completions, config check, metadata check, row entries verified, guard calls |

Successful terminal state requires returned=1 **and** errors=0, phase5, three row/two column stages, all actual posts completed, both streams retired, axis0/states2, stage-pending0, exact compact validity, cumulative counts matching epoch and three guard calls. The root callback counters are one only on owner11. Header arrays retain unused poison. Errors do not become successful qualification merely because the DONE callback returns.

## Local qualification scope and next gate

`test_source.py` checks the fixed fixture, all initializer bits, direct-DSD source guards, dimension/export completeness, signed zero, inactive poison, stale/wrong headers and complete-readback tampering. `buffer_model.py` separately models the four bounded buffers, packing-before-rearming, both callback orders and exact per-PE counters. The pinned schedule's independent atomic-rendezvous DAG/model also checks the three calls. These are not router, FIFO, cycle or compiler models.

The large mapping screen is bound by exact plan/result hashes in `fixture.PINS`. Its separate saved-output audit is still a prerequisite before native launch. This small preview makes no full-scale resource or performance claim. Root review precedes any compiler controls. Prospective ceilings remain one 600-second compile and, only if it passes source/static/resource gates, one 600-second SDK session. The runtime driver and disconnect-safe outer controls have not been generated here.
