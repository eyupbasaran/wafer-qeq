# Experiment016 D0R5 v1 target-compile recovery protocol

Status: prospective source; compiler-free qualification only

## Purpose

D0R5 v1 is a fresh one-shot lineage for the exact WaferQEq 3x1 target that
was presented to D0R4 v2. It repairs only process permission custody. It does
not change the chemistry algorithm, descriptor, images, CSL source, compile
arguments, SDK identity, WSE architecture, or interpretation boundary.

D0R4 v2 is consumed and has no retry. Its compiler invocation returned zero,
but the inherited host mask allowed compiler products to be created as 0775
directories and 0664 files. The frozen output inventory rejected `out.json`
with `file-writable-by-others`. That retained attempt therefore records no
authenticated compiler observation, no output custody, no target compile,
and no F0 advancement.

## Frozen target payload

D0R5 reuses, byte for byte, the target package at:

`experiments/016_generic_csl_backend/d0r4_target_v2/package`

The package remains bound by:

- canonical tree SHA-256
  `f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d`;
- `layout.csl` SHA-256
  `09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32`;
- `pe.csl` SHA-256
  `2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662`;
- manifest SHA-256
  `e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050`.

No payload copy is introduced. This prevents an administrative repair from
silently becoming a scientific or compiler-source change.

## D0R4 v2 predecessor binding

The prospective plan binds the consumed D0R4 v2 attempt directly, including:

- source commit `6505b9e32a3d93d36a2d0bf220ff047d4af10a34`;
- source tree `d5fb587196f57ddd5c1d1d6b9f9cb8b9b92f8124`;
- tag object `f38d09275ea9faabf38bad6df7d98d1f23a13b2c`;
- receipt SHA-256
  `6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3`;
- receipt-sidecar SHA-256
  `73a96b21f865e5e9393434743ebd17d6b77dd31b140ef1c23fa95017b0b38af3`;
- non-authoritative quarantine tar SHA-256
  `f8a11b521addee2fb423b15a4e98de803bf14cb4515e51c243034d4269599350`;
- quarantine inventory SHA-256
  `669dc0b39484106caf3e452b7509ed1565e6453c09c12ef15c071dac08cbd4dd`;
- frozen verifier SHA-256
  `34abcdb535e74f2bebafe08d164197c61f7f1aed67e8f03022f7b8c7242e6924`.

The frozen D0R4 verifier rejected that terminal receipt because its generic
identity-stage model did not cover a clean compiler exit followed by an
output-inventory permission failure. D0R5 does not edit or reinterpret that
verifier. The original target-compile closure remains absent. A distinct
failure-repair closure is complete, nonadvancing, and carries no compiler,
output-custody, target-compile, F0, execution, chemistry, timing, cycle, or
performance authority.

The failure-only recovery is bound by:

- repair commit `3fe3cf7385a0a6e066465144ebb939e0a34ac5a9` and tree
  `b7ed301c2d99127d7480c813cdeaf50697cd86ce`;
- repair tag object `3bd76a989b427cbab166c8e1f2ba3d714c3f5945`;
- offline and same-host verification SHA-256 values
  `43f803fe3d67ff4cef68be84b105ba1309335dedf8134f292592e3c8deebfcab`
  and
  `ce5a315af03f40c0f142824528e3f033ed606596051e6c51cb99d5f8bc06e983`;
- canonical 80-member recovery archive SHA-256
  `0d8f0e5ccef902dc69bd75dd4f8e89b846960169a78fef27bc71adc33fa10138`
  and manifest SHA-256
  `5dacf68a0907293c82feb495be3c77453d72352cef0f7b158616d949ba9bd99e`;
- failure-repair closure SHA-256
  `52921363dac44cfe23e64aed67d8307139549d8b904b904de766ce6c9bae8b9c`
  and sidecar SHA-256
  `6578416cafe94eaebe97d49a8694027a115a5fedec3a91e4251714bdaf164e07`;
- evidence commit `5225f6a0ca9e97c62104cd17799a370d97510987`, tree
  `5cc17a0d313efc7ab1f2a9d85475f6a62b79b1ff`, and annotated tag object
  `b8fff54bf3d3eb2c294027e18cca8d48aaebb322`;
