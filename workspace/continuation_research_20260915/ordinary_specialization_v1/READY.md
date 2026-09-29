# Linked-static preparation for the ordinary specialization

The independent `linked_audit.py` checks exact new kernel/native hashes and
independently reverses the four reviewed anchors to the preserved inspect-only
kernel and dual-mode native module. It then calls the unchanged source-ABI
auditor on the actual specialized source, including the actual native text.
All 1,000 matrix files and the other five supporting modules remain pinned.

## Selected interface

`linked_audit.py --coverage selected --retrieved <attempt/retrieved>
--receipt-sha256 <exact receipt> --output <fresh child here>`

This adds explicit source lineage to the preserved selected ELF inspector.
The old selected inspector does not itself reject changed native text, so its
required hook is this source gate before calling it. Four real owners and 996
stubs retain the original selected-only verdict; the stub grid must never run.
A source-only check is available as `check_generated_source(candidate_path)`.

## Prospective full-grid interface

Use `--coverage full-grid` only for a newly compiled genuine full-grid tree.
The source set must be exactly the old full candidate's 1,009 files, with its
exact full layout; selected stub layouts cannot be relabeled as full-grid.
Only the exact kernel/native rewrite and a correctly updated source manifest
may differ. The existing full-grid custody, successful-compiler, image/payload,
ABI, 1,000-owner coverage and 48,128 B endpoint checks are reused unchanged.

The full-grid generator/runner must explicitly provide these new fields, rather
than fabricating the old six-unchanged-support PASS record:

- Package: `source_native_sha256` for the exact specialized native module.
- `source-generation-manifest.json`: existing `resident-two-update-source-input-v1`
  schema with `supported_modes:[0]`, `mode1_supported:false`, and
  `source_native_sha256`. Its file inventory must describe the actual full tree.
- `source-preflight.json`: status
  `PASS_FROZEN_ORDINARY_SPECIALIZATION_SOURCE_RELATIONSHIPS`,
  `source_files_checked:1009`, `matrix_initializers_unchanged:1000`,
  `supporting_csl_files_unchanged:5`, and `modified_csl_files` exactly
  `["kernel.csl","layout.csl","hypersparse_spmv/pe.csl"]` relative to the
  original qualified operator. Include actual `kernel_sha256`, `layout_sha256`,
  `native_sha256`, and pinned `native_parent_sha256`.
- Authored source manifest retains the original full-grid source schema and
  initializer lineage but inventories the actual changed kernel/native bytes.
- Keep the exact inspect-only math fragment under `provenance/pilot-math.csl`.

These are prospective compatibility requirements. This preparation does not
create a full-grid candidate, compile acceptance, runtime permission, or
numerical result. Static reserve remains an engineering threshold, not a
dynamic stack/spill bound. Physical placement and runtime correctness require
their separate evidence.
