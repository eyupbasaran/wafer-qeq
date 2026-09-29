# Phase-0 engineering verification

Date: 2026-07-26

## Decision and scope

The local Phase-0 engineering implementation is complete enough to define a
reproducible, fail-closed source and external-artifact contract. It is **not**
a releasable or immutable scientific baseline yet.

**Release/source closure remains NO-GO.** The repository still lacks the
user's real Git author identity, a selected project license, an initial
commit, an annotated tag, an independently verifiable external timestamp,
and execution evidence from the required Ubuntu 24.04 CI lanes.

No confirmatory scientific experiment was run as part of this engineering
closure. In particular, this work did not run Experiment 014 or 015, query a
future randomness beacon, generate or inspect a held-out cohort, launch the
Fabric Simulator, or produce a physical WSE-3 measurement. The counts below
are software and artifact-contract tests only.

## Implemented controls

### Content-addressed external artifacts

The normative draft index is
[`evidence/artifact-index-v1.json`](../../evidence/artifact-index-v1.json),
with its structural schema at
[`docs/artifacts/artifact-index-v1.schema.json`](../artifacts/artifact-index-v1.schema.json).
The standalone `waferqeq_artifacts` package and
[`tools/fetch_artifact.py`](../../tools/fetch_artifact.py) provide strict
index validation, installed-object verification, local atomic installation,
and indexed retrieval.

The index registers exactly these release-critical external objects:

| Artifact ID | Installed bytes | Bound content |
| --- | ---: | --- |
| `chemistry.lammps-reaxff-cho105-exact-v1` | 3,239,058 | Three-file inventory root `e52e7b9c4b3aaec957b6bd85ba01e320f564b7b758eda6986bc8012d78f9c7cf` |
| `evidence.gate-e.geometry-batching-campaign-v4` | 30,082,067 | Outer archive SHA-256 `d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f` |

Both entries remain restricted, pending review, and have no retrieval URL.
`fetch` therefore fails before network access or filesystem mutation. Adding
a URL alone is insufficient: a pending or denied review state also blocks
retrieval.

Verification is fail-closed for malformed JSON, unknown fields, unsafe or
colliding paths, symlinks and Windows reparse points, partial or extra
members, wrong sizes or hashes, broken cross-links, semantic-loader failures,
unsafe archive members, and overwrite or merge attempts. Verification of one
artifact does not recursively verify dependencies; protected workflows
verify the CHO105 and Gate E objects separately.

Adversarial review found an archive time-of-check/time-of-use gap in an
earlier implementation, where the outer path was hashed and then reopened.
The final verifier parses and hashes through the same held descriptor,
rebinds final path identity, uses a private file-set snapshot for semantic
checks, and rehashes and rebinds source members before success. The artifact
manager was moved to the standalone `waferqeq_artifacts` package so that this
engineering addition did not alter the frozen `src/waferqeq` evidence tree.

### Third-party and release boundary

[`THIRD_PARTY.json`](../../THIRD_PARTY.json) and
[`THIRD_PARTY_AND_RELEASE_REVIEW.md`](THIRD_PARTY_AND_RELEASE_REVIEW.md)
provide a tested, fail-closed source and artifact inventory. The current
release state is `blocked`.

The recorded blockers are:

1. project license unselected;
2. LAMMPS exporter immutable repository/release review unresolved;
3. ReaxFF/QEq reconstruction authorship unresolved;
4. CHO105 redistribution restricted;
5. Gate E SDK/EULA review unresolved; and
6. the existing mixed `dist` bundle excluded from release.

The Cerebras SDK stencil fragment is now bound to immutable tag `v2.10.0`,
commit `4866cf330333446cb5e529e10f36be4600d1df29`, exact source and
license blobs, and all 17 propagated local CSL files. This factual
provenance closure is not project-wide release clearance.

The artifact index records exact bytes and policy; it does not grant
redistribution rights or resolve these blockers.

### Generated-output boundary

The initial source candidate was audited for unreferenced local diagnostics
and host-generated results. The earlier Phase-0 snapshot contained 486 files
and 8,054,982 bytes. That count is historical: subsequent A2 trust/runner,
Experiment016, and acceptance-plan source additions expanded the candidate.
Immediately before the final status-record edits, the canonical nonignored
inventory contained 524 files and 8,846,053 bytes with inventory SHA-256
`15062990aa434c4e4c031d592025fbfa6b5b8e142e7a3355786982ef25fb1448`.
The status edits themselves are not part of that pre-record digest. No audited
local output was deleted.

