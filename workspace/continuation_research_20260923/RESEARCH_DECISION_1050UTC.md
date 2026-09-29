# Research decision after the scalar collective measurement

23 September 2026. This is an internal experiment decision, not a publication claim.

## What is established

The 40-by-25 SDK simulator scalar benchmark passed the complete raw-wire, all-1000-PE source-order and custody audit. Root invocation-to-local-callback body intervals are 4018, 4020 and 4022 cycles for one, two and three values. All three retained repetitions per width agree. Wrapper intervals are 8779, 8831 and 8878 cycles; these have different scope and are not subtracted. This single simulator session is not an estimate of hardware variability.

Two completed updates of the subsequently stopped 3000-row instrumented solver each spent 451744 root cycles between H launch and callback. Inter-launch intervals were 503742 and 503612 cycles. These observations do not cover a converged solve, and the H interval includes validation, replication, communication and arithmetic. The stop was for simulator wall-clock cost, not a numerical failure.

Complete CHO105 frame0 host controls passed independent endpoint gates for both strict projected PCG and the known constrained-residual-update recurrence. Both required 49 updates plus four accurate checkpoints. The latter reduced logical SUM lanes from 522 to 240 without reducing H applications. Native endpoints and matched full-solver timing are still pending.

## Implications

Scalar batching is inexpensive here, but reductions are too small a fraction of the observed large-system iterations to support a large speedup by reduction removal alone. The known recurrence is a useful baseline correction, not an original numerical method.

The current H implementation uses scalar DSR operations, per-product arithmetic checks, repeated CSR validation, a full replicated-vector scan and full-vector replication. Improving these costs can produce a real implementation gain. It cannot by itself establish a new SpMV contribution, especially against optimized vectorized and two-dimensional implementations.

The historical reliable two-auxiliary-solve baseline uses more H applications but fewer SUMs. Its ranking must use matched accepted-charge work and measured operator costs; substituting old 2D operator times for the new 1D mapping would be invalid. A small complete-system native comparison is necessary before a larger commitment.

## Execution priorities

1. Close both complete CHO native solves under unchanged endpoint gates. Preserve all failures. Repair transport adapters separately from numerical sources.
2. Compare the known constrained recurrence with the reliable conventional auxiliary formulation using matched arithmetic and no deliberately wasted cold-zero products or terminal vector updates.
3. Measure the frequent naive-H path on all PEs. Separate validation/fill, communication and row arithmetic before choosing the next optimization.
4. Treat vectorization or validation amortization as implementation improvements. Require a matched accepted-solve benefit before extending the experiment set.
5. A potential paper must establish an accuracy- and memory-constrained solver/mapping tradeoff across complete systems, against credible conventional baselines. A tiny-system speedup or a single better operator does not satisfy that bar.

## Related-work constraint

Adaptive precision and residual-gap control are established research directions, including AMP-PCG (Guo, de Sturler and Warburton, 2025). Cerebras sparse-kernel optimization and multiple 2D allgather strategies also have prior work. Any contribution statement must identify a specific tested distinction instead of claiming novelty from the platform alone.

- https://arxiv.org/html/2505.04155v1
- https://arxiv.org/html/2604.27985v1
- https://www.research-collection.ethz.ch/bitstreams/f5a5e4cc-933a-47dc-be3e-93981330298d/download

The research deadline remains 19:00 UTC / 22:00 Istanbul. Publication is an evaluation target, not a promised outcome. The VM must stay on until then.
