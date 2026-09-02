# M4 run-002 endpoint and Q7-window erratum (2026-09-02)

## Status

This is a forward-only transport and qualification-window correction for the
already authorized M4 run-002 campaign. It does not change the scientific
source, dataset, P/S definitions, process order, compile count, timing policy,
acceptance thresholds, retry policy, or physical-WSE prohibition.

## Correction

The authorized EC2 instance was stopped and later started again. Its public
IPv4 transport endpoint changed from historical `16.171.34.189` to current
`13.60.31.131`. The host remains bound to:

- SSH user `ubuntu`;
- private hostname `ip-172-31-47-234`;
- private IPv4 address `172.31.47.234`;
- `/etc/machine-id` SHA-256
  `b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968`;
- frozen ED25519 host-key fingerprint
  `SHA256:OpC7SsbadtZ2PyaIADFzjbuw8aOFs/GmfqCpVbI1BDA`.

The old public endpoint remains valid only as historical provenance in earlier
receipts and records. It must not be used as the current transport target or
reported as the current Q7 execution environment.

The unlaunched attempt-010 transport was frozen to the old endpoint and to an
acceptance window ending 2026-08-31 UTC. No SSH process was started for that
transport, so it is neither a consumed remote qualification attempt nor a
scientific failure. Its local immutable bytes remain nonlaunch evidence; its
remote namespaces must remain absent and be checked before attempt 011 writes.

The compiler-free Q7 attempt-011 observation window is inclusive from
`2026-09-02T00:00:00Z` through `2026-09-04T23:59:59Z`. This window applies only
to new Q7 observations and the forward activation-repair freeze. Historical
August receipts, qualifications, and failure closures retain their original
timestamps and validators.

## Authority boundary

This erratum authorizes no compilation, materialization, simulator/runtime
execution, timing access, chemistry or performance outcome access, automatic
retry, overwrite, scope expansion, or physical WSE-3 execution. Q7 remains a
compiler-free governance qualification. Any later run-002 execution remains
subject to the previously frozen one-shot sequence and requires a newly
qualified Q7 record plus a one-file forward activation receipt.
