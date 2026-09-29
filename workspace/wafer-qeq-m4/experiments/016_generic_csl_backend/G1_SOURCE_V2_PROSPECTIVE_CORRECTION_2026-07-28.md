# Experiment016 G1-S v2 prospective correction

Date: 2026-07-28

Updated: 2026-07-29

Status: prospective successor protocol. Two discarded, untagged v2 source
drafts are disclosed below. At the time of this update, no accepted or final v2
collection baseline, v2 tag, v2 CI run, compiler observation, simulator launch,
timing observation, chemistry result, or WSE execution existed. The second
source-only gate did execute pytest and observed 463 passes and three failures;
those outcomes are failed source-qualification evidence, not a final baseline.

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

## Second discarded v2 pretag source draft

The untagged descendant source-draft commit
`a70f7506e1608046fa7348c404521f5e9b55f415` (tree
`0bd316cb83298a9f2d3c77adc3209eab4ac44c03`, 190 paths) corrected the virtual-
environment interpreter binding and was transferred by bundle SHA-256
`7a6ecf3a00c5defe730d1486fcd815fac6f4cff9f2d4504ad862f7b8917b36d0`
to a new Ubuntu workspace. A fresh hash-locked CPython 3.12.3 / pytest 9.1.1
outcome-free collection again completed with exactly 466 nodes, no test-call
phase, and the frozen tuple and node-ID digests. Candidate ledger, receipt,
manifest, and v3 contract files were generated, but were never accepted as
final controls.

The full locked-environment source-only gate then ran all 466 selected tests. It
finished with 463 passes, three failures, zero skips, zero errors, and three
deselections outside the selected denominator. The exact failed nodes were:

- `tests/test_experiment016_compile_development.py::test_executable_disappearance_is_retained_as_identity_failure[probe]`;
- `tests/test_experiment016_compile_development.py::test_executable_disappearance_is_retained_as_identity_failure[compile]`;
- `tests/test_experiment016_compile_development.py::test_output_tree_rejects_symlink`.

The first two failures were one POSIX fixture collision: Linux adds no `.exe`
suffix, so a copied fake compiler occupied the same path later requested as the
fresh run directory. The third was a test regex mismatch: production correctly
rejected the symlink as an unsafe tree entry, while the assertion expected the
word `forbidden`. These are narrow source-test portability defects. Their repair
may change only existing test bodies and the necessary custody/trust
documentation; it may not remove or deselect a failed node, change the frozen
466-node identity, alter a scientific criterion, or relax an authorization
boundary.

No real compiler, Fabric Simulator, timing path, chemistry calculation, or WSE
was invoked. No v2 tag, branch push, or CI run existed. All candidate controls
were discarded, and the terminal receipt, JUnit, stdout, stderr, and controls
were archived outside the repository. Their exact identities and the chain to
the first failed draft are closed in
`provenance/g1/exp016-g1-source-v2-pretag-source-gate-failure-record-v1.json`.
Commit `a70f7506e1608046fa7348c404521f5e9b55f415` remains immutable ancestry but is
not an execution baseline. A descendant repair and entirely fresh collection,
manifest, v3 contract, and full source gate are required.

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
