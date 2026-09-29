# Pre-Experiment-017 shared-compiler replay overlay

This overlay binds two recovered source blobs whose exact SHA-256
digests are required by the frozen E1, Experiment 010, Experiment 012, and
Experiment 013 records:

- `src/waferqeq_compiler/ir.py`
  (`6aea6cc120137d1ef5442360501c1c4dc53850d9a2a20c5b36491b5b50e3b4b9`)
- `src/waferqeq_compiler/exact_fixed_tree.py`
  (`d23a7399b5a473d7be4c86351ee11cc369664e0b3028d7241011791003a66dc0`)

The extensionless payloads live in `provenance/source_blobs/sha256/`, outside all importable source trees. The live files at the original paths are intentional Experiment 017 successors.
They must not be replaced in place.  Use
`tools/historical_source_overlay.py` to verify this capsule or materialize it
over a fresh temporary copy of the repository.

The recovered bytes are corroborated by the digests and sizes already stored
in the historical authority records.  Their inclusion here is recovery
provenance established on 2026-07-27; it is not represented as a
contemporaneous Git commit or timestamp.

This two-file overlay is complete for the six bound historical test modules.
The separately inventoried older Experiment 017 rectilinear production
receipts now have complete byte-level source custody, including the recovered
historical `a2_joint_optimizer.py` blob. That blob is not an override in this
capsule: the manifest remains intentionally limited to the same two files and
six historical tests. No detached rectilinear replay is claimed here.
