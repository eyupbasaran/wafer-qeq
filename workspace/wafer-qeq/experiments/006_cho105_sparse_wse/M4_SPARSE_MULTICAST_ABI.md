# M4 Gate F0 V2 device and runner ABI

## Status and authority

This document defines the host/device ABI for the additive M4 Gate F0
comparison. The only device candidates covered here are:

- `layout_m4_sparse_multicast_v2.csl`
- `pe_m4_sparse_multicast_v2.csl`

The unversioned V1 layout and PE files are rejected engineering records. They
must never be compiled, measured, transferred into a campaign bundle, or cited
as M4 evidence.

V2 has not yet been compiled under the Cerebras SDK and no M4 Fabric Simulator
timing exists. `run_m4_sparse_multicast.py` now implements the V2 host oracle,
isolated qualification and retained child modes, capture schemas, aggregation,
and byte-exact result verification. `commands_m4_sparse_multicast.sh` now
implements the fail-closed campaign orchestration specified below. Nothing in
this document, the source-only runner, or the unexecuted wrapper upgrades V2
from a compile candidate to accepted evidence.

The scientific workload is frozen to:

```text
dataset                    lammps-reaxff-cho105-exact-v1
source timestep            0
program rectangle          15 x 7
owner mapping              rank = y*15+x
N                          105
MAX_DEGREE                 66
words per owner            2, ordered as S then T
horizontal stages          14
vertical stages            6
reduce color               8
```

The canonical sparse schedule fingerprint is:

```text
8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3
```

## Arms

Both arms execute the same schedule-driven PE state machine from one compiled
image. They differ only in uploaded schedule tensors, the schedule tag, and
the selected entrypoint.

| Arm | Code | Tag | Entrypoint | Schedule |
|---|---:|---:|---|---|
| P, packed exact | 0 | `0x50455831` (`PEX1`) | `exchange_spmv_packed_exact()` | Full row bounds and all 15 owner bits in every geometrically valid vertical block |
| S, packed sparse | 1 | `0x50535031` (`PSP1`) | `exchange_spmv_packed_sparse()` | Canonical graph-selective row bounds and vertical masks |

P is a new packed-exact same-image control. It is not the accepted M3 exact
implementation: M3 sends its vertical S and T blocks separately, whereas P
packs them into one dynamic `2*k` move. The historical M3 result is context and
a possible requalification anchor, never the causal P denominator.

## Compiled resources

The V2 layout fixes the following resources:

| Resource | Assignment |
|---|---|
| Directional colors | 0 through 7, with the accepted M3 alternating nearest-neighbor topology |
| Synchronization allreduce color | 8 |
| Exchange local tasks | send 14, receive 15, stage 16 |
| Allreduce local tasks | 17 through 20 |
| Memcpy-reserved local tasks | 21 through 23; M4 does not allocate them |
| Synchronization queue | 2 |
| Directional input/output queues | 3 through 6 |
| Send DSRs | destination 2, source 2 |
| Receive DSRs | destination 3, source 3 |
| Send UT | 2 |

The compile must fail unless `width=15`, `height=7`, `N=105`,
`MAX_DEGREE=66`, and `REDUCE_COLOR_ID=8`.

## Exported symbols

All symbols are exported on every PE. The host tensors use
`[height,width,local_length]` and Cerebras `COL_MAJOR` memcpy packing.

### Host-to-device inputs

