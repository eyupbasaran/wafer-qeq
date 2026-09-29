# Matched CHO105 receive-microthread correction

This is a source-only correctness correction for the existing frame-zero uninstrumented projected ABI6 and centered paired ABI8 solvers. It is not a numerical optimization or a new experimental input.

Both exact-copy engines permit one send and one receive to be live concurrently. TX explicitly uses microthread 2; west RX currently inherits microthread 2 from input queue 2. The SDK forbids concurrent operations on the same microthread. The small concurrent halo has now exposed a UT2 ownership fatal; the same static hazard exists in both retained CHO kernels. Earlier successful numerical outputs remain evidence of those executions, not proof of all-interleavings safety.

## One identical change per kernel

Add `const exchange_in_ut = @get_ut_id(4);` and set `.ut_id = exchange_in_ut` on the four receive-side fabric descriptor loads and their four asynchronous moves. TX remains UT2. No routing color, queue, task, DSR identity, callback, descriptor extent, memory buffer, arithmetic, projection, scalar reduction, input, guard, clock or acceptance gate changes.

Each RX first loads a memory-only destination with no explicit UT, then a fabric source with UT4. Source UT4 therefore wins under SDK operand precedence. The instruction also specifies UT4. The four directions share one serialized receive state machine and cannot be live together. TX2, RX4, collective UT3/6 and retained memcpy resources0/1 are disjoint. Both streams must retire before stage progression and later arithmetic.

The complete parent source trees and four CSR/input artifacts are authenticated. A reversible byte transformation establishes the exact kernel edit; every other source file and artifact remains unchanged. Tiny tests check the old collision, new resource allocation, lifecycle anchors, all four overrides and wrong/partial transformations. They do not prove compiler lowering or concurrent native execution.

## Prospective next qualification

After source review, compile both corrected candidates and repeat the same frame-zero full solves with unchanged raw input, full CSR readbacks, endpoint/counter audit and root start/end clocks. Check all non-clock terminal evidence against the corresponding retained parent separately from numerical acceptance. The new cycles are a fresh paired comparison; do not silently replace old timing results or ascribe changes to formulation alone. No new frames8/12 until both corrected frame-zero outcomes are closed and interpreted. An error, incomplete output or failed endpoint remains a failure; no threshold adjustment or source tuning is authorized by this plan.

Primary semantics: [Microthread IDs](https://cerebras-sdk-docs-130.netlify.app/csl/language/microthreads_wse3), [DSD microthread responsibility](https://cerebras-sdk-docs-130.netlify.app/csl/language/dsds). These are Cerebras SDK documentation snapshots; no claim of a new library qualification.
