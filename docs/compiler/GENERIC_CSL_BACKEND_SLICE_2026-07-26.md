# Generic CSL backend conformance slice

Date: 2026-07-26

Status: host-side line and branch lowering exists. Experiment016 additionally
contains a line-only descriptor-driven CSL source candidate, frozen
causal-line authority, exact image/source-package emitter, and disabled run
plan. A hardened development compile wrapper v2 now exists, but it has not
invoked `cslc`. The source has not been accepted by `cslc`; no trusted
compiler-origin receipt, Fabric Simulator execution, or physical WSE-3
evidence is claimed.

## Audit result

The existing backend foundation has three useful layers:

1. `device_ir.py` defines immutable, content-addressed device-profile,
   compiled-image, storage, terminal-slot, lane, and operation records.
2. `device_verify.py` independently replays v1-to-v2 structure, storage
   bounds, exact lane deposition, resource capacities, and strict
   epoch-separated forwarding. It correctly fails closed on serialized
   compiler claims because no trusted artifact-root auditor exists.
3. Experiment 006 contains an independently exercised, hand-written SDK 2.10
   CHO105 CSL implementation and wrapper. Its schedule readback, status/path
   audit, bitwise outputs, and retained Fabric Simulator cycles make it a
   useful golden control.

Experiments 008 and 009 stop on the host side. Experiment 008 imports the
legacy CHO105 semantics into canonical schedule IR and reproduces its eleven
legacy arrays. Experiment 009 proves abstract fixed-tree epoch results. Neither
experiment lowers arbitrary current schedules into CSL.

Experiment016 is the deliberately bounded next layer. Its one `layout.csl`
and `pe.csl` interpret uploaded descriptors for the frozen three-PE poison
line. An independent semantic oracle, poison-disjoint fixture validation, and
pinned full SHA-256 prevent a structurally valid caller-mutated program and
contract from impersonating that experiment. The prior source-candidate
no-launch slice passed 40 focused tests and Ruff. The independent compile-
wrapper-v2 hardening slice passes 18 tests with one expected Windows
symlink-capability skip and Ruff. These establish source-contract and bounded
compile-attempt readiness only, not compiler acceptance or device behavior.

## Development compile wrapper / receipt v3

Experiment016 now contains `compile_development.py` and a checked-in
development receipt contract. Before either compiler invocation, the wrapper
rechecks the frozen construction-source closure, vendored inputs, exact
source-package inventory and hashes, manifest, compile request, line-image
identity, and device-program identity. It resolves the compile-launcher `cslc`
and caller-supplied dedicated version-probe launcher to distinct regular
executables and verifies stable path/device/inode/size/mtime/SHA-256 snapshots
for both before the probe, after the probe, and after compilation.

The wrapper executes logical host argv `cslc-version-probe --version`; that
dedicated helper must enter the pinned SIF and exec the in-SIF driver at
`/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver`
with sole argument `--version`. It requires exact stdout
`CSL version 2.10 (Cerebras SDK)` plus LF and empty stderr. The host
`cslc --version` wrapper is invalid. The frozen WSE-3 line compile argv is then
executed without a shell. Defaults bound each captured stream to 4 MiB, the
compiled tree to 100,000 total directory/file entries and 2 GiB, and the
compile deadline to 60 seconds. Tree limits are charged before processing an
entry; an oversized file is rejected from `lstat` before hashing, and every
hashed file must retain stable identity, size, and mtime. Symlinks, reparse
points, nonregular entries, path escapes, source/package mutation, compiler
replacement, output overflow, timeout, and unsafe or empty output trees fail
closed.

The resulting canonical receipt records exact argv/cwd/timing/status,
bounded Base64 streams and hashes, process-group cleanup facts, separate
compile-launcher and version-probe custody snapshots, exact internal probe
target metadata, source/package closure, and a complete bounded output-tree
inventory. It always remains
`development-only-compiler-untrusted`, with compiler trust, independent audit,
execution eligibility, simulator authorization, and WSE authorization all
false. Even a zero-exit, hashable tree does not authenticate compiler facts or
authorize `run_line.launch_line`.

This wrapper is not an OS sandbox. On POSIX it uses a new session and bounded
process-group cleanup, but qualifying use still requires Ubuntu/POSIX under
external containment. On Windows it does not use a Job Object; an uncontained
infinite descendant can survive the leader and retain daemon reader threads
and pipes after wrapper return. The deadline and output-memory bounds are
observed, but descendant thread/pipe lifetime is not bounded there. Endpoint
environment redaction is privacy hardening, not network containment.

No real `cslc`, Fabric Simulator, or WSE invocation has been made through this
wrapper. A separately trusted compile-tree/fact auditor remains mandatory.

## Implemented interface

New module:

```text
src/waferqeq_compiler/device_lower.py
```

The entry point is:

