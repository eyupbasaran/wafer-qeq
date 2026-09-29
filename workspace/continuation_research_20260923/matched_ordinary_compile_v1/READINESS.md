# Matched ordinary compile adapter: local readiness

The compile-only adapter is implemented and passes 18 bounded offline tests (`tests-v1`, 0.689 s wall time). No preparation, SSH connection, compiler, simulator, cleanup, or shutdown was performed by this task. The earlier candidate, compensated compile, and running q55 runtime files remain unchanged.

## Scope and source pairing

This adapter derives deterministically from the frozen `compensated_spmv_compile_v1/control.py` and `remote.py`. It changes the experiment identity, predecessor binding, candidate/reference binding, and local qualification requirements. Compiler invocation, placement, resource bounds, ELF inspection, initialized-memory inspection, retrieval custody, and acknowledgement mechanics are retained.

- Ordinary candidate manifest: `14756e8237099890ecd78241b5acf25587ad8c1799c75640751f6b9245f51b3b`.
- Compensated reference manifest: `e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7`.
- Only `hypersparse_spmv/pe.csl` differs between these candidates. The other 1,008 source files, including the admission-guard kernel, are byte-identical.
- Relative to the original operator, only `pe.csl` and `kernel.csl` differ. The original manifest and all 1,000 initialized matrix sources remain bound to the original initialized-memory check.
- Both original-to-baseline and compensated-to-baseline diff files are authenticated locally and remotely.

The ordinary control does **not** require a host-model numerical pass. A numerical failure is a valid control observation. This compile establishes neither runtime correctness nor performance; any runtime requires its own reviewed operation.

## Unchanged bounds

One compiler invocation, at most 1,200 seconds, `--max-parallelism=2`, no runtime. The linked-memory gate requires exactly 1,000 compute images, `max_low_memory_end <= 48128`, and a 1,024-byte reserve. Original initialized matrix words must pass the existing verification. The fresh namespace is `/home/ubuntu/qeq-matched-ordinary-spmv-20260923-compile-v1`; the distinct job is `qeq-matched-ordinary-spmv-compile-v1-20260923`.

## Predecessor and next action

Preparation requires an explicit actual receipt via `control.py prepare --prior-receipt <actual SHA-256>` after the compensated q55 runtime has been fully retrieved and acknowledged. No receipt default or placeholder is accepted. The gate verifies the complete local returned inventory with the unchanged runtime receipt verifier, successful one-session readback custody, the exact job/namespace, and its completed ACK with all jobs received and shutdown disabled. Preparation pins the receipt, result, intent, and ACK; launch revalidates them. Remote bootstrap also checks the predecessor receipt and guard state before creating its new namespace.

The parent must review the numerical outcome and choose whether to schedule this compile. No `preparation.json` or `attempt-v1` was created here. The current runtime does not have to finish for the local adapter tests; those tests use clearly synthetic temporary predecessor evidence and do not contact the VM.

## Frozen adapter identities

| File | SHA-256 |
| --- | --- |
| `derive.py` | `d057aed2359097bf905c452c0ba23189fa0984f084659d0a605999489c09ce90` |
| `control.py` | `b2274aed3f336c55bcda59de22eb1d0e9e9dfd1ab3fa5c6ee63495b2afb05559` |
| `remote.py` | `d0fb0d5aa31a896d2af31751271b0d2406e41efb4160127aa458fa38a04ffa6a` |
| `test_control.py` | `8c128f05d856262ab3ef123eaf80a1feda25cbe5a3e524598c815f4f7d691671` |

Tests cover exact derivation, candidate/reference/original inventories, additional source-change rejection, unchanged compiler bounds, one SSH call in the launcher, no runtime path, all compile custody stages, receipt tampering, missing/false ACKs, absent receipt rejection, distinct operation identities, and syntax of the retained guard/acknowledgement code. They do not execute a compiler or establish that the new candidate fits.