| Symbol | Per-PE type/length | Distributed host shape | Meaning |
|---|---:|---:|---|
| `diag` | `f32[1]` | `(7,15,1)` | Local Hessian diagonal |
| `row_length` | `u32[1]` | `(7,15,1)` | Active ELL entries |
| `columns` | `u32[66]` | `(7,15,66)` | Sorted global owner rank for each ELL slot |
| `values` | `f32[66]` | `(7,15,66)` | Local off-diagonal coefficients |
| `local_pair` | `f32[2]` | `(7,15,2)` | Exact frame-zero Jacobi direction `(p_s,p_t)` |
| `schedule_tag` | `u32[1]` | `(7,15,1)` | `PEX1` or `PSP1`, matching the selected arm |
| `sparse_x_min_row` | `u32[15]` | `(7,15,15)` | Inclusive minimum horizontal destination column for each owner column in this physical row |
| `sparse_x_max_row` | `u32[15]` | `(7,15,15)` | Inclusive maximum horizontal destination column for each owner column in this physical row |
| `sparse_send_south_masks` | `u32[6]` | `(7,15,6)` | Owner-column masks sent south at each vertical stage |
| `sparse_recv_from_north_masks` | `u32[6]` | `(7,15,6)` | Matching masks received from the north |
| `sparse_send_north_masks` | `u32[6]` | `(7,15,6)` | Owner-column masks sent north at each vertical stage |
| `sparse_recv_from_south_masks` | `u32[6]` | `(7,15,6)` | Matching masks received from the south |

For S, the 105-element `x_min` and `x_max` schedule arrays are reshaped as
`[source_row,owner_column]` and replicated across all 15 physical columns of
that row. Thus every PE in one physical row stores identical horizontal-bound
arrays.

For P, every `x_min` entry is zero, every `x_max` entry is 14, and every
geometrically valid vertical transfer uses mask `0x00007fff`. Geometrically
invalid entries are zero.

Only bits 0 through 14 of a vertical mask are legal. Bit `b` identifies owner
`owner_row*15+b`, where `owner_row` is derived from the current PE coordinate,
direction, and stage. Adjacent sender and receiver masks must be identical.
This cross-PE equality is a host gate; one PE cannot validate its neighbor's
memory locally.

### Device-to-host outputs

| Symbol | Per-PE type/length | Distributed host shape | Meaning |
|---|---:|---:|---|
| `exchange_vector` | `f32[210]` | `(7,15,210)` | Planar `[S owners,T owners]` values materialized by the selected route |
| `ap_local` | `f32[2]` | `(7,15,2)` | Ordered-f32 local dual SpMV result |
| `precheck_status` | `u32[8]` | `(7,15,8)` | Result of `reset_and_validate` |
| `status` | `u32[8]` | `(7,15,8)` | Final run status |
| `path_audit` | `u32[16]` | `(7,15,16)` | Exact local path counters and path-error counters |
| `exchange_time_words` | `u16[6]` | `(7,15,6)` | 48-bit start and exchange-end timestamps |
| `time_words` | `u16[6]` | `(7,15,6)` | 48-bit start and exchange-plus-SpMV end timestamps |
| `time_ref` | `u16[3]` | `(7,15,3)` | Synchronization reference timestamp |

`exchange_vector[j]` stores owner `j`'s S value and
`exchange_vector[105+j]` stores its T value. P must materialize all 210 slots
on every PE. S must materialize exactly the schedule-membership slots,
including transit-only memberships; all predicted absent slots must remain raw
`+0.0`.

## Exported functions

```text
reset_and_validate(i16 selected_arm)
enable_timer()
sync()
reference_timestamps()
exchange_spmv_packed_exact()
exchange_spmv_packed_sparse()
```

`reset_and_validate` is an untimed, blocking reset and local-input precheck. It
sets the requested arm, zeros run outputs and scratch, restores only the local
owner pair in `exchange_vector`, validates local inputs, writes
`precheck_status`, and unblocks the command stream.

The run entrypoints reset run outputs again and repeat local validation. The
device does not latch proof that the host inspected a successful precheck;
therefore the runner must D2H and validate `precheck_status` before launching a
run.

`enable_timer` enables the TSC and sets `timing_enabled` true. On its valid
idle path, `reset_and_validate` resets `timing_enabled` to false before
resetting outputs and validating inputs. Timer-free qualification still uses a
fresh simulator process, never resolves a timer symbol, and never launches a
timer entrypoint. Retained invocations also use fresh processes.

