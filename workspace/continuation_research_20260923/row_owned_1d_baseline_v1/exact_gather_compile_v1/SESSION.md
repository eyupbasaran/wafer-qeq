# Standalone exact-gather compile launch

One bounded compile-only operation was launched from root terminal session **35503** on 23 September 2026, approximately 03:13 UTC. No other remote operation is active in this task.

The prior full-P2 SUM-gather compile completed successfully with maximum static memory end 43,008 bytes; its actual receipt `813eb3a2d9cad1fe34318cdfa8400a4a9178fe4e065b8c64a33818244915c4cb` has been acknowledged. The acknowledgement confirmed no live SDK/compiler processes and cancelled the shutdown countdown. The VM stays on.

This new compile binds the standalone exact-gather candidate `efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580`. It does not compile or run a full solver. Local derivation, preparation and review all passed in separate preserved captures.

- Job: `qeq-row-owned1d-exact-gather-compile-v1-20260923`.
- Namespace: `/home/ubuntu/qeq-row-owned1d-exact-gather-20260923-compile-v1`.
- Control SHA-256: `a2760a510623df1e204f1decca7230046966419bb0306fb1a38e827f0604b459`.
- Remote driver SHA-256: `98429d090e4e95cad7e996afc8003e5bfad3dcd8447e18300acac4487927d2d1`.
- Limits: compiler 1,200 seconds; runner 1,380; outer 1,440; transport 1,800. Two workers, no runtime, retry, cleanup or shutdown.

Wait on the existing terminal process. Never relaunch while unresolved. Inspect bounded non-`EVIDENCE` capture lines only, then the returned operation/ELF/initializer records. A successful compile still needs its exact receipt ACK before any separate runtime preparation.

The future one-H runtime retains the same q55 input, five simulator threads, 26-read schedule and eight full-vector replica samples. In addition to existing numerical checks, all 3,000 output words must equal the preserved SUM-gather output bits. The runtime adapter is under `exact_gather_runtime_tools_v1`; operational controls must remain absent until the actual successful compile and ACK exist.
