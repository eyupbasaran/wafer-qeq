# Targeted related-work recheck

10 September 2026,04:01UTC. Primary pages were inspected during the overnight
experiments. This is a targeted scope check, not an exhaustive literature review.
It adds context to the preserved report without changing its measured results.

## Stability is established prior work

Cools, Yetkin, Agullo, Giraud and Vanroose analyze propagation of rounding errors
in pipelined CG, estimate the recursive-to-true residual gap, and use automated
residual replacement to improve attainable accuracy. Cools and Vanroose also
study stabilized recurrence variants. These works prevent presenting residual
replacement, roundoff-aware stopping, or the general stability/performance
tradeoff as our new idea. Our current work has a different implementation scope:
an equality-constrained charge problem, representedFP32 matrix, checkpoint
association and explicitly limited simulator primitives. That distinction alone
does not establish a contribution. A stronger baseline should include a suitable
stable communication-reduced solver, not only ordinary dualPCG.

Sources: [rounding-error and residual-replacement study](https://arxiv.org/abs/1601.07068),
[stabilized pipelined CG variants](https://arxiv.org/abs/1706.05988).

## Sparse kernels on Cerebras are already an active research area

Shah, Di and Becchi's April2026 preprint studies CSL SpMM and SDDMM kernels,
including compressed storage, host streaming, multiple I/O channels and memory
limits. Its design stores dense-vector/matrix slices at workers and streams
sparse matrix batches; partial sums move through worker/accumulator stages.
Our present component keeps a small matrix resident and evaluates scalar SpMV.
Those different input-residency and workload contracts prevent direct comparison
of their headline ratios with our simulator cycles. Sparse-kernel mapping or
using compressed formats on Cerebras is not a defensible novelty claim for us.

Source: [Exploring Sparse Matrix Multiplication Kernels on the Cerebras CS-3](https://arxiv.org/html/2604.27985v1),
especially Sections3.1.1–3.1.2. This recheck does not independently reproduce
their experiments or assess every numerical-validation detail.

The ISC2026 poster abstract on SpMV describes arbitrary-sparsity CSR input, a
host/device split, component profiling and communication-dominated execution.
It names a full resident SpMV/Krylov solver as later work. That is a close
implementation-level comparison to include in a future related-work section.
The public page lists Jonathan Schaefer as speaker and Daniel Renschler,
Johannes Gebert and Mark Parsons as contributors. Search results also display
registered attendees; attendee names must not be treated as authors.

Source: [SpMV for the Cerebras Wafer-Scale Engine, ISC2026 poster abstract](https://isc.app.swapcard.com/event/isc-high-performance-2026/planning/UGxhbm5pbmdfNDQ1NjYxMg==).

## Charge error needs force and energy validation

The iQEq work for fourth-generation neural-network potentials evaluates iterative
charge determination against a direct solution, examines tolerance effects on
charges and forces, and tests energy behavior in molecular dynamics. Its charge
model and periodic treatment differ from our cutoff/shielded source, so its
tolerance values cannot be copied into our acceptance gates. It illustrates
the missing validation level if we want a chemistry-facing claim: connect solver
error to force/energy accuracy and trajectory behavior.

Source: [Iterative charge equilibration for fourth-generation high-dimensional neural network potentials](https://arxiv.org/html/2502.07907v2),
SectionsII.2 andIII.2–III.3.

## Consequence for our next decision

The present question should remain narrow: can an ownership-compatible checkpoint
policy meet an independently checked charge-quality contract and improve total
accepted-solve cost against competent stable controls? Neither a reliable-update
policy by itself nor a faster component against our weaker custom baseline is
sufficient. The immediate saved-state block test answers a feasibility question;
it cannot establish that broader advantage.
