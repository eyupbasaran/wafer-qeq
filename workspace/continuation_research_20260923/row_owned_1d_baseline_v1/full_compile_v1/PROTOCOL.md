# ABI5 full-P2 compile-only adapter preparation

This local generator reuses the completed 1D compile controls, changing only the frozen source candidate, full-P2 source contract, fresh namespace/job, and predecessor admission. The compile command, fixed dimensions, two compiler workers, 1,200-second compiler cap, all-1,000-image CSR initializer checks and low-memory end <=48,128 bytes remain unchanged. It never invokes the solver or simulator as part of this compile operation.

The new namespace is `/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v1`, job `qeq-row-owned1d-full-p2-compile-v1-20260923`. The source candidate is the exact ABI5 manifest `e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca`.

## Required predecessor

Before writing actual control files, `derive.py --prior-receipt <actual SHA256>` must verify the current q55 operation under `runtime_control_v1`, job `qeq-row-owned1d-checkpoint55-runtime-v1-20260923`. It requires complete retrieved inventory, the exact supplied receipt, preserved transport sources, a recognized runtime outcome, known process-group termination, and successful exact acknowledgement with no live compiler/simulator and no armed shutdown countdown. Missing, live, unresolved or unacknowledged evidence fails closed. A fully preserved and resolved scientific/runtime failure can be acknowledged without being relabelled as success.

The actual receipt is unknown during generator testing. Synthetic test receipts are used only in temporary local unit fixtures and in-memory generated source strings. They are never written as operational controls or used for a connection. No current runtime output is inferred, and no control files, preparation manifest or connection are created until actual predecessor admission passes.

## Later workflow

After the actual receipt and ACK arrive, parent review can run the generator. Its new `control.py prepare --prior-receipt <same SHA256>` performs local packaging checks and freezes sources. A separate authorized dispatch invokes one SSH connection and at most one compiler; there is no automatic retry, runtime, cleanup or shutdown. All failure artifacts remain preserved, and acknowledgement preserves the recorded compile outcome. Static resident fit is only a compile result; full-solver acceptance still requires a separate native run and independent endpoint audit.
