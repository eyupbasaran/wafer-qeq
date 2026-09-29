# WaferQEq artifact index v1

## Status and purpose

The normative index is
[`evidence/artifact-index-v1.json`](../../evidence/artifact-index-v1.json).
Its current `release_state` is `draft`. It is a content-addressed contract for
claim-critical files omitted from the Git source tree, not evidence that those
files may be redistributed.

The structural schema is
[`artifact-index-v1.schema.json`](artifact-index-v1.schema.json). The Python
implementation in `waferqeq_artifacts` is authoritative for canonical ordering,
duplicate-key rejection, dependency semantics, filesystem safety, exact
content verification, and semantic validation that JSON Schema cannot fully
express.

The index intentionally contains no Git commit, tree, tag, or timestamp
receipt. Embedding those values would create a circular source seal because
the index is itself part of the Git tree. A separate external receipt must bind
the final index SHA-256 to the tagged Git closure.

## Registered release-critical artifacts

| Artifact ID | Installed path | Exact bytes | Content root | Availability |
| --- | --- | ---: | --- | --- |
| `chemistry.lammps-reaxff-cho105-exact-v1` | `data/generated/lammps-reaxff-cho105-exact-v1` | 3,239,058 | inventory SHA-256 `e52e7b9c4b3aaec957b6bd85ba01e320f564b7b758eda6986bc8012d78f9c7cf` | restricted; local-only pending review |
| `evidence.gate-e.geometry-batching-campaign-v4` | `evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz` | 30,082,067 | outer SHA-256 `d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f` | restricted; SDK/EULA review required |

The CHO105 entry binds all three and only three files, their sizes and
SHA-256 digests, a canonical inventory digest, the manifest-to-payload digest
links, and both chemistry/source-evidence semantic loaders.

The Gate E entry binds the outer archive before parsing it. It then audits all
1,676 tar members without extraction, rejects links and special files, checks
1,366 regular files and 310 directories, rehashes all 1,365 entries in the
internal checksum manifest, and directly binds `result.json` and the corrected
campaign verification.

Verification of one artifact ID does not recursively verify its dependency
entries. A claim workflow must explicitly verify every dependency; the
protected CI lane verifies CHO105 and Gate E separately before running tests.

## Commands

Install the `src/`-layout package once in a fresh checkout:

```bash
python -m pip install -e ".[dev]"
```

Validate only the source-resident index:

```bash
python -m waferqeq_artifacts check-index \
  --index evidence/artifact-index-v1.json
```

Verify already installed artifacts:

```bash
python -m waferqeq_artifacts verify \
  --index evidence/artifact-index-v1.json \
  --root . \
  --artifact-id chemistry.lammps-reaxff-cho105-exact-v1

python -m waferqeq_artifacts verify \
  --index evidence/artifact-index-v1.json \
  --root . \
  --artifact-id evidence.gate-e.geometry-batching-campaign-v4
```

Install an exact object supplied through an independently authorized local
channel:

```bash
python -m waferqeq_artifacts install \
  --index evidence/artifact-index-v1.json \
  --root . \
  --artifact-id ARTIFACT_ID \
  --from /path/to/exact/source
```

Installation is private-staged, verified before and after the atomic
no-replace operation, and never merges with or overwrites an existing target.
For a file-set, `--from` names its exact source directory. For an opaque
archive, it names the exact archive file.

`fetch` uses only immutable HTTPS locations encoded in the index:

```bash
python -m waferqeq_artifacts fetch \
  --index evidence/artifact-index-v1.json \
  --root . \
  --artifact-id ARTIFACT_ID
```

Both current entries have empty source arrays. Therefore both fetch commands
fail before network access or filesystem mutation. Do not add a URL until the
corresponding redistribution review is approved and the URL serves the exact
indexed bytes.

## Fail-closed contract

Index loading rejects:

- malformed UTF-8 JSON, BOMs, nonfinite numbers, duplicate keys, unknown keys,
  missing keys, unsorted or duplicate identities, and dependency cycles;
- non-ASCII, absolute, backslash, drive-qualified, traversal, or
  noncanonical POSIX paths;
- inconsistent byte totals, inventory roots, digest syntax, public-status
  declarations, and archive type counts; and
- unknown semantic validators or references to absent members.

Verification and installation reject:

- symlink or Windows reparse-point roots, parents, members, sources, targets,
  and archive members;
- partial or extra file-set members, wrong bytes, broken digest cross-links,
  or chemistry payloads rejected by the versioned semantic loaders;
- duplicate, case-colliding, escaping, linked, special, missing, extra, or
  wrongly typed tar members, and incomplete internal-manifest coverage;
- redirects, oversized or undersized responses, wrong HTTPS payloads, and
  unindexed acquisition locations, including indexed URLs whose review state
  is still `pending` or `denied`; and
- merge, overwrite, partial-target, concurrent-install, or non-atomic
  installation states.

Archive verification hashes the outer file before and after parsing the tar
from the same held descriptor and rebinds the final pathname identity.
File-set verification copies exact bytes through held descriptors into a
private snapshot; cross-links and semantic loaders run only on that snapshot,
then every source member is rehashed and rebound before success.

The public Linux CI separately requires its four dedicated symlink safety
tests plus the artifact-manager symlink regression to pass without skips and
exercises seven malformed-presence states in disposable source copies. All
third-party Actions use full commit SHAs, and Python/build/test dependencies
come from the hash-locked Python 3.11.15 closure under `requirements/`. The
artifact-acquired lane is manual and environment-gated; it cannot be enabled
by a pull request or by supplying a workflow URL.

## Known coverage gaps

The following objects are deliberately not represented as available
release-critical artifacts:

- The earlier Gate D checksum manifest is 9,680 bytes with SHA-256
  `285280e1e2f4d94c0a0f964622942bab9c7077c59f221a2615e1d547e352cffe`
  and 98 lines, but its 42 omitted raw files (1,084,788 bytes) have no reviewed
  acquisition bundle.
- The pentane generated directory has 11 files, 104,659 bytes, and canonical
  inventory SHA-256
  `d06cf3c841fbf38d5706d831f494ae05d2b310a881bde05b1bb50afebe2b3e1e`.
  Including the raw force-field file gives 12 files and 112,818 bytes. Its
  redistribution review and exact acquisition path remain unresolved.
- Historical Gate E amendment repair archives are transport/debugging
  material, not registered scientific inputs. The existing `dist/` bundle is
  explicitly excluded from release.

These gaps must remain visible; they must not be converted to a nominal
`available` state without exact bytes, provenance, and review.

## Release and source-seal gate

The release audit in
[`THIRD_PARTY_AND_RELEASE_REVIEW.md`](../reproducibility/THIRD_PARTY_AND_RELEASE_REVIEW.md)
remains fail-closed. SDK stencil provenance is immutable and byte-bound. The
project license, separated LAMMPS exporter release closure, CHO105
redistribution decision, and Gate E SDK/EULA decision are unresolved.

After those decisions and the user's real Git identity are available:

1. create the source-only commit and annotated tag;
2. build the deterministic Git-object closure with
   `tools/build_git_source_closure.py --tag TAG --output OUTPUT`;
3. bind the commit, tree, tag name, tag object/signature, source-closure
   digest, artifact-index digest, dependency lock, third-party inventory
   digest, and environment manifest in a separate receipt;
4. obtain an independently verifiable external timestamp over that receipt;
   and
5. test receipt reconstruction from a clean Linux clone.

No Experiment 014/015 confirmatory run, future-beacon query, or held-out
inspection is authorized by the draft index alone.