- evidence bundle SHA-256
  `20e00e592a3cead7502aefbaea324bc9fa03ba77a13a6a33e426e5d5cef0b52f`;
- compact custody-record SHA-256
  `050e9820d065b2295152c146d32fe4d7ddfa659f16f38349e1c727a38ff6dda3`.

The D0R5 source commit must be a direct child of that evidence commit. The
ancestry and source-tag message independently bind the same predecessor.

## Permission-custody repair

The required effective umask is exactly `0077`.

1. The sterile D0R5 launcher calls `os.umask(0o077)` once after interpreter
   authentication and immediately before repository `chdir` and `execve`.
2. The D0R5 runner reads-and-normalizes the inherited mask as its first
   production-startup control. A different prior value yields the specific
   nonconsuming preclaim error `runner-umask-mismatch` before lock acquisition,
   SDK readiness, plan loading, campaign creation, or claim creation.
3. The bounded version/compile child process receives `umask=0o077`
   explicitly, so its file-creation policy is not dependent on a future
   refactor of the parent process.
4. Output custody continues to reject group- or other-writable regular files
   and roots. The repair does not weaken inventory validation.

Under normal creation modes, 0777 directories become 0700 and 0666 files
become 0600. The compiler remains free to request stricter modes.

## Fresh one-shot namespaces

- source root: `/home/ubuntu/wafer-qeq-d0r5-target-source-v1`;
- annotated tag: `private-d0r5-exp016-target-source-v1`;
- campaign: `/home/ubuntu/wafer-qeq-evidence/exp016-d0r5-target-compile-v1/run-001`;
- claim text: `waferqeq-exp016-d0r5-target-compile-v1-attempt run-001` plus LF;
- tmux socket:
  `/home/ubuntu/wafer-qeq-evidence/d0r5-target-run001-v1.tmux.sock`;
- tmux session: `waferqeq-d0r5-target-run001-v1`;
- receipt schema: `waferqeq.exp016.d0r5-target-compile-receipt.v1`;
- verifier schema: `waferqeq.exp016.d0r5-target-compile-verification.v1`;
- closure schema:
  `waferqeq.experiment016.d0r5-target-compile-closure.v1`.

The D0R4 v2 campaign, source tag, receipt, quarantine snapshot, frozen
verifier, recovery seal, failure-repair closure, evidence commit, and evidence
tag are immutable predecessors. No D0R5 tool writes to them.

## Qualification boundary

Qualification is compiler-free and must include:

1. canonical plan regeneration and exact retained-byte equality;
2. launcher call-order tests proving one `0077` establishment before handoff;
3. a production-preflight test proving a mismatched mask is nonconsuming and
   prevents readiness and claim activity;
4. a child-process boundary test proving `umask=0o077` is passed to `Popen`;
5. a POSIX creation probe proving 0700 directories and 0600 files;
6. output-inventory tests accepting secure 0700/0600 products and rejecting
   group- or other-writable products;
7. byte checks for the unchanged D0R4 v2 target package;
8. unit tests for the fresh verifier and closure namespaces;
9. lint and source-only test completion on Windows and Ubuntu.

Qualification must not call `cslc`, a version probe wrapper, Fabric Simulator,
the Cerebras runtime, or a WSE endpoint. Passing qualification grants no
compiler, runtime, chemistry, correctness, cycle, or performance authority.

## Source-freeze mode requirement

The launcher is an authenticated executable control. Before the prospective
source commit or annotated tag is created, its Git index mode must be staged as
`100755`, including when the source tree is prepared on Windows. The freeze
operator must use
`git add --chmod=+x tools/launch_exp016_d0r5_target_run001_v1.py` and verify the
resulting index mode. A working-tree permission observation, plan declaration,
or later remote `chmod` is not a substitute for the committed tree mode. Until
that staging step and the remaining predecessor-lineage binding are complete,
D0R5 remains unfrozen and no one-shot launch is authorized.

## Launch authority

Creating `run-001` is irreversible. No launch is authorized by this document,
by source qualification, or by any prior approval. After a final source tag is
frozen and compiler-free Ubuntu qualification passes, the operator must review
the exact transport and compiler command. A fresh explicit one-shot approval
is then required. The approved invocation, if any, may occur exactly once.
