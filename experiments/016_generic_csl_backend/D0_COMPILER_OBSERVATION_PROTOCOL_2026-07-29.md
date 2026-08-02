# Experiment016 D0 compiler-observation protocol

Date: 2026-07-29

State: prospective and non-authorizing until the complete D0 source
qualification chain exists. No D0 compiler attempt has occurred under this
protocol.

## Purpose and authority boundary

D0 permits one retained observation of how the frozen Experiment016 source is
handled by the exact qualified Cerebras SDK 2.10 compiler environment. The
observation is discovery-only and nonpromotable. Its only possible positive
outcome is permission to begin the separate F0 compiler-fact and output-schema
freeze.

D0 cannot establish or authorize:

- a trusted, production, or execution-eligible compile;
- SDK runtime construction, materialization, or a Fabric Simulator launch;
- a physical WSE-3 launch;
- numerical or chemical correctness;
- cycle counts, timing, scaling, energy, or performance;
- an independent scientific result.

The receipt authority contains exactly fourteen booleans. Only
`compiler_observation` is true. A successful D0 receipt remains explicitly
false for chemistry, execution, materialization, runtime, simulator, timing,
performance, production, trusted-compile, independent-result, and WSE
authority.

## Qualified predecessors

D0 depends on both completed predecessor gates.

The exact G1-S v4 source predecessor is:

- annotated tag `private-g1-exp016-source-v4`;
- tag object `1954d4da2979b12153c5404548ad7753a5a7e402`;
- commit `6690c1571445c067ae705d8c18ea8cb67495e21b`;
- tree `3fabe660644a0c54d6e4ff2752fbf107105d2e6d`;
- parent source-gate receipt SHA-256
  `61fdb817e14f67db893fd770fed746d5b4acfad599efebc8fac2e132bc34ca95`;
- parent outer-result SHA-256
  `6bcaeb1a8038b2a095bfdfc6e22f16cbb581de4762033be9af7bc71757e01cd3`;
- final tagged run `30456969885`, attempt 1, job `90592929906`;
- final artifact `8725953882`, digest
  `sha256:75b8ac663c29c796586cd22a2c22114f1dd2686163faf8a6089ff1bfe37a63e7`,
  and size 113,666 bytes;
- final receipt SHA-256
  `af2263b963cca20e61b94a1ce9abbc5254c40fd9aaf18476c9e379797b0de60f`;
- final independent outer-result SHA-256
  `55f1eccf92ae2c557153ba2dfef250813804afa242c716bfb19d99e43361e54b`.

The exact same-host G1-L predecessor is retained under
`/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001`. Its receipt, sidecar, and
attempt-claim SHA-256 values are respectively:

- `1afd36e4d288c6c00aaf655ee317ba7961f31cedd4418544f899e273855dfdc9`;
- `1da73635d8f10e07abcca6725f5d7f755c2a01cb29a09033ada68db8b207aba8`;
- `3758259dfe2c8204d151ba2bb69b594131e753266c6f79a5caca3e0e31a22da6`.

Immediately before D0, the independent G1-L verifier must reproduce canonical
result SHA-256
`e54f632b5573a64247c8fdba9bb691ba7f6a1d902142a1eddd10ff39b2cd09ae`
and explicitly advance to D0.

## Retained nonqualifying v1 source campaign

The v1 source campaign is closed and cannot be rerun. Its exact branch commit
`7d7831baf7cad0be2377d6157a00ef066d0bbcc2`, tree
`5ec8192c8db90f2613a5a9d851697e4e8b53e08c`, and sole GitHub Actions run
`30471279437` are retained. All three matrix jobs were rejected before runner
allocation because the repository owner's hosted-runner payment-or-budget admission was
blocked. Each job has runner ID zero, an empty step list, the same billing
annotation, and no artifact; the run produced zero artifacts in total.

Neither `private-d0-exp016-source-v1` nor
`private-d0-exp016-qualified-v1` was created or pushed. No checkout,
dependency installation, source gate, compiler, simulator, chemistry, timing,
performance, or WSE observation occurred. The canonical record is
`provenance/d0/exp016-d0-source-v1-hosted-pretag-failure-record-v1.json`.
Its SHA-256 is
`7228aeff32fd55e04952333ff283abc5f65e01eb9c80c8c5f2fdd28ee7b7052d`
and its exact size is 6,786 bytes. The v2 manifest binds that record and the
unchanged v1 frozen contract,
manifest, and workflows.

