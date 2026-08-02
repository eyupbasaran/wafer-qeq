# Experiment016 D0R4 v2 target-compile recovery protocol

Status: prospective, compiler-free qualification only

Plan version: 2

Run: `run-001`

## Purpose and authority boundary

D0R4 v2 preserves the exact repaired 3x1 WaferQEq target while repairing one
preclaim evidence-contract defect in the frozen D0R4 v1 runner. It asks only
whether the byte-identical target package is accepted once by the frozen SDK
2.10/WSE-3 compiler path and produces a bounded, content-addressed output
tree.

This protocol does not authorize its compiler invocation. Compiler-free
qualification, an immutable v2 commit/tree/tag object, exact host preflight,
full disclosure, and fresh explicit one-shot approval are required first. It
never authorizes runtime, Fabric Simulator, physical WSE, timing, cycle,
performance, chemistry, production, or independent scientific claims.

## Immutable D0R4 v1 history

The accepted v1 transport entered this frozen source lineage:

- commit: `97c23abc41634bedcbcaea1c17d8842ea04a4200`;
- tree: `00332b8312a7b14c11a0a2ebb30932a9c4585340`;
- annotated tag: `private-d0r4-exp016-target-source-v1`;
- tag object: `9e074d378144848719869cbbb82e72cf2662c52e`;
- bundle SHA-256:
  `d4525a4dbd3c9961236d884ef014cfb4f430b3308136e862ae51f31912b8dfe3`;
- bundle size: 2,948,429 bytes;
- plan SHA-256:
  `b1dd8e5e0164b6e4da240097227ad22e111f9a96923c795c8e419ad017eaa9ec`;
- runner SHA-256:
  `16b8014f579538822ec24ca129cc7770fb516c92ed29e7cab11e6cfa07a8d88b`;
- verifier SHA-256:
  `ca5b50592475498c163ad11b70caffdd9a3baf2bc80bdc16ca293ea7b23f8c1f`;
- readiness-module SHA-256:
  `06d62139832a72fdd0fcd83de27357052b6707f31d4cc07feda18d3ccfd8c46e`;
- launcher SHA-256:
  `36b76cf03509e9a6fc85e34d9a142ded4dea5b870ce8bac31de788080f421425`.

The transport command was accepted, and the retained dedicated socket ctime
observation is `2026-08-02T11:29:17.229424622Z`. Its stale lstat identity is a
Unix socket with permission mode `0600`, UID/GID 1000, device 66305, inode
271802, and link count one. The complete accepted argv is retained in
`provenance/d0r4/exp016-d0r4-v1-preclaim-diagnostic-v1.json`.

The runner then rejected the qualified readiness record before
`create_attempt`. The entire v1 campaign parent, campaign, and claim remained
absent. The frozen control flow establishes zero version-probe, compiler,
runtime, simulator, and WSE launches. This is a source-based inference from
the pre-`create_attempt` failure boundary, not a retained process transcript.
V1 `run-001` was not consumed, but its tag and authorization remain immutable;
v1 is not authorized for another launch.

## Transparent diagnostic limitation

The original tmux pane stdout and stderr were not retained, so this recovery
does not invent raw stream hashes or claim possession of a transport
transcript. The frozen runner deterministically reconstructs the canonical
2,726-byte preclaim record at SHA-256
`21bf118dc2ab6be414eef178764515eb5854a25c0309bcfe79de2744f94c804e`.
That reconstruction is checked in as
`provenance/d0r4/exp016-d0r4-v1-preclaim-runner-record-reconstructed-v1.json`
and is explicitly labeled as reconstructed rather than raw capture.

The diagnostic record binds the source, controls, actual qualified readiness
record SHA-256
`a9f15c7c25ad72e285946d09e8b1c54796ebd73c923b4d519c1a89ce3e15a6b5`,
postflight absence observations, transport identity, control-flow inference,
and limitations. Its SHA-256 is
`2e3ce40882058273732240977d84b93f34ff7cf7c4c3e10b14ec0bb97341f479`.

## Exact defect and single causal repair

The unchanged readiness-v1 producer correctly emitted an advisory authority
map in which every field, including `compiler_observation`, was false. The v1
target runner incorrectly compared that producer record with the D0R4 target
protocol authority map, in which `compiler_observation` is true. The exact
mismatch was therefore producer `false` versus consumer `true`.

V2 makes the readiness record authority an explicit, closed plan field at
`sdk_readiness.record_authority`. All its values are false. The v2 consumer
validates readiness evidence against that map while retaining the separate
target-protocol authority map for a future terminal compiler-observation
receipt. The readiness module and its schema remain byte-identical v1
controls. Qualification must exercise the actual producer-to-consumer path;
consumer-only synthetic fixtures are insufficient.

No CSL, target-package, compile-argv, descriptor, image, algorithm, or intended
semantics changes in v2.

## Prospective v2 namespace

