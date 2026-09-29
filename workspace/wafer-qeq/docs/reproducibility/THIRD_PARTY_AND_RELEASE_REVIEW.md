# Third-party and release review

Date: 2026-07-28  
Machine-readable authority: [`THIRD_PARTY.json`](../../THIRD_PARTY.json)

## Decision

The current release state is **blocked**. This is an engineering provenance
and artifact-boundary record, not a legal conclusion. The owner selected
Apache-2.0 for project-owned code, recorded by the canonical root `LICENSE`
(11,358 bytes; SHA-256
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`).
That selection clears original project code under Apache-2.0; it does not
relicense or declare any unresolved data, third-party source, generated
artifact, exporter, or restricted class cleared for external distribution.

`THIRD_PARTY.json` is deliberately fail-closed:

- the root project license is `selected-owner-approved` at `LICENSE`, while
  the overall release state remains `blocked`;
- the SDK stencil fragment has immutable provenance while the LAMMPS source and authorship gaps remain `unresolved`;
- the CHO105 payload remains `restricted-local-only-pending-review`;
- the Gate E archive remains `restricted-sdk-eula-review-required`; and
- the existing mixed `dist` bundle remains `excluded-do-not-release`.

The private development source baseline may include the root license, this
inventory, documentation, tests, and reviewed project source files. Public
release remains a separate decision. No baseline or release may include an
external artifact merely because the artifact has a digest.

## Documented vendored source

The one fully byte-bound third-party component is the unmodified Cerebras SDK
examples v2.10.0 allreduce:

| Local path | Role | Bytes | SHA-256 |
|---|---|---:|---|
| `experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/layout.csl` | source | 2,059 | `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3` |
| `experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/pe.csl` | source | 39,160 | `6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb` |
| `experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/LICENSE` | Apache-2.0 text | 11,358 | `c95bae1d1ce0235ecccd3560b772ec1efb97f348a79f0fbe0a634f0c2ccefe2c` |
| `experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/NOTICE` | provenance notice | 503 | `4d11985db5d873fea6df34936daca4e69fa0e57bf10ab4a35e16aba91e7a4448` |

The notice identifies these upstream paths:

```text
sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/layout.csl
sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl
```

The public upstream repository is
`https://github.com/Cerebras/sdk-examples`, with the SDK 2.10 release tag
`rel-sdk-2.10.0`. Repository policy is to preserve both source headers, the
license, the notice, and all four byte hashes. This documented component is
not project-wide release clearance.

## Unresolved source reviews

### Cerebras four-neighbor stencil fragment

The copied/adapted route provenance is now closed against immutable tag
`v2.10.0`, commit
`4866cf330333446cb5e529e10f36be4600d1df29`. The previously cited
`rel-sdk-2.10.0` name is a mutable branch; it was observed at
`06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1`, where the relevant blobs were
identical to the immutable tag.

| Upstream object | Bytes | SHA-256 | Git blob |
|---|---:|---|---|
| `benchmarks/benchmark-libs/stencil_3d_7pts/layout.csl` | 3,895 | `3c08ef35172565394a22681a47a1377271711548186500e7d679f68c4732004c` | `00ceae0c85ca996ddb338b4c7a9f516bb79b2deb` |
| `benchmarks/benchmark-libs/stencil_3d_7pts/wse3/pe.csl` | 31,827 | `70254202cc17742aa1e2a798dc09a5b31022de6367d2e7d880e59da1a5ea0879` | `d7e514f5bf1de50873f227eaf4d3a79c62e97e48` |
| `LICENSE` | 11,558 | `1eb85fc97224598dad1852b5d6483bbcf0aa8608790dcc657a5a2a761ae9c8c6` | `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64` |

The applicable upstream license expression is `Apache-2.0`; no upstream
`NOTICE` is present. The manifest also byte-binds the source fragments:
layout lines 53--128 (2,041 bytes), PE route/queue lines 644--776 (4,711
bytes), and the first route comptime block at lines 656--776 (4,385 bytes).

The canonical local claim plus route block is
`pe_m3_allgather.csl` lines 445--527 (2,699 bytes, SHA-256
`c9a3e45e168e112e543dbb312b07bc99cf526b00ffe66aae588cce6dd0792f17`).
Its route body is adapted rather than verbatim: after formatting
normalization, the ordered 24 route/queue calls match upstream. The inventory
now binds all 17 propagated files: eight Experiment006 layouts, seven
Experiment006 PE programs, and the two horizontal-only Experiment016 CSL
files. This adds the four previously missed files
`pe_m3_snake.csl`, `pe_m4_sparse_multicast_v2.csl`, and Experiment016's
`layout.csl` and `pe.csl`.

This is source-provenance closure, not project-wide legal or release
clearance. Preserve the immutable object identities, Cerebras copyright,
Apache-2.0 attribution, and rerun the exact propagation inventory whenever a
bound CSL file changes.

### GPL-separated LAMMPS exporter

`src/waferqeq/lammps_export.py` consumes the documented
`WAFERQEQ_QEQ_SYSTEM 1` text format without importing or embedding the
exporter. The exact source is present in the sibling working tree
`../waferqeq-lammps-export`, pinned to LAMMPS commit
`c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf` and tree
`08c4aaeb98d6c8d2f8334d4eaeb5be12a0c14fc5`.

| Sibling object | Bytes | SHA-256 |
|---|---:|---|
| `src/REAXFF/fix_qeq_reaxff_export.cpp` | 9,922 | `c651e5e6fee3725a83ea79109aa5603f097bfa47beb10c0cb5bd29c33a404568` |
| `src/REAXFF/fix_qeq_reaxff_export.h` | 1,058 | `7a50eaee195f578d83c4bbb0c57b5ade4b7f6c5ef507ca1f2498a82fe73e43a8` |
| `tools/install-overlay.sh` | 998 | `89355f8b5e26fb1a74b814985886d7d52306900db8ea2763d9753634beb3363b` |
| `LICENSE` | 18,093 | `640d90f6ee401241ff62834d0d1b33f83049e99b8bfdfa04ed1b0a1635dde3e7` |
| `NOTICE` | 709 | `bdb999abe30b53a291d79841eddfcb17f4e6d6ef6a4b610747d71ba751ee35a8` |
| `FORMAT.md` | 3,554 | `599a99fcb91190515960a51a049e22877ea538b10339b640937792c4a8d74f58` |
| `README.md` | 4,265 | `a4afbba85992009a25bb9041e38f5ca660fa6f35c451e07daa327c4616be5226` |

The sibling is an initialized `main` Git repository with zero commits and no
remote. Its files are therefore working-tree facts, not an immutable external
repository object. The local files declare `GPL-2.0-only`, but the exact
license text differs from pinned LAMMPS's license bytes and remains a review
item.

The source boundary is now prepared but not immutable: exactly 23 candidate
files contain reviewable source, tests, the synthetic
`tests/fixtures/two_atom.wqeq` fixture, recipes, and documentation. Generated
exports, evidence, chemistry payloads, binaries, and logs remain excluded.
The ordinal path-plus-raw-file-SHA-256 manifest is
`3de0e3849f22745000d538a376b2cecee98b81f406c22c9d13dee2f5290b53a7`;
all 14 exporter tests and Ruff pass. This closes the fixture-ignore defect,
not the missing commit, remote, author, or license review.

Required resolution:

1. create and bind the first reviewed commit, tag, remote, and clean-clone
   inventory;
2. review the exact license bytes and machine-readable provenance inclusion
   policy, preserving the prepared 23-file boundary; and
3. keep the exporter-source decision separate from the generated-data
   decision.

### ReaxFF/QEq reconstruction

`src/waferqeq/reaxff_qeq.py` describes itself as an independent reconstruction
of the LAMMPS `fix qeq/reaxff` operator and implements exact LAMMPS numerical
conventions. The current repository has no commit history or authorship record
that is sufficient to close whether any implementation material was copied or
transliterated.

Experiment 005's generator also directly copies the upstream force field and
QEq parameter file into its ignored output and extracts an input structure
from the upstream CHO data file.

Required resolution:

1. review authorship and source records for the reconstruction;
2. record the boundary between mathematical conventions, independently
   authored implementation, and any source-covered material; and
3. review copied input, force-field, parameter, trajectory, and generated-data
   classes separately.

## Restricted and excluded artifacts

### CHO105 exact closure

The local external closure contains:

| Path | Bytes | SHA-256 |
|---|---:|---|
| `data/generated/lammps-reaxff-cho105-exact-v1/manifest.json` | 7,098 | `2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b` |
| `data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz` | 1,485,578 | `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83` |
| `data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz` | 1,746,382 | `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74` |

Its own manifest says:

```text
source_exporter_spdx = GPL-2.0-only
generated_dataset_redistribution_status = local-only-pending-review
```

The inventory does not override those fields. If payload distribution is not
approved, the release fallback is reviewed metadata plus a pinned acquisition
or generation recipe, not the NPZ bytes.

### Gate E campaign archive

The external archive is 30,082,067 bytes with SHA-256
`d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f`.
Its 1,676 members include 732 ELF files and 72 NPZ files. It contains no CSL
source and no `LICENSE`, `NOTICE`, `COPYING`, or EULA member.

The archive records:

```text
SDK release:       2.10.0
SDK image:         sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif
SDK image bytes:   3456897024
SDK image SHA-256: 4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a
```

Its SDK directory inventory names a 143,655-byte
`cerebras-software-eula.pdf`, but the EULA is neither included nor hashed.
Before any external archive release, bind the exact applicable EULA and
record a reviewed decision separately for:

- project CSL source;
- the Apache example sources;
- compiler-generated ELF and JSON trees;
- simulator logs; and
- NPZ result captures.

### Existing local distribution bundle

`dist/wafer-qeq-m4-v2-20260725.tar.gz` is explicitly excluded. It combines
project code with the Apache allreduce subtree and the complete CHO105 closure
whose manifest still says
`local-only-pending-review`.

The archive predates and does not contain the new root `LICENSE`; adding that
file retrospectively would not resolve the restricted payload or mixed-bundle
boundary.

Do not reuse this archive. Build a new source-only package containing the root
license only after the remaining artifact policies and public-release controls
are cleared.

## Baseline and release gate

The inventory's open blockers are:

1. LAMMPS exporter immutable repository/release review unresolved;
2. ReaxFF/QEq reconstruction authorship unresolved;
3. CHO105 redistribution restricted;
4. Gate E EULA review unresolved; and
5. the mixed local `dist` bundle excluded.

The former project-license blocker is closed for project-owned code only. It
does not weaken or transitively clear any blocker above. The repository's
private-development versus future-public-artifact transition also remains
subject to separate repository custody and owner release controls.

Resolving a blocker requires updating the factual evidence, reviewer, decision
date, and exact license/EULA object. Merely changing a status string is not
sufficient.

The source baseline now has a draft
[content-addressed artifact index](../artifacts/ARTIFACT_INDEX_V1.md) with
public/restricted/regenerable availability, byte counts, SHA-256 digests,
retrieval policy, semantic validation, and a complete internal manifest
contract for the Gate E archive. Both registered objects remain restricted and
have no retrieval URL, so this engineering closure does not resolve or weaken
blockers 5 or 6.

## Verification

Run:

```bash
python -m pytest -q tests/test_third_party_inventory.py
python -m ruff check tests/test_third_party_inventory.py
python -m ruff format --check tests/test_third_party_inventory.py
```

The test module:

- rejects duplicate JSON keys and unknown schema fields;
- validates canonical repository-relative paths;
- verifies size and SHA-256 for every installed local object;
- requires every source-resident object to exist;
- allows an external object to be absent, but rejects a malformed, symlinked,
  wrong-size, or wrong-hash installed object;
- verifies the Apache source headers, license, notice, and provenance hashes;
- verifies the canonical root Apache-2.0 license bytes and scoped clearance;
- keeps unresolved source reviews and restricted artifacts blocking;
- checks the installed CHO105 manifest's own restriction fields;
- checks Gate E member-class counts without inspecting scientific outcomes;
  and
- verifies that the existing mixed distribution bundle remains excluded.