The top-level `results/` tree is now excluded from source closure. Its two
unreferenced host-generated records are reproducible from reviewed runners;
one also embeds the developer's absolute Windows path. If either record later
becomes claim evidence, it must be regenerated portably, moved to a canonical
evidence location, hash-bound, and covered by an independent replay test.

Two generated diagnostic artifacts are excluded by exact anchored paths: a
JUnit XML file containing host, user, temporary-path, and timestamp metadata;
and an amendment-3 qualification copy that is byte-identical to the canonical
record at
`experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_HOST_QUALIFICATION.json`
(SHA-256
`7b8abe3ec7538a1f2c9e02a76f06e93155d6cb87370f534dc2bb937685148207`).
The two reusable Python diagnostic utilities remain source candidates and are
explicitly labeled non-evidence in [`diagnostics/README.md`](../../diagnostics/README.md).

### Dependency and CI closure

The Linux source-validation environment is pinned to Ubuntu 24.04 x86-64 and
CPython 3.11.15. Hash-locked requirements separately cover the build
bootstrap and the public development/formal dependency graph:

- `requirements/linux-py311-build.txt`, SHA-256
  `63595c7056e71add409997ff1d8560fe65ebc714cb71419236fea36b25303b98`;
- `requirements/linux-py311-dev-formal.txt`, SHA-256
  `e31e607566f921de7536188634efdf89ffb7e970f4c67258e0719c51b33a5699`;
- `requirements/uv-linux-x86_64.txt`, pinning `uv==0.11.32`.

The locked graph uses NumPy 2.4.6, SciPy 1.17.1, pytest 9.1.1, Ruff 0.16.0,
pip 26.1.2, setuptools 83.0.0, and wheel 0.47.0, with a
2026-07-26T00:00:00Z package cutoff. Cross-target resolution and wheel
hash verification covered all 11 required wheels. This new CI closure does
not retroactively replace the environment recorded for earlier numerical
evidence.

[`python.yml`](../../.github/workflows/python.yml) defines:

- a Linux source-only closure;
- a Linux no-skip symlink safety contract;
- seven malformed external-artifact states in disposable copies; and
- a manual, environment-gated exact-artifact lane that cannot be enabled by a
  pull request or workflow-supplied URL.

All third-party Actions are pinned to full commit SHAs:

- `actions/checkout@11d5960a326750d5838078e36cf38b85af677262`
  (`v4.4.0`);
- `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065`
  (`v5.6.0`); and
- `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02`
  (`v4.6.2`).

The workflow definition and locks are implemented, but no Ubuntu 24.04
runner has executed them. Windows-hosted success cannot substitute for the
Linux symlink, install, and environment contracts.

## Earlier recorded local verification (historical)

The earlier local Windows verification matrix, before the latest A2 and
Experiment016 compile-wrapper changes, was:

| State and command scope | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| Complete exact-artifact suite | 871 | 6 | 0 |
| Complete disposable source-only suite | 722 | 155 | 0 |
| Exact-artifact `artifact_required` slice | 29 | 0 | 0 |
| Source-only `artifact_required` slice | 8 | 21 | 0 |

The six exact-artifact skips were expected Windows symlink-capability skips.
The 155 source-only skips were explicit absence behavior for external
artifacts; malformed presence is required to fail rather than skip. The
source-only marker contract specifically requires the 8-pass/21-skip split,
and the acquired marker contract requires all 29 tests to pass.

Additional local checks recorded:

- strict JSON Schema Draft 2020-12 and authoritative index validation passed;
- deep CHO105 and Gate E verification passed;
- disposable atomic installation, post-install verification, and
  no-overwrite behavior passed for both artifacts;
- Ruff lint passed for the repository;
- format checks passed for the nine new or modified Python paths; and
- the candidate source secret scan found no private-key, AWS, GitHub, OpenAI,
  or Slack token match.

That earlier tree also passed 40 focused Experiment016 source-contract tests,
65 focused A2 activation/budget/runner tests, and repository Ruff. No `cslc`,
Fabric Simulator, worker process, privileged cgroup integration, or physical
WSE was invoked. The A2 receipts remain structurally evidence-ineligible.

