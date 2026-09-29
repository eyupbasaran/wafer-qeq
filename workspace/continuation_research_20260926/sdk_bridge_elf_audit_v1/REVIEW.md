# SDK bridge static-storage and admission gate

## Current correction, superseding the initial pins below

Both actual entrypoints now call `adapter.prepared(controller, path)`. The
runtime custody reviewer found that the initial implementation omitted the
controller argument; initial historical tests did not exercise those paths.
Two new autospecced mocked integration tests call the actual audit/assembler
entrypoints and verify that exact signature before stopping without network.

- Current `audit.py`: `d6ee142a51e0d424a1bedffa9b3e9309e90c4d559670e6cb0bb1131df52c8687`
- Current `admission.py`: `87df86debb11896269913665ec00a6a0355958a9023876946b673f319eafbbaf`
- Current `tests-capture-v2/result.json`: `569f8355a77def28700b4ef9a962b6f51356c342753811971a24f765d1992738`

All 15 tests pass in 2.027 test seconds, 2.2755141 bounded wall seconds. Fresh
`historical-regression-v3` also passes; its runner took 5.0305385 seconds. Old
captures and the original review text remain preserved as historical records.
No actual SDK compile or ACK was fabricated for these tests. One clearly named
`signature-test-audit-*` folder records the intentional mocked stopping failure.

## Initial implementation record (historical pins)

The local checker and admission assembler are ready for root review. No new SDK
bridge build has been inspected by this work, and no runtime is admitted.

## Files and pins

- `audit.py`: `7f69d2b3e3931a3e8d01ffc96806b981ebebfcd876cd510c6aed7861182a10e5`
- `admission.py`: `fb0279d014494ea0b85b03f9c7112afdb8bb738a3956877f18a4aa262ed0ca2d`
- Bounded 13-test result, `tests-capture-v1/result.json`:
  `564f1caa787235e2b8b7a20dfdd73a2598913e2ece279b40505b2ae14bcb0ce6`
- Final historical structural regression, `historical-regression-v2/result.json`:
  `930f6586932fdc6307fc4ae4cea98b95bb33b117d1dcefe6dac15fc7b9d04d6d`

All 13 tests passed in 1.490 test seconds; the bounded runner confirmed one
child, known termination and exit zero, 1.7368246 wall seconds. Tests cover
frozen matrix-array binding, changed ELF coefficient payload, wrong ELF object
size, missing/duplicate owners, capacities, all-owner transpose source formulas
and phase roles, wrong parameter echo, parent-versus-new source mismatch, and
actual ACK mechanics with negative receipt/hash/state/transport/source cases.
The ACK mechanics test uses an existing received dense compile, explicitly not
a manufactured SDK bridge ACK or admission.

The final historical regression authenticated the old SDK compile receipt and
its **old initializer manifest**, then replayed all 1,000 compute images and
9,000 matrix symbols: 3,108,000 logical elements and 8,976,000 initialized bytes.
Its recorded memory endpoint was 43,616 bytes. Source-only transpose checks
covered all 1,000 owners and four local copies. This is a structural regression,
not acceptance of the new wrapper/build. It took 4.264999999999418 checker
seconds, 4.4444987 bounded-runner wall seconds. The earlier successful v1
regression is preserved; subsequent code only preloaded each NPZ array once
instead of repeatedly decompressing it and pinned the new compile-v2 adapter.

## Actual compile audit

Use a fresh direct output directory below this folder. Run through the existing
bounded local runner, with the **actual** returned receipt hash:

```text
audit.py --compile-root <actual-sdk-compile-directory>
  --receipt-sha256 <actual-receipt-sha256>
  --output <this-folder/new-compile-replay-v1>
```

The checker binds exact candidate-v2 manifest `4bb015...`, all source bytes,
unchanged parent matrix initializers, current compile-v2 adapter `b241e520...`,
complete receipt, successful terminal compiler, compiled inventory, parameter
echo, recorded memory and independent all-ELF PT_LOAD reserve. No runtime
auxiliaries or runtime traces are allowed in the compile tree.

Each compute image's nine exact initialized arrays must match one unique parent
tile payload; all 1,000 tiles must appear exactly once. The expected payloads
are also independently rebound to the frozen seed0 packed matrix archive
`9e4e6f...`. Memory and initializer records join by exact ELF bytes/SHA.

## Transpose and placement scope

`ownership_layout.csl` and `protocol.csl` are compile-time source plans, not
exported initialized arrays. The checker parses the authenticated phase-tree
grammar, verifies source/destination inverse mapping, native column-vector
ownership, all source tile bindings, peer phase agreement and conflict-free
roles. It reports `direct_compiled_transpose_initializer_proof=false`.

Unique matrix payloads attribute logical owners. Physical-address coordinate
decoding remains descriptive; `runtime_placement_verified=false` and
`authoritative_paddr_coordinate_encoding_verified=false`. Actual all-owner
input, transpose history, lifecycle and numerical checks remain mandatory.
Static fit does not establish stack safety, liveness or full-solver fit.

## Admission after actual ACK

Only after full audit and an actual received/cancel ACK, use:

```text
admission.py --compile-root <actual-sdk-compile-directory>
  --replay <actual-replay/result.json> --replay-sha256 <actual-replay-sha256>
  --receipt-sha256 <actual-receipt-sha256>
  --ack-sha256 <actual-ack-result-sha256> --output <fresh-admission.json>
```

The assembler rechecks all initialized storage, source plan and memory against
the actual build; validates exact captured ACK stdout, remote source, intent,
one successful SSH process, exact receipt, all jobs received and shutdown
unarmed; and requires the qualified negative-test capture and exact test-source
hashes. It creates one exclusive output only after all requirements pass.

Schema: `sdk-ordinary-two-h-compile-admission-v1`.
Status: `PASS_ACTUAL_COMPILE_ADMISSION`.
Important fields include:

- `initialized_matrix_objects=9000`, `all_initializers_verified=true`;
- `all_transpose_plans_verified=true` with
  `transpose_plan_proof_scope=authenticated-source-replay-not-direct-ELF-plan-proof`;
- `full_runtime_matrix_persistence_verified=false`;
- `compile_ack_verified=true` and explicit actual receipt/ACK hashes;
- exact matrix/input/fixture/source hashes, bare relative build/source
  inventories, and absolute local `evidence_files` paths with byte/SHA pins.

No exact oracle NPZ or numerical output archives enter `evidence_files`.
Checker/test sources may be retained as opaque provenance, never executed
remotely. The local fixture manifest may declare the local oracle hash and
summary; it contains no oracle array payload.

## Compile-v2 delta review

The independent test confirms compile-v2 `b241e520...` differs from reviewed v1
by exactly one replacement: reservation `1680+5820` becomes `1680+4020`.
Candidate, workload, numerical rule, compile bounds, process/guard controls,
namespace freshness and no-retry behavior remain unchanged. This admits
strictly before 17:25 UTC. The prospective 3600-second SDK runtime resource
budget and its empirical rationale are documented in the v2 plan; it is not a
completion guarantee. Failed or timed-out runs cannot yield accepted partial
results. Current sparse work must close and be actually acknowledged first.
