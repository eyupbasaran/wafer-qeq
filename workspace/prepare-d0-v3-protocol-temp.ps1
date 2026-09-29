$source = Join-Path $PSScriptRoot "wafer-qeq-g1-v2/experiments/016_generic_csl_backend/D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
$target = Join-Path $PSScriptRoot "d0-protocol-v3.tmp.md"
$text = [IO.File]::ReadAllText($source)
$startMarker = "## Frozen D0 source objects`n"
$endMarker = "## Host, exclusivity, and literal environment`n"
$start = $text.IndexOf($startMarker, [StringComparison]::Ordinal)
$finish = $text.IndexOf($endMarker, [StringComparison]::Ordinal)
if ($start -lt 0 -or $finish -le $start) {
    throw "protocol replacement markers are missing or out of order"
}

$middle = @'
## Retained nonqualifying v2 source campaign

The v2 source campaign is closed and cannot be rerun. Its exact branch commit
`21509899c06e5c7de04e7535b368f2ba3db80915`, tree
`a3315c8e968577f5d90b85390b857e97cca77e0b`, direct parent
`7d7831baf7cad0be2377d6157a00ef066d0bbcc2`, and sole GitHub Actions run
`30485832444`, attempt 1, are retained. The run used three real Ubuntu 24.04
GitHub-hosted runners. Checkout, qualified-parent custody, CPython 3.12.3,
dependency-lock verification, hash-locked installation, and host/package
provenance completed in every replica.

Every source-gate receipt then failed at the same manifest preflight, before
any child source-check command launched. Each receipt records `commands: []`,
`repository: null`, `source_inventory: null`, and error:

`D0 source manifest does not byte-equal the workspace inventory`.

An independent path-by-path reconstruction found 240 manifest records and 240
corresponding Git-tree records, with zero missing paths, extra paths, byte
hash differences, or size differences. The sole difference is
`tools/exp016_cslc_version_probe_v1`: the Windows-frozen v2 manifest records
mode `100644`, while the immutable Git tree and Linux checkout record mode
`100755`. The later outer-verifier `E110` for missing retained JUnit is a
secondary consequence: pytest never launched, and evidence closure created
the required empty placeholder only after verification failed.

The three retained eight-file artifacts are:

- replica 1: ID `8737577498`, digest
  `sha256:471e605c17ddf21f540304d1339c4375491a1aac2481caaf9284b039ee242997`;
- replica 2: ID `8737573441`, digest
  `sha256:3bff125ba9b41342331ba7af48dc6022c740d46820b2c2b2a4f422a35255a324`;
- replica 3: ID `8737576101`, digest
  `sha256:51957286bec6c2ef1adb40c689140a587ae5b5239a6b49710959cafa1df0a123`.

Each artifact is 5,218 bytes. Its receipt is 1,998 bytes; JUnit, stdout,
stderr, and outer-result placeholders are zero bytes. Neither
`private-d0-exp016-source-v2` nor `private-d0-exp016-qualified-v2` was created
or pushed. The canonical record is
`provenance/d0/exp016-d0-source-v2-hosted-pretag-failure-record-v1.json`.
Its SHA-256 is
`7edc0efdd2b20015bf0de81f1c6ab87e4be43ecad29a4c30ee981befd991e83f`
and its exact size is 15,637 bytes.

A complete static terminal-path audit identified three additional
deterministic defects masked by the earlier manifest failure:

- checkout reports the credential-free origin without the required `.git`
  suffix unless the workflow normalizes it;
- inherited `umask 077` made synthetic ordinary test files `0600` even though
  their bindings claimed `0644`, and the version probe requires `0755`;
- resolving a symlinked venv Python in the producer made its child `PATH`
  hash differ from the independent verifier's raw-argv reconstruction.

It also identified one conditional robustness mismatch between the producer's
accepted stream bytes and the tagged workflow's archive/download bounds.
These four findings were not observed causal failures in run `30485832444`;
no source test reached them. The fresh v3 lineage repairs all four and adds
POSIX restrictive-umask, symlinked-venv, origin-normalization, and aligned
stream/archive-bound regressions.

No compiler child process, SDK runtime, simulator, chemistry calculation,
timing measurement, performance observation, or WSE launch occurred. The D0
compiler-observation campaign
`/home/ubuntu/wafer-qeq-evidence/exp016-d0/run-001` remains unconsumed.
Compiler-observation contract and receipt schemas remain version 1 because no
compiler attempt or schema defect occurred.

## Frozen D0 source objects

The active D0 v3 source namespace is:

- branch `agent/private-d0-exp016-source-v3`;
- source tag `private-d0-exp016-source-v3`;
- post-workflow qualification tag `private-d0-exp016-qualified-v3`;
- frozen contract
  `provenance/d0/exp016-d0-compiler-observation-contract-v3.json`;
- source manifest
  `provenance/d0/exp016-d0-source-manifest-v3.jsonl`;
- pretag workflow `.github/workflows/exp016-d0-source-v3-pretag.yml`;
- tagged workflow `.github/workflows/exp016-d0-source-v3.yml`.

The v3 commit must have the failed immutable v2 commit
`21509899c06e5c7de04e7535b368f2ba3db80915` and tree
`a3315c8e968577f5d90b85390b857e97cca77e0b` as its direct parent. Every
parent-v4-to-D0 change must remain an added path in the contract's exact
sorted allowlist. Modifying or deleting a qualified predecessor path is
forbidden.

The manifest inventories every regular workspace file except itself and the
frozen JSON contract. Excluding those exact two controls avoids a hash cycle:
the contract binds the manifest, while the manifest covers all other source,
failure-record, protocol, test, and workflow bytes. The manifest must be
frozen and independently rehearsed on POSIX and must encode Git regular-file
semantics: `100755` when any execute bit is set and `100644` otherwise.

The contract embeds hashes, sizes, and Git-normalized modes for every runtime
control except the contract itself. The collector reads and hashes the
contract directly, then adds that identity to the receipt. The contract must
not contain its own hash.

## Two-tag source qualification

The source qualification is causal and cannot be replaced by an arbitrary
annotated tag.

1. Finish every D0 v3 source, failure record, protocol, test, workflow,
   contract, and manifest byte.
2. Make one final descendant commit whose direct parent is the immutable v2
   commit, then push that exact commit once to
   `agent/private-d0-exp016-source-v3`.
3. Run the source-only pretag workflow once, as run attempt 1. Its fixed
   three-replica matrix must execute the same D0 source gate independently,
   retain exactly one eight-file artifact per replica, and complete all three
   jobs successfully without a rerun. Replica 1 is the prospectively
   designated receipt/outer-result source; all three artifact identities are
   bound into the source tag.
4. Create annotated tag `private-d0-exp016-source-v3` at the unchanged commit.
   Its message must bind the contract, manifest, protocol, both workflows,
   qualified G1-S v4 predecessor, the sole pretag run, designated replica-1
   job and receipt/independent-result hashes, and all three pretag artifact
   identities.
5. Push only that tag once. The tagged workflow must use the GitHub API to
   prove that the bound pretag run was the sole v3 pretag workflow run, prove
   both failed historical branches remain exact and all four v1/v2 D0 tags
   remain absent, validate all three artifact identities, safely inspect the
   downloaded designated replica-1 archive bytes, and repeat the same
   source-only gate at the unchanged commit.
6. After that tagged workflow succeeds in run attempt 1, create annotated tag
   `private-d0-exp016-qualified-v3` at the same commit. Its message must bind
   the source-tag object and the tagged run/job/artifact, receipt, and
   independent-result hashes.
7. Push only the qualification tag. Before creating `attempt.claim`, the D0
   collector must require both exact annotated tags at HEAD, validate both
   messages, cross-bind their commit/tree and live file hashes, and retain the
   complete qualification projection in the D0 receipt.

Both workflows normalize and verify the exact credential-free origin
representation immediately after checkout. The secure workflow `umask 077`
is retained; fixtures explicitly restore required file modes. Producer and
verifier reconstruct the symlinked-venv child environment identically. Each
retained command stream is capped at 16 MiB, and tagged archive download and
total-uncompressed bounds are each 64 MiB while every member remains capped
at 16 MiB.

The qualification tag is an operator attestation over already completed
GitHub evidence. The operator and GitHub repository custody are trusted by
this protocol; D0 does not claim resistance to a malicious repository owner,
malicious same-UID process, or root. No GitHub token or network API access is
given to the compiler collector.

No commit may occur between the pretag run and either tag. A failed, cancelled,
skipped, expired, manually rerun, or attempt-greater-than-one workflow closes
v3 as nonqualifying. Repair requires a fresh versioned campaign; evidence may
not be selected or rerun based on compiler or scientific outcomes.

'@ -replace "`r`n", "`n"

$updated = $text.Substring(0, $start) + $middle + $endMarker + $text.Substring(
    $finish + $endMarker.Length
)
[IO.File]::WriteAllText($target, $updated, [Text.UTF8Encoding]::new($false))
