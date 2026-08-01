# Experiment016 D0R3 generic-compatibility recovery protocol

Status: prospective, compiler-free qualification only. This document does not
authorize creation of `run-001` or launch of any compiler, runtime, simulator,
or WSE process.

## Objective and boundary

D0R3 answers one narrow question: can the exact independent 1x1 CSL control be
accepted by the already bound SDK 2.10/WSE-3 generic compile path while the
actual in-SIF `sdk_debug_shell` process lineage is retained and authenticated?

It is not a WaferQEq compile and cannot establish chemistry correctness,
performance, runtime behavior, simulator behavior, or physical WSE behavior.
Even a positive D0R3 closure remains nonadvancing. It can only make a separate
WaferQEq target-compile protocol eligible for design and fresh approval.

## Immutable D0R2 predecessor

D0R2 `run-001` is consumed and must never be rerun, relabeled, or promoted. Its
formal result remains `generic-toolchain-syntax-not-established`, with reason
`process-monitor-anomaly`, despite compiler exit status zero:

- source tag: `private-d0r2-exp016-compat-source-v2`;
- tag object: `cbc8dd150e69332c08b47a0567dc5b2958bb1e99`;
- commit: `8dcfdf01453e2a8fdb4731ab7335c0c14da7c7df`;
- tree: `f6463acc3ac120a285df1cfda637a9111d6afa1f`;
- claim SHA-256: `3b69a4ffb79eb7c58e0635cafb8f79066cdd8684faf3c851d8a7793b8ceee779`;
- receipt SHA-256: `25a8b0060e98a8d9a23772b5288940496276a269f1587727a33f2b94226b4e90`;
- sidecar SHA-256: `b22a84694fd828193070fa5be3b288fe96d00b86eadc839481296de8859f7857`;
- sealed archive SHA-256:
  `ab11dcb6badc89c627228005a15e47ad63b1d5050c418c17fbaa53b88d2d8658`;
- runtime, simulator, and WSE launches: zero.

These identities are embedded in the canonical D0R3 plan as consumed-negative
predecessor evidence.

## Single causal change

The D0R2 monitor recognized only a host-path form of `sdk_debug_shell`. The
retained D0R2 transcript proves that the custody-bound SIF instead executed the
same compiler request through two exact states of one descendant PID. D0R3
changes only that process-lineage policy.

The allowed transient state is:

```text
executable: /usr/bin/env
argv: /usr/bin/env python /cbcore/bin/sdk_debug_shell compile <exact frozen compile suffix>
```

The required state is:

```text
executable: /cb/toolchains/buildroot/buildroot-all/main/202601080020-115-9c2a6e07/monolith/rootfs-x86_64/usr/bin/python3.11
argv: python /cbcore/bin/sdk_debug_shell compile <exact frozen compile suffix>
```

`<exact frozen compile suffix>` is byte-for-byte the suffix of the sole command
after `cslc`:

```text
./layout.csl --arch=wse3 --fabric-dims=8,3 --fabric-offsets=4,1 -o out --memcpy --channels=1
```

Classification is exact equality: no path normalization, prefix matching,
wildcards, extra arguments, dropped arguments, or reordered arguments. Both
any observed allowed state must be a descendant of the probe runner during the
monitored compile sequence. This does not claim a separately retained direct
parent link to the compiler leader; the compile-specific exact argv and the
runner-descendant relationship are the frozen evidence. The transient
`/usr/bin/env` state is optional and is not sufficient for success; at least
one exact required in-SIF Python state must be observed.

The monitor continues to fail closed on incomplete sampling, zero samples,
broken ancestry, unrecognized `sdk_debug_shell` states, runtime mode `run`,
`cs_python`, `fabric_simulator`, `simfab`, and any unrelated relevant process.
The same PID may appear across distinct authenticated exec states, but an
identical record in `observed_relevant_processes` cannot be duplicated.
Repeated anomaly samples are permitted only as negative terminal anomaly
evidence. Census rows retain unique-PID semantics. The verifier implements the
classifier independently by replaying the retained record; it does not
reconstruct historical `/proc` ancestry offline.

## Frozen prospective namespace

- branch: `agent/private-d0r3-exp016-source-v1`;
- detached checkout: `/home/ubuntu/wafer-qeq-d0r3-source-v1`;
- source: `experiments/016_generic_csl_backend/d0r3_compat_v1`;
- plan: `provenance/d0r3/exp016-d0r3-generic-compat-probe-plan-v1.json`;
- runner: `tools/run_exp016_d0r3_generic_compat_probe.py`;
- verifier: `tools/verify_exp016_d0r3_generic_compat_receipt.py`;
- closure builder: `tools/build_exp016_d0r3_compat_closure_record.py`;
- closure schema:
  `provenance/d0r3/exp016-d0r3-generic-compat-closure-schema-v1.json`;
- future annotated tag: `private-d0r3-exp016-compat-source-v1`;
- campaign: `/home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001`;
- exact claim bytes:
  `waferqeq-exp016-d0r3-compat-v1-attempt run-001\n`.

The CSL sources are byte-identical to the D0R2 controls. The version probe and
D0R2 readiness-v1 implementation are unchanged cross-namespace controls.

## Qualification before approval

Before any claim or compiler launch, all of the following must hold:

1. canonical plan regeneration and byte comparison succeed;
2. D0R2 plan, runner, verifier, source tag, receipt, sidecar, claim, and sealed
   evidence remain unchanged;
3. the retained D0R2 transcript replays cleanly under the D0R3 classifier;
4. one-field, structural, ancestry, forbidden-token, incomplete-monitor, and
   missing-required-state mutations all fail closed;
5. runner and independent verifier classifiers and custody truth tables agree;
6. the complete Windows and Ubuntu compiler-free test and lint gates pass;
7. a clean commit, tree, and annotated tag are frozen and their identities are
   disclosed;
8. a clean detached Ubuntu checkout has that tag as its sole HEAD tag;
9. source/control/Git/process preflight passes with no competing Cerebras,
   compiler, simulator, or runtime experiment;
10. the entire D0R3 campaign and `run-001` claim are absent;
11. the shared lock and the unchanged two-scan D0R2 readiness gate qualify.

Only after those checks may an exact one-shot command and all frozen identities
be presented for fresh explicit approval. Qualification must not invoke the
target compiler. A rejected readiness or preclaim gate is non-consuming and
launches no child process.

## One-shot and outcome rules

After the exact claim is created, the attempt is irreversible. There is no
automatic retry under any result, interruption, timeout, transport failure, or
operator mistake.

A positive compatibility classification requires all frozen readiness,
locking, claim, version-probe, compiler, output, source, repository, SDK/SIF,
environment, process-lineage, census, monitor, custody, receipt, sidecar,
offline-verification, same-host-verification, and closure conditions to pass.

`process-monitor-anomaly` is valid only as a negative terminal outcome when
base custody is unchanged, the custody aggregate is false, and the monitor is
incomplete or anomalous. `sdk-debug-shell-descendant-not-observed` is valid
only as a negative terminal outcome when the monitor is complete and clean but
the exact required in-SIF Python state is absent. Neither outcome establishes
compatibility or authorizes another attempt.

The closure accepts only a positive D0R3 receipt plus its exact sidecar and
canonical offline and same-host verification records. It records
`compatibility_established: true` while keeping every scientific, performance,
runtime, simulator, WSE, and target-compile authority false.
