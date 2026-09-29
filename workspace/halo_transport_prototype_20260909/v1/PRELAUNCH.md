# Tiny halo prelaunch record

2026-09-09. User confirmed that ubuntu@13.48.56.68 remains available.

The exact installed SDK image and cs_python/cslc host launchers match prior
hashes. The installed frontend and MP/memcpy resource sources were retrieved
and reviewed; no speculative message-passing compiler flag is used. Compilation
will invoke the authenticated frontend through the authenticated cs_python
container launcher, avoiding reliance on an uninspected host sdk_debug_shell.

Local checks passed: 17 protocol tests, 5 independent dense-fixture/ABI tests,
and 11 simulator-driver test-double tests. The driver review found and corrected
two errors before launch: SDK column-major word interleaving and the three owned
bits in the device bitmap. Partial readbacks are preserved on later failure.
These are host tests, not simulator evidence.

The source review covers explicit MP queues4/5, bank14 colors14-18; allreduce
queue2, color8, tasks17-20, DSR1; and installed memcpy reservations. MP operations
complete locally before the same PE enters allreduce. Compilation must still
establish automatic DSR/resource allocation legality. The preserved allreduce
internally reads a timestamp at completion; no timestamp is exported, retrieved,
or used to make a performance claim.

The package has 10 files, 31,665 bytes, SHA-256
7394f3de507cb2fcd5bc151808f66d6c3629b47ec8aeb79411978898cc7dc369.
Source and fixture hashes are recorded in package-v1/manifest.json. Packaging
does not establish compiler or runtime success.

One top-level compiler invocation (including normal core/east/west subcompiles
for memcpy), four-kernel-ELF static inspection, and at most one conditional
simulator session are planned. Bounds are 300 seconds for compilation and 180
seconds for runtime. Fresh remote namespace:
/home/ubuntu/qeq-halo-prototype-20260909-v1. No automatic retry or cleanup.

The schedule is deliberately staged by source. It neither implements nor
qualifies a scalable many-sender scheduler. Device output is paired vector
bits; the subsequent tiny CSR arithmetic check runs on the host. This is not
a complete QEq/PCG solver, water3000 device test, speedup, or publishable result.
