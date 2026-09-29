# Focused mapping review: final-byte finding closed

This supplements the preserved declarative mapping in `MAPPING_REVIEW_V1.md`.
The scientific 1,004-source/1,018-build/17-evidence/eight-extra layout and all
17 local producer origins remain unchanged. Root's actual mapping instantiation,
trust/window records and future package remain uncreated by this review.

Reviewed adapter SHA-256:
`394813adc043d14e05b19da3d5769c27c7e54a9aea44b345aee4b6b8d6254c76`.
The source now reads `bootstrap.py` once for final consumption, requires
`ident(source) == value['bootstrap']`, and passes that same `source.decode()`
to `run_once`. The previously reported intervening-replacement issue is closed
at source level and by a negative behavioral test that replaces the file after
`prepared()` and observes rejection before the transport double is called.

The tested revision also binds updated `provenance.py` at
`a016596e2e9a8ef6ca578fc41b69691668b601d38b82ce4202088ec614b4a617`.
`remote_runtime.py` remains
`d5c48aabc2c7438f325dbae5ef735cf322ebf9be4d93bf6903471f1953a3e2ec`.
The helper/logging change is outside this focused mapping review; another
reviewer is handling process/fallback timing. This note does not approve that
separate behavior or grant overall launch readiness.

## Root-authorized synthetic behavioral tests

New `dense_runtime_tools_v1/test_orchestration.py` is **15,099 bytes**, SHA-256
`95c47236f04865422cc4a1f301eeb37124dbf4554d0c1a3cd68a93b13f6bb6bb`.
It was executed once under the bounded local runner. All **eight tests passed,
zero skipped**, return code 0, confirmed termination, 28.702806 s wall and
27.203125 s CPU. The earlier informal nine-case estimate was a counting error.
The preserved capture is
`dense_runtime_tools_v1/orchestration-tests-capture-v1/result.json`, 445 bytes,
SHA-256 `f4ad2dfd75fbee6a062f5556b0988246b53d445579cb7cdbee35960e7b0b66a5`.
The adapter hash remained unchanged before and after this operation.

Coverage comprises a 2,047-file synthetic mapping roundtrip through actual
reader/packing paths; stale authority before writes; changed scientific input;
archive, payload and bootstrap tampering; the final consumed-bootstrap join;
uncertain/invalid launch acknowledgement with exactly one transport-double call;
and malformed retrieval retaining its exact received wire/archive before rejection.

All input files, fake helper bytes and output trees were temporary synthetic
fixtures. Policy, scientific-contract proof, producer pins and remote operations
were scoped test doubles. Fake trust/window strings deliberately cannot satisfy
the production document schema. The suite read source templates but no actual
scientific admission/payload/reference, made no network connection, launched no
child process inside the test, and performed no SDK or numerical computation.
It did not rerun unchanged test suites or qualify the scientific contract itself.

**Focused conclusion:** no remaining scientific-mapping, import-layout or
final-bootstrap-consumption blocker was found in the identified revision.
This is source/synthetic-test evidence only. Actual package custody, explicit
future authority and the independent full outer-process review remain required.
