# Resident pilot: compile failure and next memory decision

**Decision: stop full-grid compilation until a small compile-only probe explains
the linked footprint.** Preserve this failed candidate and its 1,024-byte reserve.
No source change, threshold relaxation or new compile is authorized by this note.

## What was observed

The compiler returned exit 1 after **940.706 seconds**, without a timeout. The
supervisor records `known_terminated=true` and no remaining descendants. Stderr
reports PE-memory exhaustion in `.data`, `.bss`, `.data.hi` and the task table,
then a linker-worker termination complaint. The latter is a captured compiler
message; it does not override the separate process-group termination evidence.

The returned build contains only `bin/out_rpc.json`: **no ELF, section map or
retained object file is available**. Therefore we cannot quantify the excess,
identify the limiting PE, or separate added code, buffers, alignment and compiler
state. Our <=48,128-byte linked-layout gate never ran. This is a linker memory
failure, not an observed failure of that stricter reserve. No runtime was run.

The previous operator still has its measured 43,616-byte endpoint and 5,536-byte
headroom. Adding 1,740 bytes of named pilot backing was only an arithmetic budget;
it excluded code and compiler effects. Neither that backing nor matrix-row size
alone explains this failure. The current design needs a smaller measured footprint.

## Smallest useful next measurement

First verify the installed SDK's documented way to compile selected PE objects
and retain object/section or linker-map evidence in a fresh diagnostic namespace.
Do not invent a compiler flag or rely on deleted temporary files.

Then compare the unchanged qualified operator and unchanged failed pilot for
the **same representative owners**: root 999, prior limiting owner 519, a corner
and an interior PE. Keep the real 40x25 module dimensions, coordinates, 47x27
fabric context, 3,000-row parameters, capacities 1380/75/120, exact owner matrix
payloads, exports and reachable entrypoint dependencies. Reducing the mathematical
problem to 1x1 would change code specialization and answer a different question.
If selected-tile compilation requires surrounding stubs, explicitly check that
the selected PE receives identical parameters and retains the same reachable
code. These are compile-only probes; their collective code must never execute.

Retain object sizes even if linking fails, and compare `.text`, data/BSS,
task-table, alignment, compiler temporaries and symbols. A successful selected
image is diagnostic evidence, not proof that all 1,000 images fit. Budget this
small operation prospectively; its cost is currently unmeasured.

## Savings to evaluate after attribution

- Specialize the ordinary-only pilot so dormant Kahan code/buffers are absent;
  verify their absence in emitted objects and re-audit resource lifetimes.
- Replace redundant protocol snapshots with precisely specified checks, while
  preserving actual p/Hp, q/r and all scalar operands. This changes evidence
  strength and requires a reviewed validator before launch.
- Trim demonstrably unused live-state capacity and inspect callback inlining or
  duplicated scalar helper code. Source-byte savings do not predict linked gain.
- Consider root-only clocks or safely shared scratch only after ownership and
  lifetime proofs. Nonroot savings do not resolve a root bottleneck.

Choose the smallest measured intervention, then recheck representative images
before another full-grid compile. Do not change the matrix or numerical problem
just to obtain a fitting demonstration.

Evidence: `compile-v1/retrieved/logs/compile.status.json`, `compile.stderr`,
`operation.json` and retrieval receipt SHA-256
`04fa585a1638d9bf9fa0306f785e5f293ff98449cac003b1447c999981e06bd1`.
