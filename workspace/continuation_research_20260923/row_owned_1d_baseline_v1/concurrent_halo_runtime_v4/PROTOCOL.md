# Corrected halo: fresh three-entry native qualification

This operation requires the actual successful `concurrent_halo_compile_v3` receipt and exact received/cancelled ACK. No receipt is assumed in source, and the old `FAIL_INITIALIZERS` exception is not admitted. The new compiler must prove every ELF's memory limit and all 72 metadata objects, replayed independently before runtime. Earlier failures remain untouched.

The source is the frozen explicit RX4 candidate d71429…f852. Input archive bytes, the 1→2→1 sequence, all six H2D writes, 72 D2H captures, three starts, metadata before/after and the complete local oracle remain unchanged. Only the input manifest's candidate/kernel identities change. No expected payload is packaged.

The host preflight remains standard-library-only. Full input array semantics and successful-compile admission execute in `cs_python` before constructing the SDK runtime. The outer provenance check, host actual ELF replay, complete raw alias/protocol audit and result/capture equality remain separate required gates.

The freshly pinned fatal supervisor b40e8a…c3a7 stops only its own spawned process group on a complete `@cycle FATAL:` record. It also scans after known process termination to catch a late record. Old and active operations are not edited. Success finalization requires `simulator_fatal is None`.

Bounds remain 600/780/840 seconds, with publication before 19:00 UTC. Controls use `concurrent_halo_runtime_control_v4`, job `qeq-concurrent-halo12-runtime-v4-20260923`, namespace `/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v4`. Root serializes launch after all other jobs are received and no compute is live. This transport-only qualifier makes no full-size memory, performance or solver claim.

`prepare_outer.py --compile-receipt-sha256 ACTUAL` creates operational controls only after the real completed compiler and ACK gates. Source-only regression uses retained old metadata/build bytes strictly as synthetic scaffolding, never as a v3 compile receipt or native execution.
