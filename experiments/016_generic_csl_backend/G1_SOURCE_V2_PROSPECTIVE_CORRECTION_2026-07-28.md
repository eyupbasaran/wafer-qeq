# Experiment016 G1-S v2 prospective correction

Date: 2026-07-28

Updated: 2026-07-29

Status: prospective successor protocol. One discarded, untagged v2 source-draft
collection and pretag source-gate smoke are disclosed below. At the time of this
update, no accepted or final v2 collection baseline, v2 tag, v2 CI run, compiler
observation, simulator launch, timing observation, or WSE execution existed.

## Failed v1 campaign

The annotated tag `private-g1-exp016-source-v1` identifies tag object
`0acd11cc226174738de2752c9ce06c587d04322b`, commit
`9957a4c1e9a92919236c1ca51772d52d4fd9a2dd`, and tree
`3c7e7f83c077d8f5186e255e3b4d370a3ae9b3d1`. GitHub Actions run
`30394824374` terminated during runner preflight. The subprocess was not
launched, no JUnit file was created, and pytest did not execute.

The collection receipt correctly retained absolute collection-host paths rooted
at `/home/ubuntu/wafer-qeq/g1-clean-4b21fef7-r2`. The v1 inner and outer
verifiers incorrectly compared those historical paths with the GitHub replay
checkout rooted at `/home/runner/work/wafer-qeq/wafer-qeq`. This was a protocol
portability defect, not a failed testcase or scientific outcome.

The initial atomic branch-and-tag push did not emit the intended tag workflow.
The remote v1 tag ref was deleted and recreated once at the identical annotated
tag object solely to re-emit the push event. This administrative action changed
neither the tag object, commit, nor tree. It is disclosed here because the v2
custody rule is stricter: the v1 tag is permanently failed evidence and must
never again be deleted, moved, recreated, or force-updated.

## Discarded v2 pretag source draft

The untagged source-draft commit
`07d5e79eb153a4d2290dfd3f45697091a3fac1a0` (tree
`142cc7dc8a9e0a0c1ebbba550ac91d0a6782b92b`, 189 paths) was transferred to a
fresh Ubuntu 24.04 x86-64 workspace. Its hash-locked CPython 3.12.3 / pytest
9.1.1 outcome-free collection completed with 466 nodes, no test-call phase,
tuple SHA-256
`6aef8ba9973167161eef29007ca8818af181eeb1f0496b341f4e116a6e73db2d`,
and node-ID SHA-256
`d2cd2f3c5b12b8da1d9a8750a1083118044a3bcb4f80684a799fa71b339783d2`.
Candidate ledger, receipt, manifest, and v3 contract files were generated but
never accepted as final controls.

The subsequent pretag source-gate smoke exposed a separate interpreter-binding
defect. Although the runner was invoked through the fresh virtual environment's
`bin/python`, `Path(sys.executable).resolve()` dereferenced that symlink to
`/usr/bin/python3.12`. The spawned child therefore escaped the hash-pinned
environment and terminated with `No module named pytest`. The child process was
launched, but pytest was not imported, pytest collection did not start, no test
call or JUnit artifact occurred, and no scientific outcome was observed.

The branch and intended `private-g1-exp016-source-v2` tag had not been pushed;
no v2 tag, tag ref, or GitHub Actions run existed. The failed smoke and all
candidate-control hashes are closed in
`provenance/g1/exp016-g1-source-v2-pretag-smoke-failure-record-v1.json`.
Commit `07d5e79eb153a4d2290dfd3f45697091a3fac1a0` remains immutable ancestry, but
neither it nor its candidate controls are an execution baseline. A descendant
source fix and an entirely fresh collection, manifest, contract, and pretag
source-gate attempt are required.

## Prospective v2 repair

The successor campaign is a new namespace, not an amendment of v1:

- tag `private-g1-exp016-source-v2`;
- workflow `.github/workflows/exp016-g1-source-v2.yml`;
- contract `provenance/g1/exp016-g1-linux-source-gate-v3.json`;
- manifest `provenance/g1/exp016-g1-source-manifest-v2.jsonl`;
- ledger `provenance/g1/exp016-g1-linux-testcase-ledger-v2.jsonl`;
- receipt `provenance/g1/exp016-g1-linux-testcase-collection-receipt-v2.json`;
- JUnit suite and evidence identity `exp016-g1-source-v2`.

Collection receipt v2 preserves absolute paths as immutable collection-origin
provenance. Replay verifiers validate every claimed path by its exact role
relative to the recorded origin workspace, collection root, evidence root, and
Python directory. They do not dereference historical paths or require them to
equal the replay checkout. Payload hashes remain checked against replay-
resident, manifest-bound bytes. Mixed anchors, noncanonical paths, role
substitutions, and arbitrary evidence paths fail closed. The collector detects
and rejects any forbidden pytest test-call phase. Its transient console streams
are not qualifying artifacts and are deliberately omitted from the receipt, so
no verifier presents their deleted bytes as independently checked evidence.

Collection and source-gate execution require an active virtual environment and
preserve the lexical `venv/bin/python` path; they reject an inactive environment
or an interpreter outside the active prefix rather than dereferencing its final
symlink to a base interpreter.

The final source-gate receipt is separately versioned at v2. It records absolute
execution-origin paths as provenance while binding roles to a supplied replay
checkout and evidence directory. The retained JUnit, pytest stdout, and pytest
stderr are uploaded and byte-verified after relocation; the external checksum
ledger uses role-relative basenames.

All added adversarial checks are folded into the three pre-existing collection-
reconstruction test identities. The qualifying selection remains exactly 466
nodes, with required tuple SHA-256
`6aef8ba9973167161eef29007ca8818af181eeb1f0496b341f4e116a6e73db2d`
and node-ID SHA-256
`d2cd2f3c5b12b8da1d9a8750a1083118044a3bcb4f80684a799fa71b339783d2`.
Any other denominator or digest fails the successor freeze.

The v2 campaign requires a fresh outcome-free collection, fresh manifest, new
contract timestamp, new immutable annotated tag, and a new CI run. Both G0 and
the permanently failed v1 commit must be ancestors of that tag. No v1 control is
overwritten or treated as an execution baseline. This correction authorizes no
compiler, Fabric Simulator, timing, performance, chemistry, or WSE claim.
