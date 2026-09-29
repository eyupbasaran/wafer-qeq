# Resident compile-only static replay

This local checker is specific to the unchanged dense resident candidate-v2
manifest `885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609`.
It requires the actual successful compile receipt from dense-compile-v4 and
checks its complete retained source/build inventory. It invokes no compiler,
SDK, simulator, SSH, collector or acknowledgement. `acknowledge.verify` is used
only as an authenticated local receipt checker; actual ACK remains a separate
root-operator responsibility.

The preserved operator ELF audit is SHA-pinned. Only its two expected-manifest
scope assertions are replaced, in an in-memory module, with the resident schema
and bounded dynamic-entry scope. No manifest or receipt is rewritten/relabelled.
The owner-tag, CSR ABI/payload, ELF parser, overlapping-load consistency and
all-1000-owner replay functions remain unchanged. The preserved static memory
helper is also pinned; its exact remote result is replayed. Every stored ELF
additionally retains a low-address PT_LOAD endpoint at or below 48,128 bytes.

Success means 1,000 exact initialized logical owners and static linked reserve.
It is **not** ABI27 runtime admission, loaded placement, dynamic stack safety,
transport/controller liveness, numerical endpoint acceptance or performance.

Example, only after the real compile and complete retrieval exist:

```
python -B audit.py --compile-root ../resident_integration_v1/dense_compile_v1 --receipt-sha256 ACTUAL_RECEIPT_SHA --output result-v1
```

`--output` is an exclusive direct child of this checker folder (absolute paths
are recommended). Existing artifacts are never changed. Synthetic tests use
fresh temporary fixtures and explicitly mocked entrypoint dependencies. The CSR
mutation regression reads one closed historical dense ELF and mutates RAM only;
it does not qualify that old build as the resident build.
