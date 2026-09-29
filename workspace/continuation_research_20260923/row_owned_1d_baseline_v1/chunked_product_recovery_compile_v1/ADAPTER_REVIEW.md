# Recovery-aware successor compile, deferred

The original chunked_product_compile_v1/derive.py is immutable, pinned at
ef3f19e2a1a9449f447ace573b607c312a669f8cc038211a5f83f088abe1ff5c.
This additive adapter retains its frozen candidatecbc3c64b, source manifest,
CSR/ELF gates, compile bounds, compiler command, custody, retrieval and ACK code.
The compiler cap remains1200 seconds with two workers; no runtime is requested.

The local predecessor admission changes only its recovery join and read paths:

| Original local evidence | Successor uses |
|---|---|
| original runtime result | separate recovery-v1/result.json |
| original retrieved receipt and files | separate recovery-v1/retrieved |
| original runtime ACK | separate recovery acknowledgement-v1 |
| original intent/preparation/helpers | same preserved original files |

Before that adapted original admission runs, the exact reviewed recovery helper
replays original intent, immutable FAIL_TRANSPORT capture, recovery producer/query,
closed receipt and resolved process custody. Its exact completed ACK is mandatory.
All original classified-stage, clean-command and preparation/qualification checks
then run as before. The frozen predecessor record includes recovery provenance
and ACK identities and is rechecked by prepare() and payload(). A classified prior
runtime failure is preserved and does not require numerical acceptance.

Fresh successor identity:
qeq-row-owned1d-chunked-product-recovery-compile-v1-20260923,
/home/ubuntu/qeq-row-owned1d-chunked-product-recovery-20260923-compile-v1.
The remote bootstrap remains unchanged except that identity. It requires the
actual predecessor receipt at its original remote namespace, the guard's exact
received receipt entry, every job received, and no live foreign workload before
beginning the one new compile. Recovery never relocates remote predecessor files.

No real controls are generated without the actual recovered receipt and complete
ACK. Synthetic tests use in-memory receipts only. No source candidate, preparation,
compiler, runtime, SSH or shutdown operation is performed by this source task.
The original unresolved VM job blocks all successor compute.
