# VM storage review — 11 September 2026

## Update: approved removal completed

Following the user's explicit approval, only the two verified remote stream
copies listed below were removed on 11 September 2026, at approximately
14:28 UTC (17:28 Istanbul). The original read-only review follows unchanged.

- Fresh local hashes of both complete streams and both metadata files matched
  the preserved retrieval manifest before the cleanup SSH connection.
- Fresh remote hashes, sizes, owner, single-link status and prior inode/device
  identities matched. Both files passed all checks before either unlink.
- A privileged **read-only** open-file census inspected 175 processes, finding
  no open descriptors for either target and no scan errors. Deletion itself
  ran as the ordinary `ubuntu` user.
- The operation used one SSH process, exited 0, and returned explicit removal
  events and successful completion evidence. There was no retry.
- Exactly `simfab_traces/stream0` and `simfab_traces/stream1` were unlinked from
  `/home/ubuntu/qeq-halo-generic-spmv-20260910-v1`. All other directory entries
  remained; the two remote metadata hashes were verified unchanged afterward.
- Local archived streams and metadata were preserved. The SDK archive, old
  30.8 GB traces, other experiment files and user documents were untouched.
- Available space increased by **5,214,834,688 bytes**, from 1,017,663,488 to
  **6,232,498,176 bytes (6.23 GB)**. No experiment was launched.

Evidence: `cleanup-launch-v1/local-verification.json`, `intent.json`,
`stdout.jsonl`, `stderr.txt` and `result.json`. The earlier read-only findings
describe the state before this approved cleanup.

## Scope and result

Read-only inspection of `ubuntu@13.48.56.68`, observed hostname
`ip-172-31-47-234`, using three completed SSH processes. No remote files
were written, deleted, moved, or compressed. No experiment was launched.
This review identifies candidates; it does not authorize deletion.

The initial filesystem snapshot showed 102,888,095,744 bytes total,
101,853,663,232 bytes used and 1,017,655,296 bytes available. All GB values
below are decimal. Directory totals can overlap and must not be added.

## Prioritized candidates

| Candidate | Size | Evidence and recommendation |
|---|---:|---|
| Two generic-SpMV trace streams listed below | 5.215 GB logical; 5.215 GB allocated | Both local files were freshly hashed, and both remote files were freshly hashed. Every size and SHA-256 matches the preserved retrieval manifest. These are redundant **remote copies of archived evidence**, the strongest removal candidate. Preserve local files and all remote metadata. Obtain explicit approval before removing these two remote files. |
| Downloaded Cerebras SDK installation archive | 3.431 GB | The installed SDK image is in a separate directory. The download archive is a possible secondary candidate; its current use and installation/archive equivalence were not verified. Retain unless separately approved and checked. |
| Old `wafer-qeq/simfab_traces/stream0` and `stream1` | 30.826 GB combined logical | Large scientific trace files. Equivalent local backups were not established; the corresponding direct local paths do not exist. This does not exclude copies elsewhere. Preserve pending provenance and archival review. |
| Old experiment worktree/results traces | Several GB | Some pairs share sizes and modification times, but contents were not compared. They are duplicate candidates, not verified duplicates. Preserve pending verification. |

### Verified archived pair

Remote directory:
`/home/ubuntu/qeq-halo-generic-spmv-20260910-v1/simfab_traces/`

Local preserved directory:
`C:/Users/eyupa/Documents/Cerebras 2/overnight_research_20260910/generic_spmv_v1/device-evidence-v1/simfab_traces/`

| File | Logical bytes | SHA-256 |
|---|---:|---|
| `stream0` | 2,523,801,936 | `29efd0740a9a98a91e945dea634c43cc9ba75d2a87105f2e27cfef707cc9e4de` |
| `stream1` | 2,691,022,568 | `aa2022af1e09b32136fec25e23fe6f265b7bde79a300eb09591c8b70b47761eb` |

Original manifest:
`overnight_research_20260910/generic_spmv_v1/device-evidence-v1/retrieval_manifest.json`.
Local hashes were recomputed using PowerShell `Get-FileHash` during this review.
The remote files were regular files with one hard link each and stable identities,
sizes and timestamps throughout hashing. Their combined allocated size is
5,214,834,688 bytes. Only these two files are in the verified removal-candidate
set; the containing directory and metadata are excluded.

No reference to this experiment namespace was found in the readable same-UID
process cwd/executable/open-file scan. However, three processes returned permission
errors and 164 other-UID processes were not inspected. This is **not** proof that
no process can be using the files. Any later approved deletion should recheck
exact paths, current file identity, preserved copies and active-use concerns.

### Other exact paths

SDK download candidate:
`/home/ubuntu/software/cerebras/downloads/Cerebras-SDK-2.10.0-sdk-202604101435-4586d3f0d8.tar.gz`

Installed SDK image, **preserve**:
`/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif`

Old traces, backup unverified, **preserve**:
`/home/ubuntu/wafer-qeq/simfab_traces/stream0` (14,502,940,214 bytes),
`/home/ubuntu/wafer-qeq/simfab_traces/stream1` (16,322,891,030 bytes).

## Protected assets and limits

- Preserve installed SDK, helpers, pinned LAMMPS dependencies, source trees,
  run manifests, results, validation records, and user documents/presentations.
- Preserve the new temporal-source namespace. Its retrieved evidence and its
  non-retrieved exact exporter binary/build tree have different custody status;
  the whole namespace cannot be classified as disposable.
- Runner updates and repeated old environments need separate active-use and
  provenance checks. Their age alone does not establish that they are unused.
- Cache space is relatively small: approximately 97 MB in the user's cache;
  it does not explain the capacity problem.
- Some privileged system directories were inaccessible in the overview.
  The focused home-directory scan completed without errors (142,708 records).
- Removing only the verified pair would theoretically raise available space
  to approximately 6.23 GB if everything else stayed unchanged. No space has
  actually been reclaimed by this review.

## Captured evidence

- `overview-v1/`: filesystem and top-level directory usage; SSH exit 0.
- `details-v1/`: focused directory/file inventory; SSH exit 0, `du` exit 0.
- `copy-check-v1/`: remote hashes, identity stability and bounded process scan;
  SSH exit 0, `all_trace_copies_match: true`.

Each directory contains an exclusive launch intent, captured output and terminal
result. The review scripts are stored alongside this note.
