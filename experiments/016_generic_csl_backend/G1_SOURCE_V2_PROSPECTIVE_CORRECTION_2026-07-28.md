# Experiment016 G1-S v2 prospective correction

Date: 2026-07-28

Status: frozen prospectively before any v2 outcome-free collection, source-gate
test execution, compiler observation, simulator launch, timing observation, or
WSE execution.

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
