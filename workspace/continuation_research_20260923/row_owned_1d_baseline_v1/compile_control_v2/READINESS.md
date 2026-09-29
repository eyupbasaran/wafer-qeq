# Independent 1D compile after the resident linker failure

The resident ABI4 compile returned `FAIL_COMPILE`: one compiler process, exit1 after approximately914.7seconds, no timeout and no runtime. Its complete retrieval receipt is `d161e7d86aa1c6834ae94a6b59db30ac700b0d40f09c06de679f4961d5538d1a`. Exact acknowledgement succeeded, found no live compiler/linker/container/simulator process and cancelled shutdown. No resident runtime exists.

`compile_control_v1` remains preserved as an unlaunched prospective draft. This fresh `compile_control_v2` derives its unchanged compiler/CSR gate from that draft and replaces only the predecessor admission and operation namespace/job. It is a new independent 1D baseline compile, not a retry of the resident candidate. The 1D source manifest remains `3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98`.

The new gate requires the explicit exact actual receipt above. It imports the pinned resident compiler verifier, rechecks every returned file and requires the actual compiler-failure stage/counts, normal exit1 with resolved process custody, exact ACK, zero acknowledged runtime sessions and cancelled shutdown. Preparation freezes the identities of the actual retrieval, intent, receipt and ACK; payload generation checks those same identities again.

Fresh namespace: `/home/ubuntu/qeq-row-owned1d-spmv-20260923-compile-v2`. Job: `qeq-row-owned1d-spmv-compile-v2-20260923`. One compiler command, two workers,1200-second compiler cap;1380/1440/1800/2400-second runner/outer/transport/deadline bounds. No runtime, automatic retry, cleanup or shutdown. All1000 stored compute images must pass the unchanged full three-array CSR initializer proof and48,128-byte allocated low-memory end gate. Static fit remains unknown until a real compiler result.

After review, root can use:

```text
python -B .../compile_control_v2/control.py prepare --prior-receipt d161e7d86aa1c6834ae94a6b59db30ac700b0d40f09c06de679f4961d5538d1a
python -B .../compile_control_v2/control.py review
```

Only root performs `control.py launch` and the later `ack-review`/`ack` with the actual new receipt. This source-only subtask has not prepared a launch payload or opened a connection. Runtime preparation and sampled-readback work remain deferred until compile qualification succeeds.
