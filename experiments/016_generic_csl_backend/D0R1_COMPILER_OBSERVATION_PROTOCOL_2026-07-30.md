# Experiment016 D0R1 compiler-observation protocol

Status: prospective, one-shot, private, non-runtime protocol  
Version: 1  
Run: `run-001`

## Purpose

D0R1 asks one narrow question after the independent generic compatibility
probe: can the frozen Experiment016 target package produce a canonical
SDK 2.10/WSE-3 compiler observation under the fixed development wrapper?

This is not a chemistry experiment, performance experiment, runtime test,
Fabric Simulator test, or WSE execution. A successful receipt may advance
only to F0, where compiler-fact and output schemas are frozen. It does not
make compiler output trusted or executable.

## Immutable namespace

The only authorized campaign directory is:

`/home/ubuntu/wafer-qeq-evidence/exp016-d0r1/run-001`

The runner creates that directory and then creates, with `O_EXCL`, exactly:

`attempt.claim`

with bytes:

`waferqeq-exp016-d0r1-attempt-v1 run-001\n`

The claim is an irreversible tombstone. Interruption, rejection, collection
failure, compiler failure, and success all consume `run-001`. No cleanup or
rerun may remove or replace it.

The shared compiler/simulator lock remains:

`/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock`

## Source custody

The private repository namespace is fixed:

- clean checkout root: `/home/ubuntu/wafer-qeq-d0r1-source-v1`
- branch: `agent/private-d0r1-exp016-source-v1`
- compatibility tag at literal A:
  `private-d0r1-exp016-compat-source-v1`
- source tag at realized B: `private-d0r1-exp016-source-v1`
- qualification tag at realized B:
  `private-d0r1-exp016-qualified-v1`

The contract freezes literal A, A's tree, and the annotated compatibility-tag
object. It deliberately does not contain literal B. B must be a clean direct
child of A and may add exactly these six paths:

1. `provenance/d0r1/exp016-d0r1-compat-v1-run-001-live-verification.json`
2. `provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.json`
3. `provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.sha256`
4. `provenance/d0r1/exp016-d0r1-compat-v1-run-001-record-v1.json`
5. `provenance/d0r1/exp016-d0r1-compiler-observation-contract-v1.json`
6. `provenance/d0r1/exp016-d0r1-source-manifest-v1.jsonl`

B, its tree, and both B tags are realized only by the pretag/tag source-gate
evidence. This avoids a self-hash cycle.

Both B tags are annotated tags made by
`Eyüp Başaran <ebasaran21@ku.edu.tr>`. The source-tag message starts with the
single narrative line:

`WaferQEq Experiment016 D0R1 source v1.`

It then contains the following fields exactly once and in this order:
`d0r1-source-pretag-status`, `source-tag-commit`, `source-tag-tree`,
`compatibility-tag-object`, `compatibility-tag-commit`,
`compatibility-tag-tree`, `contract-sha256`, `source-manifest-sha256`,
`protocol-sha256`, `generic-compat-receipt-sha256`,
`generic-compat-sidecar-sha256`,
`generic-compat-live-verification-sha256`,
`generic-compat-closure-record-sha256`, `pretag-run-id`,
`pretag-run-attempt`, `designated-replica`,
`pretag-designated-receipt-sha256`,
`pretag-designated-outer-result-sha256`, followed by the four ordered
`id`, `name`, `digest`, and `size-bytes` fields for each of replicas 1, 2,
and 3. Status is `qualified`, attempt and designated replica are both `1`,
the three artifact IDs are distinct positive decimals, and replica names are
`exp016-d0r1-source-v1-pretag-replica-<replica>-<B>-<run-id>-1`.

The qualification-tag message starts with the single narrative line:

`WaferQEq Experiment016 D0R1 source v1 tagged qualification.`

It then contains exactly these fields in order:

1. `d0r1-source-tagged-status`
2. `source-tag-object`
3. `source-tag-commit`
4. `source-tag-tree`
5. `tagged-source-receipt-sha256`
6. `tagged-source-outer-result-sha256`
7. `tagged-run-id`
8. `tagged-run-attempt`
9. `tagged-job-id`
10. `tagged-artifact-id`
11. `tagged-artifact-name`
12. `tagged-artifact-digest`
13. `tagged-artifact-size-bytes`

