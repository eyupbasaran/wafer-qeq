# Clean-clone remediation verification — 2026-07-26

## Decision

**Clean-clone behavior: PASS.** A source-only copy now completes the default
test suite without failures or errors, and the claim-critical external-artifact
tests distinguish genuine absence from malformed installed state.

**Artifact-acquired behavior: PASS on this host.** The exact local CHO105
closure and Gate E archive complete both the marked artifact slice and the full
suite. The only four skips are Windows tests that require filesystem symlink
privileges.

**Release/source closure: NO-GO.** There is still no Git commit or tag, author
identity, remote, or root project license. The external-artifact index,
retrieval mechanism, immutable storage location, and redistribution decisions
also remain open.

This was an engineering verification only. It did not invoke the Cerebras
compiler or Fabric Simulator, run a measurement campaign, change a
preregistration, or produce a scientific result.

## Tested source snapshot

The source-only copy was constructed from:

```text
git ls-files --cached --others --exclude-standard
```

It contained 459 regular files and 7,754,938 bytes. It excluded the ignored
CHO105 payload and ignored Gate E archive. Its inventory SHA-256 was:

```text
c4c475845c4ac5849d80327dd850b0f6b8273d1f21d66393bf9f54cb81d23800
```

The inventory digest is over UTF-8 records sorted by ordinal relative path:

```text
relative/path<TAB>byte_length<TAB>lowercase_file_sha256<LF>
```

This memo was added after that snapshot and is therefore not part of the
459-file inventory.

The source worktree had no `HEAD`; every candidate directory was untracked.
The symbolic branch name was `main`, but `user.name`, `user.email`, and the
remote list were empty. No root `LICENSE*`, `COPYING*`, or `NOTICE*` file was
present.

## External-artifact gate verification

The registered marker is:

```text
artifact_required: requires an external content-addressed research artifact
```

There are 29 marked tests in the full suite. With both external objects absent,
the marked slice completed with 8 passes, 21 documented skips, and no
failure/error. With the exact objects installed, all 29 passed.

### Gate E archive

Exactly four of the five tests in `tests/test_paper_evidence.py` are marked
`artifact_required`; the fifth checks source-resident claim-state metadata.
The absence predicate skips only if the path neither exists nor is a symlink.
The shared fixture verifies the archive SHA-256 before opening the tar stream.

Focused probes produced:

| Installed state | Result | Interpretation |
|---|---|---|
| Path genuinely absent | 1 passed, 4 skipped | Expected source-only behavior |
| Archive path is a directory | 1 passed, 1 failed, 3 errors, 0 skipped | Malformed presence fails closed |
| Regular file, 14,136 bytes, SHA-256 `1d6daf64487ccb1393c718489aac5ae082321be0009e5f8db682c9b3b6c23ea9` | 1 passed, 1 failed, 3 errors, 0 skipped | Wrong hash fails before tar parsing |
| Exact archive installed | 5 passed | Exact artifact accepted |

The accepted local archive was:

| Bytes | SHA-256 |
|---:|---|
| 30,082,067 | `d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f` |

The final test/config hashes were:

| Path | Bytes | SHA-256 |
|---|---:|---|
| `tests/test_paper_evidence.py` | 6,868 | `8d20430bd286be15f185ce760ff41cfea9a1c41f61226d273af00eea68e71871` |
| `pyproject.toml` | 866 | `5acfa73ac50fc68325dd5956cbe15a5846b77cb652dfa5fc9d3a1187af806d47` |

`ruff check` and `ruff format --check` both passed for
`tests/test_paper_evidence.py`.

### CHO105 closure

The three claim-critical test modules use the same fail-closed absence
predicate: a file-system object or broken symlink at the canonical dataset path
cannot be treated as absence.

The five focused dataset-dependent tests produced:

| Installed state | Result |
|---|---|
| Path genuinely absent | 5 skipped |
| Canonical path is a regular file | 3 failed, 2 errors, 0 skipped |
| Empty canonical directory | 3 failed, 2 errors, 0 skipped |
| Three-file layout with a wrong payload hash | 3 failed, 2 errors, 0 skipped |
| Exact three-file closure | 5 passed |

The accepted local closure remained:

| Path | Bytes | SHA-256 |
|---|---:|---|
| `arrays.npz` | 1,485,578 | `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83` |
| `manifest.json` | 7,098 | `2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b` |
| `source-evidence.npz` | 1,746,382 | `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74` |

The guard-module hashes were:

| Path | SHA-256 |
|---|---|
| `tests/test_experiment006_m3_geometry_batching.py` | `15bc83f39400aba3dbac743eeb8825d1286203666a8b463c4e0c8edfdc090c97` |
| `tests/test_experiment012_frontier_scheduler_a1.py` | `393103119769594484fbbb904ed92e2cdc05b18891dd77303ffd6e100c92b0d5` |
| `tests/test_experiment013_frontier_scheduler_a11.py` | `7fdae3ac56efe21454921c8c88f9ae989854caae230385bac7c4e9b2ef48690d` |

Ruff lint passed for all three. `ruff format --check` reports that all three
large test files would be reformatted; this is a nonfunctional release-hygiene
item, not an artifact-gate failure.

## Final matrices

Commands were run serially to avoid resource and worktree interference.

| Environment | Command | Result |
|---|---|---|
| Fresh 459-file source-only snapshot | `python -m pytest -q` | 437 passed, 150 skipped, 0 failed/errors in 33.63 s |
| Same source-only snapshot | `python -m pytest -q -m artifact_required` | 8 passed, 21 skipped, 558 deselected in 0.42 s |
| Exact CHO105 and Gate E objects installed | `python -m pytest -q -m artifact_required` | 29 passed, 558 deselected in 37.57 s |
| Exact objects installed | `python -m pytest -q` | 583 passed, 4 skipped, 0 failed/errors in 204.33 s |

The four installed-matrix skips were all explicit Windows capability skips:

1. E1 content-address symlink escape;
2. M3 compiled-file symlink rejection;
3. M3 compiled-tree root symlink rejection; and
4. LAMMPS export symlink rejection.

Windows returned error 1314 when symlink creation was attempted, so a real
broken-symlink probe could not be executed on this host. The lexical guard is
present, but Linux CI must execute the symlink cases before release.

Post-matrix anchor hashes remained unchanged:

| Path | SHA-256 |
|---|---|
| `experiments/006_cho105_sparse_wse/m4_sparse_schedule.py` | `7ac2b769b1ca13fe082581cf2585a7858035841071ad57bff4e9202def2c7a57` |
| `src/waferqeq_compiler/__init__.py` | `d7e52a4237076a0606677b47885abbdc5358ad23c42abcce3e1e76aa631a6bcc` |
| `src/waferqeq_compiler/scalable_v2.py` | `b8e99a953566a8d6b8a36f8d090f1d56a5b5842999b33de6b1bb391cf793bae8` |

An earlier matrix attempt detected a concurrent edit to
`m4_sparse_schedule.py` through frozen-replay mismatch. After all writers were
stopped, the file returned to the exact hash above and the final matrix passed.
Any release or confirmatory run must use an immutable commit/tag or otherwise
locked worktree; a shared mutable worktree is not an acceptable execution
environment.

## Remaining blockers and next closure actions

1. Decide and record the project-code license and the chemistry/SDK artifact
   redistribution policy. The Gate E archive contains SDK-produced ELF files,
   so its external publication requires an explicit applicable EULA review.
2. Add a reviewed, source-resident `artifact-index-v1` that binds the CHO105
   closure and Gate E archive by logical path, byte count, digest, availability,
   license status, immutable retrieval location or pinned generation recipe,
   and internal-member manifest/root.
3. Add a fetch/verifier that downloads into staging, rejects size/digest/member
   mismatches, and installs only the canonical paths. A `.sha256` sidecar alone
   is not an acquisition or preservation mechanism.
4. Run two Linux CI lanes: source-only and exact-artifact-acquired. Include the
   full suite, the marked slice, malformed-presence probes, and every symlink
   test.
5. Set the real Git author identity and remote, review the complete untracked
   inventory, add the root license, commit the accepted source state, create an
   immutable annotated tag, and externally timestamp it. Then run
   `tools/build_git_source_closure.py` against that exact tag.
6. Only after those gates pass should any preregistered confirmatory execution
   start from the frozen source and artifact closure.

The earlier source-closure audit remains authoritative for the archive member
inventory, secret/host-path scan, and redistribution analysis. This memo
supersedes only its now-remediated clean-clone test failure.
