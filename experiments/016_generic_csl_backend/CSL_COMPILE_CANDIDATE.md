# Experiment016 generic CSL compile candidate

Status: **source contract only; not compiled and not launched**.

The final focused structural check on 2026-07-26 passed 40 tests and Ruff. No
`cslc`, Fabric Simulator, or physical WSE process was invoked.

This slice adds a first SDK 2.10-facing implementation of the three-PE
descriptor line. It is deliberately not evidence that `cslc` accepts the
source, that Fabric Simulator executes it, or that WSE-3 behavior is correct.
`run_line.launch_line` remains unconditionally disabled until a separate
trusted compile-audit authority exists.

## Device envelope

- Rectangle: `3 x 1`; all ranks use the same `pe.csl`.
- Exported fixed capacities per PE: 64 `program` words, 8 `arena` words,
  16 `status` words, and 32 four-word `trace` events.
- Runtime interpretation: the program header determines table bases; stage
  records select action ranges; actions select a compile-time east or west
  fabric DSD; lanes pack and unpack raw `u32` words.
- Causality: stage 0 executes rank `0 -> 1`; every PE then contributes `1.0`
  to the vendored all-reduce; only its callback can start stage 1; stage 1
  executes rank `1 -> 2` and crosses a second all-PE barrier.
- Poison precheck: action buffers must contain `BUFFER_POISON`, transit and
  terminal lane storage must contain their distinct poisons, and every
  descriptor-unclaimed arena word must contain `UNUSED_POISON`.

The PE source contains no rank-specific implementation branch for the two
operations. Rank is used only for header/neighbor validation, status, trace,
and compile-time route topology. Operation token, stage, direction, payload,
buffer, and lane selection all come from uploaded records.

The host `DeviceProgram` also carries an immutable logical contract. For this
image it authorizes exactly the rank-0 resident source range, requires exactly
the rank-2 terminal deposition range, and requires every other send lane to be
covered by a strictly earlier receive. The generic verifier enforces internal
consistency but does not treat a caller-provided contract as experiment
authority. The causal-line verifier applies a separate semantic oracle and
requires a checked-in full SHA-256 over every table, arena fact, initial word,
limit, and contract binding; the 128-bit device tag is only a runtime
correlation prefix of that digest. The emitter accepts only the frozen,
poison-disjoint fixture, uses only the authoritative path, and records the
full digest in the image and package manifests. This also rejects a retagged
one-hop program whose tables and contract were co-mutated together, in
addition to redirecting the final receive into transit storage or adding an
undeclared duplicate resident source.

## Resource partition

The interpreter follows the resource split already exercised by
Experiment006:

| Resource | Generic send/receive | Vendored all-reduce |
| --- | --- | --- |
| Local task IDs | 14, 15, 16 | 17, 18, 19, 20 |
| Queue IDs | 3, 4 | 2 |
| DSR IDs | 2 send, 3 receive | 1 |
| Colors | 0--3 | 8 |
| UT ID | 2 | module-owned behavior |

The source package emitter copies the exact Experiment006 vendored
`cerebras_allreduce` files only after checking pinned SHA-256 digests. The raw
Experiment016 directory intentionally does not duplicate those files;
`emit_source_package` creates the local `third_party/` import tree expected by
the CSL imports.

## LE-u32 upload representation

`abi.encode_program_bytes` is canonical little-endian bytes. CSL exports a
`u32` array, and the SDK transfer type is `MEMCPY_32BIT`, so the future wrapper
must not treat those bytes as an opaque byte stream. The declared
transduction is:

```text
canonical LE-u32 bytes
    -> parse every four bytes as one unsigned little-endian integer
    -> arrange [height,width,local_words] in COL_MAJOR transfer order
    -> SDK MEMCPY_32BIT upload
    -> identical u32 scalar values in CSL program[]
```

The emitted rank binaries preserve canonical LE bytes plus `UNUSED_POISON`
padding. `line-image.json` records both the representation and every exact
word expected from validation and final readback.

## Exact status and trace contracts

`status` has 16 words:

1. completion (`1` success, `2` invalid, `3` validated);
2. rank;
3. error bits;
4. terminal stage index;
5. completed sends;
6. completed receives;
7. completed all-PE barriers;
8. receive-pending flag;
9. trace-event count;
10. ABI magic;
11--14. four program-tag words;
15. terminal phase (`3` after a run);
16. reserved zero.

Each trace event is `(kind, rank, stage_index, operation_token)`. Event slots
are derived from descriptor action counts rather than appended in task
completion order. Consequently asynchronous scheduling cannot reorder the
final trace image: every stage has `STAGE_ENTER`, all logical send events,
`SEND_STREAM_DONE`, all logical receive events, `RECEIVE_STREAM_DONE`,
`BARRIER_ENTER`, and `BARRIER_DONE`; `FINAL` follows the last stage.

## Unresolved compiler/runtime questions

The following must be answered by a fresh, content-addressed SDK 2.10 compile
audit before launch is implemented:

- whether all dynamic `i16` casts and conditional expressions used by this
  interpreter are accepted exactly as written;
- whether the compiler accepts resetting both horizontal fabric DSD lengths
  before choosing one through runtime direction dispatch;
- whether this particular callback calls ordinary helper functions and starts
  another stage without an additional task handoff;
- whether a `3 x 1` rectangle is fully supported by the vendored two-
  dimensional all-reduce for consecutive calls;
- whether estimated code/data/resource use fits, including 64 program words,
  8 arena words, 16 status words, 128 trace words, validation scratch, four
  fabric DSDs, and the all-reduce module; and
- whether all queue/color routes are accepted at both endpoint and middle
  tiles with the emitted compiler flags.

Source-contract tests intentionally check ABI constants, exports, resource
separation, all-reduce gating, poison rules, deterministic emitted images,
and the disabled launcher. They do **not** assert compiler acceptance.
