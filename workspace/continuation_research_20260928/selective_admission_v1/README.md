# ABI30 actual compile admission assembler

This local-only adapter preserves the authenticated ABI29 evidence join. It
requires a separately completed compile, closed retrieval, exact captured ACK
and fresh all35 initialized-ELF audit for the selected policy. Root owns those
operations and the eventual invocation of this assembler.

Required arguments:

```
--accumulation-policy {0,1}
--compile-root PATH
--static-audit PATH
--static-audit-sha256 SHA256
--receipt-sha256 SHA256
--ack-sha256 SHA256
--output FRESH_DIRECTORY
```

The output is `admission.json` and canonical relative nonnumeric evidence
siblings. The admission schema is
`cho105-sdk-selective-compile-admission-v1`. It binds ABI30, the required typed
policy, exact compiler parameters, complete build/source inventories, immutable
chi/B and matrix fixture identities and every receipt/ACK/static/source hash.
No reference charge archive is loaded or included.

The inherited ACK result/stdout, generated remote-source and intent joins are
retained. Source and build bytes must match the actual static proof and exact
candidate. The compiler must have terminated successfully after one invocation
and no runtime. Both actual memory maxima must agree between operation and
static evidence and fit the unchanged 48,128-byte reserve boundary. The former
42,032-byte ABI29 allocation is never assumed for either new policy.

Static evidence additionally requires all35 exact32-byte `arith_status`
initializers to be zero. Static proof still does not establish dynamic stack
safety, runtime placement, compiled scalar arithmetic or numerical acceptance.

The adapter has twelve source/AST and early fail-closed tests. These verify
preserved joins, policy/schema changes, actual-size bounds, no added reference
input and publication ordering. They do not simulate or certify a real
admission. Neither real nor synthetic admission assembly was performed by the
author. Network and process creation are blocked during the test invocation.

The static producer is the independently frozen
`selective_review_v1/audit_elf_v2.py`, SHA-256
`d4069a7874cc295cd7a498cf959e8da597faa9aeca3d1ebbf2758145d91c5132`.
It accepts exact all-zero file-backed bytes or PT_LOAD zero-fill, including
the SDK's file-backed zero NOBITS representation, and records the distinction.
An unset or malformed producer/evidence pin fails before evidence is accessed
or output is created.