`sync` performs the one-lane SDK allreduce used for clock synchronization.
`reference_timestamps` copies the resulting per-PE reference words. The runner
must call it only after the blocking `sync` launch completes and after
`enable_timer`; the PE rejects a non-idle or timer-disabled call with
`ERROR_TASK_PATH`.

## Exchange and packing semantics

Every run starts from a zeroed planar vector with the local pair installed at
the local owner slots. It then executes:

1. Fourteen horizontal pair-propagation stages.
2. Six vertical packed-block stages.
3. One common ordered-f32 local SpMV.

Horizontal transfers use a two-element strided memory DSD and `mov32`, so S and
T bits are forwarded without floating-point arithmetic. Sender predicates use
strict edge tests against inclusive bounds; the paired receiver predicates use
the corresponding inclusive endpoint tests.

For a nonzero vertical mask with popcount `k`, owner bits are scanned from low
to high and packed as:

```text
packed_send[0:k]   = raw S(owner_ids)
packed_send[k:2*k] = raw T(owner_ids)
```

Both memory and fabric DSD lengths are explicitly set to `2*k`. The receiver
uses the identical ordered mask to unpack raw bits into the planar owner slots.
A zero mask skips the operation. A zero-length move, mask bit above 14, count
above 15, pending-receive collision, or unexpected task transition is a
fail-closed path error.

The common SpMV visits ELL slots in ascending slot order:

```text
Ap_s = diag*p_s(self) + sum_slot values[slot]*p_s(columns[slot])
Ap_t = diag*p_t(self) + sum_slot values[slot]*p_t(columns[slot])
```

P/S agreement is not an independent correctness oracle. Both arms must also
match `m1_reference.one_update_ordered_f32(prepared).ap` bit for bit.

## Status ABI

Completion codes are:

| Code | Meaning |
|---:|---|
| 0 | Not yet completed or zeroed |
| 1 | Successful precheck/run |
| 2 | Invalid precheck/run |

`precheck_status` and `status` share this layout:

| Index | Meaning |
|---:|---|
| 0 | Completion code |
| 1 | Row-major PE rank |
| 2 | Arm code, P=0 or S=1 |
| 3 | Phase: precheck=1, final run=5 |
| 4 | Uploaded local `row_length` |
| 5 | Horizontal stages: successful precheck/final run=14 |
| 6 | Vertical stages: successful precheck/final run=6 |
| 7 | Error bit mask |

A successful precheck is exactly:

```text
[1, rank, arm, 1, row_length, 14, 6, 0]
```

A successful final run is exactly:

```text
[1, rank, arm, 5, row_length, 14, 6, 0]
```

An early or path failure reports completion 2 and phase 5 in `status`.
Indices 5 and 6 then contain the number of stages recorded in
`path_audit[1:3]`, which can be less than 14 and 6.

Error bits are:

| Bit value | Name | Meaning |
|---:|---|---|
| 1 | `ERROR_BAD_INPUT` | Invalid arm, nonpositive/nonfinite diagonal, nonfinite local pair, invalid row length, or invalid active ELL column/value |
| 2 | `ERROR_BAD_TAG` | Uploaded tag does not match the selected valid arm |
| 4 | `ERROR_BAD_MASK` | Invalid horizontal-bound/mask input or a runtime invalid-mask counter |
| 8 | `ERROR_NOT_IDLE` | Entrypoint called while the PE state machine was not idle |
| 16 | `ERROR_ZERO_LENGTH` | A vertical operation reached the zero-length path |
| 32 | `ERROR_OVERFLOW` | Packed owner count exceeded width |
| 64 | `ERROR_TASK_PATH` | Unexpected task/callback path or pending-receive collision |

Status and error fields must be validated before payload, science, or timing is
interpreted.

## Per-PE path audit ABI

