# Experiment016 D0R4 target-compile protocol

Status: prospective, one-shot, private, non-runtime protocol
Version: 1
Run: `run-001`

## Purpose and exact claim

D0R4 asks one narrow question: can the exact repaired 3x1 WaferQEq
descriptor-interpreter package be accepted by the frozen SDK 2.10/WSE-3
compiler path and produce a bounded, content-addressed output tree?

A positive result, after independent offline and same-host verification,
canonical core-evidence sealing, and authenticated closure, may establish only:

> The exact repaired 3x1 WaferQEq CSL target compiled once under the frozen
> SDK 2.10/WSE-3 toolchain and produced a content-addressed output tree.

Only that final closure may advance to F0, the compiler-fact and output-schema
freeze.  The raw receipt and both verifier results remain non-advancing.  The
output remains quarantined and runtime-ineligible.  D0R4 is not a runtime,
Fabric Simulator, physical WSE, chemistry, timing, cycle, performance,
scaling, production, or independent scientific experiment.

## Immutable predecessor chain

D0R4 is branched directly from the completed D0R3 evidence commit:

- evidence commit: `632cdd60a89e8d812e2339b59829ee96f0ca001e`;
- evidence tree: `b753b182f016718304c22ea1749752dece1b3d8e`;
- evidence tag: `private-d0r3-exp016-compat-evidence-v1`;
- evidence tag object: `df6f37be99040540f4aea8df01b550399e41cd44`;
- D0R3 source commit: `8e870e16eb46ba2b476e19769ecaebf61754baae`;
- D0R3 source tree: `54d98f86bc632ce5077037640037be4f8fda4758`;
- D0R3 source tag object: `45508a4d90eab5cc6bfd3444ba11289f82680126`;
- D0R3 receipt SHA-256:
  `3ff680ff0880dc681aea642bef2f9f41050973249baf281aea6da204bede6fca`;
- D0R3 closure SHA-256:
  `c40a392de53c3abc3da343d4264914d7e52a9224fddd22f1397d1dd0bed6cd40`;
- sealed evidence archive SHA-256:
  `e4514c3a8866f4f61b5a5feb4a2acc3adbb644ea8cc23fbb92d5b705c5cd1fc1`;
- sealed source bundle SHA-256:
  `4118772e1fb2205233d2c208db2f4c438ba0de8b533c292347aa7f00e6b474e4`;
- custody record SHA-256:
  `0a7c22f53da139c800611f627922b1eff5e67ccb298409760a291362022db228`;
- artifact manifest SHA-256:
  `416ca607f1506c478d81a941645ffe887083334dbe2961a8a4b65410d6be875e`.

D0R3 established generic toolchain syntax compatibility only.  It granted no
target-compile authority.  The prospective D0R4 plan, its realized immutable
source tag, compiler-free qualification, and a fresh exact one-shot operator
approval are jointly required before a compiler invocation.

The plan also binds the consumed original target failure and its certified
repair.  The original compile used pre-repair `pe.csl`, stopped at the first
diagnostic because `direction` shadowed a CSL builtin, and cannot be retried.
The D0R4 PE uses the certified semantics-preserving `action_direction` rename.
This repaired exact target has never been compiled.

## Frozen namespace

- branch: `agent/private-d0r4-exp016-target-source-v1`;
- remote tagged checkout: `/home/ubuntu/wafer-qeq-d0r4-target-source-v1`;
- source package:
  `experiments/016_generic_csl_backend/d0r4_target_v1/package`;
- plan: `provenance/d0r4/exp016-d0r4-target-compile-plan-v1.json`;
- runner: `tools/run_exp016_d0r4_target_compile.py`;
- verifier: `tools/verify_exp016_d0r4_target_compile_receipt.py`;
- seal and closure builder:
  `tools/build_exp016_d0r4_target_compile_closure_record.py`;
- closure schema:
  `provenance/d0r4/exp016-d0r4-target-compile-closure-schema-v1.json`;
