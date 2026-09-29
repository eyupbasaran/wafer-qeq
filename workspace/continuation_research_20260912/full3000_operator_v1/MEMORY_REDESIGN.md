# Full3000 operator: next memory experiment

12 September 2026. Design note only. This note changes no CSL source, compiled
image, numerical gate or existing result. The current operator qualification
must finish against its preserved source. No memory saving below has been
compiled or measured in a changed implementation.

## Decision

The smallest useful first candidate is one cross-mode arena for the Kahan
packet and the ordinary north/south value buffers. Keep the gathered column,
all protocol observations, arithmetic association, routes, queues, tasks and
physical-completion guards unchanged in this candidate.

This candidate would remove 960 bytes of declared backing storage. It cannot by
itself accommodate the planned full checkpoint histories and resident solver.
Its purpose is to qualify a specific safe storage reuse before changing the
solver harness and its code budget.

## Measured baseline

The largest retrieved compute image is `build/bin/out_977_0.elf`, SHA-256
`537c96c4daeff1b1dae97c8d35c9bd6afa6b84d9c27143127ed2f106109f4705`.
The static end is 48,320 bytes against a 49,152-byte limit: 832 bytes remain.
These are static linked addresses, not a dynamic stack/spill certificate.

| Item | Bytes | Evidence scope |
|---|---:|---|
| `.text` | 27,248 | Linked section |
| `.bss` | 19,504 | Linked section |
| Initialized low data | 532 | `.data.lo` plus `.data` |
| Task table | 1,024 | Linked section |
| Alignment gap | 12 | Section addresses |
| Stationary matrix arrays | 13,686 | Nine declarations and ELF symbols |
| Four ordinary value/row buffer pairs | 2,880 | Four times `(120*4 + 120*2)` |
| Two ordinary row-TX scratch arrays | 480 | Two times `120*2` |
| Kahan `hq_packet[241]u32` | 964 | ELF symbol |
| Kahan `q_column_bits[75]u32` | 300 | ELF symbol; required numerical input |

The last five rows are contained within the memory sections above; do not add
them again. Direct ELF64 symbol inspection gives 5,636 bytes for the contiguous
named wrapper functions `native_complete` (424), `join_transpose_phase` (548),
`begin_transpose_phase` (796) and `barrier_done` (3,868). This identifies a code
review target. These functions include essential communication and error
coordination, so 5,636 bytes is not an available saving.

Baseline sources and section inventory:
[kernel](<C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260912/full3000_operator_v1/source-v1/kernel.csl>),
[SpMV module](<C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260912/full3000_operator_v1/source-v1/hypersparse_spmv/pe.csl>),
[memory inventory](<C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260912/full3000_operator_v1/compile-v3/retrieved/memory.json>),
[maximum ELF](<C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260912/full3000_operator_v1/compile-v3/retrieved/build/bin/out_977_0.elf>).

## Candidate A: packet plus two ordinary value views

Retain a single 32-bit-aligned arena of 241 words. Its Kahan view has the same
layout and extent as the present `hq_packet`. Replace the two independent
ordinary value-array allocations with float views of this arena:

| Mode/view | Arena word interval, inclusive | Logical type/extent |
|---|---|---|
| Ordinary `y_vals_north_buf` | 0..119 | 120 `f32` values |
| Ordinary `y_vals_south_buf` | 120..239 | 120 `f32` values |
| Ordinary unused slot | 240 | One reserved 32-bit word |
| Kahan carry packet | 0..240 | 241 `u32` words: tag, 120 sums, 120 corrections |
| Kahan return packet | 0..120 | 121 `u32` words: tag and 120 sums |

The previous backing storage totals `480 + 480 + 964 = 1,924` bytes. The arena
requires 964 bytes. The raw allocation difference is exactly 960 bytes. Pointer
storage, DSD setup, generated code and alignment can change; the total linked
image reduction is unknown until compilation.

Keep `y_rows_north_buf`, `y_rows_south_buf`, both east/west value/row pairs and
both row-TX scratch arrays separate. The ordinary module already uses the north
pair as west buffer 1 and the south pair as east buffer 1. The arena retains
those two disjoint ordinary buffers; it does not remove either double buffer.

Keep `q_column_bits` separate. Its 75 words are consumed by Kahan arithmetic.
In ordinary calls the current protocol also requires all 75 words to retain
the reset poison. Aliasing them with ordinary work storage would change that
observable contract and requires a separate candidate and prospective gate.

### CSL alias mechanism: supported patterns and remaining check

Local source demonstrates a many-item pointer into an array element:
`@ptrcast([*]f32, &work[serial_lane])` in
[native reduction packing kernel](<C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/native_reduction_packing_v1/source/benchmarks/spmv-hypersparse/src/kernel.csl:257>).
The preserved SDK system source reinterprets aligned `stack_u32` as `[*]u16`
for indexed reads and writes in
[SDK stack implementation](<C:/Users/eyupa/Documents/Cerebras 2/halo_transport_prototype_20260909/v1/resource-inspection-v1/008-sys.csl:50>).
The current SpMV already builds multiple DSD views of north/south buffers and
uses `@set_dsd_base_addr` for a caller-provided input vector.

These examples support an arena-and-pointer approach. They do not establish
that an untested fixed-array cast or module-level alias declaration compiles.
Prefer the demonstrated `[*]f32` view form. Review all affected scalar accesses,
helper argument types and DSD base declarations together. Existing helpers use
`*[120]f32` and `(buffer.*)[i]`; adapting them to a many-item pointer requires
indexed pointer accesses while retaining the same arithmetic statements and
bounds. Do not use a numeric u32-to-f32 conversion in place of a pointer view.
Confirm that the emitted symbols contain one arena and no hidden copies of
the removed value arrays. Compile-time casts and the new DSD declarations
remain part of Candidate A's qualification.

