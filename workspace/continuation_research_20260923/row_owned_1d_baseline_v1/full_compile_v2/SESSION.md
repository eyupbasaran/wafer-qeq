# Single compile-only operation

Local prepare and review passed after the qualification-path correction. The preserved v1 draft was never launched. The v2 launch is one new compile operation, not a retry of a remote failure.

- Local live terminal session: 83686 (launched 23 September 2026, approximately 02:57 UTC).
- Remote namespace: `/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v2`.
- Job: `qeq-row-owned1d-full-p2-compile-v2-20260923`.
- Candidate manifest: `e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca`.
- Control SHA-256: `f7da983e47a361c504816df5a8f6fe5e81c0234eb9e5e5e33c86d3db1fadac00`.
- Remote driver SHA-256: `ab096c86516bf133557611ed510728e717bb7474f4e4058663e4214660d1e0f7`.
- Limits: 1,200-second compiler, 1,380-second remote runner, 1,440-second outer wait, 1,800-second transport, two compiler workers.
- No simulator, solver, physical hardware, automatic retry, cleanup or shutdown.

Wait on the existing local process. Do not launch again or open a second SSH connection while this operation is unresolved. The output files may contain a large base64 `EVIDENCE` line; do not print that line. After complete retrieval, inspect the exact recorded outcome and all ELF/initializer checks, then perform local ACK review and the exact receipt acknowledgement. Keep the VM on and verify the acknowledgement cancels any shutdown countdown.

Static fit alone does not establish numerical convergence or performance. The unchanged allreduce-gather full solve is deferred because the preceding one-H operator spent approximately 1,336 seconds waiting for queued execution and a small output transfer.