| Index | Meaning |
|---:|---|
| 0 | Arm code |
| 1 | Completed horizontal stages |
| 2 | Completed vertical stages |
| 3 | Horizontal pair sends |
| 4 | Horizontal pair receives |
| 5 | Nonempty vertical send batches |
| 6 | Nonempty vertical receive batches |
| 7 | Owners contained in vertical send batches |
| 8 | Owners contained in vertical receive batches |
| 9 | Total payload words sent, horizontal plus vertical |
| 10 | Total payload words received, horizontal plus vertical |
| 11 | Zero-length attempts |
| 12 | Invalid masks observed by a batch operation |
| 13 | Packed-buffer overflow attempts |
| 14 | Unexpected task paths or pending-receive collisions |
| 15 | Completed local SpMV rows |

For every successful PE, indices 1, 2, and 15 must be 14, 6, and 1, while
indices 11 through 14 must all be zero. Every per-PE counter must match
`m4_device_contract.expected_path_audit`; checking only global sums is
insufficient.

The frozen global sums are:

| Arm | H sends/receives | V batches sent/received | V owners sent/received | Payload words sent/received | Physical sends |
|---|---:|---:|---:|---:|---:|
| P | 1,470 / 1,470 | 630 / 630 | 9,450 / 9,450 | 21,840 / 21,840 | 2,100 |
| S | 1,466 / 1,466 | 551 / 551 | 4,822 / 4,822 | 12,576 / 12,576 | 2,017 |

The expected path-audit tensor hashes are:

```text
P  0070abd72e7b18b8eb5c1cea47b28fbef51be8dd82d92530b62c01cbc96c5afd
S  b7551f8363ed5c22bc652856a539c1cce5ae6b841487bda93a251c829690aab2
```

The expected `ap_local` tensor hash is:

```text
f37839228fe44dc2a8f11c92a84ee8c837b37e2f0d27c58e82d9b1a223e84b35
```

## Timing ABI

When timing is enabled:

- `exchange_time_words[0:3]` is the start immediately before the first row
  stage;
- `exchange_time_words[3:6]` is captured after the final vertical exchange
  and before SpMV;
- `time_words[0:3]` is the same start;
- `time_words[3:6]` is captured after the common SpMV.

Each three-word value is a little-endian 48-bit TSC value. The runner must use
the accepted M3 reference correction and report the cross-PE envelope from the
earliest corrected start to the latest corrected end.

The primary endpoint is the corrected `exchange_time_words` envelope. The
secondary endpoint is the corrected `time_words` envelope. H2D/D2H, simulator
startup, host validation, reset/precheck, synchronization, timestamp-reference
copy, and compilation are outside both regions.

In timer-free qualification, the PE run-reset path leaves `time_words` and
`exchange_time_words` all-zero, but the runner intentionally does not resolve
or copy timer symbols. The qualification capture schema contains no timer
arrays or cycle values. Simulator process-level cycles and host wall-clock time
are diagnostics, not endpoints.

## Required runner protocol

### Host preparation

For each arm, the runner must:

1. Load and checksum-verify the fixed CHO105 dataset.
2. Build and validate the canonical sparse schedule.
3. Build arm inputs through
   `m4_device_contract.build_device_inputs(prepared,schedule,arm)`.
4. Call `validate_device_inputs` before any H2D.
5. Verify compiled parameters, exported symbols, source hashes, compiled-tree
   hash, schedule fingerprint, SDK identity, and runtime options.
6. Upload every input tensor in the same order for P and S.

The arm name, arm code, schedule tag, uploaded schedule tensors, and launched
entrypoint must agree. Any disagreement is a failed invocation.

### Timer-free qualification

Qualification occurs before the retained pre-run manifest is frozen:

1. Run host schedule, device-contract, and static CSL source tests.
2. Compile one V2 image and audit its parameters, resources, exports, routes,
   and complete tree.
3. Launch a fresh P simulator process.
4. H2D P inputs; call `reset_and_validate(0)`; D2H and require the exact P
   `precheck_status`.
5. D2H all six uploaded schedule tensors; require raw-bit equality with the
   host inputs and require both sender/receiver mask pairs to agree across
   every adjacent row.
