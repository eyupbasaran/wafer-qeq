# Experiment016 D0R4 v2 failure-closure repair v1

## Scope

D0R4 v2 is consumed and must never be invoked again. Its one compiler
invocation exited `0`, but the runner stopped while inventorying the first
group-writable compiler product:

`source/out/out.json`

The original receipt therefore has `output: null` and every observation,
custody, target-compile, F0, runtime, simulator, execution, and advancement
claim remains false. The frozen v2 verifier correctly rejects the record under
its frozen state model with:

`terminal reason does not match recorded stage`

This repair does not alter that verifier, the original closure builder, source
tag, receipt, sidecar, claim, campaign, or compiler products. It creates only a
new failure verifier, a new quarantined recovery seal, and a new nonadvancing
failure closure. D0R5 is still required for a clean target-compile attempt.

## Frozen predecessor identities

- Source commit: `6505b9e32a3d93d36a2d0bf220ff047d4af10a34`
- Source tree: `d5fb587196f57ddd5c1d1d6b9f9cb8b9b92f8124`
- Source tag: `private-d0r4-exp016-target-source-v2`
- Source tag object: `f38d09275ea9faabf38bad6df7d98d1f23a13b2c`
- Receipt: `6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3`
  (`533996` bytes)
- Sidecar: `73a96b21f865e5e9393434743ebd17d6b77dd31b140ef1c23fa95017b0b38af3`
  (`106` bytes)
- Claim: `a7f21de0bbcb0f6f1f17f978c8aee633f1d73e643499c80f80cabc29e1495f8b`
  (`55` bytes)
- Frozen verifier: `34abcdb535e74f2bebafe08d164197c61f7f1aed67e8f03022f7b8c7242e6924`
- Frozen builder: `84be027d686fae13cfcaa8ede8586c74602ef0c3d26e469f838ce27a01affcb8`
- Raw quarantine inventory:
  `669dc0b39484106caf3e452b7509ed1565e6453c09c12ef15c071dac08cbd4dd`
  (`11946` bytes)
- Externally retained raw tar:
  `f8a11b521addee2fb423b15a4e98de803bf14cb4515e51c243034d4269599350`
  (`952320` bytes)

The raw tar is rehashed but not vendored in the recovery seal. Its exact hash
and size are cross-bound through the pinned inventory.

## Frozen repair control identities

- Failure verifier:
  `3f1594070e1b5d0aa8d736ffebb1ea5080f88bbe44d43dc8f60badacaaf09bba`
- Recovery sealer:
  `e8695c215cd559336a0675b390e938ac20fd9fdbc01204c40f04d361fe4747e5`
- Failure closure builder:
  `80243579552b208e4adbe29f50986dca6aabf0b471ed940538ae1f4784aad099`

The sealer pins the failure verifier bytes, and the closure builder pins both
the verifier and the sealer bytes.

## Exact repaired predicate

Acceptance is receipt-pinned before JSON interpretation. Recomputing the
receipt sidecar cannot admit any changed receipt. After that byte pin, the
repair verifier requires all of the following:

1. The frozen v2 verifier bytes reproduce the one exact rejection above.
2. The failure code, step, and message are exactly
   `file-writable-by-others`, `identity`, and the absolute
   `source/out/out.json` permission error.
3. There is exactly one clean version probe and one clean compiler record;
   both exited `0`, and the version output is exactly SDK 2.10.
4. Runtime, simulator, and WSE launch counts are all zero.
5. `output` remains null and every result/promotion flag remains false.
6. All pre-state needed to launch is present, while all post-output source,
   control, repository-control, tmpdir, and launcher snapshots remain absent.
7. Monitor cleanup, post-census, and shared-lock release are complete and
   clean.
8. The original source commit, tree, tag, tag object, frozen verifier, and
   frozen builder identities match exactly.

Same-host mode additionally checks the untouched original source checkout and
annotated tag, installed controls, the same-UID relevant-process census, and a
clean detached repair checkout at the repair tag. The repair tag message binds
every repair tool/schema digest and every predecessor identity.

## Recovery seal

The inventory pins the complete portable campaign set: exactly 63 members in
ASCII path order. The sealer stable-opens every live member three times using
descriptor-relative, no-follow reads and requires device, inode, owner, group,
link count, mode, size, and digest continuity. Exactly 18 members may have
group/other write bits, and all 18 must be the inventory-pinned members under:

`exp016-d0r4-target-compile-v2/run-001/source/out`

No additional unsafe member or campaign path is admitted. The recovery archive
preserves the observed campaign modes but normalizes tar UID/GID, names, and
mtime. It also includes the claim, receipt/sidecar, both repair verification
records, all three frozen-verifier replay files, the pinned inventory, repair
tool custody, and the repair controls. It excludes the external raw tar.

