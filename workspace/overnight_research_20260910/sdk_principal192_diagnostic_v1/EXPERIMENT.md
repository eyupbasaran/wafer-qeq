# First-call native SpMV phase diagnostic

Prepared 2026-09-09 23:44 UTC. This is a fresh observation experiment after
the preserved sdk_principal192_v1 first-output timeout. No previous operation
is retried and no previous source or result is overwritten.

Question: which device phase is reached after all host inputs have been
verified? The exact same 192-row H32 principal slice,8x8 grid,3 vector values
per PE and first s input are retained. The only device-source changes are
bounded simprint observations documented in EVENT_LEDGER.md. The preceding
four-call sequence is shortened prospectively to one call. This cannot
qualify repeated-call reset behavior or native performance.

All nine initial matrix readbacks, the initial y sentinel and the first x
readback remain. If the product completes, use the unchanged exact dyadic
gamma34 numerical rule on192 output values, then check x and all nine matrix
fields again. A completed protocol has22 raw records,35 transfer/entrypoint
operations and78 host-stage records. Host markers are orchestration evidence,
not device phase completion. Device events must be parsed per PE/call/sequence.

One compile (180s bound), static-memory gate, and conditionally one simulator
session (180s bound). Sample sim.log against1MiB and full trace files against
16MiB, terminating only this runner's process group on a threshold or timeout.
These are sampled termination thresholds, not hard quotas. Trace suppression
is retained. Runner/bootstrap450s and one SSH600s bounds leave retrieval margin;
absolute05:00UTC guards remain. No automatic or within-operation retry.

Package:110,547 bytes,16files, SHA-256
`7f23ce5ef408de58d1033acac6f71c334973d94ce17ebb9e258ee8a5823f146d`.
Remote namespace: `/home/ubuntu/qeq-sdk-principal192-diagnostic-20260910-v1`.
Source/source-preservation review passed. Final independent host-driver,
watchdog and launcher tests are required before launch.

Decision rule: a missing phase guides one isolated next diagnostic. A complete
instrumented numerical pass qualifies only this observer revision. Neither
outcome establishes that an inherited ordering concern caused the previous
timeout. No guard or routing repair is authorized by this document alone;
any subsequent source correction must be justified by reviewed evidence.
