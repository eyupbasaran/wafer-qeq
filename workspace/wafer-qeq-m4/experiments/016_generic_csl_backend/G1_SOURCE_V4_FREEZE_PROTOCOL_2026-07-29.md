# Experiment016 G1-S v4 source-freeze protocol

Date: 2026-07-29

State: prospective before the one authorized v4 hosted pretag campaign and the
one authorized annotated-tag campaign.

## Authority boundary

G1-S v4 can establish only that one exact Git source tree, its frozen source
contract, its complete source manifest, and its selected Linux tests passed the
declared source-only protocol. A qualified G1-S receipt has no authority to
claim any of the following:

- successful CSL compilation or compiler behavior;
- legal or resource-feasible Fabric Simulator execution;
- numerical chemistry correctness;
- simulator timing, WSE-3 timing, scaling, or performance;
- a scientific QEq result of any kind.

No `cslc`, `cs_python`, `csrun`, Fabric Simulator, Apptainer, SDK container, or
physical WSE-3 invocation is permitted in this gate. Those observations belong
to later, separately authorized gates. The next possible gate after a qualified
G1-S v4 tag is G1-L same-host SDK/runtime qualification.

## Immutable predecessor custody

The v4 source must retain the complete historical G0, failed G1-S v1, failed
G1-S v2, and failed hosted-v3-pretag custody already frozen by v3. Their tags,
workflows, failure records, hashes, and conclusions are historical evidence and
must not be edited or relabeled.

The immediately qualified predecessor is exact:

- annotated tag: `private-g1-exp016-source-v3`;
- tag object: `7fa1b0842d6886ada38cbb14c09da9c647e70dff`;
- commit: `75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33`;
- tree: `c5956848fb52d45e2d47e3d8a086fe6c04dec8d6`;
- tracked paths: 206;
- successful tagged run: 30439974088, attempt 1;
- successful job: 90536676339;
- evidence artifact: 8719024467;
- artifact name:
  `exp016-g1-source-v3-75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33-30439974088-1`;
- artifact SHA-256:
  `1c7beb33b143b9454e9074ab64c9755b389b72540b520e0822458d1e6de32a7f`;
- artifact size: 99,864 bytes;
- inner receipt SHA-256:
  `c1e04a0b04b8e19dae8335f49a49744b66299a8d84d9f1e48b5c98236da2e98b`;
- independent outer-result SHA-256:
  `301b6da185e99ba990f8c3a889b8d35c32ae98fb16282547e6d1beabbdabdf9c`.

Both v4 workflows must prove that annotated tag, commit, tree, 206-path count,
and ancestry locally. They must also query the successful run, job, and artifact
through the GitHub Actions API and inspect the downloaded artifact bytes. API
metadata alone is not predecessor evidence.

## Frozen v4 objects

The live v4 namespace is limited to:

- branch `agent/private-g1-exp016-source-v4`;
- annotated tag `private-g1-exp016-source-v4`;
- pretag workflow `.github/workflows/exp016-g1-source-v4-pretag.yml`;
- tagged workflow `.github/workflows/exp016-g1-source-v4.yml`;
- contract `provenance/g1/exp016-g1-linux-source-gate-v6.json`;
- manifest `provenance/g1/exp016-g1-source-manifest-v4.jsonl`;
- collection ledger
  `provenance/g1/exp016-g1-linux-testcase-ledger-v4.jsonl`;
- collection receipt
  `provenance/g1/exp016-g1-linux-testcase-collection-receipt-v4.json`;
- v4 receipt, JUnit, stdout, stderr, outer result, external digest ledger, and
  portability-stress evidence names.

Historical v1, v2, and v3 namespace files remain byte-immutable. A repair to any
qualifying v4 source byte after the hosted pretag event requires a new versioned
source gate and a new campaign; it cannot reuse v4 evidence.

## Canonical source-gate receipt

