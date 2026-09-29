# Independent dual-control core review

The reviewed core has no identified mathematical blocker. This is a preliminary core-only verdict; the source-input custody and bounded batch harness require their own review before source cases.

Core SHA-256: `4af5c40aa1aec4457650a2bbd162049e899848fd0d67ab0a0b577b4c23da11d1`. Common base SHA-256: `b6b1045b814cc94ba8f29324f4dbda71074e6a2087e8c02bd836c2d0141897cf`, identical to the saved projected-control core. Only its `CholeskyBlocks`, common gates and validation helpers are used; its projected solver is not called by the dual core.

The full plan, core, common base and eleven tiny tests were read. Four additional independent synthetic tests passed under `core-independent-v1/`, using only six-row SPD controls. They spy on actual H applications, B actions, norms, dot products and `math.fsum` calls and reconcile those counts against the ledger for both diagonal and three-row block preconditioners. They independently recompute saved joint first crossings and the multiplier sign, verify partial-round preservation when the second matvec fails, and check that a terminal cap does not execute an unused next B action or beta update.

The two auxiliary solves are conventional independent FP64 PCG recurrences using B directly. There is no constrained correction C, B1 setup action, fused reduction or paired device execution. With `Hs=-chi` and `Ht=-ones`, `u=sum(s)/sum(t)`, `q=s-u*t` and `lambda=-u` give the correct KKT sign. Reconstructed q is certified by a fresh Hq after a completed pair round; an s-only partial round creates no joint milestone and explicitly marks the returned previous q as inconsistent with the latest partial auxiliary state.

The auxiliary freeze is triggered by a recursive candidate and confirmed using a separately counted true Hx residual at fixed relative tolerance `1e-12`. A false candidate keeps the unchanged ordinary recurrence. A frozen RHS performs no subsequent H/B/dot update; it is retained in charge reconstruction and the joint certificate. A frozen-both endpoint without joint accuracy is an adverse terminal status. No unfreeze, replacement, restart or tolerance adaptation exists. First milestone counts are saved before optional next-iteration B/beta work, and no next recurrence is constructed after sensitivity success or cap.

The additional operation ledger is a logical host-work description. It is not a device collective count, transport count or latency model. The quality gate compares the same matrix's numerical charge reference, not an independent physical-chemistry observable; source binding and shared-budget preservation remain pending harness gates.

The first attempt to run the independent tiny tests under the bundled artifact Python stopped at import because that runtime lacks SciPy. No tests or solves executed in that invocation. The installed Python311 runtime then ran the four synthetic tests successfully; this did not retry a source case or change any core code.
