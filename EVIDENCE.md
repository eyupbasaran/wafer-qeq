# Evidence retrieval and integrity

## Latest CONP/ME local evidence

The [revised review packet](reviews/2026-10-02-pro-v2/README.md) includes the
previous compact packet plus the new source-scoped decision, scalar results,
independent arithmetic reconciliation and partial source excerpts. All twelve
small upstream files, both full example inputs, original GPL license, local
protocol and diagnostic code are preserved under
[`workspace/conp_neutrality_feasibility_20261002_v1/`](workspace/conp_neutrality_feasibility_20261002_v1/DECISION.md).
They do not require a new large Release. The old raw Releases are unchanged.
Source identity does not establish a production/MD failure or publication novelty.

## Current compact review and later evidence

For the latest review, start with the [2 October Pro reading packet](reviews/2026-10-02-pro/README.md).
It includes complete selected reports, JSON and implementation source plus the
preserved local follow-up plan/arithmetic check, not all raw numerical arrays.
The [1 October packet](reviews/2026-10-01-pro/README.md) remains unchanged.
The latest combined component and solver evidence is in the separate private
[lattice Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-lattice-certified-integration-2026-10-01).
The [restoration guide](workspace/lattice_restoration_20261001_v1/README.md)
documents its required small qualification supplement and same-host limits.
Other incremental Releases and receipts are indexed in PUBLICATION_STATUS.md.
Git-only access is not full binary-evidence retrieval.

## Initial archival snapshot from 29 September

The initial snapshot assets below belong to the private release
[`research-snapshot-2026-09-29`](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-snapshot-2026-09-29).
Authenticated repository access is required. The repository visibility has not
been changed, and no data has been copied into a public repository.

## Choose the smallest useful artifact

- `QEq_Research_Reader_20260929.zip`: compact, text-oriented first reading;
  all unique Markdown reports plus selected small result/audit/comparison
  records, the reading guide and experiment index. Not full raw evidence.
- `QEq_ACCEPTED_3000_20260929.zip`: the complete already-retrieved final run
  evidence, terminal audit and closure records. No recollection or re-ACK.
- `QEq_Cerebras_PRO_REVIEW_20260929.zip`: the earlier broader 497 MiB reading
  package, retained for completeness; usually unnecessary for first reading.
- `QEq_Cerebras_COMPLETE_20260929.zip.partNNN`: the complete archival snapshot,
  split into ordered binary parts. These are parts of **one** ZIP, not separate
  independently extractable ZIP files.
- `wafer-qeq-all-preserved-refs-20260929.bundle`: all preserved local WaferQEq
  Git refs and reachable objects at publication preparation time.

## Reconstruct the full ZIP

Download all `.partNNN` files and `COMPLETE_ARCHIVE_PARTS.json` into one folder.
The helper verifies every part before committing an output and checks the
whole ZIP digest. It never downloads or executes experimental code itself.

```text
gh release download research-snapshot-2026-09-29 --repo eyupbasaran/wafer-qeq --pattern "*.part*" --pattern COMPLETE_ARCHIVE_PARTS.json --dir evidence-download
python tools/join_evidence_parts.py evidence-download
```

The complete ZIP SHA-256 is
`5fa3e9c271af695ef97b9e17fe3039ad99f1fe2a3116cac71b1263f6293a0294`.
Part files plus reconstructed ZIP require about 37.2 GB free space. Extracting
and restoring every duplicate path additionally requires about 43.2 GB.

After extraction, read `00_START_HERE_TR.md`. The included
`packaging_tools/restore_workspace.py` reconstructs byte-identical alias paths
without overwriting different files. The original path maps and full manifest
are both in the ZIP and in this repository's sharded inventories.

## Limits and exclusions

No result-based pruning was applied to the full snapshot. Failed runs and
unreadable historical partial artifacts are evidence, not discarded noise.
Technical exclusions are itemized in
`evidence/2026-09-29/inventory/exclusions/`.

The readable Git layer is a navigation layer, not a claim that all binaries are
Git blobs. The complete release archive carries those binaries without making
every repository clone download tens of gigabytes. Hash/path-map verification
does not replace independent numerical acceptance or expand its scope.
