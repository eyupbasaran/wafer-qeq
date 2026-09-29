# Saved arithmetic audit with explicit auxiliary-format limitations

10 September 2026. Preserve both failed saved audits, all earlier code, and the
same immutable device capture. Read review/AUDIT_V2_FAILURE.md for the complete
auxiliary-header diagnosis. There is no device or scientific-trajectory retry.

Root reviewed the full v2-to-v3 entrypoint/helper diffs and all six synthetic
tests. For the three generated auxiliaries only, v3 distinguishes bounded byte
inventory from unverified loader semantics: it records section flags, every
header field, PT_LOAD ranges and any filesz>memsz discrepancy without inferring
their hardware meaning. All file-payload bounds and exact closure/identity
checks remain. The78 pre-runtime images still require unchanged inspect_elf
results, including its original memory checks. No arithmetic path, input,
tolerance, numerical check, clock check or raw-capture check changes.

The auxiliary format therefore remains an explicitly unverified memory/loader
aspect even if the independent numerical replay passes. The successful static
gate must be described as covering the recorded pre-runtime images, not as a
complete dynamic-memory or post-materialization proof.

New frozen SHA-256 identities:

- audit_saved_v3.py: 87120b92c1c1039647c83ecb6315b35de9b6b3461b937ce77820e1fe81dd74a6
- generated_elf_inventory_v2.py: 5e367b0ead9d4a6afe9a869fc04c2dc41ff683d6395252238fbc4b4ceba8c5a4

All input and arithmetic pins from AUDIT_GATE.md remain unchanged. Run one
saved-only v3 audit under the same120second local whole-child CPU/wall bound,
with fresh review/actual-run-v3 and review/actual-v3. No SDK, SSH, compiler,
simulator, new source frame or candidate solve is invoked by this audit.