6. Without resolving timer symbols or calling any timer entrypoint, launch
   `exchange_spmv_packed_exact()` exactly once.
7. D2H and validate status, full per-PE path audit, all 22,050 vector slots,
   ELL coverage, `ap_local`, and finiteness. The qualification capture must
   contain no timer arrays or cycle values.
8. Stop the process.
9. Repeat steps 3 through 8 in a fresh S process with arm code 1, tag `PSP1`,
   and `exchange_spmv_packed_sparse()`.
10. Require P/S bitwise `ap_local` equality in addition to each arm's
   independent oracle result.

Any qualification failure suppresses all timing. A corrected source,
schedule, runner, validator, compile option, or binary requires a new
qualification directory and, when applicable, an append-only preregistration
amendment.

### Retained execution

After all qualification gates pass, freeze `PRE_RUN_ARTIFACTS.sha256` and use
four new, initially empty invocation directories and four fresh simulator
processes in this exact order:

```text
pair A: P, then S
pair B: S, then P
```

Each retained process must execute exactly:

1. Load/run the one common compiled image.
2. H2D the assigned arm's complete inputs.
3. Call `reset_and_validate(arm_code)`.
4. D2H and validate `precheck_status` before continuing.
5. D2H all six schedule tensors and require exact raw-bit equality plus
   adjacent sender/receiver mask pairing before arming.
6. Call `enable_timer()`.
7. Call blocking `sync()`.
8. Call `reference_timestamps()`.
9. Launch exactly one assigned arm entrypoint.
10. D2H status and path metadata and validate them before reading science or
   timing.
11. D2H and validate `exchange_vector`, `ap_local`, timestamp words, and
    reference words.
12. Stop the process and seal its capture and logs.

Instruction tracing is suppressed. No process is warmed or reused. A
scientifically valid slow invocation is retained; there is no outlier removal.
An infrastructure failure before valid device status is rerun only in a new
directory and remains listed in the run ledger.

For pair A and pair B respectively:

```text
D_A = exchange_cycles(S at position 2) - exchange_cycles(P at position 1)
D_B = exchange_cycles(S at position 3) - exchange_cycles(P at position 4)
```

The preregistered primary endpoint is `median(D_A,D_B)`. Support for the
directional hypothesis requires both differences and their median to be
strictly negative. Full-PCG integration additionally requires the median S
exchange-plus-SpMV cycles to be no greater than P.

## Fail-closed scientific acceptance

An arm is capture-ready only if:

1. Every PE has the exact successful precheck and final status.
2. Before the arm entrypoint, every read-back schedule tensor is raw-bit equal
   to its uploaded host tensor and adjacent sender/receiver masks are paired.
3. Every per-PE path counter equals the device-contract oracle.
4. Every P vector slot matches the fully replicated owner-pair oracle as raw
   `uint32`.
5. Every S predicted-present slot matches its owner pair as raw `uint32`.
6. Every S predicted-absent slot is raw `+0.0`.
7. Every diagonal and ELL-required owner value is present.
8. Every exchanged input/output is finite.
9. `ap_local` matches the independent ordered-f32 oracle bit for bit.
10. P and S `ap_local` tensors are bitwise identical.
11. Timestamp intervals are positive, ordered, within the invocation, and
    reference-correctable for every PE.
12. Input, schedule, source, compile, runtime, and SDK provenance matches
    across all qualified and retained invocations.

Status/path fields are always validated before payload. Payload is validated
before SpMV output, and SpMV output before timing.

## Immutable evidence requirements

Immediately after timer-free qualification and before the first retained
timing, the fail-closed pre-run manifest must hash at least:

- this ABI, the frozen preregistration, design, and implementation ledger;
- V2 layout and PE sources;
- the current V2 runner and the eventual campaign command wrapper;
- `m4_sparse_schedule.py`, `m4_device_contract.py`, `preprocess.py`,
  `m1_reference.py`, and the reused M3 host helpers;
