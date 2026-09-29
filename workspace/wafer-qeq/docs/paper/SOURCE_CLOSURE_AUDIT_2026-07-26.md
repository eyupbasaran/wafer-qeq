# WaferQEq source-closure and artifact audit

Date: 2026-07-26  
Scope: prospective first commit only; no experiment was run and no ignored
artifact was copied, force-added, or modified.

## Decision

Do not publish or seal the first commit yet. The source tree is close to being
commit-ready, but three blockers remain:

1. there is no project license, Git author identity, remote, commit, or tag;
2. a clean source-only copy cannot pass the default test suite because the
   claim-critical CHO105 dataset is ignored; and
3. the 30 MB Gate E archive contains Cerebras-SDK-produced ELF files whose
   redistribution status has not been reviewed.

The correct closure is two-layered: a tagged Git source closure plus a separate
content-addressed artifact index. A Git tree hash alone cannot close ignored
chemistry payloads, raw simulator evidence, SDK/toolchain state, or an LFS
object.

## Inventory snapshot

The repository currently has no `HEAD`; every candidate path is untracked. In
the pre-memo snapshot, the default nonignored candidate set contained 458 files
and 37,975,532 bytes (36.216 MiB). This memo adds one file. The ignored snapshot
contained 769 files and 41,533,297 bytes (39.609 MiB); that total is volatile
because it includes caches.

The default commit candidate includes source, tests, documentation,
preregistration/specification files, curated JSON/log evidence, the vendored
Apache-2.0 Cerebras allreduce example with its `LICENSE` and `NOTICE`, three
small historical fix archives, and this large archive:

| Candidate | Bytes | SHA-256 | Audit observation |
|---|---:|---|---|
| `evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz` | 30,082,067 | `d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f` | 1,676 members, including 732 ELF and 72 NPZ files; no `data/`, force-field, or chemistry-payload path was found |

That single archive is 79.2% of the candidate bytes. Its SDK inventory names a
Cerebras software EULA and binds the 2.10.0 SDK container by hash, but the
container itself is not in the archive. Generated ELF redistribution therefore
needs an explicit SDK/EULA review.

The default commit omits the following important classes:

| Omitted class | Files / bytes | Cause | Closure importance |
|---|---:|---|---|
| Canonical `lammps-reaxff-cho105-exact-v1` | 3 / 3,239,058 | `data/generated/` | Claim-critical: required by Experiments 012 and 013 and two geometry-qualification tests |
| CHO105 prehardening and replay copies | 6 / 6,476,922 | `data/generated/` | Not independently claim-critical; both reuse the canonical NPZ payload hashes and mainly preserve conversion history |
| Pentane-17 generated tree plus copied raw force field | 12 / 112,818 | `data/generated/`, `data/raw/`, `*.npz` | Claim-conditional for Experiment 005; redistribution remains unreviewed |
| Gate D raw simulator logs/configs/captures | 42 / 1,084,788 | `sim.log`, simulator-output rules, `*.npz` | Claim-supporting audit trail; retained `ARTIFACTS.sha256` binds every omitted file |
| Experiment result/build trees | 558 / 24,545,012 | `experiments/*/results/` and simulator-output rules | Mostly generated, duplicated, or superseded; curate only evidence needed by retained claims |
| Distribution archives | 2 / 1,729,889 | `dist/` | Packaging output, not source |
| Python/test/tool caches | volatile | cache and `*.pyc` rules | Disposable |

The canonical CHO105 closure is exact:

| File | Bytes | SHA-256 |
|---|---:|---|
| `manifest.json` | 7,098 | `2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b` |
| `arrays.npz` | 1,485,578 | `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83` |
| `source-evidence.npz` | 1,746,382 | `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74` |

Both frozen runners enumerate exactly these three names and verify these
digests. The tracked Gate D `ARTIFACTS.sha256` is 9,680 bytes with SHA-256
`285280e1e2f4d94c0a0f964622942bab9c7077c59f221a2615e1d547e352cffe`;
it binds all 42 omitted Gate D raw files but does not make their bytes
available.

## Clean-clone behavior

A temporary source-only copy was built from a 454-file nonignored snapshot,
with no ignored dataset or result tree. `python -m pytest -q` completed in
37.45 seconds with:

```text
412 passed, 128 skipped, 4 failed, 13 errors
```

The failures are deterministic source-closure defects, not environment noise:

- two tests in `test_experiment006_m3_geometry_batching.py` call the absent
  CHO105 dataset without an artifact-required guard;
- the Experiment 012 replay fixture produces five setup errors and its default
  CLI replay test fails because it requires the exact three-file dataset; and
- the Experiment 013 replay fixture produces eight setup errors and its default
  CLI replay test fails for the same reason.

Other dataset-dependent tests skip explicitly. Copying only `manifest.json`
would not repair this result: loaders need `arrays.npz`, while the frozen
runners require the directory to contain exactly all three files.

A release gate should require two clean environments:

1. **source-only CI:** the default suite has zero failures and zero errors,
   with every external-artifact test explicitly marked and skipped with one
   documented reason; and
2. **artifact-acquired CI:** a fetch/generation step verifies all three hashes,
   then the complete suite and the Experiment 012/013 CLI replays pass.

Do not silently weaken checksum verification or replace the payload with a
synthetic fixture. Separate `artifact_required` tests from unit tests, and make
the acquisition command and expected skip count part of the release record.

## Licensing and redistribution boundary