## Lifetimes and conflicts

| Interval | Buffers that must remain disjoint/live | Release condition |
|---|---|---|
| Rectangular input permutation | `row_input_bits`, `transpose_tx`, `transpose_received`, `x_tx_buf`, collective state | Physical MP completion plus all three phase decisions |
| Vertical train, both modes | `x_tx_buf`, four 3-word north/south RX buffers, control state | Both receive/compute paths and physical reset sends complete |
| Ordinary vertical accumulation | North and south value views; stationary row maps | Completion of both directional computations |
| Ordinary horizontal stage | West buffer 0 vs north-backed buffer 1; east buffer 0 vs south-backed buffer 1; separate west/east row-TX scratch | Every RX/TX direction drained; value-send completion releases that direction's row scratch |
| Kahan gather and compute | `q_column_bits`, arena packet, arithmetic operands/result, matrix and control state | Gather complete before carry; column stays live through local canonical compute |
| Kahan carry/return | Entire carry packet during east TX; return prefix during west RX/TX | East-send callback before return-prefix poison/RX; west-send callback before final handoff |
| Common completion | Output vector, status/error state and collective buffer | DONE completion before host readback or next H call |

Candidate A relies on mutually exclusive H modes for the entire call.
`zero_out_flags_and_data` takes an early Kahan branch and does not initialize
ordinary working data. The Kahan branches of directional/local compute only
gather source words. Kahan `compute_done` exits before ordinary `start_reduce`.
Those properties must remain explicit source regressions after aliasing.

Across calls, the arena becomes reusable only after the native completion and
common DONE handoff. The existing ordinary callback checks all RX/TX states;
Kahan completion requires its packet transfers to have completed. Preserve these
guards. `reset_hq` may poison the arena before the next call because the previous
call is complete. Ordinary initialization then replaces its live value prefix
with zeros. The final ordinary packet contents are intentionally unobserved.

Do not alias the arena with matrix values/indices, `q_column_bits`, the live
vertical buffers, `x_tx_buf`, the returned output, collective storage or future
PCG vectors that must survive an H operation. Those lifetimes overlap.

## Diagnostics versus control

The current exported status, receipt, timing and output-copy arrays occupy
376 bytes excluding row/native vectors and the 300-byte gathered column.
This is an accounting group, not removable storage:

- `native_status`, `wrapper_status`, `body_status`, `transpose_status` and
  `cumulative_errors` participate in admission, phase, callback, error or
  completion decisions. Preserve their semantics in Candidate A.
- Collective result snapshots, phase-history receipts and timestamp exports
  are primarily observations, but the current host gate requires them.
  Removing them would change qualification evidence.
- `transpose_received` is a live message payload as well as an observation.
  `output_bits` is a second output representation used by the current gate.
  Neither is reclaimed in Candidate A.
- Root timestamps and clock counters must remain valid for any reported
  instrumented interval. Export removal alone may not eliminate the backing
  state or associated code.

For a later resident solver, replace the standalone four-call wrapper with a
purpose-built state machine and retain its common error/completion guarantees.
Separate one-time matrix admission from per-H admission. Moving a matrix scan
to initialization can reduce repeated work; it does not automatically reduce
compiled code size. Measure code changes separately from storage changes.

## Next compile budget and decision gates

Candidate A should change storage representation only. Do not add PCG code,
checkpoint histories or remove diagnostics in the same compile.

1. Freeze the new source separately from `source-v1`. Prove exact mode sequence,
   arithmetic operations, tags, matrix arrays, observations and transfer lengths
   are unchanged. Enumerate the alias views and their nonoverlapping ordinary
   ranges. Test mixed-mode reset and physical release conditions structurally.
2. Compile against the same 40x25 geometry and 2165/75/120 capacities. Inspect
   every compute ELF, including `.text`, data, task table and static end. Count
   the arena and eliminated arrays by symbol; a successful compile alone does
   not demonstrate the intended reuse.
3. If everything except the 960-byte backing allocation were unchanged, the
   largest static end would be 47,360 bytes with 1,792 bytes of headroom. This is
   an arithmetic comparison target, not a forecast or pass threshold. Report
   the actual worst image, code delta, data delta and total delta. Require every
   static image below 49,152 bytes and review dynamic safety separately.
4. Reuse the fixed four-call mixed-mode numerical fixture and rules in a fresh
   bounded runtime qualification. Require all protocol, matrix-persistence,
   Kahan exact-bit and ordinary exact-bound checks. A compile or a passing
   prefix does not qualify Candidate A.

The older full-solver observation proposal costs 4,952 bytes: two histories of
201 checkpoints times 3 words times 4 bytes, plus one 128-byte sharded event
slot. Even the unchanged-code 1,792-byte headroom scenario is 3,160 bytes short
before adding solver code/state. Preserve that failed budget rather than
silently shrinking the evidence contract.

The next resident design must budget actual solver state/code together with
one of two explicit observation choices: reclaim enough code/storage for full
histories, or prospectively qualify bounded checkpoint readback while retaining
every required checkpoint pair and decision. Readback pauses and host work must
be reported separately; they cannot be called uninterrupted resident latency.
The unchanged endpoint and earlier-checkpoint audit requirements remain in
[integration decisions](<C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260912/full3000_layout_v1/INTEGRATION_DECISIONS.md>).

This plan offers a testable memory reduction. It does not establish full-solver
fit, speedup, an accepted QEq endpoint or a publication result.