- all M4 host, device-contract, CSL-source, runner, and corruption tests;
- the host schedule record and device-contract record;
- every canonical schedule array and every P/S H2D tensor;
- the vendored allreduce sources and notices;
- the pinned SDK artifact or immutable SDK identity;
- compiler command, complete compiler output, `out.json`, routes, and the
  complete compiled-tree digest;
- qualification captures, decoded records, simulator logs/configuration, and
  runtime-option record.

Every retained invocation directory must contain or immutably reference the
same pre-run manifest, preregistration, schedule record, device-contract
record, compiled-tree root, and SDK identity. Child records must include the
fresh process/invocation ID, arm/order position, input hashes, status/audit
hashes, scientific hashes, corrected timestamps, runtime-artifact hashes, and
claim boundary.

After aggregation, write `ARTIFACTS.sha256` over every other regular file in
the result tree and immediately verify it strictly. Never overwrite a compile,
qualification, invocation, capture, aggregate, or manifest path.

The currently inspected candidate identities are:

```text
layout V2           a825887cf87d51b223c9d55121822b899eeebfe4921d173c12e5e0996307e701
PE V2               5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012
V2 runner           19b68ba1177f70d1b094ad1feaa325b3e462149520ef4e74923449bf5a4ab8f7
schedule generator  7ac2b769b1ca13fe082581cf2585a7858035841071ad57bff4e9202def2c7a57
device contract     815f8872c1c3d26fe43e35ff665e4d861c30c8f03967e4439a87d3d5ff708d40
runner test         58fa07f2015f9613c7a0d3a886377ea7c629194ab543db1ae47a61db88db3192
CSL source test     916c7f727562cf64e675b4c7f655b970c55213cfbf82a9050954115c884dd512
campaign wrapper    d7a569e6f1bf9af79734085a6067f5c23b9ee4fc78b9a8e57fd1041aa1d52a16
wrapper test        b4c9dbf6681391737ae44bcd834fb4ca503de850236e7f878d32d6c5e9add569
```

These identify the current candidate only. The pre-run manifest must recompute
them after the runner, wrapper, tests, and ABI are final; this list is not a
substitute for the manifest. This ABI cannot embed its own stable digest; its
finalized digest must be recorded externally in that manifest.

## Current implementation gaps and cross-check notes

As of this ABI revision:

1. V2 has not been compiled, so compiler acceptance, dynamic DSD length
   behavior, resource fit, exports, and routes remain unverified.
2. V2 has not run in Fabric Simulator, so deadlock freedom, timer behavior,
   device correctness, and cycle endpoints remain unverified.

The implemented runner and wrapper close the earlier host-enforcement and
orchestration gaps. Building the device inputs invokes
`validate_device_inputs`, including cross-PE mask pairing. After H2D, both
qualification and retained paths D2H and validate the exact `precheck_status`,
then read back all six schedule tensors bitwise and recheck adjacent mask
pairing before launching an arm. The hardened PE resets `timing_enabled` false
on every valid idle reset and rejects invalid timestamp reference calls.
Fresh-process execution in the frozen P,S,S,P order is enforced by the wrapper.

The host schedule record's current `next_gate` text calls the control an
   "accepted exact allgather control." V2 actually implements the new packed
   exact P arm. The schedule topology facts remain valid, but that descriptive
   field must not be used to equate P with accepted M3.

No other mismatch was found between the V2 layout/PE symbol definitions,
`m4_device_contract.py`, the V2 runner, and their current source-contract
tests. Passing static tests still does not establish compilation or runtime
correctness.

## Claim boundary

Gate F0 can establish raw-bit correctness, ordered-f32 SpMV parity, exact
source-derived path counters, and a controlled Fabric Simulator cycle
comparison between P and S at one fixed CHO105 frame and mapping. It cannot by
itself establish physical WSE-3 performance, scaling, energy, full-PCG or
end-to-end MD acceleration, or chemistry-general speedup.