Status is `qualified`; the source tag object, B, and B's tree are exact;
attempt is `1`; run, job, artifact, and size values are positive decimals;
the digest is `sha256:<64 lowercase hexadecimal digits>`; and the artifact
name is `exp016-d0r1-source-v1-<B>-<run-id>-1`. Exactly the qualification
and source tags, sorted by name, may point at B. The target runner and
independent verifier reconstruct both annotated tag objects and cross-bind
the explicit source receipt and outer-result SHA-256 values.

## Mandatory gates before the target worker

No target worker call is permitted until both gates pass.

### Source gate

The tagged D0R1 source receipt must be independently verified against the live
workspace. The result must say:

- schema `waferqeq.experiment016.d0r1-source-gate-verification.v1`;
- mode `tag`;
- status `qualified`;
- `source_qualified: true`;
- `live_workspace_verified: true`;
- the exact A/B commits and trees; and
- all authority fields false.

The operator must supply two distinct local files with fixed basenames:
`exp016-d0r1-source-v1.receipt.json` and
`exp016-d0r1-source-v1.outer-result.json`. Their parent is outside the source
checkout and is not derived from `${RUNNER_TEMP}`, a workflow run ID, or any
persistent host convention. Both must be canonical, single-link regular files
with safe mode and no symlink/reparse alias. The target independently binds
their exact bytes, SHA-256, size, schemas, source and qualification annotated
tags, and A/B identities.


### Generic compatibility gate

The target runner must bind and validate all four B-resident records:

- the successful generic compatibility receipt;
- its exact sidecar;
- the successful same-host verification record; and
- the compatibility closure record.

The generic receipt must report
`generic-toolchain-syntax-compatible`. The same-host verification must report
`verified-generic-toolchain-syntax-compatible`, must have performed same-host
checks, and must bind the exact receipt and sidecar. The closure record must
bind those artifacts to literal A, A's tree, and the compatibility-tag object.
Offline-only verification is insufficient.

Generic success is prerequisite evidence only. It grants no target compiler
authority and cannot consume, start, or advance the D0R1 target attempt.


## Fixed target controls

The target phase reuses, without substitution:

- SDK 2.10 and its fixed SIF;
- `/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc`;
- `tools/exp016_cslc_version_probe_v1`;
- `experiments/016_generic_csl_backend/compile_development.py`;
- `experiments/016_generic_csl_backend/observe_compile_v3.py`;
- the fixed external TCB inventory; and
- the previously qualified G1-L host record.

Endpoint variables, SDK aliases, concurrent same-UID compiler/simulator
processes, a changed external TCB, or an unstable worker tree fail closed.
The version-probe control must be a regular `0755` file; a mode-demoted
Windows-derived manifest or checkout is rejected before the target worker.

The receipt's exact `controls` wrapper has only `pre`, `post`, and
`unchanged`. `pre` is the sorted exact 39-role qualified control map. `post`
is either another complete sorted map or null when bounded postflight
collection failed. `unchanged` is exactly
`post is not null and pre == post`. Success and retained compiler failure
require `unchanged: true`; collection failure retains a null or differing
postflight map. The sole worker and version probe bind to `pre`.

The child receives exactly 15 environment keys. This is the frozen 14-key
environment plus `TMPDIR` equal to the campaign-contained `tmp` directory.
`IMPORT_PATH` and `CSL_IMPORT_PATH` are absent. The fixed vendor
`sdk_debug_shell` emits a standalone empty `--bind=` when `IMPORT_PATH` is
absent; exact Apptainer 1.5.1 parser/version custody makes that argument a
skipped no-op. No dummy import bind is created or claimed.

The exact `launcher_custody` record has `pre`, nullable `post`, and
`custody_requirements_satisfied`. Each snapshot contains `tmpdir` and
`sdk_sif_selection`. TMPDIR is a real campaign-contained `0700` directory,
owned by the qualified UID, empty before launch, and represented by a bounded
symlink/reparse/hardlink-rejecting inventory. Postflight must retain the same
path, resolution, device, inode, UID, and mode; timestamps and postflight
contents are observational because TMPDIR is legitimately live, and
nonempty postflight alone is not attributed to the target. The SDK SIF glob
must have exactly one match, the frozen SIF, and its SDK-directory
fingerprint and selection must be identical before and after.
The SDK directory preflight requires exact owner UID 1000 and mode `0755`;
group/other write permission, any unsafe directory-chain component, or a
noncanonical path fails closed before the compiler attempt.

