# Complete qualified QEq control comparison evidence

Start with [the result and limitations](RESULT.md). The balanced study contains 2,100 independently accepted endpoints; its separate one-repeat [qualification](../lattice_endpoint_qualification_20261001_v1/RESULT.md) contains 420. No case or failed earlier method is discarded.

The private branch is `research/lattice-qualified-controls-v1`. Small sources, protocols, records, reports and receipts are retained in Git. The complete raw arrays, all inputs and separate references are in the incremental [Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-lattice-qualified-controls-2026-10-01), archive `QEq_LATTICE_QUALIFIED_COMPLETE_CONTROLS_20261001.zip`. Upload verification, byte count and SHA256 are recorded in `workspace/lattice_controls_publication_20261001_v2/GITHUB_RECEIPT.json` after publication.

The archive's `MANIFEST.json` covers every member. Its portable standard-library checker is `workspace/lattice_controls_publication_20261001_v2/package.py`; run it with `check /path/to/archive.zip` to reconcile member hashes, frozen inputs, all 2,520 accepted records, complete census, independent-audit summaries, correction accounting and method ledgers. This checker does not rerun the numerical solvers or independent auditors.

The first archive checker incorrectly assumed zero-based water frame IDs. The preserved v1 checker and failed capture, the corrected v2 checker, and `PACKAGING_REPAIR.json` document the repair using the actual frozen frame IDs. All v1 archive members were hash-verified separately. The redundant v1 transport ZIP is retained locally with its identity recorded, not embedded inside the corrected Release. No numerical source, result or solver execution changed; the previous README bytes are preserved as `PREVIOUS_README.md`.

Original matched-control and repeated-projection failures remain in their own immutable Releases. The two lattice probes are development evidence on exposed vectors, not extra solver repetitions. None of these artifacts establishes general FSAI speedup, native qualification or publication readiness.