The compiler-observation contract and receipt schemas remain version 1
because no compiler attempt or schema defect occurred. The `v2` frozen
contract/manifest filenames and source namespace denote a fresh
source-qualification campaign only; they grant no additional authority.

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
## Host, exclusivity, and literal environment

D0 is Linux-only and fixed to the G1-L-qualified Ubuntu 24.04 x86-64 host,
CPython 3.12.3, SDK directory, SIF, wrappers, in-container paths, and
Apptainer identities.

The EC2 instance must be dedicated to D0 for the full attempt. Concurrent
compiler, simulator, or other experiments are prohibited. The collector must:

- acquire the shared nonblocking compiler/simulator lock;
- require a clean same-UID process census before launch;
- monitor the same-UID process set every 50 ms during the attempt;
- require clean post-attempt census and descendant cleanup;
- record pre/post network state;
- reject `CMADDR`, `CS_IP_ADDR`, and container environment aliases;
- require the external TCB to be byte-identical before and after.

The compiler wrapper and observation importer receive exactly twelve
environment keys: `APPTAINER_CACHEDIR`, `APPTAINER_TMPDIR`,
`CEREBRAS_INSTALL_PATH`, `HOME`, `LANG`, `LC_ALL`, `PATH`,
`PYTHONHASHSEED`, `PYTHONDONTWRITEBYTECODE`, `PYTHONNOUSERSITE`,
`PYTHONPATH`, and `TZ`. Their values are fixed by the contract and the
irreversible campaign root. No ambient endpoint or user-selected compiler
argument is admitted.

## One-shot D0 sequence

The only authorized campaign is
`/home/ubuntu/wafer-qeq-evidence/exp016-d0/run-001`.

1. Run the collector with isolated CPython from the detached, clean,
   doubly-tagged source checkout.
2. Create `attempt.claim` with `O_EXCL`. Its existence permanently consumes
   `run-001`, including after interruption or preflight failure.
3. Load and cross-check the canonical frozen contract and all control bytes.
4. Acquire the shared lock and establish continuous host exclusivity.
5. Reverify exact source custody, both qualification tags, manifest equality,
   G1-S evidence, and live G1-L evidence.
6. Snapshot the exact external TCB and literal environment.
7. Call the fixed development compiler wrapper exactly once. That wrapper
   invokes the exact `cslc` launcher and exact version probe with frozen
   arguments and bounded process-group cleanup.
8. Call the read-only observation importer exactly once, even when possible
   worker failure evidence must be retained.
9. Inventory and embed the raw development receipt, imported observation,
   process projections, and complete worker tree.
10. Repeat external-TCB, control, network, monitor, process, and cleanup
    checks.
11. Self-validate a terminal pass or failure receipt, then create the receipt
    and SHA-256 sidecar exclusively.
12. Run the independent receipt verifier immediately on the same host.

The version probe must end before the compiler begins. A passing receipt
requires complete, untruncated stdout and stderr, exact process projections,
canonical base64, canonical embedded JSON, exact hostile-evidence markings,
and no eligibility claimed by the development importer.

## Receipt and verification semantics

The receipt is canonical ASCII JSON with exactly one trailing LF. Both
passing and retained-failure shapes are closed and exact. A failure may retain
only the validated prefix that existed before the first terminal error; it
cannot fill later sections with synthetic success.

Receipt-byte validation and offline artifact validation are structural only.
They must report that same-host live checks were not performed, remain
nonadvancing, and return a nonzero CLI status for an otherwise passing
receipt. Only the independent verifier's successful same-host mode may report
`advances_to_f0: true`.

A missing receipt, missing sidecar, missing claim, overwrite, extra campaign
file, dirty source, changed control, changed TCB, process residue, endpoint
environment, timeout, truncated stream, compiler failure, importer
inconsistency, failed self-validation, or failed independent verification is
a retained nonadvancing D0 outcome. It does not authorize a rerun.

## Immediate next gate

A same-host independently verified D0 pass advances only to
`F0 compiler-fact/output-schema freeze`. F0 manually inspects the retained
compiler output, freezes the actually observed schemas and negative
mutations, and creates a new source baseline before any compile may become
audit-eligible.

Fabric Simulator access is not used in D0. Physical WSE-3 access is not
required until H0, after untimed simulator legality and numerical gates have
passed. No D0 observation should be described as chemistry or WSE-3 evidence.
