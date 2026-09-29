# Deferred chunked-product operator compile

Only the additive generator and in-memory tests are prepared here. No operational controller, remote namespace, receipt, compilation or runtime is created by this preparation.

The fixed source is `chunked_product_source_v1/candidate-v1`, manifest `cbc3c64b1a156761974d2a7e106a47296753a2a11e21b404c085317fb84b0208`. It is the standalone40x25 one-H operator: the same exact-copy gather and forward Neumaier row arithmetic, with separately materialized64-product vector chunks. It does not implement a full solver. Native arithmetic equivalence and timing remain unqualified.

The prospective new compile inherits the exact-gather operator's compiler, source inventory,1000-ELF CSR initializer proof, all-PE low-memory ceiling48,128 bytes,1024-byte reserve,1200-second compiler limit and two workers. It requests one compile, zero runtime sessions, no retries, cleanup or shutdown. Success would mean compiled operator fit and initializer verification only.

Generation requires an explicit actual receipt for the currently running `qeq-row-owned1d-selective-exact-full-runtime-v1-20260923`, its complete closed retrieval, the pinned current preparation and helper identities, exact intent/package join, resolved runtime process custody, and the exact completed acknowledgement. All guarded jobs must have been received, with no live compute process and shutdown cancelled. Properly classified preflight/runtime/post-runtime failures are admissible only after complete custody and acknowledgement. A successful scientific solve is not required. Missing or partial evidence cannot authorize successor controls.

After the parent reviews this preparation and the current runtime is fully closed, the prospective local-only generation command is:

```
python -B derive.py --prior-receipt <actual-completed-runtime-receipt-sha256>
```

No receipt value is assumed or frozen in advance. Generation writes exclusive future controls under this directory and binds the supplied receipt; preparing or launching those controls remains a separate parent action. The distinct future namespace is `/home/ubuntu/qeq-row-owned1d-chunked-product-20260923-compile-v1`.
