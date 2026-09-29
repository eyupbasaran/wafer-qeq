# Decision rule for the next operator comparison

This is a prospective research decision record, not a new result.

The SDK hypersparse SpMV implementation is an established reference, with its
own distributed input and output ownership. We must distinguish our instrumented
SDK-derived port from an untouched SDK release.
[Cerebras SDK example](https://github.com/Cerebras/sdk-examples/tree/master/benchmarks/spmv-hypersparse).

The recent CS-3 sparse-kernel paper studies SpMM and SDDMM, including host-device
streaming, sparse storage and mapping choices. Its SpMM evaluation uses256 dense
columns and synthetic matrices, rather than our two sequential vector inputs.
It explicitly discusses keeping results resident for consecutive operations as
future work. Its CPU speedups are not numbers we can directly compare with our
simulator two-H bracket. Residency or sparse storage alone is therefore an
insufficient novelty argument.
[Shah, Di and Becchi, v2,9August2026](https://arxiv.org/html/2604.27985v2).

## Decisions after the actual matched results

1. If the new sparse implementation loses to its matched dense arm, reject that
   implementation for this frozen two-use regime. Separate row evaluation,
   distribution, setup and consensus costs before proposing another change.
2. If it wins internally but loses to the SDK-derived ordinary arm at the
   prospective common quality bound, integrate the stronger established kernel
   as the performance reference. Do not build a paper around beating our weaker
   baseline. This does not yet select the full solver: if its ordinary arithmetic
   cannot reach the required QEq endpoint, compare time-to-accepted-solution and
   the cost of an adequate accuracy strategy before discarding compensation.
3. If it wins against that reference, retain the actual error levels and disclose
   partitioning, arithmetic and instrumentation differences. This is a whole
   implementation comparison, not a causal communication-only ablation.
4. In every case, a gamma117 operator pass does not establish a converged QEq
   solution. Full-solver true residual, constraint accuracy, total H calls,
   complete memory footprint and several problem/mapping regimes remain needed.

My assessment: the current work is building credible measurements. Neither
the source-only SDK bridge, removing redundant static validation, nor a possible
17-cycle per-term accessor fix is independently a strong research contribution.
A useful research question would identify and validate the regimes where an
alternative ownership/communication scheme improves a complete solver at a fixed
accuracy target. We do not yet have the evidence to claim that result.
