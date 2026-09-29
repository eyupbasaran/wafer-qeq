# E3d evidence and local reproduction

Read `DECISION.md`, `DESIGN.md`, then `COMPILER_DIAGNOSTICS.md`.
`SHA256_MANIFEST.json` freezes the whole new namespace except itself and the
explicitly separate publication-operation namespace. All files are small
enough for direct private Git storage; no new large ZIP/release is needed.

The committed `candidate-v1` is the only proposed candidate. It has never been
compiled or run. The two older compile failures remain unchanged historical
records. No VM observation occurred in this phase; the last preserved VM
observation is E3c's earlier closure, not a newly verified current state.

From the workspace root, with Python and NumPy:

```text
python -B -m unittest discover -s fsai_compact_control_design_20260929_v1 -p test_design.py -v
```

`test_design.py` checks all 80 current source hashes, inverse source semantics,
the continuation graph and exact factors/schedules via the earlier test suite.
It imports no SDK or remote control module. This is same-author verification.
`derive.py`'s transformation is re-executed in memory by the tests, allowing
reproduction without overwriting a candidate or reusing an expired window.
Its original one-shot `main` is intentionally deadline-bound and output-exclusive.

`audit_local.py` consumes historical ABI30 ELF files from the existing complete
research evidence release, the prior ELF reader, current factor payload and
locally preserved compiler help. It generates a conservative all-buffer ledger,
not a new linked image. To rerun the audit or receipt-producing checks, select
a fresh output namespace first; do not overwrite preserved `audit-v1` or
`checks-v1`. The historical ELF archive need not be downloaded to run the source
tests. The current ledger records the old symbols and section identities for
inspection without that large download.

Dependencies already in earlier Git branches are checked byte-for-byte before
publication; the exact compiler help and its original result are added if
absent. No SDK binaries, credentials, fresh VM data or large release assets are
part of this increment. The repository remains private. A known-pattern secret
scan is a precaution, not a general guarantee or redistribution license.

Do not run preserved launchers, bootstraps or ACK scripts as reproduction.
Publication of source or plans grants no remote execution authority. Any future
compile needs the new window and full admission gates in `DECISION.md`.
