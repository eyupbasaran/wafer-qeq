# Experiment016 G1 compiler-audit and untimed-runtime protocol

Status: **protocol frozen; production authorization intentionally disabled**.

This protocol qualifies one three-PE descriptor line. It does not measure
cycles, establish performance, or authorize a Fabric Simulator or WSE-3
claim. The compiler-fact contract remains deliberately fail-closed until a
fresh Experiment016 SDK 2.10 development compile has been inspected and the
remaining exact compiler outputs have been frozen.

For G1-S only, host Git and `/usr/bin/cc` are ambient availability
prerequisites. Their observed versions may be retained as non-qualifying host
provenance; G1-S does not freeze or qualify either executable identity.

## Trust boundary

The development compiler receipt is untrusted input. A qualifying auditor
must independently bind:

- one clean immutable Git commit containing the source closure, compiler
  wrapper, auditor, and runtime adapter;
- the exact SDK 2.10 SIF, compile-launcher `cslc`, dedicated host
  `cslc-version-probe`, `cs_python`, and exact in-SIF `cslc-driver` path and
  bytes;
- version-probe stdout exactly `CSL version 2.10 (Cerebras SDK)` followed by
  LF, with empty stderr;
- the canonical source package, compile request, line image, compiler argv,
  captured output, and complete compile tree;
- strict compiler JSON, every program and helper ELF, the compiler route
  table, RPC exports, physical placement, local memory, task slots, color
  routes, and queue/color bindings; and
- the exact generated-support lineage created by the first SDK runtime
  lifecycle and unchanged by a second lifecycle.

An authorization is an opaque process-local capability. It is single-use,
purpose-bound, cannot be serialized, and is consumed before any SDK runtime
construction. A serialized receipt, JSON record, digest, or reconstructed
Python object is evidence only and is never launch authority.

`runtime_untimed.py` accepts injected SDK-like bindings so its transfer and
cleanup logic can be tested without the Cerebras SDK. Its returned records are
development-adapter records, not independently authenticated simulator
evidence. A separate pinned production child adapter is mandatory.

## Required sequence

1. **G0 immutable baseline.** Select the project license, create a clean Git
   commit, record its commit ID, and externally timestamp that identity.
2. **D0 development compile.** Run the bounded source-only compiler wrapper
   on Linux/POSIX with endpoint variables removed. Retain its untrusted
   receipt and all output bytes.
3. **F0 compiler-fact freeze.** Manually review the first real Experiment016
   output, then freeze and test the dedicated host probe-launcher identity,
   exact in-SIF `cslc-driver` identity and version bytes, east/west helper
   inventories and schemas, compiler route table, and generated ELF structure.
   The host `cslc --version` wrapper is not a valid version probe. Commit this
   auditor update and repeat D0 from the new clean baseline.
4. **A0 pristine audit.** Independently reconstruct all compiler facts. The
   compile tree must contain no `generated/` directory. Issue an
   initial-materialization-only capability.
5. **M0 initial materialization.** In a fresh externally supervised child,
   construct `SdkRuntime`, call `load`, `run`, and `stop`, and perform no
   `get_id`, memcpy, or device entrypoint call.
6. **A1 lineage audit.** Consume the post-operation ticket. Permit exactly
   `generated/MEMCPY_XY_ROUTES.elf`, `generated/coord.elf`, and
   `generated/default.elf`, with no other file or directory delta. Parse the
   ELFs and retain their exact identities as process-local lineage.
7. **M1 verification materialization.** Re-audit, issue a verify-only
   capability, repeat the same no-symbol/no-transfer/no-launch lifecycle in a
   second empty runtime directory, and require zero compile-tree delta.
8. **A2 execution authorization.** Re-audit the verified materialized tree
   and issue one untimed-execution-only capability bound to the same
   generated hashes.
9. **U0 exact poison-line transaction.** Resolve the four audited RPC IDs,
   load and run the image, upload exact `program` and poison-initialized
   `arena`, read both back exactly, call `reset_and_validate`, read exact
   validation status plus unchanged program and arena, call `run_program`,
   then read exact final arena, status, trace, and unchanged program.
10. **A3 final audit.** Always call `stop`, including on failure. Require zero
    compile-tree delta and retain only bounded content identities from the
    isolated runtime directory.

Every potentially blocking child operation is covered by a parent-owned
process-group deadline. If the child times out, the parent terminates the
whole group and the attempt yields no authorization or passing evidence.

## Compiler facts that must be derived

- ELF64 little-endian `ET_EXEC`, WSE machine `248`, SDK 2.10 flags, bounded
  program/section tables, valid non-overlapping loadable ranges, and required
  sections.
- Cerebras note fabric dimensions `(10,3)` and program-PE physical placement
  giving logical rectangle `(3,1)` at fabric offset `(4,1)`.
- Exact program RPC set: `program`, `arena`, `status`, `trace`,
  `reset_and_validate`, and `run_program`.
- Per-PE backing capacity: 256, 32, 64, and 512 bytes respectively.
- Exact generic task slots 14--16 and all-reduce task slots 17--20.
- Exact program color set `{0,1,2,3,8,21,22,23}`, the 20 active route rows,
  and full SDK-2.10 q2/q3/q4 queue/color words.
- Per-PE local-memory high watermark. The 30% remaining-memory threshold is a
  project safety policy, not a compiler fact.

Counting low-memory DSR initialization records is structural evidence only.
It must not be described as authentication of logical DSR IDs until that
binary encoding has been independently documented and tested.

## Immediate kill conditions

Stop this backend line if any of the following occurs:

- the frozen source does not compile under the exact SDK;
- a compiler output, helper ELF, route row, physical placement, RPC symbol,
  task slot, queue binding, or memory policy cannot be independently checked;
- runtime construction creates any unexpected path or a second
  materialization changes the compile tree;
- any SDK call cannot be externally bounded and cleaned up;
- any H2D input is mutated, symbol ID differs, exact readback differs, poison
  causality fails, or final program bytes change; or
- the production adapter cannot authenticate the genuine SDK runtime
  environment without accepting caller-declared compiler/runtime facts.

Passing U0 establishes only that one generic descriptor engine survives an
exact untimed compiler-to-simulator transduction. It does not establish
speedup, scalability, chemistry utility, or WSE-3 hardware behavior.
