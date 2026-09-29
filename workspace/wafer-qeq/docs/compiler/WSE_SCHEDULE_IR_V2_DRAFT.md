# WSE device schedule IR v2 draft

Status: design contract derived from the current CSL sources. An isolated
host-side schema, canonical codec, and structural verifier slice is
implemented, but independent red-team findings keep image binding and launch
authorization disabled. No generic CSL lowering, trusted compiler-artifact
audit, or simulator qualification exists, so this supports no WSE
image-legality claim. See `IR_V2_RED_TEAM_2026-07-25.md`.

Authority: `docs/paper/ACCEPTANCE_PLAN_2026-07-25.md`.

## Purpose

IR v1 proves abstract multicast trees, packing, epoch-start causality, and a
hash-bound link/slot profile. IR v2 adds only what is required to lower one
generic terminal-deposition primitive into CSL and to reject a schedule before
compilation when its concrete device resource assignment is impossible.

IR v2 is not intended to model every legal CSL program. It is a backend
conformance contract for this primitive. A schedule is called device-legal
only after all four layers pass:

1. v1 abstract semantics and profile verification;
2. v2 lowering and device-resource verification;
3. binding to a real compiler receipt and compiled-image contract; and
4. functional replay in Fabric Simulator.

Physical WSE-3 cycles, power, and performance remain outside all four layers.

## Non-negotiable separation

IR v2 uses four content-addressed objects. The schedule cannot declare its own
limits, compiler facts, or successful execution.

### 1. Logical schedule

The existing canonical v1 workload and schedule remain unchanged. The v2
device schedule references their SHA-256 values. This preserves all existing
exact-oracle, MILP, and M4 evidence and avoids widening the frozen v1 schema.

### 2. Device program profile

The externally reviewed profile describes resources that the backend is
permitted to allocate. Candidate identity:

```text
waferqeq.wse-device-program-profile  version 2
```

Required fields are:

- profile ID, architecture ID, SDK identity, and supported mesh class;
- PE coordinate and rank mapping;
- color IDs and allowed local route templates;
- local-task IDs, owners, roles, and reserved IDs;
- input/output queue IDs, direction, role, and color-binding rules;
- destination/source DSR IDs, kinds, roles, and concurrency capacities;
- microthread IDs and permitted operations;
- maximum simultaneous pending receives;
- maximum payload and dynamic DSD length in words;
- pack, receive, transit, and terminal-slot buffer limits in bytes;
- descriptor count and descriptor-byte limits per PE;
- total local-memory limit and required safety margin;
- profile-owned physical address spaces, capacities, and alias classes;
- alignment and scalar word-size rules; and
- permitted entrypoint and state-machine templates.

The profile records design limits, not observed compiler usage.

### 3. Compiled image contract

The image contract binds a concrete backend build. Candidate identity:

```text
waferqeq.wse-compiled-image-contract  version 2
```

It contains:

- architecture, SDK container/image digest, compiler version, command, and
  normalized options;
- every CSL source and imported-module digest;
- compile-time parameter names, types, and exact values;
- exported symbol and entrypoint ledgers;
- compiled tree, route, receipt, `out.json`, and binary digests;
- compiler-reported code, static data, stack, and remaining local-memory bytes
  for every distinct PE image;
- actual colors, routes, tasks, queues, DSRs, and microthreads found in the
  compiled artifacts; and
- a complete-tree digest that detects an altered symlink target or omitted
  generated file.

Missing compiler memory or route metadata is a failed image binding, not a
zero-valued field. Source-visible array sizes are diagnostics only.

A serialized image contract cannot authenticate itself. Production image
binding additionally requires a trusted artifact-root audit that reads the
actual compiled tree, rejects symlink or omission ambiguity, recomputes every
digest, parses routes/memory/symbols/parameters, and returns a separate
non-serialized verification result. Until that auditor exists, a record whose
`receipt_kind` says `compiler` must fail closed rather than enabling launch.

### 4. Device schedule

The device schedule binds one v1 schedule to one program profile and one image
contract. Candidate identity:

```text
waferqeq.wse-device-schedule  version 2
```

Top-level fields include:

- v1 workload and schedule SHA-256;
- device-profile and compiled-image-contract SHA-256;
- backend algorithm and descriptor-layout version;
- envelope and active-set policy identities;
- canonical PE storage allocations;
- canonical terminal-slot maps;
- canonical transfer-operation records;
- explicit completion dependencies and barriers;
- per-PE runtime descriptor tables; and
- provenance digests for the lowering inputs and backend source.

## Core records

### Storage allocation

Every per-PE object has:

```text
storage_id
pe
kind
scalar_type
element_count
size_bytes
alignment_bytes
address_space
lifetime_start_step
lifetime_end_step
compiler_symbol or descriptor_offset
```

Kinds are restricted to `resident_value`, `terminal_slot`, `transit_slot`,
`pack_buffer`, `receive_buffer`, `descriptor`, `status`, and backend-owned
scratch roles approved by the profile. Two objects may share storage only when
their byte ranges do not overlap during intersecting lifetimes.

### Terminal slot

A terminal-slot record maps one demanded value at one PE to bounded local
storage:

```text
value_id
terminal_pe
local_slot
word_offset
word_count
storage_id
consumer_id
```

The production backend must use neighbor-indexed terminal slots or direct
accumulator deposition. It must not require M4's `2*N` replicated global
vector. A PE that is both terminal and transit may forward from its terminal
slot only after the causal barrier makes the delivery resident.

### Pack lane

A transfer batch is lowered into ordered pack lanes:

```text
value_id
source_storage_id
source_word_offset
batch_word_offset
word_count
destination_storage_id
destination_word_offset
destination_kind
```

The lanes must partition `[0,payload_words)` without gaps or overlap. Their
concatenated word count must equal the installed memory and fabric DSD lengths.
`destination_kind` is `terminal`, `transit`, or `terminal_and_transit`.

### Device transfer operation

Every adjacent directed-link batch has:

```text
operation_id
abstract_batch_index
epoch
slot
sender_pe
receiver_pe
direction
payload_words
pack_lanes
color_id
sender_output_queue
receiver_input_queue
send_task_id
receive_task_id
stage_task_id
send_dest_dsr_id
send_source_dsr_id
receive_dest_dsr_id
receive_source_dsr_id
send_ut_id
send_buffer_storage_id
receive_buffer_storage_id
pending_receive_token
completion_dependencies
```

The abstract batch index is the position in canonical v1 batch order. One v1
batch lowers to exactly one device operation unless an explicitly versioned
fragmentation rule is present. Fragmentation is forbidden in the first
backend.

## Verification invariants

Passing one family of checks does not imply that another family passed. The
verifier emits a named result for every invariant below and fails closed when
an input, limit, or receipt field is absent.

### Exact lowering of v1 semantics

- Every canonical v1 batch has exactly one device operation, and there are no
  extra device operations.
- Sender, receiver, epoch, slot, value IDs, and value word counts are identical
  to the referenced abstract batch.
- Pack lanes are in canonical value order and partition the device payload
  range exactly. Installed send, receive, and unpack lengths equal the sum of
  lane word counts.
- Each terminal lane names the terminal PE and local slot assigned to that
  abstract demand. Each transit lane names a PE that is an internal node of the
  corresponding verified tree.
- Completion dependencies preserve epoch-start causality. A value received in
  epoch `e` cannot be forwarded until a later epoch, even when the PE has an
  otherwise idle task or queue.

### Colors, routes, and queues

- The operation direction is an adjacent mesh edge permitted by the image
  route ledger. Sender transmit direction and receiver receive direction agree.
- Both endpoints use a compatible color and route template. A color cannot be
  silently repurposed by schedule data.
- Every named queue is initialized, has the correct direction and role, and is
  bound exactly as the program profile requires.
- Operations active in the same device step do not exceed a profile capacity
  and do not create a forbidden color, queue, or local-route conflict.

### Tasks, DSRs, microthreads, and completion

- Every task, DSR, and microthread belongs to the profile owner and is not in a
  reserved range. Its actual image role matches the schedule role.
- Per-step task and DSR use respects the declared concurrency capacity. Send
  and receive source and destination DSRs cannot be aliased unless the profile
  explicitly permits that exact alias.
- The send microthread is authorized for the operation and its completion path
  reaches the named stage barrier.
- Outstanding receive tokens never exceed the profile limit. The barrier for
  a stage releases only after every scheduled send and receive completion for
  that stage has been observed.
- Status transitions are single-writer, bounded, and cannot skip a stage or
  report completion while a receive remains pending.

### Memory, descriptors, and lifetimes

- Element counts, byte sizes, offsets, and alignments use checked arithmetic.
  No derived range may wrap or exceed its storage allocation.
- Pack and receive buffers are large enough for the maximum operation payload.
  Terminal and transit slots cover every referenced lane.
- Storage ranges with intersecting lifetimes are disjoint unless the profile
  contains an explicit, verified overlay rule.
- Descriptor counts and bytes fit both the profile limits and the compiled
  image. Runtime descriptor offsets are in range and refer to the intended
  scalar type and PE.
- Compiler-reported code, data, stack, descriptors, and safety margin fit the
  architecture memory limit for every PE image. Missing receipt data fails this
  check; it cannot be reconstructed from visible arrays alone.