The D0R1 external-TCB projection is the exact sorted 15-role list. It binds
the nine inherited executable/logical in-SIF identities; `/usr/bin/env`,
PATH-selected `/usr/bin/bash`, `/usr/bin/dirname`, `/usr/bin/realpath`, and
`/usr/bin/tr`; and the bare `singularity` launcher alias. The alias is the
sole seven-key row: path `/usr/bin/singularity`, raw link text `apptainer`,
resolved path `/usr/bin/apptainer`, resolved mode `0755`, size 47,876,784,
and SHA-256
`7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583`.
The SDK directory must contain no shadowing `bash`, `dirname`, `realpath`,
`tr`, or `singularity`, and its sole `*.sif` is fixed above. The receipt
separately binds SHA-256
`512fcae9e125e39713d09d633477b26a6cc539f04cdeda90c9dd1efb7bf58f2b`,
independently recomputed over the canonical whole `external_tcb` object in
the fixed G1-L receipt. External-TCB `post`, `post_sha256`, and `unchanged`
use nullable/derived postflight semantics; normal outcomes require equality.

Network evidence is observational, not isolation evidence. The receipt
retains independent pre/post snapshots and requires empty endpoint-variable
and endpoint-alias ledgers, but `/proc/net/dev` counters may legitimately
change because activity cannot be attributed to this process. It therefore
states `network_isolation_enforced: false`, `network_nonuse_claim: false`,
and `network_activity_attribution: not-established`; no pre/post equality or
network-nonuse inference is permitted.

The shared lock's observation window begins before the pre-census and ends
only after post-census and monitor stop. The receipt is constructed and
persisted only after release is attempted. Success and retained compiler
failure require a completed release. Release failure is exact nonadvancing
collection failure `exclusive-lock-release-failed` at stage `lock-release`;
no previously observed successful worker result can override it.
The exclusivity object and pending lock row exist immediately after lock
acquisition, before the initial census, with all four census/unexpected arrays
initialized empty and the monitor null. If that census raises, exact
`pre-census-failed` at stage `exclusivity` retains empty pre-census evidence
and the null monitor. Finalization still attempts the post-census and lock
release, retains any bounded post-census evidence, and persists only after
release. Its message is exactly
`preflight process census failed: <TYPE>`, where `<TYPE>` is one bounded
ASCII identifier. Lock-release failure still replaces every earlier
terminal condition.


The version probe must complete exactly once with:

`CSL version 2.10 (Cerebras SDK)\n`

The target compiler may be invoked exactly once. Runtime, simulator, and WSE
launch counts must remain zero.

## Worker/importer state machine

The development worker has a closed outcome union:

- `compile-succeeded-development-only`; or
- `compile-failed` with a strictly positive compiler exit.

Before importing, the supervisor validates the canonical worker receipt and
two equal bounded inventories of the worker tree. Worker exception, malformed
receipt/result, non-positive failed exit, source/package/output mismatch,
tree-observation failure, or tree race must not invoke the importer.

For either canonical worker outcome, the supervisor invokes
`observe_compile_v3.build_observation` exactly once and retains its exact
canonical record. A stable post-import inventory must still equal the accepted
tree.

Collection failure has a closed stage-aware evidence union. The receipt keeps
every safely authenticated fragment available at the terminal stage:

- a pre-worker failure has no worker process, raw receipt, tree, or importer;
- a worker exception retains any safely readable raw fragment but records no
  importer invocation;
- `worker-receipt-invalid` retains only the bounded raw malformed worker
  receipt and exact failure metadata; processes, tree observations, an
  accepted tree, and importer evidence are absent;
- a pre-import tree-observation failure retains both ordered observations
  with at least one null tree, has no accepted tree, and records no importer
  invocation;
- a pre-import tree race retains two non-null differing inventories, has no
  accepted tree, and records no importer invocation;
