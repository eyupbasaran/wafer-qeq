# Experiment016 G1-S v3 prospective correction

Status: prospective correction protocol after the immutable failed v2 tagged campaign and immutable failed v3 hosted pretag attempt.

This document authorizes no compiler, simulator, timing, performance, chemistry, or WSE observation. Every such authorization remains false. Its scope is source qualification, failure custody, and the requirements for a fresh v3 source-only campaign.

## Immutable v2 terminal state

The annotated tag `private-g1-exp016-source-v2` is permanently bound to tag object `43e2235f77d9444ae9fa189e094c86808f9d9005`, commit `cc2b4726846710a9127595069fd5136c88ded3e9`, and tree `c6641b0c266dad3838cabe9b89b4dec3da0dbca3`. The tag, its object, the v2 branch, the controls, GitHub Actions run `30408159828`, attempt 1, and artifact `8707371829` must not be deleted, moved, recreated, force-updated, or presented as a passing baseline.

The tagged workflow passed custody, host, dependency, collection, and source-inventory preconditions. Its exact 466-test source gate then finished with 464 passes, two failures, zero errors, zero skips, and three deselections. The independent outer verifier correctly rejected the non-pass JUnit with `E203`. No compiler, simulator, timing, chemistry, or WSE observation occurred.

The canonical machine-readable record is `provenance/g1/exp016-g1-source-v2-ci-failure-record-v1.json`. It binds the v2 tag and source, all frozen controls, the earlier passing AWS pretag evidence, the failed GitHub run and job, the GitHub artifact digest, every extracted evidence-file digest and size, the exact failed identities, and the disposition of v2.

V2 must not be rerun for qualification. A later pass of unchanged bytes would demonstrate nondeterminism, not repair it, and would create an ambiguous campaign history. Any forensic repetition must use a new diagnostic branch or workflow, must be labeled non-qualifying, and cannot change the terminal status of v2.

## What failed

The two failures were:

1. `tests/test_experiment016_observation_supervisor.py::test_descendant_holding_pipes_cannot_extend_deadline` returned without raising `ChildTimeoutError`.
2. `tests/test_experiment016_observation_supervisor.py::test_git_preflight_accepts_exact_seal_then_rejects_dirty_tree` failed closed because `git fsck` could not fork helpers for refs, commit-graph, and multi-pack-index.

The second failure directly exposes a portability defect in the resource-limit model. `ResourceLimits.max_processes=32` is implemented with Linux `RLIMIT_NPROC`. That limit is counted for the process's real user ID; it is not a private 32-process allowance for the supervised process group. Hosted runners already execute ambient same-UID processes. Lowering the child to a fixed UID-global ceiling of 32 can therefore leave too few slots for a supervised program to fork, even when the supervised process group itself is small.

The Git failure is confirmed fork denial under that ceiling. The same mechanism is the strongest explanation for the first failure: if the leader could not fork its descendant, it could exit and close its streams before the deadline. The first test did not capture child return code or stderr on its no-timeout assertion path, so that causal attribution remains an inference until v3 captures descendant readiness and the child's terminal evidence. The record deliberately separates these confirmed observations from this inference.

This was fail-closed behavior. It did not bypass custody or authorize an external observation. It nevertheless implicates production portability because the supervisor's fixed UID-global limit can reject valid child behavior according to unrelated ambient process population.

## V3 namespace

V3 must use a fresh namespace descended from the immutable v2 commit:

- branch `agent/private-g1-exp016-source-v3`;
- annotated tag `private-g1-exp016-source-v3`;
- tag workflow `.github/workflows/exp016-g1-source-v3.yml`;
- hosted pretag workflow `.github/workflows/exp016-g1-source-v3-pretag.yml`;
- contract `provenance/g1/exp016-g1-linux-source-gate-v5.json`;
- source manifest `provenance/g1/exp016-g1-source-manifest-v3.jsonl`;
- testcase ledger `provenance/g1/exp016-g1-linux-testcase-ledger-v3.jsonl`;
- collection receipt `provenance/g1/exp016-g1-linux-testcase-collection-receipt-v3.json`;
- JUnit suite and evidence identity `exp016-g1-source-v3`.

