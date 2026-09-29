# Recovered historical source blobs

`sha256/` contains extensionless, byte-exact source payloads addressed by
their lowercase SHA-256 digest. They are intentionally outside `src/`,
`tools/`, and `experiments/` so no normal import or source-closure discovery
can mistake them for live implementation files.

The inventory records honest recovery provenance. A recovery date is not an
authenticated historical timestamp, and the current commit that first stores
a blob is not represented as the commit that originally produced it.

Consumers must verify the inventory, authority records, byte count, and
digest before copying a blob into a fresh detached replay tree. They must
never replace a live worktree source in place.

Inventory v2 closes the older rectilinear-receipt source-custody gap. The
final `a2_joint_optimizer.py` payload was reconstructed from one verified
base plus 16 ordered, successful source-patch calls and is stored under its
digest without a `.py` extension. The canonical
[`a2_joint_optimizer_recovery_receipt_v1.json`](a2_joint_optimizer_recovery_receipt_v1.json)
binds the base, complete session-log digests, call IDs and JSONL line numbers,
replay method, and final byte and line-ending facts without storing local
absolute paths. The receipt authenticates neither a historical timestamp nor
a contemporaneous Git commit.