The protected scientific-source hashes were rechecked unchanged:

- `experiments/006_cho105_sparse_wse/m4_sparse_schedule.py`:
  `7ac2b769b1ca13fe082581cf2585a7858035841071ad57bff4e9202def2c7a57`;
- `src/waferqeq_compiler/__init__.py`:
  `d7e52a4237076a0606677b47885abbdc5358ad23c42abcce3e1e76aa631a6bcc`;
- `src/waferqeq_compiler/scalable_v2.py`:
  `b8e99a953566a8d6b8a36f8d090f1d56a5b5842999b33de6b1bb391cf793bae8`;
  and
- the frozen `src/waferqeq` tree:
  `5aca755dc1408bf35e02f59bfe5f9faa8aaa66977411a9e971b269453e86ece2`.

## Current local verification addendum

After the fixed-tree A2 oracle, development portfolio certifier, Theorem 3
repair, and Experiment016 compile-wrapper v2 hardening, the current local
Windows matrix is:

| State and command scope | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| Complete acquired-artifact worktree | 939 | 7 | 0 |
| Fresh disposable source-only snapshot | 790 | 156 | 0 |
| Acquired `artifact_required` slice | 29 | 0 | 0 |
| Source-only `artifact_required` slice | 8 | 21 | 0 |

The full acquired-artifact worktree completed in 236.17 seconds. All seven
skips were explicit Windows symlink-capability skips. The independently
reverified acquired marker slice completed in 37.98 seconds, and its exact
29-pass/zero-skip JUnit contract passed.

The disposable copy was built from
`git ls-files --cached --others --exclude-standard`, after rejecting unsafe,
nonregular, and reparse-point members and verifying every copied file hash. It
contained 534 regular files and 9,102,614 bytes. The canonical inventory
SHA-256 over sorted
`relative/path<TAB>byte_length<TAB>lowercase_file_sha256<LF>` records was:

```text
6d52d51f2cb8fdb27e80116d840de61f61aed89422231a0cce127c826d91a0a1
```

The host snapshot path was
`<system-temporary-directory>\wafer-qeq-source-only-20260726-5cc5b0bfa4cf`.
The ignored external artifacts and caches were absent; the source-resident
artifact index and explicit absence contract passed. The complete source-only
suite completed in 74.03 seconds, and its 790-pass/156-skip/zero-failure JUnit
contract passed. The exact source-only marker contract also passed with 8
passes and the registered 21 artifact-absence skips. This addendum and the
corresponding current-status update were written after the snapshot and are
therefore not members of its 534-file byte inventory.

Repository-wide Ruff passed. The three protected file hashes and the frozen
12-file `src/waferqeq` Python-tree digest were recomputed and exactly matched
the values above. The focused A2 joint slice passes 28 tests, the fixed-tree
oracle passes 24 focused and 39 broader tests, the broader A2/fixed-tree family
passes 214 tests, and a selected adversarial replay passes 16 tests with 27
deselected. The compile-wrapper-v2 hardening slice passes 18 tests with one
expected Windows symlink-capability skip.

These are still local source-contract checks. No `cslc`, Fabric Simulator,
physical WSE, confirmatory A2, or chemistry campaign was run. The immutable
baseline, external activation authority, Ubuntu 24.04 lanes, trusted
compile-tree auditor, and runtime custody remain open NO-GOs.

## Required closure sequence

Before any new confirmatory or held-out scientific run:

1. obtain the user's real Git author name and email;
2. select the project license and resolve or explicitly exclude each
   redistribution and third-party blocker;
3. review the final source inventory, then create the initial commit and
   annotated baseline tag;
4. bind the commit, tree, tag, artifact-index digest, dependency locks,
   third-party inventory, and environment manifest in an external receipt;
5. obtain an independently verifiable timestamp over that receipt;
6. run and retain evidence from the Ubuntu 24.04 source-only,
   symlink-contract, and malformed-presence lanes;
7. after authorized artifact acquisition is configured, run and retain the
   protected exact-artifact lane with zero Linux skips; and
8. only then activate and execute the separately frozen scientific protocol.

Until this sequence closes, the Phase-0 result supports engineering
readiness only. It must not be described as a publishable result, a scalable
algorithm result, a Fabric Simulator result, or WSE-3 performance evidence.