Contract v5 is required because contract v3 is consumed by the failed v2 campaign and the prospective v4 bytes were exercised by the failed hosted v3 pretag attempt. The v4 contract remains retained failed-candidate evidence and must not be rewritten. The v5 source-manifest binding explicitly records Git-reproducible regular-file modes: `100755` when any executable bit is set, otherwise `100644`. The committed v2 controls and failed v3 pretag controls remain byte-immutable; the repair adds a new contract identity rather than repurposing either predecessor.

The v3 contract must bind both the canonical v2 CI failure record and the canonical failed v3 hosted-pretag record as trust documents, while continuing to identify v2 as the immediate immutable tagged predecessor. The contract and workflow must require ancestry from G0, v2, and failed hosted-pretag commit `53e52a70b1152bc569098d3dbe88c62d0de02e22`. The v3 tag message must bind the v5 contract, manifest, tag workflow, hosted-pretag workflow, ledger, collection receipt, v2 failed tag object, both failure-record digests, and the passing replacement hosted-pretag run plus all three artifact IDs, SHA-256 digests, and byte sizes.

## Required repair properties

The two failed node IDs must remain selected. They must not be deleted, renamed, skipped, marked `xfail`, parameterized away, or added to a deselection list.

The historical selected identity remains exactly 466 unique tests. Fresh v3 collection must reproduce:

- testcase tuple digest `6aef8ba9973167161eef29007ca8818af181eeb1f0496b341f4e116a6e73db2d`;
- node-ID digest `d2cd2f3c5b12b8da1d9a8750a1083118044a3bcb4f80684a799fa71b339783d2`.

The descendant test must establish a positive readiness fact after the descendant has been created and has inherited the relevant streams. A no-timeout path must retain the child return code and stderr so fork denial cannot masquerade as successful supervision. The hosted pretag workflow must execute the two fixed failed-node identities in 100 fresh processes in each of its three replicas, stop on the first failure without another attempt, and retain the per-iteration stress log in the replica artifact.

The production limit model must stop describing a fixed `RLIMIT_NPROC` value as a process-group-local bound. Its semantics and claim boundary must be explicit and must work on the supported hosted same-UID environment. The correction cannot merely loosen the assertion, ignore Git stderr, retry until green, or raise the number without documenting what is actually bounded.

## Recorded external portability corroboration

The repaired source at commit `69e5b11da94de614ada4d29430ee9b5be8f3458e` passed the two exact v2 failed-node identities in 100 consecutive fresh processes on an external AWS Ubuntu 24.04 host, on attempt 1, with zero retries and zero failed repetitions. The raw 22,819-byte log is archived outside the repository in two independently hashed copies under SHA-256 `ba17fbe7268de35cd7ee8c158935ed5c0ff21eb33d6a86059f2c1503d995c7ec`. The canonical machine-readable record is `provenance/g1/exp016-g1-v3-external-portability-stress-v1.json`.

This is supportive pre-control portability evidence only. It binds the tested ancestor commit, tree, bundle, exact exercised source bytes, exact node IDs, environment facts, counters, timestamps, external-log digest, and independent post-run custody checks. It is not a full source gate, did not test the later control-bearing v3 commit, does not replace the three required GitHub-hosted pretag replicas, and grants no compiler, simulator, timing, chemistry, performance, or WSE authorization.

## Immutable failed v3 hosted pretag attempt

GitHub Actions run `30414942874`, attempt 1, exercised untagged branch commit `53e52a70b1152bc569098d3dbe88c62d0de02e22` and tree `84d5eee44ba38ed898808eea6747fe662e501f11` in three independent replicas. Every replica first passed all 100 fresh-process portability-stress repetitions. The sole qualifying source entrypoint then failed closed during manifest preflight, before pytest launch, with `ManifestError: workspace inventory differs from the source manifest`. The independent outer verifier returned `E110` because no retained JUnit could be stated. No compiler, simulator, timing, performance, chemistry, or WSE observation occurred.

The failed manifest contained 202 regular-file records, all with mode `100664`; the corresponding Git tree blobs are all mode `100644`. Git preserves only executable versus non-executable semantics for regular blobs, so freezing ambient group-write permission made the manifest non-reproducible across a clean clone. The exact hosted per-path mode vector was not retained, so its 202-mode difference vector is recorded as a high-confidence root-cause inference rather than a confirmed artifact fact.