```python
lower_schedule_structure(
    logical_schedule,
    *,
    abstract_profile,
    device_profile,
    image_contract,
    plan,
    provenance_digests,
) -> DeviceSchedule
```

`plan` is a `UniformDeviceLoweringPlan`. It explicitly supplies:

- one selected `RouteBinding` for every direction used by the fixture;
- send, receive, and stage task IDs;
- send/receive DSR IDs and the send microthread ID;
- address space, scalar type, alignment, and an opaque descriptor-record
  size; and
- algorithm, envelope, active-set, and descriptor-layout identities.

The function first verifies the complete logical schedule against its bound
abstract profile. It then deterministically materializes:

- compact resident, terminal, and transit storage for exactly the tree nodes
  that hold each value;
- one terminal-slot map for every exact logical demand, including a source
  terminal backed by resident storage;
- one ordered pack lane per value in each canonical v1 batch;
- one transfer operation per v1 batch, with no fragmentation;
- explicit route, queue, task, DSR, microthread, receive-token, and completion
  ledgers; and
- content-bound workload, schedule, profile, image, envelope, active-set, and
  provenance digests.

The first scaffold deliberately allocates one pack buffer, receive buffer, and
opaque descriptor record per operation. This is safe for the tiny conformance
fixtures but is not a production memory-compaction strategy.

## Current conformance fixtures

`tests/test_device_lower.py` exercises:

1. a two-hop line carrying a two-word value, with transit deposition in epoch
   zero and terminal deposition in epoch one; and
2. a branch that sends the same two-word value east and south in one abstract
   step through independent directional route bindings.

Both lowerings are deterministic and independently pass
`verify_device_schedule(..., allow_synthetic_test_fixture=True)`. Tests also
reject a missing used-direction route and an image rebound to a different
profile.

These tests are structural only. Their image contracts are explicitly tagged
`synthetic-test-fixture`, verification reports are not image-bound, and
`simulator_launch_eligible` remains false.

## Red-team hardening

An adversarial audit added permanent regressions for five boundary cases:

- Compiler static-data accounting now includes alignment holes. A PE layout
  with only `56` object bytes but a `6176`-byte physical high-water mark is
  rejected against a `4000`-byte static-data receipt.
- A valid source-only demand with no transfers now uses empty operation,
  envelope, and active-set ledgers while its terminal map reuses the exact
  resident-value allocation.
- A root transmission must use the exact source-terminal resident storage
  range. An unproven second resident copy for the same value and PE is
  rejected.
- Two operations in one device step cannot reuse one pack buffer or write
  through one receive buffer on the same PE.
- Every operation descriptor must be live at that operation's profile-width
  device step, just like its lane and transfer-buffer storage.

These checks harden only synthetic structural verification. They do not
authenticate compiler memory facts, prove an executable completion state
machine, or change `image_binding_verified` or
`simulator_launch_eligible` from `false`.

## Production execution-contract hardening

The next isolated layer is now implemented in:

```text
src/waferqeq_compiler/device_execution.py
tests/test_device_execution_contract.py
```

It is a separately content-addressed host-static contract. It does not alter
the frozen logical schedule, and it does not elevate the synthetic image
fixtures into compiler or simulator evidence. The contract adds four facts
that the uniform structural lowering could not express:

1. Every logical rank is mapped to its canonical logical coordinate and one
   unique absolute fabric coordinate inside an explicit compile rectangle.
   Each used operation edge is independently checked for physical adjacency
   and compass direction under that mapping.
2. Every used directed edge has one endpoint-scoped route record, including
   color, sender queue, receiver queue, route-template identities, and owner.
   Every used color, queue, task, DSR, and microthread also has a PE-scoped
   ownership claim. Import-owned resources must name a digested image import,
   are never schedule-allocatable, and cannot alias a backend claim on the
   same PE/resource key.
3. The former opaque descriptor size is refined by an exact v1 binary layout:
   named semantic fields, byte offsets, unsigned little-endian encodings,
   record size, alignment, and storage scalar type. Each operation receives a
   deterministic zero-padded record, table symbol, table index, and record
   SHA-256. Verification reconstructs every value from operation and storage
   facts, checks capacity and alignment, then re-encodes the bytes.
4. Operations are grouped into exact `(epoch, slot)` aggregate barrier stages.
   Each stage binds its senders, receivers, receiver stage-task IDs, and exact
   operation membership. A fail-closed replay machine rejects foreign,
   duplicate, skipped, or premature send/receive completions and forbids stage
   release until both completion sets are complete. Empty schedules have a
   separate explicit terminal transition.

The strict canonical JSON codec rejects duplicate, unknown, reordered, or
noncanonical representations of this contract. Focused tests mutate rank
placement, endpoint routes, resource allocation authority, descriptor values,
record digests, symbols, stage membership, and barrier event order. Descriptor
width overflow also fails closed before byte generation.

