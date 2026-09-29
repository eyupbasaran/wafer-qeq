# E3c evidence and safe reproduction

Read `RESULT.md`, then `terminal-audit-v1/result.json`. The complete new
namespace is exact-byte frozen by `SHA256_MANIFEST.json`; separate publication
operations are excluded explicitly. No old source/evidence was modified.

The actual compiled source is preserved twice by reference and custody:
the prior phase's `candidate-v2` manifest and this phase's retrieved
`compile-v1/retrieval-v1/retrieved/source/`. Their 80-file identities match.
The prior eight local source tests remain runnable without SSH or SDK:

```text
python -B fsai_native_compile_20260929_v1/test_pointer_candidate_v2.py
```

`audit_failure.py` is local-only and requires NumPy plus the historical ABI30
build at its original path. The historical release contains those ELF files;
their role is context, never substitution for absent ABI31 files. Its exclusive
output directory must be changed to a fresh namespace for another audit.
`elf_objects.py` is a newly prepared reader smoke-checked against all 35 actual
parent matrix-value objects and a wrong-size negative case; it did not validate
any new ABI31 initializer because no new ELF exists.

The raw receipt has no ELF/object/map artifacts or excluded temporary files.
Compiler-named `/tmp/cslc-*` files were not returned; this archive does not imply
that inaccessible compiler-container temporary state was recovered.

Do not run `compile_once.py`, captured bootstraps or ACKs as reproduction steps:
their one-shot job, deadline and receipt are consumed. No new remote authority
comes from publishing operational evidence. Check all preserved hashes before
any later adaptation and use fresh jobs/paths and an explicitly authorized window.

All new small evidence is directly in Git; a separate large ZIP is unnecessary.
SDK binaries and credentials are not uploaded. The repository remains private,
and archival custody does not grant third-party redistribution rights.
