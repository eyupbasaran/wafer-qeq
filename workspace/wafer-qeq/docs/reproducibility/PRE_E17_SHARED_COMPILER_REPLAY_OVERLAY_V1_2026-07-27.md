# Pre-E17 shared-compiler replay overlay v1

Date: 2026-07-27

## Decision

The live `ir.py` and `exact_fixed_tree.py` files are intentional Experiment
017 successors.  They remain in place.  The exact predecessor bytes required
by E1 and Experiments 010, 012, and 013 are preserved in a content-addressed
overlay and may be used only in a fresh, detached materialization.

This resolves a real provenance conflict without rewriting historical
evidence, silently accepting source drift, or invalidating the current
Experiment 017 source receipts.

## Recovered predecessor bytes

| Repository-relative path | Historical SHA-256 | Bytes | Live Experiment 017 successor SHA-256 |
|---|---:|---:|---:|
| `src/waferqeq_compiler/ir.py` | `6aea6cc120137d1ef5442360501c1c4dc53850d9a2a20c5b36491b5b50e3b4b9` | 17,066 | `238c31dad2150847cef1ed6a899a2f3930d7281cfb0be2cdfabc057ee40452dc` |
| `src/waferqeq_compiler/exact_fixed_tree.py` | `d23a7399b5a473d7be4c86351ee11cc369664e0b3028d7241011791003a66dc0` | 44,368 | `47faf99750ee11b40f172a5774ebd256439044aa12e13816305ed8d11211ea96` |

The files were recovered on 2026-07-27 from the local source-only remediation
snapshot labelled
`waferqeq-source-only-remediation-20260726051050821`.  Their bytes and sizes
match the pre-existing frozen authority records exactly.  This establishes
recovery provenance only; it does not authenticate a historical timestamp or
recover a contemporaneous Git commit.

## Semantic disposition

No public symbol or function signature changed between the predecessor and
successor files.  On valid exact inputs, the serialized profile, workload,
schedule, and digest outputs agree.  The successor changes enforce exact
built-in types, recursively revalidate nested frozen dataclasses, and reject
subclass or post-construction mutation attacks at serialization and MILP
entry boundaries.

The old bytes are therefore required for literal historical source replay,
while the new bytes are required for the current Experiment 017 hardened
closure.  Importing both object models in one interpreter would also create
unsafe class-identity ambiguity because the hardened code intentionally uses
exact-type checks.

The payloads are stored as extensionless objects beneath
`provenance/source_blobs/sha256/`; they are not importable package modules.

## Required execution split

Current Experiment 017 lane:

```text
python -m pytest <current Experiment 017 gate files>
```

Historical replay lane:

```text
python -I tools/historical_source_overlay.py verify
python -I tools/historical_source_overlay.py run-tests
```

Explicit node selection does not waive source-generation custody. The Linux
symlink-capability contract therefore uses
`tools/run_source_test_matrix.py --current-node ... --historical-node ...`:
its E1 amendment node executes in this detached predecessor overlay, while its
three current modules execute in the live successor lane. The runner rejects
a manifest-bound historical module assigned to the current lane (or a current
module assigned to the historical lane) and merges the two lane-specific
JUnit reports only after both subprocesses finish.

The overlay tool:

1. verifies its canonical manifest;
2. verifies the live successor bytes;
3. verifies all historical authority and test-file bindings;
4. copies the required repository inputs into a fresh temporary directory;
5. replaces exactly the two declared files in that temporary directory;
6. re-verifies the materialized historical bytes; and
7. runs the six historical replay files in an isolated subprocess.

It refuses an existing destination, refuses in-place materialization, rejects
symlinks and special files, and never changes the live worktree.

## Diagnostic evidence before preservation

A temporary current-tree materialization with exactly these two overrides
produced:

```text
66 passed, 1 skipped in 26.21s
```

The single skip was the Windows symlink-capability check.  A full-tree probe
also showed the expected inverse result: restoring these bytes invalidates
the Experiment 017 source manifests and preflight receipts.  The only
non-identity semantic regression observed outside those source receipts was
the deliberately hardened falsey/subclass `FixedTreeMilpOptions` test.

These diagnostics are not a Git anchor and are not a causal outcome.

## Separate older rectilinear-receipt recovery

The two older Experiment 017 rectilinear production receipts bind hybrid
ten-file closures. Six of those source versions differ from the live tree.
All six historical blobs are now preserved:

- `ir.py`
- `exact_fixed_tree.py`
- `a2_activation.py`
- `a2_objective.py`
- `lexicographic_fixed_tree.py`
- `a2_joint_optimizer.py`

The final recovered object is:

```text
src/waferqeq_compiler/a2_joint_optimizer.py
ec01a2a4c7d6d1f8bca05fd39c5e2ec4c65712cea624c983baa71c206d8af8bc
75,424 bytes; 2,083 LF line endings; final newline present
```

The canonical
[`a2_joint_optimizer` recovery receipt](../../provenance/source_blobs/a2_joint_optimizer_recovery_receipt_v1.json)
binds the verified 62,819-byte base, both complete session-log digests, all 16
ordered successful call IDs and their JSONL line numbers, the forward
context-matched patch replay method, and the final byte facts. Independent
replay reproduced the required digest exactly.

Consequently, byte-level source custody for both rectilinear receipt closures
is complete. This recovery does not change the manifest or broaden this
two-file, six-test overlay; the optimizer blob is not one of its overrides.
It also does not claim that a detached rectilinear receipt replay has been
executed and authenticates neither a historical timestamp nor a
contemporaneous Git commit.

## Remaining Git action

The repository still has no initial commit or configured author identity.
After that administrative blocker is resolved, the overlay, its manifest,
the live successor tree, and the two-lane test receipts must be committed and
externally anchored before any registered causal outcome is executed.
