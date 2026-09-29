# Bounded pruned SDK compile transport, v2

This fresh adapter preserves the unlaunched v1 sources and prepared artifacts.
Root alone owns preparation, transport, compilation, retrieval and ACK. This
task authored source and ran one local test process; it did not prepare a
package or invoke network/compiler/runtime operations.

## Scope and custody review

The exact candidate remains
`316811350f0bdc109ab1a5a5a204e633ff8810e80ffd20d00453cbd30990f566`:
ABI28, full 3000-row geometry 40x25, unchanged operator and method requirements,
one 434-byte unreachable Q_READY branch deletion, all other 1008 sources unchanged.
Only 1009 authenticated source files and compile support enter the package;
there is no runtime fixture, reference solution, solver driver or simulator.
The rendered remote compiler is byte-identical to the previous SDK resident
compile transport, including its 1200-second compiler timeout and parameters.

The previous 1680-second admission check was insufficient to describe a complete
compile/retrieval/ACK reservation. V2 changes only orchestration admission,
publication timeout and namespace selection. Both local launch and the remote
bootstrap require 2400 seconds remaining before 28 September 2026, 21:00 UTC.

| Reserved component | Seconds |
|---|---:|
| Launch transport/prelude |120|
| Detached supervisor wait |1440|
| Two owned process-group termination paths |42|
| Guard finish |30|
| Receipt publication |120|
| Evidence retrieval |180|
| Receipt ACK |120|
| Scheduling, preflight and verification margin |348|
| **Total reservation** |**2400**|

The inherited group termination makes at most two 10-second TERM/KILL censuses
plus a 1-second reap per group. Bootstrap may terminate its supervisor and the
separately owned compiler group, hence 42 seconds. Publication now uses
`min(120, remaining_to_absolute_deadline)`, rather than the entire remaining
window. The scientific compiler source and its 1200-second timeout are unchanged.

This is a conservative whole-operation reservation with bounded implemented
phases, not a guarantee of successful retrieval under filesystem/network
failure or arbitrary operator delay. A supervisor/publication failure can leave
no complete receipt; root must preserve and inspect that failure, never
automatically relaunch. Completion and numerical success are not inferred.

Only version `v2` is accepted, yielding
`/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v2` and job
`qeq-sdkresident3000-pruned-compile-v2-20260928`. The CLI defaults to `v2` and
prepared-state verification rejects the unlaunched v1 namespace.
Original boot/instance/guard checks, exclusive files, no conflicting compute,
one compiler process, immutable retrieval and unarmed ACK are inherited.

## Local validation

Thirteen tests passed on the first bounded local run: outer 0.6701382 seconds,
return code 0, known terminated. Process/network constructors and actual
prepare/package/save/launch/collection calls are blocked inside the tests.
They include the inherited source/payload/provenance mutations, byte equality of
the remote compiler, exact 2400-second sum, bounded publication, unchanged
remaining bootstrap, and exclusive v2 namespace/default. Test capture:
`test-capture-v1/` (result SHA
`ebd710962b15b53533351dd702d107ecfbf7241545cf0e7110aeb51544084113`).

Reviewed source pins:

- adapter.py: `3e7d96cbca7f573f89dd1ffa54f07c96d81bf81139f35aabb709e1b31311955b`
- control.py: `d2955a89f81a2784cfac47ae05da4b37ece5be5d64564b311fda44f4fb0e22fb`
- test_adapter.py: `cd227deb250599b82d112f9301ea0433901c8b22efb242c99e37eb6e8a23bff7`

Even a successful compile provides static fit evidence only. A complete
all-image initializer audit and actual admission remain necessary before any
later runtime; no runtime is included in this operation or reservation.