- checkout: `/home/ubuntu/wafer-qeq-d0r4-target-source-v2`;
- source package:
  `experiments/016_generic_csl_backend/d0r4_target_v2/package`;
- plan: `provenance/d0r4/exp016-d0r4-target-compile-plan-v2.json`;
- runner: `tools/run_exp016_d0r4_target_compile_v2.py`;
- verifier: `tools/verify_exp016_d0r4_target_compile_receipt_v2.py`;
- launcher: `tools/launch_exp016_d0r4_target_run001_v2.py`;
- closure builder:
  `tools/build_exp016_d0r4_target_compile_closure_record_v2.py`;
- closure schema:
  `provenance/d0r4/exp016-d0r4-target-compile-closure-schema-v2.json`;
- core-seal manifest schema:
  `provenance/d0r4/exp016-d0r4-core-evidence-seal-manifest-schema-v2.json`;
- annotated source tag: `private-d0r4-exp016-target-source-v2`;
- campaign:
  `/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001`;
- claim bytes:
  `waferqeq-exp016-d0r4-target-compile-v2-attempt run-001\n`;
- dedicated socket:
  `/home/ubuntu/wafer-qeq-evidence/d0r4-target-run001-v2.tmux.sock`;
- dedicated session: `waferqeq-d0r4-target-run001-v2`.

The plan, receipt, independent-verification, closure, and core-seal manifest
interfaces are v2. The readiness producer, preclaim-failure interface,
canonical USTAR profile, and version probe remain their unchanged v1 controls.
The seal namespace uses the v2 campaign name while retaining `seal-v1` as the
canonical archive-format suffix.

## Byte-identical target package

The v2 package must have exactly the same 27 path/payload pairs and 105,607
bytes as v1. Its shared identities are:

- canonical tree SHA-256:
  `f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d`;
- manifest SHA-256:
  `e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050`;
- `layout.csl` SHA-256:
  `09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32`;
- `pe.csl` SHA-256:
  `2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662`.

The v2 freeze record binds byte identity to the v1 package and retains no
launch authority. The manifest still sets `launch_enabled` false and the
compile request still sets `execution_authorized` false.

## Frozen prospective action

The prospective sterile transport is fixed as:

```text
/usr/bin/env -i HOME=/home/ubuntu LANG=C LC_ALL=C LOGNAME=ubuntu PATH=/usr/bin:/bin SHELL=/usr/bin/bash TZ=UTC USER=ubuntu /usr/bin/tmux -S /home/ubuntu/wafer-qeq-evidence/d0r4-target-run001-v2.tmux.sock -f /dev/null new-session -d -s waferqeq-d0r4-target-run001-v2 'exec /usr/bin/python3 -I -B /home/ubuntu/wafer-qeq-d0r4-target-source-v2/tools/launch_exp016_d0r4_target_run001_v2.py'
```

Only after the v2 claim is irreversibly created may the runner perform one
version probe and at most one direct-argv compile:

```text
/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc ./layout.csl --arch=wse3 --fabric-dims=10,3 --fabric-offsets=4,1 --params=width:3,height:1,REDUCE_COLOR_ID:8 --memcpy --channels=1 --width-west-buf=0 --width-east-buf=0 -o out --out-routes
```

The raw success receipt and both verifier modes remain nonadvancing. Only a
positive authenticated v2 closure over the complete v2 core seal may establish
the exact target compiler observation and advance to F0. Every negative or
infrastructure outcome remains terminal and nonadvancing.

All unchanged v1 closure and custody threat-model requirements remain in
force: exclusive cooperative custody, complete campaign binding, independent
offline and immediate same-host verification, canonical USTAR sealing,
collision failure, no automatic retry, quarantined outputs, and no claim of
protection against malicious root or same-UID races. The only namespace-level
change is that every path-bound plan, campaign, receipt, verification,
closure, seal-manifest, tag, transport, and control interface is the explicit
v2 interface described above.

## Qualification before fresh approval

Before any v2 transport is presented for approval, qualification must prove:

1. canonical plan-v2 regeneration and exact schema/path closure;
2. immutable v1 source, plan, controls, reconstruction, and diagnostic hashes;
3. path-for-path byte equality of every v1/v2 package file;
4. explicit separation of all-false readiness authority from target authority;
5. actual readiness producer-to-v2-consumer acceptance and mismatch mutations;
6. runner/verifier/launcher/builder agreement on all v2 schemas and paths;
7. complete compiler-free Windows and Ubuntu tests and lint;
8. a clean detached v2 checkout with its sole annotated source tag;
9. an absent v2 campaign, claim, socket, session, seal root, and staging root;
10. two identical qualified readiness scans and no competing relevant process;
11. disclosure of the exact v2 commit, tree, tag object, plan and control
    hashes, host, transport argv, and compiler argv; and
12. fresh explicit approval naming the immutable v2 tag object, irreversible
    claim, exact transport, and single compiler invocation.

Qualification is compiler-free and grants no execution authority.
