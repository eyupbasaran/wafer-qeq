# Small concurrent-halo compile control

Scope is one compiler invocation, at most 600 seconds, two compiler workers, no runtime, cleanup, retry or VM shutdown. Runner/outer caps are 780/840 seconds; detached publication is bounded and the absolute deadline remains 2026-09-23 19:00 UTC. Root owns all SSH and serializes this operation with the active native job.

The immutable source preview is `concurrent_halo_native_v1/review-v1`, manifest `e32de3484241e11ddada946d6c4813b0d8bc1e8df2fae3d436a9ff1423a846eb`. It contains 12 owners, 16 source files and no matrix or expected input/output payload. The local oracle, fixture generator and numerical material are forbidden package members.

This is an additive derivative of the qualified scalar compile-v2 controller at the same directory depth. Generated lifecycle imports the **new** `derive` and uses its exact predecessor job/namespace/receipt. The actual same-depth integration test executes preparation and `lifecycle.launch` through a subprocess stub, inspects the complete generated launch input, and creates no process. The retained staging tree is marked synthetic-only; it is not an operational attempt.

Preparation requires the exact completed/acknowledged centered-fpops compiler receipt `bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289`, with its preserved outcome, complete package/receipt verifier and unarmed ACK. This is a custody prerequisite, not a chemistry qualification. The remote detached bootstrap must still check fresh guard/process state, so a currently running unrelated job blocks launch.

Separate compiler qualifications bind the independently completed four-mapping audit `454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9` and the official SDK2.10 `SOURCE_MANIFEST.json` `e52dd46cb606a59d471d23666c385f5125ad37cb47b8f63985ceef8c8d7dd8a3`. The frozen source preview is unchanged.

Every stored ELF is inspected by the existing static-memory gate with exact 4×3 parameters/fabric11×5/offset4,1 and the 1,024-byte reserve (`static end <= 48,128`). The new read-only `elf_metadata.py` then requires all six named metadata objects at each of twelve distinct initialized owner tags: 72 objects, 216 scalar elements, 624 initialized bytes. It authenticates exact source hashes and nonoverlapping SRAM ranges. Nonzero data must be fully file-backed by PT_LOAD. Zero-only NOBITS objects must lie wholly in a PT_LOAD zero-fill tail with no overlapping file-backed segment. Missing bytes alone do not prove zeros.

Physical-address coordinate decoding remains descriptive. Actual loading/placement and transport correctness require the later complete native readbacks. Compiler success is named `PASS_COMPILED_SMALL_CONCURRENT_HALO_TRANSPORT`, not a solver or native transport pass.

## Local and root-owned commands

1. Run `test_control.py` once through local_once into `tests-v1`, then `test_integration.py` into `integration-tests-v1` (120-second bounds).
2. Run `derive.py` locally once to emit controls; no connection occurs.
3. Run `control.py prepare --prior-receipt bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289`, then `control.py review` locally.
4. **Only after root review and the active native job is closed**, root may call `control.py launch` once. Collection and exact receipt ACK are separate existing commands; no compile retry is inferred from any failure.

The three-call SDK driver is not part of this compiler package. Its intended contract is recorded separately in `concurrent_halo_native_v1/DRIVER_PLAN.md`.
