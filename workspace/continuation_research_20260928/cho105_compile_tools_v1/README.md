# ABI29 CHO105 compile-only transport

Prepared locally for root review and dispatch. No actual preparation namespace,
launch intent, network connection, compiler or simulator was created/executed by
the author. The test's package/prepare roundtrip exists in RAM only.

Entry point: `adapter.py`. Actions are the inherited explicit `prepare`,
`launch`, `progress`, `collect`, `verify-ack`, and `acknowledge`. Root owns them.
The candidate is frozen at `../cho105_resident_v1/candidate-v1`, manifest
SHA-256 `d095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e`.

Scope changes from the authenticated existing SDK compiler adapter:

- Exact105/5×7 parameters; 44 source files with all35 matrix owners.
- New `cho105-resident-compile-v1` package schema and fresh namespace
  `/home/ubuntu/qeq-cho105resident-20260928-compile-v1` for version `v1`.
- Job `qeq-cho105resident-compile-v1-20260928`.
- Fabric12×9 at offsets4,1; exact35 compute-image requirement. The independent
  source review showed all35 matrix payloads are distinct.
- The1,200-second compiler and1,680-second complete-operation bounds remain.
  The inherited extra4,020-second runtime reserve was removed because this
  adapter has no runtime operation.
- No fixture NPZ, runtime inputs, reference charges or scientific entrypoint are
  packaged. The49-member transport includes sources, manifest and compile helpers.

`control.py` reuses the exact reviewed 28September root controller, SHA-256
`d2955a89f81a2784cfac47ae05da4b37ece5be5d64564b311fda44f4fb0e22fb`.
The source guard, process ownership/bootstrap, read-only collector and explicit
exact-receipt ACK implementations are unchanged and separately hash-pinned.
They retain pinned boot/instance/host, fresh no-clobber paths, no automatic retry,
and the keep-on/unarmed shutdown state after ACK. The deadline is1790629200
(28September2026 21:00UTC).

Adapted remote compiler:7,456 bytes, SHA-256
`b2c16d35baa87e58208d0c3a9908c103384a4e1251230cc407dad1d0726c38ed`.

`python -B test_adapter.py`:8 tests PASS. Subprocess APIs and sockets were blocked
for imports, AST checks, candidate hashing, a RAM-only prepare/prepared custody
roundtrip, and mutation tests for matrix bytes, candidate manifest, parameters,
namespace and version. The RAM output path does not exist.

A successful compiler result proves linked-memory checks only. All35 actual ELF
files still need independent initialized-array/owner review. It neither admits
the controller's scalar arithmetic nor accepts a native complete QEq solve.