Publication uses an owner-only, no-follow parent and staging directory plus
Linux `renameat2(RENAME_NOREPLACE)`. Validation opens the published seal root
as an owner-owned `0700` non-symlink directory, reads both direct children
relative to that descriptor, and requires the root identity to remain stable
across both reads. The namespace is distinct from the original planned
canonical seal:

`/home/ubuntu/wafer-qeq-evidence-archives/exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1`

Any collision fails closed. Failed staging is retained. The campaign is never
chmodded, copied over, deleted, renamed, or otherwise mutated.

## Closure

The closure builder operates only after the recovery seal already exists. It
validates that seal and the unchanged live campaign, reproduces both repair
verification records, assembles the closure, and validates the seal again.
The production entry point performs one additional live seal/campaign
revalidation immediately before publication. It cannot create or repair the
seal.

Closure completion is an atomic two-file condition. The final directory must
contain both the canonical JSON and its exact SHA-256 sidecar. A record without
its sidecar, a sidecar without its record, or any mismatch is incomplete. The
pair is staged and atomically published no-replace at:

`/home/ubuntu/wafer-qeq-evidence-archives/exp016-d0r4-target-compile-v2-run-001-failure-closure-repair-v1`

The read-only `--verify-published` mode structurally validates the integrity of
a copied closure pair off-host. The unkeyed sidecar is not an external trust
anchor; provenance still requires a separately pinned closure hash, repair
tag, or bundle. Publication itself has one fixed canonical namespace; no CLI
option can mint alternate closure claims.

## Production sequence

Run these only from the clean detached repair tag after compiler-free Windows
and Ubuntu qualification. These commands do not invoke a compiler, simulator,
runtime, or WSE workload.

```bash
python3 -I -B tools/verify_exp016_d0r4_v2_failure_repair_v1.py \
  --receipt /home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/exp016-d0r4-target-compile-receipt.json \
  --sidecar /home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/exp016-d0r4-target-compile-receipt.sha256 \
  --claim /home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/attempt.claim \
  --output /home/ubuntu/wafer-qeq-evidence-diagnostics/d0r4-v2-failure-repair-verification-offline-v1.json

python3 -I -B tools/verify_exp016_d0r4_v2_failure_repair_v1.py \
  --receipt /home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/exp016-d0r4-target-compile-receipt.json \
  --sidecar /home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/exp016-d0r4-target-compile-receipt.sha256 \
  --claim /home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/attempt.claim \
  --same-host \
  --output /home/ubuntu/wafer-qeq-evidence-diagnostics/d0r4-v2-failure-repair-verification-same-host-v1.json

python3 -I -B tools/seal_exp016_d0r4_v2_failure_recovery_v1.py \
  --receipt /home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/exp016-d0r4-target-compile-receipt.json \
  --sidecar /home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/exp016-d0r4-target-compile-receipt.sha256 \
  --claim /home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/attempt.claim \
  --verification-offline /home/ubuntu/wafer-qeq-evidence-diagnostics/d0r4-v2-failure-repair-verification-offline-v1.json \
  --verification-same-host /home/ubuntu/wafer-qeq-evidence-diagnostics/d0r4-v2-failure-repair-verification-same-host-v1.json \
  --frozen-replay-stdout /home/ubuntu/wafer-qeq-evidence-diagnostics/d0r4-v2-frozen-verifier-replay-v2/frozen-verifier-replay.stdout \
  --frozen-replay-stderr /home/ubuntu/wafer-qeq-evidence-diagnostics/d0r4-v2-frozen-verifier-replay-v2/frozen-verifier-replay.stderr \
  --frozen-replay-exit-status /home/ubuntu/wafer-qeq-evidence-diagnostics/d0r4-v2-frozen-verifier-replay-v2/frozen-verifier-replay.exit-status \
  --quarantine-inventory /home/ubuntu/wafer-qeq-evidence-quarantine/exp016-d0r4-target-compile-v2-run-001-6cc24139/campaign-raw-inventory-v1.json \
  --raw-quarantine-archive /home/ubuntu/wafer-qeq-evidence-quarantine/exp016-d0r4-target-compile-v2-run-001-6cc24139/campaign-raw-nonauthoritative-v1.tar

python3 -I -B tools/build_exp016_d0r4_v2_failure_closure_repair_v1.py
```

Off-host pair verification is read-only:

```bash
python3 -I -B tools/build_exp016_d0r4_v2_failure_closure_repair_v1.py \
  --verify-published /path/to/exp016-d0r4-target-compile-v2-run-001-failure-closure-repair-v1
```

## Interpretation

A successful repair closure binds the exact consumed failure artifacts and
records that the byte-pinned receipt reports compiler exit `0` before evidence
custody failed. It does not authenticate a compiler observation, compiler
acceptance, or the compiler-created output tree as usable output. It cannot be
cited as a target-compile success and does not advance to F0.