The execution verification report always sets
`compiler_binding_verified=false` and `simulator_launch_eligible=false`.
Route-template strings and table-symbol names are hash-bound declarations, not
compiler-authenticated facts.

## Why the CHO105 kernel remains external

The following files are unchanged and remain the golden control:

```text
experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl
experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl
experiments/006_cho105_sparse_wse/run_m4_sparse_multicast.py
experiments/006_cho105_sparse_wse/m4_device_contract.py
```

The wrapper already hashes the layout, PE source, complete compiled tree,
compile parameters, uploaded schedule tensors, outputs, status/path audit, and
runtime artifacts. Future compiler-generated executions must be compared
against this control, not relabel it as generated evidence.

The hand-written layout assigns colors by coordinate parity. The current
device profile has only global direction/color/queue route records, so it
cannot prove those PE-specific assignments. Consequently the new uniform
lowering must not be applied to CHO105 as a production legality claim.

## Remaining production blockers

The host-static contract closes the schema and independent-replay portions of
rank mapping, PE-scoped ownership, concrete descriptor encoding, and aggregate
barriers. The following still remain mandatory before the backend can be
called generic CSL or simulator-launch eligible:

1. **Line qualification and engine extension:** independently compile and
   audit the existing line candidate on Ubuntu/POSIX under external
   containment, using wrapper v2 for the bounded development attempt and a
   separate trusted auditor for authority. Then extend the same layout, PE
   engine, and receipt path to branch and congested schedules without
   per-fixture algorithms. Source emission and a development receipt are not
   compiler acceptance.
2. **Compiler fact importer:** parse rank placement, actual RAMP/compass
   routes, imported memcpy/all-reduce reservations, and exported symbols from
   real SDK output. Host-declared route-template and ownership strings are not
   substitutes for these facts.
3. **Symbol/image binding:** bind every storage ID and descriptor table to the
   compiler-reported PE image, address, size, scalar type, and capacity.
4. **Trusted artifact audit:** read the actual compile tree, reject
   symlinks/omissions, recompute all digests, parse compiler facts, and return
   an opaque audit result that serialized JSON cannot forge.
5. **Runtime completion audit:** bind aggregate barrier events, status
   transitions, outputs, and failures to simulator readback. Host replay alone
   does not prove that generated CSL implemented the state machine.
6. **Compact allocation:** color buffer lifetimes and descriptor-table slots
   rather than allocating permanent per-operation objects.

## Executable next file and test plan

### Contract hardening

Extend only device-backend modules:

```text
src/waferqeq_compiler/device_ir.py
src/waferqeq_compiler/device_codec.py
src/waferqeq_compiler/device_verify.py
src/waferqeq_compiler/device_lower.py
tests/test_device_ir_v2.py
tests/test_device_lower.py
```

Add explicit rank-coordinate, PE-route, imported-resource, descriptor,
barrier, and compiler-symbol records. Mutation tests must independently reject
one altered field in each record family.

### Existing line source candidate

The implemented isolated experiment is:

```text
experiments/016_generic_csl_backend/
  abi.py
  compile_development.py
  DEVELOPMENT_COMPILE_RECEIPT.md
  lowering.py
  verify.py
  replay.py
  emit_line_image.py
  run_line.py
  README.md
  layout.csl
  pe.csl

tests/
  test_experiment016_compile_development.py
  test_experiment016_device_program.py
  test_experiment016_csl_source.py
```

The next implementation is not another emitter or another development
wrapper. It is a trusted SDK 2.10 compile-tree auditor and compiler-fact/symbol
importer for this exact source candidate. Run wrapper v2 only on Ubuntu/POSIX
under external containment. `run_line.launch_line` must remain disabled until
the separate audit authority exists. Only after exact untimed line readback
passes should the same engine be extended to branch and congested fixtures.

### Gate order

1. Actual Ubuntu/POSIX SDK compilation through wrapper v2 under external
   containment, followed by a separate trusted artifact audit for the line.
2. Untimed line Fabric Simulator replay with exact output and completion
   status.
3. The same compiled engine and receipt path for the branch.
4. Packed and congested fixture, including negative pending-receive and
   descriptor mutations.
5. Differential CHO105 replay against the hand-written golden kernel.

Every real fixture must retain at least 30 percent compiler-reported local
memory, match independent host outputs and status transitions, and carry
content hashes for its logical schedule, device schedule, sources, compiled
tree, inputs, outputs, and runtime artifacts.

## Claim boundary

The slice establishes deterministic host lowering, an authority-bound CSL
source candidate for one frozen three-PE poison line, and a bounded
compiler-untrusted development-attempt wrapper. It does not establish `cslc`
acceptance, compiler-fact authenticity, image legality, simulator execution or
cycles, or physical WSE-3 performance. No compiler, simulator, or WSE run has
occurred for Experiment016.