### Envelope, active set, and image binding

- A runtime active set is a subset of the compile-time envelope. It may disable
  a compiled transfer but cannot introduce a value, lane, tree edge, direction,
  resource assignment, or descriptor outside that envelope.
- Envelope and active-set encodings are canonical, length checked, hash bound,
  and tagged with their policy versions. Invalid input selects a documented
  safe fallback or aborts; it never executes partially decoded state.
- Source digests, parameters, exports, compiler options, resource ledgers,
  compiled tree, and every generated artifact match the image contract.

## Verification reports and execution evidence

Static verification produces a canonical report containing all input hashes,
every invariant result, derived resource maxima, and the verifier version. It
must remain separate from an execution receipt so that passing validation is
not confused with running a program.

A Fabric Simulator execution receipt contains at least:

- profile, image-contract, workload, logical-schedule, and device-schedule
  hashes;
- SDK and simulator identity, command, process exit status, and wall-clock
  start and end times;
- host-to-device input hashes and device-to-host output hashes or readbacks;
- selected envelope and active-set identities;
- a status-path audit proving every expected completion was observed;
- reference outputs, tolerances, comparison results, and failure diagnostics;
  and
- cycle or timestamp fields only when their measurement mechanism has itself
  passed a timer-control experiment.

Simulator cycle counts are never labeled physical WSE-3 performance. A process
exit code without output comparison and completion audit is not a successful
execution receipt.

## M4-derived seed profile

The current fixed `15 x 7` M4 source supplies the first auditable resource
ledger. These are source facts to import into a seed profile, not proof of a
successful compile:

| Resource | M4 assignment |
| --- | --- |
| Directional colors | `0` through `7` |
| All-reduce color | `8` |
| Exchange tasks | send `14`, receive `15`, stage `16` |
| All-reduce tasks | `17` through `20` |
| Reserved memcpy tasks | `21` through `23` |
| Synchronization queue | `2` |
| Directional input/output queues | `3` through `6` |
| All-reduce DSR | `1` |
| Send destination/source DSR | `2` |
| Receive destination/source DSR | `3` |
| Send microthread | `2` |
| Maximum pending receives | `1` |
| Maximum vertical payload | `30` words |
| Pack buffer | `30` `u32`, or `120` bytes |
| Receive buffer | `30` `u32`, or `120` bytes |
| Exchange vector | `210` `f32` |
| Dummy vector | `210` `f32` |

The lower bound from source-visible static arrays is `2872` bytes per PE. It
omits code, stack, DSDs, imported modules, and compiler-owned state, so it is a
diagnostic only. No local compile receipt is currently present. M4 therefore
cannot yet pass image binding, and its replicated `2*N` exchange vector makes
it a compatibility fixture rather than the production compact-storage backend.

## First conformance fixtures

The first implementation must compile and run three deliberately small CSL
fixtures through the same verifier and receipt path:

1. A two-hop line with a two-word value and strict epoch separation. It checks
   terminal/transit deposition, task completion, and the no-same-epoch-forward
   rule.
2. A branch that emits in two directions. It checks endpoint color and queue
   compatibility plus independent output-resource accounting.
3. A congested mesh case with multiple terminal slots and packed values. It
   checks dynamic DSD lengths, lane offsets, pending-receive limits, and stage
   completion under contention.

Each fixture also has single-field negative mutations for a bad hash, lane
overlap, queue/color mismatch, reserved task, undersized buffer, premature
forward, excessive pending receive, and altered compiler parameter. Every
mutation must be rejected before simulator launch.

## Implementation sequence and exit gate

IR v1 remains frozen. New isolated modules should be named `device_ir.py`,
`device_codec.py`, and `device_verify.py` until the contract stabilizes.

1. Implement canonical schemas, checked arithmetic, hash binding, and the M4
   resource-ledger importer.
2. Implement generic terminal-slot lowering and descriptor generation for the
   three fixtures without fragmentation.
3. Generate compiler image contracts and Fabric Simulator receipts from actual
   tool output; do not hand-author successful receipts.

The backend-fidelity gate passes only when all positive fixtures compile and
run correctly, all negative mutations fail at the intended invariant, and
compiler-reported memory for every PE retains at least the profile safety
margin. The initial target margin is `30%`; changing it requires a versioned
profile and written rationale.

## Explicit nonclaims

This draft does not establish that M4 compiles, that the generic backend fits
WSE-3 memory, that Fabric Simulator timing predicts hardware, that the current
compiler is asymptotically superior, or that chemistry-scale QEq has run. Those
claims require the receipts and gates above.
