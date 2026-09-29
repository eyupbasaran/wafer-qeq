# Core implementation gate

Core and model are frozen. No actual source matrix or solver trajectory was loaded or executed during this implementation gate.

- core.py SHA:d8b43c4e6d767c1c33ce14914249af48cf211661099a6fc789079da54e0233e3
- blocked_model.py SHA:6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452, byte-identical to the reviewed association model.
- test_core.py SHA:5a92df97d33b2c7c10d5fb4fb0136c6405ddb8dcb1723c7b28351670440644fe

The derivative adds a blocked arm, its setup object and a checkpoint-only Hproduct branch. Iterate, projections, preconditioning, stopping reasons and all ordinary vector/scalar methods are unchanged. Four synthetic groups pass, including source-level AST equality of those methods and exact old-mode trace/counter equality on a tiny diagonal problem. A separate synthetic3000-dimensional diagonal exercises the fixed40×75 block geometry and strict cap; it contains no physical source data.

`iterate(H,chi,B,w,'blocked',maxiter=200,state=state,guard=guard)` and `arrays(state)` keep the prior ABI. The arrays export adds `checkpoint_block_partials` as FP32[completed checkpoint,3000,40], or an empty FP32 vector if no checkpoint product completed. All old trace arrays are preserved. The driver must distinguish partial numerical failure from input/contract failure as before.

Existing H32_checkpoint and active coefficient multiplication counts remain. New counts distinguish attempted/completed blocked H products, attempted/completed40 block components, completed active products and local/global tree additions, plus local/global positive-zero padding. Forty local components constitute one full H action, not40 H-equivalents. A failed product preserves its attempt/component counters without fabricating completed partials.

The one test process consumed0.421875 CPU seconds and0.41209080000407994 inner active-wall seconds; outer command wall was0.6485215 seconds. Charge at least the complete outer duration and process CPU, including independent/root tests separately. No failed synthetic test occurred in this derivative namespace.

The parent-owned driver and architecture-owned launcher still require their independent gates. Source execution is conditional on the saved-state association audit passing, the latest shared budget, and the prospective deadline. The new trajectory's independent auditor must verify the sealed old prefix through update16 and all new blocked checkpoint partials, without rerunning either old source control.