- core-seal manifest schema:
  `provenance/d0r4/exp016-d0r4-core-evidence-seal-manifest-schema-v1.json`;
- sterile launcher: `tools/launch_exp016_d0r4_target_run001_v1.py`;
- source tag: `private-d0r4-exp016-target-source-v1`;
- campaign:
  `/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v1/run-001`;
- claim bytes:
  `waferqeq-exp016-d0r4-target-compile-v1-attempt run-001\n`.

The source commit, tree, annotated-tag object, and all repository-control
digests remain prospective until the implementation is qualified and frozen.
They must be disclosed before fresh execution approval.

## Frozen candidate

The self-contained package has 27 files and 105,607 bytes.  Its identities are:

- package freeze-record SHA-256:
  `c28f1b6b7643cc773c9c0ce1801a558339e7a91d4706d49dcdb8d8860adfde3d`;
- canonical package-tree SHA-256:
  `f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d`;
- manifest SHA-256:
  `e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050`;
- compile request SHA-256:
  `79d507027842d9da1b563fdff8a4e7538b10a4028fd15cdbb8754d6a0bfb937d`;
- line image SHA-256:
  `363652048897ee769d4e3e4b6872e4041db65a855f44d60c5430ab8a627bf41a`;
- device program SHA-256:
  `f1a6ad00add251bba20ec4cab7a9f14feaec12d7eda97e6682e88b9d8f05df7a`;
- `layout.csl` SHA-256:
  `09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32`;
- `pe.csl` SHA-256:
  `2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662`.

The manifest sets `launch_enabled` false, and the compile request sets
`execution_authorized` false.  Those fields describe package authority and
must remain false even after the separate D0R4 protocol becomes executable.

The target represents two distinct `u32` words moving from PE 0 resident
storage to initially poisoned PE 1 transit storage, then across an all-PE
barrier to initially poisoned PE 2 terminal storage.  Compilation can observe
syntax, resource fit, and emitted artifacts; it cannot establish that causal
behavior.

## Exact compiler action

After all preapproval gates and fresh approval, D0R4 permits exactly one
version probe followed by exactly one direct-argv compiler invocation:

```text
/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc ./layout.csl --arch=wse3 --fabric-dims=10,3 --fabric-offsets=4,1 --params=width:3,height:1,REDUCE_COLOR_ID:8 --memcpy --channels=1 --width-west-buf=0 --width-east-buf=0 -o out --out-routes
```

The fixed launch counts are:

- source materialization: one in-process copy into fresh campaign storage;
- SDK version probe: exactly one;
- compiler: exactly one;
- observation importer: zero;
- `cs_python`: zero;
- runtime: zero;
- Fabric Simulator: zero;
- WSE: zero.

The launcher is an isolated absolute-Python program, not a shell script.  It
rejects arguments, changes only to the exact tagged checkout, and replaces
itself once with `/usr/bin/python3 -I -B` running the absolute D0R4 runner.  It
passes exactly seven fixed environment keys (`HOME`, `USER`, `LOGNAME`, `PATH`,
`LANG`, `LC_ALL`, and `TZ`), so endpoint aliases and inherited shell, loader,
Python, and Git startup controls cannot reach the runner.

The compiler runs with `shell=false`, a 60-second deadline, 4 MiB per stream,
bounded process-group termination and reaping, and the D0R3 literal environment
adapted only to the fresh D0R4 campaign paths.  Endpoint variables and aliases
are absent.

## Custody and fail-closed controls

Before claim creation, the runner must:

1. acquire and continuously retain the shared compiler/simulator lock;
2. authenticate the D0R3 evidence chain and exact D0R4 plan;
3. require two identical SDK readiness scans;
4. require a clean detached checkout whose sole HEAD tag is the realized D0R4
   annotated source tag;
