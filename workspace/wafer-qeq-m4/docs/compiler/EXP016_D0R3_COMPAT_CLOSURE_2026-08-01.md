# Experiment016 D0R3 generic-compatibility closure

This document defines the post-observation closure for a successful D0R3
generic compatibility probe. The closure is deliberately nonadvancing: it
records that one exact independent 1x1 CSL program was accepted by one exact
recorded generic toolchain. It does not authorize a WaferQEq target compile,
F0, chemistry, performance, runtime, simulator, or WSE claim.

## Required retained evidence

All five inputs must be direct, single-link regular files at the fixed
`run-001` campaign root and must have POSIX mode `0600`:

1. `attempt.claim`;
2. `exp016-d0r3-generic-compat-receipt.json`;
3. `exp016-d0r3-generic-compat-receipt.sha256`;
4. `exp016-d0r3-generic-compat-verification-offline.json`;
5. `exp016-d0r3-generic-compat-verification-same-host.json`.

The two verification records are separate evidence. The offline record must
say that offline verification was nonadvancing and that no same-host checks
were performed. The same-host record must say that same-host checks were
performed and that no relevant process remained. Both must classify the
receipt as `verified-generic-toolchain-syntax-compatible`.

The builder reads every input with bounded before/open/after identity checks,
replays the exact source-controlled verifier first offline and then in
same-host mode, canonicalizes each live result, and compares the resulting
bytes with the corresponding retained record. It then rereads every input and
the verifier to reject any concurrent change. Publication uses an exclusive
temporary file followed by an atomic no-replace link; an existing closure is
never overwritten.

## Source custody and the D0R3 v1 tag

The closure binds the origin, annotated tag name, tag object, commit, and tree
from the verified receipt. Production construction accepts only the repository
workspace co-resident with the executing closure builder. Before any verifier
code executes, the builder stable-reads it, requires the frozen verifier
SHA-256, and executes only those authenticated bytes; a later path change is
also rejected by the continuity reread. The exact verifier then supplies the
tag name and checks it against the receipt during the live same-host replay.
This avoids trusting a caller-substituted verifier or inventing the commit,
tree, or annotated-tag object IDs before the repaired source is frozen.

The D0R3 attempt uses the fresh annotated
`private-d0r3-exp016-compat-source-v1` tag. Before `run-001`, the owner must
create that exact tag only after the D0R3 v1 runner, verifier, closure builder,
and closure schema identities are frozen and qualified. The resulting commit,
tree, and tag-object IDs are evidence inputs, not values to predict in this
document or in the JSON Schema. The immutable D0R2 tag and its negative
`process-monitor-anomaly` receipt are predecessor evidence only; neither may
be moved, rewritten, replayed, or promoted into this closure.

## Construction after a successful retained attempt

After the receipt and sidecar exist, retain canonical verifier stdout (one LF,
no extra text) under the fixed filenames:

```text
python3 -I -B tools/verify_exp016_d0r3_generic_compat_receipt.py \
  /home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001/exp016-d0r3-generic-compat-receipt.json \
  --sidecar /home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001/exp016-d0r3-generic-compat-receipt.sha256

python3 -I -B tools/verify_exp016_d0r3_generic_compat_receipt.py \
  /home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001/exp016-d0r3-generic-compat-receipt.json \
  --sidecar /home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001/exp016-d0r3-generic-compat-receipt.sha256 \
  --same-host
```

Write those two outputs as mode-`0600` files, then invoke:

```text
python3 -I -B tools/build_exp016_d0r3_compat_closure_record.py \
  --workspace /path/to/exact-detached-source \
  --receipt /home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001/exp016-d0r3-generic-compat-receipt.json \
  --sidecar /home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001/exp016-d0r3-generic-compat-receipt.sha256 \
  --offline-verification /home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001/exp016-d0r3-generic-compat-verification-offline.json \
  --same-host-verification /home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001/exp016-d0r3-generic-compat-verification-same-host.json \
  --output /path/to/exact-detached-source/provenance/d0r3/exp016-d0r3-compat-v1-run-001-record-v1.json
```

The output must not already exist. Its schema is
`provenance/d0r3/exp016-d0r3-generic-compat-closure-schema-v1.json`. The v1
closure format consumes the D0R3 v1 receipt and D0R3 v1 verification records.
The closure schema and closure record version are also v1.

## Fail-closed boundary

A preclaim failure has no claim, receipt, or retained verification pair and
cannot produce this closure. A structurally valid negative receipt also cannot
produce a successful compatibility closure. Verifier exit status alone is not
evidence: the retained JSON status, compatibility boolean, nonadvancing flag,
same-host flag, receipt hash, sidecar hash, authority map, and exact replay
bytes must all match.
