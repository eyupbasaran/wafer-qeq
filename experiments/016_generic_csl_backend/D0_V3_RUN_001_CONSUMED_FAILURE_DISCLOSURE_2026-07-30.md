# D0 v3 run-001 consumed-failure disclosure

This note closes the single authorized D0 v3 compiler-observation attempt for
Experiment 016. It is an evidence and causal-classification record, not a
scientific result.

## Scope and nonclaims

The compiler/version probes ran under the deliberately narrow D0 boundary.
This closure grants no authority: all 14 top-level closure authorization flags are false. The retained verifier separately preserves the consumed receipt's historical ``compiler_observation: true`` scope. That historical scope is not new or continuing authorization. No runtime, fabric
simulator, physical WSE, chemistry workload, timing, cycle, performance,
production, or independent scientific result was observed. This run does not
advance to F0.

## Frozen source custody

The consumed source was commit
`1e5e9efa97ee1c2c75ca785e7e824aff79c243a8`, tree
`b0578401815bb35aeb9d409a0fd2ef33e9c5696d`, source-tag object
`186db2994351d4e943b315e7b9209b687bfbdbe0`, and qualification-tag object
`f72887c5819e32d44c4b67db8417e0179b33576a`. The pretag and tagged source
qualification runs were qualified. The locally retained tagged artifact
contains 198 passing tests with zero errors, failures, or skips.

## Consumed one-shot chronology

The claim `waferqeq-exp016-d0-attempt-v1 run-001` was created before the
processes. The version probe exited 0 and reported
`CSL version 2.10 (Cerebras SDK)`. Exactly one compiler invocation then ran and
exited 1. Its stdout and stderr captures were complete, untruncated, and did
not time out. The attempt is permanently consumed. No rerun of D0 v3 run-001
is permitted.

## Primary compiler outcome

In the archived `pe.csl`, line 456 was compiler-observed with
`declaration shadows builtin type`; the compiler also reported the import site
at `layout.csl:74:7`. This compiler diagnostic caused the exit status of 1.

Lines 640 and 659 were identified only by static inspection of the archived
source after the run. They are same-class latent declarations, but neither was
compiler-observed in this attempt and neither may be represented as causal for
the observed compiler exit.

## Secondary collector defect

After the raw development compiler receipt had been retained, the outer
collector emitted `unexpected-collector-error` with
`ObservationSchemaError: receipt schema, outcome, or nonauthority boundary
differs`. That secondary collector defect prevented a promoted compiler
observation record. It did not cause the compiler rejection.
The terminal and verifier projections therefore retain
`compiler_observation_recorded: false` and `advances_to_f0: false`.

## Evidence integrity

The immutable failure archive is 256,000 bytes with SHA-256
`888ce7c2d667261d12a6ee8d521c4d781ff45284baec2e72ae2270d8991a8c6e`.
The repository inventory records all 47 safe, unique archive members and was
generated post hoc by hashing that immutable archive; repository tests do not
depend on the out-of-repository tar file.

The retained independent-verifier file has two intentionally different byte
identities. The raw capture is 1,506-byte UTF-16LE with BOM and CRLF, SHA-256
`0e71d8a1fd15df961b67a3f012475b16ebc609d91c6c28aed33a7402589534c2`.
Its canonical parsed projection is 751-byte ASCII JSON plus LF, SHA-256
`e4dc0b79a4ebbd361fa1c17de208fec9418f77f00feb3eb13e3d48872d1a4e63`.
The verifier status is `verified-retained-failure`; although
`same-host-live` mode was requested, retained-failure semantics report
`same_host_live_checks_performed: false`.

## Disposition

D0 v3 run-001 is closed as a consumed compiler rejection plus secondary
collector failure. It authorizes no science claim and does not advance to F0.
Any future compiler observation belongs to the fresh D0R1 adaptive repair
campaign, rooted at `/home/ubuntu/wafer-qeq-evidence/exp016-d0r1/run-001`,
with fresh branch and tag namespace. It cannot be treated as a rerun or
replacement outcome for this consumed attempt.