The canonical G1-S v4 source receipt is defined as the exact bytes of
`exp016-g1-source-v4.receipt.json` inside replica 1's nine-file artifact from the
single successful v4 pretag run, attempt 1. It is canonical only when all three
matrix replicas from that same run succeed and the independently produced
`exp016-g1-source-v4.outer-result.json` in replica 1 verifies it.

The canonical receipt is not an API status, an artifact identifier, a local
copy, a later tagged-workflow receipt, or a digest copied from metadata. The
tagged workflow must download the designated replica-1 ZIP, verify the ZIP's
outer SHA-256 and size against the tag-bound artifact metadata, reject unsafe or
unexpected members, validate its ordered external digest ledger, then compute
the receipt and outer-result SHA-256 values from the extracted member bytes.

Replica 1's receipt SHA-256 is recorded exactly once as
`source-gate-receipt-sha256`. Its outer-result SHA-256 is recorded exactly once
as `source-gate-outer-result-sha256`. The annotated tag also records exactly
once:

- `source-gate-status: qualified`;
- `source-gate-receipt-artifact-replica: 1`;
- contract, manifest, workflow, pretag-workflow, collection-ledger, and
  collection-receipt SHA-256 bindings;
- `pretag-run-id` and `pretag-run-attempt: 1`;
- artifact ID, `sha256:` digest, and byte size for replicas 1, 2, and 3;
- the qualified-v3 tag object, commit, tree, path count, successful run,
  attempt, job, artifact identity, receipt hash, and outer-result hash.

Every required tag-message field must occur once. Missing, duplicate, malformed,
or mismatched fields reject the tag run.

## Exact evidence closure

Each pretag replica uploads exactly nine regular files:

1. `exp016-g1-source-v4.receipt.json`
2. `exp016-g1-source-v4.junit.xml`
3. `exp016-g1-source-v4.stdout.txt`
4. `exp016-g1-source-v4.stderr.txt`
5. `exp016-g1-source-v4.outer-result.json`
6. `exp016-g1-source-v4.external.sha256`
7. `exp016-g1-host-provenance.txt`
8. `exp016-g1-installed-packages.txt`
9. `exp016-g1-source-v4.portability-stress.txt`

The ordered external digest ledger binds the receipt, JUnit, stdout, stderr,
outer result, and portability-stress log. The tagged confirmation uploads the
corresponding exact eight-file closure without a portability-stress member; its
ordered external digest ledger binds the first five execution-evidence files.
Missing execution evidence is represented only by the already-declared
post-verification transport placeholder rule, is hashed unconditionally, and
cannot produce a qualified receipt.

## One-shot causality

The authorized causal sequence is:

1. Complete every v4 source, control, workflow, protocol, test, collection, and
   manifest byte before the hosted event.
2. Make one final commit and push that exact commit once to
   `agent/private-g1-exp016-source-v4`.
3. Let the pretag workflow create exactly three replicas with `fail-fast: false`
   in run attempt 1. Do not manually rerun jobs or the workflow.
4. Retain all three artifacts. Verify their IDs, SHA-256 digests, byte sizes,
   closures, and inner evidence. Select replica 1 prospectively as canonical;
   never select a replica by its result bytes.
5. Create one annotated `private-g1-exp016-source-v4` tag at the unchanged
   pretag commit. Its message binds the frozen source objects, the one pretag
   run, all three artifacts, the canonical receipt and outer-result hashes, and
   the qualified-v3 predecessor.
6. Push only that tag once. The tag workflow revalidates custody and downloads
   the designated artifact before it runs the same sole source-gate entrypoint.

No commit may occur between the pretag push and tag creation. Any pretag failure,
run attempt other than 1, missing or expired artifact, unsafe archive, hash
mismatch, replica failure, post-pretag source change, tag-run failure, or
operator-requested rerun closes v4 as nonqualifying. Investigation remains
allowed, but qualification then requires a fresh versioned campaign.

This order prevents future evidence from causing its own frozen source bytes:
the source commit causes the pretag evidence, and the already-existing pretag
evidence causes the later annotated tag bindings. The tagged workflow verifies
that history; it does not retroactively manufacture the canonical receipt.
