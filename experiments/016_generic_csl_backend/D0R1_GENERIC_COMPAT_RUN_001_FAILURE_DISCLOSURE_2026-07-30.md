# Experiment016 D0R1 generic compatibility run-001 failure disclosure

Status: closed, nonqualifying, no compiler invocation
Date: 2026-07-30

## Disposition

The only authorized D0R1 generic compatibility attempt, `run-001`, is
irreversibly consumed. It failed closed during host-custody collection before
the version probe or compiler could be invoked. It must not be deleted,
restarted, relabelled, or used to authorize the WaferQEq target compile.
No D0R1 file, ref, receipt, or claim may be rewritten to change that result.

The retained receipt reports:

- status `generic-toolchain-syntax-not-established`;
- reason `sdk-entry-writable-by-others` at step `custody`;
- zero version-probe invocations;
- zero compiler invocations;
- zero runtime, simulator, and WSE launches;
- a clean process monitor with no relevant observed process;
- successful shared-lock acquisition and release; and
- terminal stage `lock-release-complete`.

This is a host-readiness failure, not evidence for or against CSL syntax
compatibility, WaferQEq compilation, chemistry, performance, simulation, or
physical WSE execution.

## Frozen source custody

- compatibility tag:
  `private-d0r1-exp016-compat-source-v1`;
- annotated tag object:
  `98340d42f7f4d8d04018ae45bf3362565afc33ce`;
- commit A:
  `1508dfc85b8fe4ec5a3203cb4e04d445fa5fdf88`;
- tree A:
  `e85fd8e3a404ae55cc381b2cc4882b4add015a4f`.

The tag remains published and immutable. No D0R1 source or qualification tag
was created.

## Retained run evidence

The irreversible claim has SHA-256
`dff491e459cddf678fe033a2d9a3c612e965a204af4759a59491bf7a2c53b821`
and size 47 bytes.

The canonical terminal receipt has SHA-256
`52b8f8f7ded680c47611390b36f3c9d4acb5e66d8a2af79c14b15fbcaab20946`
and size 11,063 bytes. Its exact sidecar has SHA-256
`7b20bde5dba69d81c8c98b0125cc6d1ee473dcd79028e25489f8dc2853d75406`
and size 106 bytes. The sidecar names that receipt and states the same receipt
digest.

The launcher stdout has SHA-256
`94dd5cfd29d56d5883a0e1d81f0393960dd68f895a326aff83dc13beab37ee66`
and size 262 bytes. Launcher stderr is empty.

## Host-custody cause

The only group/other-writable entry found under the fixed SDK tree was:

`csl-extras-202604101435-6-d2f7d96e/examples/benchmarks/conjugate-gradient/__pycache__`

It was an Ubuntu-owned directory with mode `0775`. Its two regular files were
mode `0644`. The exact one-row inventory has SHA-256
`cc91fb44b3c2c904a52ff3d5ad574a4d78980d57737d4dc56a2f70d733593060`.

After the failed evidence was retained and copied, that directory was changed
to mode `0755`. A complete follow-up scan then found zero group/other-writable
SDK entries. That prospective host repair does not change, cure, or reopen the
consumed D0R1 result.

## Independent-verifier defect

The frozen D0R1 independent verifier rejected the retained receipt with:

`VerificationError: terminal reason/step binding differs`

The replay returned exit code 1. Its stderr has SHA-256
`f60eb096c3fae6951aa391e3140122599b575db98fbb01825aca48c1cc78f219`
and size 1,162 bytes; stdout is empty.
Before that mapping failure, the verifier accepted canonical JSON/LF framing,
the receipt/sidecar/claim identities, plan/source/control structure, partial
exclusivity structure, and all execution counts. No completed verification
record exists: the attempted live-verification file is empty, and final
same-host checks were not reached. Git custody, repository-control identity,
after snapshots, complete SDK fingerprint stability, and live post-failure
process absence are therefore not formally verified by D0R1.


Static audit established two defects in the frozen verifier:

1. `sdk-entry-writable-by-others` is emitted by the runner at step `custody`
   but is absent from the verifier's reason registry.
2. The terminal verifier has no accepting stage-shape predicate for custody
   failures, so adding the missing string alone would still be insufficient.

The same audit found broader runner/verifier reason-policy drift. Therefore no
post hoc patch may qualify D0R1. The receipt and verifier failure are retained
together as a nonadvancing diagnostic.

## Prospective recovery

Any new attempt requires a separately named D0R2 protocol, source tag,
campaign root, and explicit authorization. D0R2 must acquire the shared lock
before a non-consuming, two-scan SDK readiness gate; create its irreversible
claim only after readiness passes; retain the lock through the one-shot; and
test complete runner/verifier reason-stage parity. Target compiler-observation
integration remains deferred until a D0R2 generic result succeeds and is
independently verified.