5. prove the complete `run-001` path is absent;
6. prove no competing compiler, simulator, runtime, or WSE process is present;
7. prove all forbidden endpoint variables and aliases are absent.

Atomic creation of the run directory consumes the attempt.  The runner then
creates `attempt.claim` with exclusive creation.  Any surviving run directory,
including one left by a host crash before complete receipt publication, is a
consumed incident and can never be retried as D0R4.

The corrected D0R3 process-lineage monitor is parameterized by the exact target
argv.  It must observe the exact in-SIF Python `sdk_debug_shell compile` state
inside the owned compiler lineage, retain a complete nonempty sampling window,
and reject unrelated compiler states, repeated identical process-state rows,
`sdk_debug_shell run`, `cs_python`, simulator, runtime, or WSE activity.

The compiler output is accepted only for observation when exit status is zero,
capture is complete and untruncated, the output tree is nonempty, and two
bounded inventories are identical.  Inventories reject unsafe paths, links,
special files, hardlink aliasing, excess entries, and excess bytes.  Compile
inputs, checkout controls, SDK directory, SIF, wrappers, environment, process
custody, and lock state must remain unchanged through postflight.

## Terminal outcomes

The complete receipt has a closed result union:

- success: `exact-waferqeq-target-compile-recorded`, with
  `compiler_observation_recorded: true`, `output_custody_recorded: true`, and
  `eligible_for_f0_closure: true`, but `target_compile_established: false` and
  `advances_to_f0: false`;
- positive compiler rejection: `verified-retained-target-compile-failure`,
  with all three recorded/eligibility fields false,
  `target_compile_established: false`, and `advances_to_f0: false`;
- any collection, custody, interruption, timeout, cleanup, publication, or
  verification failure: a bounded terminal failure with no advancement.

Compiler rejection is useful engineering evidence but permanently consumes
D0R4.  A source repair requires D0R5 with a new source, plan, tag, campaign,
claim, qualification, and approval.  No outcome selection or automatic retry
is permitted.

Neither verification mode advances.  A positive verifier result authenticates
the compiler observation and output custody and marks the exact evidence
eligible for closure, while keeping `target_compile_established: false` and
`advances_to_f0: false`.  Positive closure requires the exact receipt and
sidecar, successful independent offline verification, immediate same-host
verification, deterministic evidence sealing, and a closure record that binds
the sealed archive and manifest.  Every terminal outcome, including compiler
rejection and infrastructure failure, requires the same seal before a closure
record can be published.  Only a sealed, independently verified success sets
`target_compile_established: true`, `output_custody_established: true`, and
`advances_to_f0: true`.  Failure closures remain non-advancing, and output
remains quarantined after every closure.

## Canonical core-evidence seal

The authority-bearing seal is deliberately non-circular.  It contains the
complete retained campaign under `campaign/` and exact duplicates of the claim,
receipt, receipt sidecar, offline verification, and same-host verification
under `closure-inputs/`.  It excludes the closure record itself.  The three
runner-created inputs must reside at the campaign root.  Verification records
may be campaign-root files or direct, non-linked external regular files with
the exact frozen filenames.

The external final namespace is:

- seal root:
  `/home/ubuntu/wafer-qeq-evidence-archives/exp016-d0r4-target-compile-v1-run-001-core-seal-v1`;
- staging root: the same path with `.staging` appended;
- archive:
  `exp016-d0r4-target-compile-v1-run-001-core-evidence-seal-v1.tar`;
- manifest:
  `exp016-d0r4-target-compile-v1-run-001-core-evidence-seal-v1.manifest.json`.

The archive is an uncompressed canonical USTAR stream: ASCII bytewise POSIX
member order, files and directories only, live permission bits, normalized
uid/gid zero, empty user/group names, zero mtime, no GNU or PAX extensions,
directory suffixes, exact 512-byte padding, and exactly two zero end blocks.
The canonical manifest binds every member, including the five authenticated
input rows, plus the archive SHA-256 and size, counts, byte totals, and the
complete 47-field seal policy.  The closure independently binds the
canonical-JSON SHA-256 digest of those same five input rows.