The run also exposed a transport-closure defect: each declared nine-file replica artifact retained only six files when preflight failed before JUnit/stdout/stderr creation. The repaired workflows must perform outer verification first, then create non-truncating zero-byte transport placeholders for any absent declared role, reject symlinks and nonregular paths, hash a fixed role list, assert exact counts, and upload only after that closure succeeds. A placeholder is packaging state, not execution evidence; the receipt remains authoritative and the outer verifier rejects an absent or empty JUnit.

The canonical record is `provenance/g1/exp016-g1-source-v3-hosted-pretag-failure-record-v1.json`, 12,648 bytes, SHA-256 `5ff3556cf2c8f0abac7d12f6accff644b228d0abeb501bb73e76aa3efb2bfe70`. It binds the run, jobs, raw artifact ZIPs, retained files, missing roles, passing stress logs, failed controls, evidence limitation, and no-science boundary.

Run `30414942874` must not be rerun, and its commit cannot qualify by a later attempt. No v3 tag was created, so the tag namespace remains unused. Qualification must proceed from a fresh descendant with contract v5 and a new first-attempt hosted run.

## Pretag requirements

Before a v3 tag exists:

1. Archive the v2 GitHub artifact ZIP outside the repository before its retention expiry, verify GitHub's SHA-256 artifact digest, and retain a canonical extracted-file inventory.
2. Retain the v2 and failed-v3-pretag records on the v3 branch and bind both consistently in the loader, minter, outer verifier, workflows, and independent verifier tests.
3. Repair and exercise both failures without changing their selected identities.
4. Run the two repaired tests repeatedly in fresh processes on Ubuntu 24.04 in both the external AWS environment and GitHub-hosted Actions. Capture same-UID process count, applicable resource limits, Git path/version/hash, descendant readiness, child return code and stderr, and process-group cleanup. The target is 100 consecutive repetitions per host without retrying a failed repetition.
5. Run three independent full source gates in fresh evidence roots. Each must pass on its first attempt with 466 passes, zero failures, zero errors, zero skips, the exact frozen identity digests, and equal pre/post source inventories.
6. Produce a fresh collect-only ledger and receipt with `test_call_executed=false`, build the manifest-v2-formatted v3 manifest, mint contract v5, and rebuild the manifest byte-for-byte.
7. Independently audit trust-path parity, all control hashes and sizes, Git-index modes, canonical framing, and the absence of unexpected source paths.
8. Push the final control-bearing v3 descendant commit to the v3 branch exactly once and start a new GitHub-hosted pretag run at that exact SHA. Never rerun failed run `30414942874`. Use fresh environments and no rerun. All replacement pretag jobs must pass, the outer result must be nonempty and verified, and all exact nine-file artifacts must be downloaded and independently hashed.
9. Make no commit after the passing hosted pretag run. Confirm that local HEAD, the remote v3 branch, and the passing run SHA are identical; confirm that the v3 tag does not yet exist; then create and push the annotated tag exactly once.

## Tagged CI requirements

The v3 tag workflow must verify the repository, event, exact annotated tag, exact v2 failed tag object and commit, both failure-record digests, G0/v2/failed-pretag ancestry, clean detached checkout, and every required tag-message binding exactly once. Actions remain pinned by commit, CPython remains exactly 3.12.3, and the hash-locked dependency closure remains mandatory.

The workflow must use read-only Actions API access to require a completed successful first attempt of the exact replacement hosted-pretag workflow at the tagged commit, the unchanged v3 branch ref, and exactly three nonexpired replica artifacts matching the tag-bound IDs, SHA-256 digests, and byte sizes. It must record ambient process and Git facts, invoke the sole qualifying source gate once without retry, run independent outer verification, close the exact evidence set after verification, and upload the exact eight-file set on upstream success or failure only when closure itself succeeds. Qualification requires a pass receipt, a nonempty verified outer result, 466 exact passing identities, and exact source-inventory equality. The successful artifact must then be downloaded, independently hashed, and archived outside GitHub's finite retention window.

Until all of these conditions hold, v3 is prospective source work only and grants no authority to compile, launch a simulator, collect timing, make a performance claim, run chemistry observations, or access WSE hardware.
