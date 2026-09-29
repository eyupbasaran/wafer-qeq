# Fixed40x25 compile-time transport constants

Coordinate-only preparation. No matrix inputs, H products, SDK/compiler/native
execution or network. The generator authenticates ownership.json by its frozen
62,739-byte SHA-256 identity, then independently checks every destination, cycle,
phase matching, incoming/outgoing role and lane mapping. It imports no producer
or scientific module. All output paths are exclusive; do not rerun generated-v1.

Run synthetic tests with `python -B test_generate.py`. The sole authorized actual
emission, from this directory, is:

```text
python -B generate.py --ownership ../evidence-v1/ownership.json --output generated-v1
```

The recorded result binds the resolved path used at emission.

`ownership_layout.csl` is imported **only by layout**. Call
`get_params(px,py)` on compile-time coordinates and pass the resulting small
struct as the PE's `ownership` parameter. A balanced literal branch tree returns
each owner's outgoing phase; incoming phase is the source owner's outgoing phase.
Neither generated module declares a runtime table or mutable array.

`protocol.csl` is the small PE helper, imported with that parameter. It provides
role(phase): IDLE0/SEND1/RECEIVE2, partner_x/y for nonidle roles, typed tag helpers,
and gather/packet constants. Fixed owners use phase sentinel3 and local_copy=true;
they copy their three values locally outside the three message phases.
Kinds EAST1/WEST2/PERMUTATION3 preserve the existing east/west meaning. Tag fields
are epoch16/kind6/physical-owner10 bits. Helpers require epoch1..65535, kind1..63
and physical owner0..999, a narrower domain than every representable field value.

Runtime `@assert` preconditions represent **caller/state bugs**, not coordinated
payload validation. Future transport must compare untrusted incoming tags against
the expected tag, latch errors, drain the prescribed fixed traffic and join its
common error gate. It must not call these assertion helpers on malformed received
fields or use assertions as a substitute for collective failure handling.

`params.json` is host-only coordinate evidence, never a table to upload to a PE.
`result.json` records all output hashes and statuses:
`PASS_COMPTIME_TRANSPORT_CODEGEN_UNCOMPILED` and
`PASS_FIXED_40X25_OWNERSHIP_INDEPENDENT_CHECKS`.

Tests parse and evaluate the actual emitted CSL branch tree for all1,000 owners
and all3 phases, simulate all3,000 lane deliveries, inspect typed tag constants,
test domain/collision regressions and corruption rejection, and verify exclusive
synthetic output/hash receipts. This is **not CSL compiler qualification**, route
liveness, matrix fit, callback protocol implementation or solver arithmetic.