`seal-core` authenticates both verifier modes, cross-binds all five authenticated
input SHA-256/size pairs to the archive rows, builds and validates the archive
and manifest in the absent sibling staging root, then atomically renames the
complete pair to the absent final root without replacement.  A failed staging
tree is retained, final-root collision fails closed, and automatic retry is
forbidden.  `close` cannot create or repair a seal.  It reconstructs the
archive byte-for-byte from the unchanged live evidence, authenticates the
manifest and required-input digest, and rechecks the seal immediately before
exclusive closure publication.

### Custody threat model

The protocol assumes exclusive, cooperative custody of its mode-0700 campaign,
seal, and staging namespaces after preflight.  The closure is staged beneath an
owner-controlled repository provenance directory that must not be writable by
group or other; its published file mode is 0644.  The protocol detects and
fails closed on the tested accidental mutations, process overlap, namespace
residue, replacement, and publication collisions, but it does not claim
protection against a malicious root or same-UID actor continuously racing path
components.
Path operations use absolute names rather than a fully descriptor-relative
`openat`/`renameat2` design, so uninterrupted inode custody against such an actor
is outside the claim.  Establishing that stronger property would require a
separate privilege or mount namespace, pinned parent descriptors throughout,
or immutable external storage.  The result established here is exact byte and
canonical-seal custody under the stated exclusive-host assumption.

## Preapproval checklist

No target compiler command is eligible until all of the following are complete:

1. plan, runner, verifier, package checks, closure tooling, and launcher are
   implemented and pass their full compiler-free Windows and Ubuntu suites;
2. the canonical plan is regenerated byte-exactly;
3. the source is committed and receives a new annotated D0R4 source tag;
4. branch and tag are pushed to the private repository;
5. a clean detached remote checkout is verified against that sole tag;
6. the package and repository controls are rehashed on Ubuntu;
7. two nonlaunching readiness scans agree and the campaign, final seal root,
   and staging seal root are absent;
8. the exact commit, tree, tag object, plan, package, controls, readiness record,
   host, launcher, and command are disclosed;
9. fresh explicit approval names the immutable tag object, irreversible claim,
   exact launcher command, and single compiler invocation.

The frozen dedicated clean-server transport argv is:

```text
/usr/bin/env -i HOME=/home/ubuntu LANG=C LC_ALL=C LOGNAME=ubuntu PATH=/usr/bin:/bin SHELL=/usr/bin/bash TZ=UTC USER=ubuntu /usr/bin/tmux -S /home/ubuntu/wafer-qeq-evidence/d0r4-target-run001-v1.tmux.sock -f /dev/null new-session -d -s waferqeq-d0r4-target-run001-v1 'exec /usr/bin/python3 -I -B /home/ubuntu/wafer-qeq-d0r4-target-source-v1/tools/launch_exp016_d0r4_target_run001_v1.py'
```

It creates a fresh dedicated tmux server under an empty, eight-key transport
environment, loads only `/dev/null` as configuration, and enters the isolated
Python launcher through the exact bound Bash and Python paths.  The campaign,
socket, and session must all be proved absent immediately before launch.  The
session must finish and the immutable receipt pair must exist before
verification.  Existing-server reuse and automatic retry are forbidden.

After the session finishes, the raw receipt and sidecar remain non-advancing.
The exact order is: retain offline verification; retain immediate same-host
verification; invoke the tagged builder in `seal-core` mode with the frozen
five inputs and exact staging/final paths; verify the complete published seal;
then invoke the same tagged builder in `close` mode with the pre-existing
archive and manifest.  No closure command may run before the tmux session has
finished, and no seal or closure command may invoke the compiler, simulator,
runtime, or WSE.

It must not be executed until the prospective identities above have been
realized, qualified, disclosed, and freshly approved.