- an importer exception records one invocation, the accepted pre-import tree,
  raw receipt, and processes, but no importer record;
- a post-import tree-observation failure retains the accepted tree and importer
  with a null post observation; and
- a post-import race retains the importer record and a non-null differing post
  tree but cannot advance.

The exact worker-evidence object has keys `stage`, `raw_receipt`, `tree`,
`tree_observations`, and `importer`. Its closed terminal stage names are:
`not-started`, `worker-exception`, `worker-receipt-invalid`,
`pre-import-tree-observation-failed`, `pre-import-tree-race`,
`importer-failed`, `importer-record-write-failed`,
`post-import-tree-observation-failed`, `post-import-tree-race`,
`complete-success`, and `complete-compiler-failure`.
Tree-observation phases are ordered from the closed set `pre-import-1`,
`pre-import-2`, and `post-import`. An accepted `tree` exists only after the
two pre-import inventories are non-null and exactly equal. Stage
`pre-import-tree-observation-failed` means one or both ordered pre-import
observations are null; its exact message is
`one or more pre-import worker inventories failed: <TYPE>`.
`pre-import-tree-race` instead requires two non-null unequal trees. Stage
`post-import-tree-observation-failed` retains the accepted tree and importer
but has a null post observation and exact message
`post-import worker inventory failed: <TYPE>`.
`post-import-tree-race` requires a non-null post tree unequal to the accepted
tree. Each `<TYPE>` is one bounded ASCII identifier. A raw malformed receipt
may be retained as exact bytes with `canonical: false` and `record: null`;
this never invokes the importer.

A pass has no errors or reason codes. Every terminal failure has exactly one
bounded error, and `outcome.reason_codes` is exactly the ordered, duplicate-
free list of error codes. For the eight worker-stage collection failures, both
the error code and error stage exactly equal the worker-evidence stage; this
distinguishes `importer-failed` from `importer-record-write-failed`. Retained
positive compiler failure uses only `compiler-returned-positive-exit` and
binds error stage `complete-compiler-failure`.
No partial-evidence receipt may advance F0. Missing evidence is represented
explicitly as absent at its stage; already authenticated compiler-attempt
evidence is never discarded merely to satisfy a receipt validator.


### Canonical success

The v3 record must be an accepted success observation and bind the raw receipt,
processes, tree, source package, and output. Exactly this case may set
`advances_to_f0: true`.

### Canonical positive-exit compiler failure

The v3 record must be a retained failure observation. It must state that no
compiler facts were emitted and no compiler output is eligible. The outer
receipt remains terminal and nonadvancing.

## Receipt and independent verification

The outer receipt and sidecar are created exclusively and retained beside the
claim. The receipt is canonical ASCII JSON with LF termination and schema:

`waferqeq.experiment016.d0r1-compiler-observation-receipt.v1`

For either canonical worker outcome, the receipt embeds and hashes the raw
worker receipt, v3 importer record, stable worker tree, source closure, package
projection, output projection, fixed processes, gates, controls, environment,
exclusivity, and external TCB. For collection failures it instead uses the
stage-aware union above, retaining every safely authenticated fragment and an
absent importer record whenever the importer was not successfully retained.

Independent verification is mandatory. Offline verification can authenticate
a retained artifact pair but performs no launch and cannot widen authority.
Same-host verification additionally checks the live source/TCB/namespace
conditions. It independently reads the fixed G1-L receipt, verifies its exact
receipt hash, recomputes the canonical whole-object external-TCB digest, and
compares every D0R1 external-TCB row. It reconstructs both annotated source
tags and all four generic-gate evidence objects, validates the exact 15-key
environment and launcher custody, and replays the retained importer record
for complete success or retained compiler failure. Missing or unqualified
controls, TCB, launcher, network-post, exclusivity, or lock-release evidence
fails closed and cannot advance F0.

## Authority and nonclaims

D0R1 authority has exactly one true field:

`compiler_observation: true`

Every other authority is false, including:

- chemistry claim;
- compile promotion;
- execution;
- materialization;
- runtime launch;
- simulator launch;
- WSE launch;
- timing or cycle analysis;
- performance or production claim;
- trusted compile; and
- independent scientific result.

No D0R1 outcome changes those nonclaims.
