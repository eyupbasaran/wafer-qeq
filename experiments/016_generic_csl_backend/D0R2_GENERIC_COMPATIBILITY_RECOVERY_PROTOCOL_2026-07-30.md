# Experiment016 D0R2 generic compatibility recovery protocol

Status: prospective, generic-only, non-runtime
Version: 1
Run: `run-001`

## Purpose and boundary

D0R2 repairs the host-readiness and independent-verification defects exposed
by the consumed D0R1 generic compatibility attempt. It asks only whether the
same independent 1x1 CSL program is accepted by the fixed SDK 2.10 WSE-3
compiler.

D0R2 is not a rerun of D0R1. It does not authorize the WaferQEq target
compiler observation, runtime, Fabric Simulator, physical WSE execution,
timing, performance, chemistry, or scientific claims. Target-stack
integration is deferred until the D0R2 generic result succeeds and is
independently verified.

## Immutable D0R1 predecessor

D0R1 `run-001` remains closed and nonqualifying:

- compatibility tag object:
  `98340d42f7f4d8d04018ae45bf3362565afc33ce`;
- commit A:
  `1508dfc85b8fe4ec5a3203cb4e04d445fa5fdf88`;
- tree A:
  `e85fd8e3a404ae55cc381b2cc4882b4add015a4f`;
- claim SHA-256:
  `dff491e459cddf678fe033a2d9a3c612e965a204af4759a59491bf7a2c53b821`;
- terminal receipt SHA-256:
  `52b8f8f7ded680c47611390b36f3c9d4acb5e66d8a2af79c14b15fbcaab20946`;
- receipt-sidecar SHA-256:
  `7b20bde5dba69d81c8c98b0125cc6d1ee473dcd79028e25489f8dc2853d75406`;
- verifier-replay stderr SHA-256:
  `f60eb096c3fae6951aa391e3140122599b575db98fbb01825aca48c1cc78f219`.

No D0R1 file, ref, receipt, or claim may be rewritten, removed, or presented
as D0R2 evidence.

## D0R2 namespace

The fixed source custody is:

- checkout:
  `/home/ubuntu/wafer-qeq-d0r2-source-v1`;
- branch:
  `agent/private-d0r2-exp016-source-v1`;
- annotated compatibility tag:
  `private-d0r2-exp016-compat-source-v1`;
- campaign root:
  `/home/ubuntu/wafer-qeq-evidence/exp016-d0r2-compat-v1/run-001`;
- shared lock:
  `/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock`.

The irreversible claim bytes are:

`waferqeq-exp016-d0r2-compat-v1-attempt run-001\n`

The D0R2 tag and plan bind the exact generic runner, independent verifier,
readiness module, two CSL source files, and unchanged version probe. A fresh
explicit operator authorization is required after source qualification and
before the runner may create the claim.

## Non-consuming host readiness

Host readiness occurs before claim creation. The runner must:

1. acquire the shared compiler/simulator lock;
2. confirm that the D0R2 campaign and claim are absent;
3. perform two complete, bounded, descriptor-relative SDK-tree scans;
4. require the scans to be identical;
5. create the campaign and irreversible claim only after readiness passes;
6. retain the same lock continuously through claim creation, version probe,
   compiler attempt, postflight collection, and lock release.

A readiness rejection creates no D0R2 campaign directory or claim and invokes
no version probe, compiler, runtime, simulator, or WSE process. It therefore
does not consume `run-001`. A standalone readiness CLI is advisory, may be
repeated, writes no campaign state, and cannot authorize a launch.

Before source qualification on 2026-07-30, the three Ubuntu-owned SDK
ancestors `/home/ubuntu/software`, `/home/ubuntu/software/cerebras`, and
`/home/ubuntu/software/cerebras/sdk` were prospectively normalized from mode
`0775` to `0755`; ownership remained UID/GID 1000. The SDK root remained
`0755`, a complete follow-up scan found no group/other-writable SDK entry, and
no D0R2 campaign, claim, or child-process launch occurred.

Each readiness scan must:

- bind the canonical SDK root
  `/home/ubuntu/software/cerebras/sdk/cs_sdk`;
- require root UID 1000 and mode `0755`;
- reject root or entry races and unsafe directory-chain components;
- traverse without following symlinks;
- reject every symlink after bounded link-text observation, and reject every
  other unsupported file type;
- reject every regular file or directory for which `mode & 0022 != 0`;
- collect all mode violations rather than stopping at the first;
- enforce fixed entry, path, link-text, and aggregate-byte bounds; and
- return a canonical snapshot and digest suitable for independent replay.

The runner repeats the relevant custody scan after the compile-only attempt.
Post-claim drift is terminal and nonadvancing.

## Closed runner/verifier reason policy

The D0R2 runner and independent verifier maintain separate reason-stage
registries. Compiler-free tests statically extract every literal runner
`ProbeError(code, step)` pair and require exact verifier coverage after
subtracting one explicit frozen allowlist of preclaim, emergency, or
publication-only paths.

The policy must:

- reject missing, duplicated, or multiply classified normal reasons;
- split or context-wrap helper errors that can arise at different semantic
  stages;
- validate the exact partial evidence shape for every terminal stage;
- make the runner reject, before publication, any receipt that the
  independent verifier would reject under the same frozen policy; and
- include real filesystem tests for group/other-writable files and
  directories plus end-to-end retained-receipt tests.

Synthetic happy-path snapshots alone are insufficient.

## Fixed generic operation

The program and compiler command remain the independent D0R1 compatibility
probe, copied into the D0R2 namespace and rebound by exact SHA-256. The only
authorized child calls after the claim are:

1. one exact version probe producing
   `CSL version 2.10 (Cerebras SDK)\n`; and
2. at most one compile-only 1x1 CSL invocation.

Runtime, Fabric Simulator, and WSE launches remain exactly zero.

## Qualification rule

Compatibility is established only if:

- readiness passed under the continuously held shared lock;
- the claim was created exactly once;
- the version probe and compiler each completed exactly once;
- compiler exit status is zero;
- output and all pre/post custody snapshots are stable;
- the canonical receipt and sidecar are retained;
- the independent verifier accepts them offline and on the same host; and
- a closure record binds the successful evidence to the D0R2 source tag.

Any other outcome is terminal after claim creation and cannot authorize the
target compiler observation.