- No root `LICENSE`, `COPYING`, or `NOTICE` exists. The README itself says a
  project license must be selected before external distribution.
- The vendored allreduce files match their preserved `NOTICE` hashes:
  `layout.csl` is
  `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3`
  and `pe.csl` is
  `6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb`.
- Chemistry manifests label the source exporter or copied source artifacts
  `GPL-2.0-only` and the generated dataset
  `local-only-pending-review`. Do not publish the force field, parameter file,
  raw trajectory, exporter, or generated NPZ payload until that review is
  complete.
- The Gate E archive has no raw chemistry payload, but its compiled ELFs are
  SDK products. Do not assume that the Apache license for the allreduce example
  grants redistribution rights for compiler output or linked SDK/runtime
  material.

These are release blockers, not a legal conclusion. Record the reviewer,
decision date, applicable license/EULA version, and allowed artifact classes.

### Metadata-only CHO105 manifest

Yes, the 7,098-byte canonical manifest is a good candidate for an exact,
reviewed metadata-only copy under a location such as
`evidence/manifests/chemistry/lammps-reaxff-cho105-exact-v1/manifest.json`,
without either NPZ payload. Repository documentation already states that the
manifest, recipe, validation method, and checksums can be reviewed without
redistributing the local payload. A targeted scan found no secret or host path.

Make that copy only after the redistribution review records that metadata is
publishable. Preserve its bytes and hash, label the surrounding index
`metadata_only=true` and `payload_available=false`, and keep it outside
`data/generated/`. It supports provenance review but does not make a clean
clone executable.

## Recommended public artifact architecture

Track one canonical `artifact-index-v1.json` in the source repository. Each
entry should include:

- logical ID, schema/version, byte count, media type, and SHA-256;
- `public`, `restricted`, or `regenerable` availability;
- license/SPDX or explicit review status;
- immutable retrieval URL(s) or a pinned generation recipe;
- source commit, tree, tag, and source-closure SHA-256;
- dataset, SDK/container, compiler, and experiment/preregistration hashes; and
- an internal member manifest/root hash for every archive.

Store immutable payloads by digest, for example
`sha256/d0/f4/...e297f`, in a DOI-bearing or institutional artifact repository.
Publish a small verifier/fetcher that downloads to a staging directory,
rejects a size or digest mismatch, verifies archive members, and only then
installs the exact logical layout. If chemistry redistribution is denied,
publish the pinned acquisition/generation and validation recipe, not the
payload, and report that independent reproduction requires the upstream
licensed source.

Use separate objects for (a) chemistry data, (b) raw simulator captures/logs,
and (c) compiled SDK artifacts. This allows a public source release even if the
third class remains access-controlled.

## Archive and LFS recommendation

Prefer an external content-addressed evidence object over Git LFS for the
30,082,067-byte Gate E archive. It is immutable run evidence, dominates every
clone, and has unresolved SDK redistribution status. Keep only its reviewed
index entry, digest, size, member-root hash, and retrieval policy in Git.

LFS is acceptable as a private preservation bridge only after the SDK review,
but it is not a closure by itself: the Git closure hashes the LFS pointer, so
the artifact index must separately bind and test retrieval of the LFS object.
The three 76--79 KB fix archives duplicate files already present in the source
tree and do not merit LFS; retain them externally as migration evidence or omit
them from the baseline after a content comparison. The ignored 1.73 MB `dist`
archive is also packaging output, not baseline source.

## Exact seal gates

No registered run should begin until all gates below pass:

1. Stop concurrent writers and freeze an explicit path allowlist.
2. Select the project license; document GPL separation, Apache NOTICE
   preservation, chemistry-data review, and Cerebras SDK artifact decision.
3. Configure the real Git author name/email and the intended remote.
4. Review `git status --short`, nonignored and ignored inventories, maximum
   file sizes, archives, secrets/credentials, host paths, and personal data.
   Every omitted claim input must have a content-addressed index entry.
5. Decide the Gate E archive and historical-fix-archive disposition before
   staging. Do not use `git add -f` as a substitute for an artifact policy.
6. Make source-only CI pass with zero failures/errors, then acquire the exact
   CHO105 closure and make the full suite and frozen CLI replays pass.
7. Run Ruff and all focused frozen-hash, preregistration, evidence, and
   third-party NOTICE checks. Run `git diff --cached --check`, inspect
   `git diff --cached --name-status`, and compare the staged inventory with the
   allowlist.
8. Commit only the reviewed index, source, tests, docs, and permitted evidence.
   Create an annotated (preferably signed) tag and require a clean worktree.
9. Run `tools/build_git_source_closure.py` against that exact tag to an
   external output path, generate it twice, require byte identity, and bind its
   SHA-256 plus the tag/commit in the external timestamp receipt.
10. Resolve and verify every artifact-index object in a fresh clone before
    authorizing the first registered experiment.

The closure tool is suitable for its narrow role. Its 8 focused tests pass and
Ruff passes. It hashes raw Git blobs, records modes and symlink targets,
requires the named tag to resolve to the requested commit, and rejects
submodules/special members. Current tool SHA-256 is
`c6cbaea2c0282659d4ef97dd103f49631c643b1a222f89301ea5d8a2fa793338`.
It intentionally ignores dirty, untracked, and ignored files; therefore the
inventory and external-artifact gates above are mandatory. It also records the
tag name and resolved commit, not the annotated tag object/signature, so bind
the tag object or signature separately in the timestamp receipt.
